import numpy as np
from src.common import CLASSES
from src.multiclass import class_outputs
from src.experiments.rf_group_holdout_v24.metrics import decide as paired_decide


def targets(labels,arm):
    y=np.asarray(labels)
    if y.ndim!=1 or y.dtype.kind not in 'iu' or not len(y) or np.any(y>10) or np.any(y<0):raise ValueError('Canonical integer labels required')
    if arm not in ('rf11','binary'):raise ValueError('Unknown arm')
    return y.copy() if arm=='rf11' else (y>0).astype(np.uint8)


def outputs(probabilities,classes,arm):
    p=np.asarray(probabilities);classes=np.asarray(classes)
    if p.ndim!=2 or classes.ndim!=1 or p.shape[1]!=len(classes) or not np.isfinite(p).all() or np.any(p<0) or np.any(p>1) or not np.allclose(p.sum(1),1,rtol=0,atol=1e-10) or len(set(classes.tolist()))!=len(classes):raise ValueError('Valid aligned class probabilities required')
    if arm=='binary':
        if set(classes.tolist())!={0,1}:raise ValueError('Binary requires benign and attack classes')
        return dict(scores=p[:,classes.tolist().index(1)])
    if arm!='rf11' or classes.dtype.kind not in 'iu' or 0 not in classes or np.any(classes<0) or np.any(classes>10):raise ValueError('RF11 canonical classes required')
    canonical=np.zeros((len(p),11));canonical[:,classes.astype(int)]=p;r=class_outputs(canonical)
    return dict(scores=r['attack_score'],closed_set=r['closed_set'],candidate_class=r['candidate_class'],candidate_score=r['candidate_score'],class_margin=r['class_margin'])


def assess(records,inner=True):
    mapped=[dict(r,arm='uniform10k' if r['arm']=='rf11' else 'coverage10k') for r in records];r=paired_decide(mapped)
    objectives={('rf11' if k=='uniform10k' else 'binary'):v for k,v in r['objectives'].items()}
    reduced=objectives['binary']['mean_device_FPR']<objectives['rf11']['mean_device_FPR']-1e-12
    coverage={c:len({x['evaluation_device'] for x in records if x['arm']=='binary' and x['metrics']['row_weighted']['detection']['per_class'][c]['support']>=20}) for c in ('gafgyt_tcp','gafgyt_udp','mirai_scan','mirai_udpplain')}
    covered=all(n>=2 for n in coverage.values()) if inner else True
    passed=r['pilot_guards_passed'] and reduced and covered
    return dict(stage='inner_source_selection' if inner else 'confirmation',candidate='binary',guards=r['pilot_guards'],all_guards_passed=r['pilot_guards_passed'],class_guard_failures=r['class_guard_failures'],objectives=objectives,mean_FPR_reduced=reduced,target_support_devices=coverage,minimum_two_source_devices_per_target_passed=covered,primary_passed=bool(passed),selection_devices='fit07 original source3 only' if inner else 'Danmini/Samsung confirmation after source selection',held_confirmation_used_for_inner_choice=False,current_reference_changed=False,new_method_promoted=False,deployable_selection=False)
