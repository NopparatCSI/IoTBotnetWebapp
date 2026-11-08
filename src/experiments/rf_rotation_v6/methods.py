from itertools import combinations
from collections import defaultdict
import numpy as np
from src.common import CLASSES
from rf_inner_device_v4.methods import integer_loss_guard

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')


def design(manifest,inventory):
    devices=sorted(d for d,r in manifest['devices'].items() if r=='train')
    if len(devices)!=5:raise ValueError('Five original training devices required')
    fitsets=[];routes=[]
    for i,fit in enumerate(combinations(devices,3)):
        excluded=[d for d in devices if d not in fit]
        if {r['class_id'] for r in inventory if r['device_id'] in fit}!=set(CLASSES):raise ValueError('Fit3 class coverage incomplete')
        fid=f'fit_{i:02d}';fitsets.append(dict(fit_id=fid,fit_devices=list(fit),excluded_devices=excluded))
        for held in excluded:
            routes.append(dict(fit_id=fid,fit_devices=list(fit),calibration_device=next(d for d in excluded if d!=held),evaluation_device=held))
    return fitsets,routes


def validate_routes(records):
    expected=None
    for family in ('baseline','weighted'):
        rows=[r for r in records if r['family']==family];keys=[(r['evaluation_device'],r['calibration_device']) for r in rows]
        devices=sorted({r['evaluation_device'] for r in rows})
        if len(devices)!=5 or len(keys)!=20 or len(set(keys))!=20 or set(keys)!={(h,c) for h in devices for c in devices if c!=h}:raise ValueError('All 20 distinct held/calibration directions required per family')
        if expected is not None and set(keys)!=expected:raise ValueError('Unpaired families')
        expected=set(keys)


def metrics_summary(rows):
    byclass=defaultdict(lambda:defaultdict(list));novel=defaultdict(lambda:defaultdict(list));targets={c:set() for c in TARGETS};worst=[]
    for r in rows:
        held=r['evaluation_device'];m=r['metrics']
        for c in CLASSES[1:]:
            p=m['overall']['per_class'][c];n=m['common_unmatched']['per_class'][c]
            if p['support']:byclass[c][held].append(p['alert_rate'])
            if n['support']>=20:
                novel[c][held].append(n['alert_rate'])
                if c in targets:targets[c].add(held);worst.append(n['alert_rate'])
    mean=lambda mapping:float(np.mean([np.mean([np.mean(v) for v in devices.values()]) for devices in mapping.values()])) if mapping else None
    return dict(supported_macro_recall=mean(byclass),common_macro_recall=mean(novel),worst_common_target_recall=min(worst) if worst else None,
        target_unique_held_coverage={c:len(ds) for c,ds in targets.items()},
        maximum_device_FPR=max(r['metrics']['overall']['fpr'] for r in rows),maximum_block_FPR=max(b['FPR'] for r in rows for b in r['metrics']['normal_blocks']),
        FP=sum(r['metrics']['overall']['FP'] for r in rows),FN=sum(r['metrics']['overall']['FN'] for r in rows))


def select(records):
    validate_routes(records);byfamily={f:{(r['evaluation_device'],r['calibration_device']):r for r in records if r['family']==f} for f in ('baseline','weighted')}
    baseline_summary=metrics_summary(list(byfamily['baseline'].values()));candidates={}
    for family in ('baseline','weighted'):
        rows=list(byfamily[family].values());s=metrics_summary(rows)
        guards=dict(device_FPR=s['maximum_device_FPR']<=.012,block_FPR=s['maximum_block_FPR']<=.02,macro_recall=baseline_summary['supported_macro_recall']-s['supported_macro_recall']<=.001,
            class_recall=True,actual_unmatched_recall=True,common_unmatched_recall=True,type_F1=True,target_coverage=all(n>=2 for n in s['target_unique_held_coverage'].values()),useful=True)
        failures=[]
        for key,w in byfamily[family].items():
            b=byfamily['baseline'][key]['metrics'];m=w['metrics'];guards['useful'] &= m['overall']['macro_attack_recall'] is not None and m['overall']['macro_attack_recall']>0
            if b['types'] is not None:guards['type_F1'] &= b['types']['present_class_macro_f1']-m['types']['present_class_macro_f1']<=.01
            for subgroup,guard in [('overall','class_recall'),('unmatched','actual_unmatched_recall'),('common_unmatched','common_unmatched_recall')]:
                for c in CLASSES[1:]:
                    before,after=b[subgroup]['per_class'][c],m[subgroup]['per_class'][c];assert before['support']==after['support'];n=before['support']
                    if not n or (subgroup!='overall' and n<20):continue
                    ok=integer_loss_guard(before['alerts'],after['alerts'],n);guards[guard] &= ok
                    if not ok:failures.append(dict(evaluation_device=key[0],calibration_device=key[1],subgroup=subgroup,class_id=c,support=n,baseline_alerts=before['alerts'],candidate_alerts=after['alerts']))
        candidates[family]=dict(eligible=all(guards.values()),guards={k:bool(v) for k,v in guards.items()},summary=s,class_failures=failures)
    eligible=[f for f in candidates if candidates[f]['eligible']]
    def objective(f):
        s=candidates[f]['summary'];return (s['worst_common_target_recall'],s['common_macro_recall'],-s['maximum_device_FPR'],f=='baseline')
    chosen=max(eligible,key=objective) if eligible else None
    return dict(status='eligible_reference_or_candidate' if chosen is not None else 'no_eligible_candidate',selected_family=chosen,candidates=candidates,
        unqualified_baseline_fallback=False,selection_scope='single-fold inner design pilot; no deployment selection')
