import numpy as np
from measurements_v1.metrics import measured
from rf_inner_device_v4.methods import calibration_cutoff


def aligned(a,b,fields):
    for field in fields:
        if not np.array_equal(a[field],b[field]):raise ValueError('Paired row mismatch: '+field)


def cohorts(matched2,matched3):
    a=np.asarray(matched2,dtype=bool);b=np.asarray(matched3,dtype=bool)
    if a.shape!=b.shape or a.ndim!=1 or np.any(a&~b):raise ValueError('Fit2 reference must be nested in fit3 reference')
    return dict(all=np.ones(len(a),dtype=bool),matched_both=a,newly_covered_by_fit3=~a&b,common_unmatched=~b)


def auc_sorted(negative,positive):
    if not len(negative) or not len(positive):return None
    left=np.searchsorted(negative,positive,side='left');right=np.searchsorted(negative,positive,side='right')
    return float(np.sum(left.astype(float)+.5*(right-left))/(len(negative)*len(positive)))


def score_summary(values):
    if not len(values):return None
    q=np.quantile(values,[.1,.5,.9,.99])
    return dict(rows=len(values),mean=float(np.mean(values)),q10=float(q[0]),median=float(q[1]),q90=float(q[2]),q99=float(q[3]))


def model_metrics(score,classes,blocks,cal_score,cal_blocks,source_cutoff,masks):
    source,_=calibration_cutoff(cal_score,cal_blocks)
    if source!=source_cutoff:raise ValueError('Original one-device cutoff not reproduced')
    normal=classes==0;oracle,_=calibration_cutoff(score[normal],blocks[normal]);negative=np.sort(score[normal]);result={}
    thresholds=dict(source_one=source,target_benign_oracle=oracle)
    for policy,cut in thresholds.items():
        pred=score>=cut
        result[policy]=dict(threshold=cut,cohorts={name:measured(classes,pred,mask) for name,mask in masks.items()},
            normal_blocks=[dict(block=b,rows=int(np.sum(normal&(blocks==b))),FP=int(np.sum(normal&(blocks==b)&pred))) for b in range(5)])
    rankings={}
    for name,mask in masks.items():
        positive=mask&~normal
        rankings[name]=dict(attack_rows=int(positive.sum()),benign_reference_rows=len(negative),attack_auc=auc_sorted(negative,score[positive]),
            classes={str(i):dict(support=int(np.sum(mask&(classes==i))),auc=auc_sorted(negative,score[mask&(classes==i)]),scores=score_summary(score[mask&(classes==i)])) for i in range(1,11)})
    return dict(operating_points=result,rankings=rankings,source_benign_scores=score_summary(cal_score),target_benign_scores=score_summary(score[normal]),target_benign_oracle_reuses_evaluation_benign=True)
