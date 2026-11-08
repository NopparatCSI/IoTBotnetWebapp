"""Read-only score diagnostics; no estimator fitting or prediction."""
import numpy as np
from transfer_diagnostics_v1.methods import cutoff, block_counts, distribution, ks_distance, rank_auc

FIELDS=('classes','devices','file_id','row_index','blocks','matched','common_unmatched')

def aligned(a,b):
    for field in FIELDS:
        np.testing.assert_array_equal(a[field],b[field])

def counts(y,s,t):
    normal=y==0; pred=s>=t
    return dict(normal_rows=int(normal.sum()),attack_rows=int((~normal).sum()),
                FP=int(np.sum(normal&pred)),FN=int(np.sum(~normal&~pred)),
                FPR=float(np.mean(pred[normal])),attack_recall=float(np.mean(pred[~normal])))

def transitions(normal,old,new):
    return {name:normal&mask for name,mask in (
        ('persisted_FP',old&new),('new_FP',~old&new),('rescued_FP',old&~new),('both_correct',~old&~new))}

def analyze(c,e,t):
    z=c['classes']==0; normal=e['classes']==0
    source=c['scores'][z]; target=e['scores'][normal]
    assert cutoff(source,c['blocks'][z])==t
    oracle=cutoff(target,e['blocks'][normal])
    classes=[]
    for label in (4,5):
        sel=(e['classes']==label)&e['common_unmatched'];s=e['scores'][sel]
        classes.append(dict(class_index=label,support=len(s),distribution=distribution(s),
            AUC=rank_auc(target,s),source_alerts=int(np.sum(s>=t)),oracle_alerts=int(np.sum(s>=oracle)),
            source_recall=float(np.mean(s>=t)) if len(s) else None,
            oracle_recall=float(np.mean(s>=oracle)) if len(s) else None,
            exact_ties_to_target_max=int(np.sum(s==target.max()))))
    return dict(source_cutoff=t,target_benign_oracle_cutoff=oracle,
        source_benign=distribution(source),target_benign=distribution(target),
        benign_KS=ks_distance(source,target),
        source_blocks=block_counts(source,c['blocks'][z],t),
        target_blocks_source=block_counts(target,e['blocks'][normal],t),
        target_blocks_oracle=block_counts(target,e['blocks'][normal],oracle),
        target_source=counts(e['classes'],e['scores'],t),
        target_oracle=counts(e['classes'],e['scores'],oracle),common_classes=classes,
        oracle_diagnostic_only=True,target_benign_reused_for_oracle_evaluation=True)
