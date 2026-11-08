import numpy as np
from measurements_v1.metrics import measured


def cutoff(scores, blocks, budget=.01, minimum=1000):
    scores=np.asarray(scores,dtype=float);blocks=np.asarray(blocks)
    if scores.ndim!=1 or blocks.shape!=scores.shape or not np.isfinite(scores).all() or np.any(scores<0) or np.any(scores>1):
        raise ValueError('Aligned finite probability scores required')
    if set(np.unique(blocks))!=set(range(5)):
        raise ValueError('Five benign blocks required')
    cuts=[]
    for b in range(5):
        v=np.sort(scores[blocks==b]);n=len(v)
        if n<minimum:raise ValueError('Insufficient benign support')
        cuts.append(float(np.nextafter(v[n-int(np.floor(budget*n+1e-12))-1],np.inf)))
    return max(cuts)


def block_counts(scores, blocks, threshold):
    return [dict(block=b,normal_rows=int(np.sum(blocks==b)),FP=int(np.sum((blocks==b)&(scores>=threshold))),
                 FPR=float(np.mean(scores[blocks==b]>=threshold))) for b in range(5)]


def rank_auc(negative,positive):
    """P(positive > negative) + half of exact ties, without score rounding."""
    negative=np.sort(negative);positive=np.asarray(positive)
    if not len(negative) or not len(positive):return None
    left=np.searchsorted(negative,positive,side='left');right=np.searchsorted(negative,positive,side='right')
    return float(np.sum(left.astype(float)+.5*(right-left))/(len(negative)*len(positive)))


def distribution(values):
    values=np.asarray(values)
    if not len(values):return None
    return dict(rows=len(values),mean=float(np.mean(values)),quantiles={str(q):float(v) for q,v in zip((0,.5,.9,.95,.99,.999,1),np.quantile(values,[0,.5,.9,.95,.99,.999,1]))})


def ks_distance(a,b):
    a=np.sort(a);b=np.sort(b);axis=np.unique(np.concatenate((a,b)))
    delta=np.searchsorted(a,axis,side='right')/len(a)-np.searchsorted(b,axis,side='right')/len(b)
    i=int(np.argmax(np.abs(delta)))
    return dict(distance=float(abs(delta[i])),at_score=float(axis[i]),source_CDF_minus_target_CDF=float(delta[i]))


def analyze(cal,cb,score,classes,blocks,matches,frozen_cutoff):
    normal=classes==0;neg=score[normal];nb=blocks[normal]
    reproduced=cutoff(cal,cb)
    if reproduced!=frozen_cutoff:raise ValueError('Frozen source cutoff not reproduced')
    target_cut=cutoff(neg,nb)
    old=measured(classes,score>=frozen_cutoff);oracle=measured(classes,score>=target_cut)
    old_unmatched=measured(classes,score>=frozen_cutoff,~matches);oracle_unmatched=measured(classes,score>=target_cut,~matches)
    return dict(source_cutoff=frozen_cutoff,target_benign_oracle_cutoff=target_cut,
        cutoff_difference=target_cut-frozen_cutoff,source_blocks=block_counts(cal,cb,frozen_cutoff),
        target_blocks_frozen=block_counts(neg,nb,frozen_cutoff),target_blocks_oracle=block_counts(neg,nb,target_cut),
        source_benign=distribution(cal),target_benign=distribution(neg),benign_KS=ks_distance(cal,neg),
        target_metrics_frozen=old,target_metrics_oracle=oracle,
        target_unmatched_frozen=old_unmatched,target_unmatched_oracle=oracle_unmatched,
        target_attack_score_auc=rank_auc(neg,score[~normal]),
        per_attack_score_auc={str(i):rank_auc(neg,score[classes==i]) for i in range(1,11)},
        target_class_score_distributions={str(i):distribution(score[classes==i]) for i in range(1,11)},
        oracle_FP_change=oracle['FP']-old['FP'],oracle_FN_change=oracle['FN']-old['FN'],
        diagnostic_only=True,target_benign_reused_for_oracle_evaluation=True,
        target_attack_labels_used_for_cutoff=False,deployable_threshold_selected=False)
