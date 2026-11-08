import numpy as np
from rf_rotation_v6.methods import metrics_summary
from rf_inner_device_v4.methods import integer_loss_guard
from src.common import CLASSES

FAMILIES=('baseline','weighted','leaf5','leaf20')
LEAVES={'leaf5':5,'leaf20':20}


def validate(records):
    reference=None
    for family in FAMILIES:
        rs=[r for r in records if r['family']==family];keys=[(r['evaluation_device'],r['calibration_device']) for r in rs];devices=sorted({r['evaluation_device'] for r in rs})
        if len(keys)!=20 or len(set(keys))!=20 or len(devices)!=5 or set(keys)!={(h,c) for h in devices for c in devices if h!=c}:raise ValueError('All 20 distinct directions required for every candidate')
        if reference is not None and set(keys)!=reference:raise ValueError('Candidate rotations changed')
        reference=set(keys)


def select(records):
    validate(records);byfamily={f:{(r['evaluation_device'],r['calibration_device']):r for r in records if r['family']==f} for f in FAMILIES};baseline=metrics_summary(list(byfamily['baseline'].values()));candidates={}
    for family in FAMILIES:
        s=metrics_summary(list(byfamily[family].values()));guards=dict(device_FPR=s['maximum_device_FPR']<=.012,block_FPR=s['maximum_block_FPR']<=.02,macro_recall=baseline['supported_macro_recall']-s['supported_macro_recall']<=.001,
            class_recall=True,actual_unmatched_recall=True,common_unmatched_recall=True,type_F1=True,target_coverage=all(n>=2 for n in s['target_unique_held_coverage'].values()),useful=True);failures=[]
        for key,r in byfamily[family].items():
            b=byfamily['baseline'][key]['metrics'];w=r['metrics'];guards['useful'] &= w['overall']['macro_attack_recall'] is not None and w['overall']['macro_attack_recall']>0
            if b['types'] is not None:guards['type_F1'] &= b['types']['present_class_macro_f1']-w['types']['present_class_macro_f1']<=.01
            for subgroup,guard in [('overall','class_recall'),('unmatched','actual_unmatched_recall'),('common_unmatched','common_unmatched_recall')]:
                for c in CLASSES[1:]:
                    before,after=b[subgroup]['per_class'][c],w[subgroup]['per_class'][c];assert before['support']==after['support'];n=before['support']
                    if not n or (subgroup!='overall' and n<20):continue
                    ok=integer_loss_guard(before['alerts'],after['alerts'],n);guards[guard] &= ok
                    if not ok:failures.append(dict(evaluation_device=key[0],calibration_device=key[1],subgroup=subgroup,class_id=c,support=n,baseline_alerts=before['alerts'],candidate_alerts=after['alerts']))
        candidates[family]=dict(eligible=all(guards.values()),guards={k:bool(v) for k,v in guards.items()},summary=s,class_failures=failures)
    eligible=[f for f,c in candidates.items() if c['eligible']]
    def objective(f):
        s=candidates[f]['summary'];return (s['worst_common_target_recall'],s['common_macro_recall'],-s['maximum_device_FPR'],-FAMILIES.index(f))
    selected=max(eligible,key=objective) if eligible else None
    return dict(status='eligible_reference_or_candidate' if selected is not None else 'no_eligible_candidate',selected_family=selected,candidates=candidates,
        unqualified_baseline_fallback=False,selection_scope='single-fold development pilot; no deployed model chosen')


def changed_parameters(reference,actual):
    if set(reference)!=set(actual):raise ValueError('RF parameter keys changed')
    return {k:dict(before=reference[k],after=actual[k]) for k in reference if reference[k]!=actual[k]}
