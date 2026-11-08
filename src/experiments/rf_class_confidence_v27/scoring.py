import numpy as np
from src.experiments.rf_group_holdout_v24.metrics import decide as paired_decide

def transform(bundle):
    s=np.asarray(bundle['scores']);a=np.asarray(bundle['candidate_score']);m=np.asarray(bundle['class_margin'])
    if (s.ndim!=1 or a.shape!=s.shape or m.shape!=s.shape
            or not all(np.isfinite(v).all() for v in (s,a,m))
            or np.any(s<0) or np.any(s>1) or np.any(a<0) or np.any(a>s+1e-12)
            or np.any(m<0) or np.any(m>a+1e-12)):
        raise ValueError('Aligned canonical finite attack sum, top attack and margin required')
    out=dict(attack_sum=s.copy(),max_attack=a.copy(),benign_margin=np.maximum(a-(1-s),0.),attack_confidence=a*m)
    assert all(np.isfinite(v).all() and np.all(v>=0) and np.all(v<=1) for v in out.values())
    return out

def transitions(classes,before,after):
    classes=np.asarray(classes);before=np.asarray(before,bool);after=np.asarray(after,bool)
    if classes.shape!=before.shape or before.shape!=after.shape:raise ValueError('Aligned labels and alerts required')
    rows=[]
    for cls in range(11):
        at=classes==cls;n=int(at.sum());lost=int(np.sum(at&before&~after));recovered=int(np.sum(at&~before&after))
        b=int(np.sum(at&before));a=int(np.sum(at&after));assert a==b-lost+recovered
        rows.append(dict(class_index=cls,support=n,before_alerts=b,after_alerts=a,old_alerts_removed=lost,new_alerts_added=recovered,net_alert_change=a-b))
    return rows

def assess(records):
    assessments={}
    for method in ('max_attack','benign_margin','attack_confidence'):
        pair=[dict(r,arm='uniform10k' if r['method']=='attack_sum' else 'coverage10k') for r in records if r['method'] in ('attack_sum',method)]
        result=paired_decide(pair);before=result['objectives']['uniform10k']['mean_device_FPR'];after=result['objectives']['coverage10k']['mean_device_FPR']
        assessments[method]=dict(guards=result['pilot_guards'],all_guards_passed=result['pilot_guards_passed'],class_guard_failures=result['class_guard_failures'],objectives=result['objectives'],mean_FPR_reduced=after<before-1e-12,eligible_under_predeclared_gates=bool(result['pilot_guards_passed'] and after<before-1e-12))
    return dict(primary_method='max_attack',primary_passed=assessments['max_attack']['eligible_under_predeclared_gates'],assessments=assessments,secondary_methods_diagnostic_only=True,method_selected_from_EVAL=False,current_reference_changed=False,deployable_selection=False,full_5device_qualification_evaluated=False)
