"""Empirical threshold diagnostics. No model or deployable cutoff selection."""
import numpy as np
from src.common import CLASSES
from transfer_diagnostics_v1.methods import cutoff,distribution,ks_distance,rank_auc,block_counts
from measurements_v1.metrics import measured

POLICIES=('source','target_1pct_oracle','target_gate_oracle','source_and_target_gate_oracle')
TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')

def budget_floor(values,rate):
    values=np.asarray(values,dtype=float)
    if values.ndim!=1 or not len(values) or not np.isfinite(values).all():raise ValueError('Finite nonempty vector required')
    if not 0<=rate<1:raise ValueError('Budget must be between zero inclusive and one exclusive')
    s=np.sort(values);allowed=int(np.floor(rate*len(s)+1e-12))
    return float(np.nextafter(s[len(s)-allowed-1],np.inf))

def target_gate_floor(scores,blocks):
    if set(np.unique(blocks))!=set(range(5)):raise ValueError('Five target benign blocks required')
    return max(budget_floor(scores,.012),*(budget_floor(scores[blocks==b],.02) for b in range(5)))

def recall_ceiling(scores,baseline_alerts,limit=.01):
    scores=np.asarray(scores);n=len(scores)
    if not n or not 0<=baseline_alerts<=n:raise ValueError('Valid baseline count required')
    loss=int(np.floor(limit*n+1e-12));required=max(0,int(baseline_alerts)-loss)
    return dict(support=n,baseline_alerts=int(baseline_alerts),allowed_alert_loss=loss,minimum_alerts=required,
                ceiling=float(np.sort(scores)[n-required]) if required else None)

def cohort_masks(e,effective):
    return {'overall':np.ones(len(e['scores']),bool),'unmatched':~e['matched'],
            'common_unmatched':e['common_unmatched'],'effective_common_unmatched':effective}

def constraints(e,baseline_metrics):
    rows=[]
    for group,mask in list(cohort_masks(e,e['common_unmatched']).items())[:3]:
        for idx,cls in enumerate(CLASSES[1:],1):
            sel=mask&(e['classes']==idx);n=int(sel.sum());b=baseline_metrics[group]['per_class'][cls]
            assert n==b['support']
            if not n or (group!='overall' and n<20):continue
            rows.append(dict(subgroup=group,class_id=cls,**recall_ceiling(e['scores'][sel],b['alerts'])))
    return rows

def analyze(c,e,effective,source_threshold,baseline_metrics):
    cn=c['classes']==0;en=e['classes']==0;source=c['scores'][cn];target=e['scores'][en];cb=c['blocks'][cn];eb=e['blocks'][en]
    reproduced=cutoff(source,cb);assert reproduced==source_threshold
    target1=cutoff(target,eb);targetgate=target_gate_floor(target,eb);dual=max(source_threshold,targetgate)
    rows=constraints(e,baseline_metrics);upper=min(q['ceiling'] for q in rows if q['ceiling'] is not None)
    thresholds=dict(zip(POLICIES,(source_threshold,target1,targetgate,dual)));policies=[]
    for name,t in thresholds.items():
        metrics={g:measured(e['classes'],e['scores']>=t,mask) for g,mask in cohort_masks(e,effective).items()}
        policies.append(dict(policy=name,threshold=t,source_blocks=block_counts(source,cb,t),target_blocks=block_counts(target,eb,t),metrics=metrics))
    distributions={'source_benign':distribution(source),'target_benign':distribution(target)};ranking=[]
    for group,mask in [('common_unmatched',e['common_unmatched']),('effective_common_unmatched',effective)]:
        for cls in TARGETS:
            pos=e['scores'][mask&(e['classes']==CLASSES.index(cls))]
            ranking.append(dict(subgroup=group,class_id=cls,support=len(pos),AUC=rank_auc(target,pos)))
            distributions[group+'_'+cls]=distribution(pos)
    return dict(source_threshold=source_threshold,target_1pct_threshold=target1,target_gate_floor=targetgate,
        joint_floor=dual,recall_ceiling=upper,target_only_count_constraints_feasible=bool(targetgate<=upper),
        source_and_target_count_constraints_feasible=bool(dual<=upper),
        binding_constraints=[q for q in rows if q['ceiling']==upper],constraints=rows,policies=policies,
        distributions=distributions,benign_KS=ks_distance(source,target),ranking=ranking,
        target_benign_reused=True,target_attack_labels_used_only_for_diagnostic_ceiling=True,
        global_macro_recall_gate_not_implied=True,deployable_threshold_selected=False)
