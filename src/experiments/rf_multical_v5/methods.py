from collections import defaultdict
import numpy as np
from src.common import CLASSES
from rf_inner_device_v4.common import split_devices
from rf_inner_device_v4.methods import calibration_cutoff,integer_loss_guard

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')


def split(manifest,inventory,held):
    original=split_devices(manifest,inventory,held)
    devices=sorted(d for d,r in manifest['devices'].items() if r=='train');first=original['calibration_device'];at=devices.index(first)
    for offset in range(1,5):
        second=devices[(at+offset)%5]
        if second in (held,first):continue
        fit=[d for d in devices if d not in (held,first,second)]
        if {r['class_id'] for r in inventory if r['device_id'] in fit}==set(CLASSES):
            return dict(fit_devices=fit,calibration_devices=[first,second],evaluation_device=held)
    raise ValueError('Two fit devices with complete combined class coverage required')


def cuts(calibrations,minimum=1000):
    if len(calibrations)!=2 or calibrations[0]['device']==calibrations[1]['device']:raise ValueError('Two distinct calibration devices required')
    values=[];groups=[]
    for cal in calibrations:
        value,g=calibration_cutoff(cal['scores'],cal['blocks'],minimum);values.append(value)
        groups.extend(dict(device=cal['device'],**r) for r in g)
    return dict(one=values[0],two=max(values)),groups


def stats(records,policy):
    rates=defaultdict(list);novel=defaultdict(list);target_support={c:0 for c in TARGETS};target_rates=[]
    for r in records:
        m=r['policies'][policy]['overall'];u=r['policies'][policy]['unmatched']
        for c in CLASSES[1:]:
            if m['per_class'][c]['support']:rates[c].append(m['per_class'][c]['alert_rate'])
            if u['per_class'][c]['support']>=20:
                novel[c].append(u['per_class'][c]['alert_rate'])
                if c in TARGETS:target_support[c]+=1;target_rates.append(u['per_class'][c]['alert_rate'])
    return dict(supported_macro_recall=float(np.mean([np.mean(v) for v in rates.values()])),
        novel_macro_recall=float(np.mean([np.mean(v) for v in novel.values()])) if novel else None,
        worst_target_recall=min(target_rates) if target_rates else None,target_device_coverage=target_support,
        FP=sum(r['policies'][policy]['overall']['FP'] for r in records),FN=sum(r['policies'][policy]['overall']['FN'] for r in records),
        maximum_device_FPR=max(r['policies'][policy]['overall']['fpr'] for r in records),
        maximum_block_FPR=max(b['FPR'] for r in records for b in r['policies'][policy]['normal_blocks']))


def decide(records):
    byfamily={f:{r['evaluation_device']:r for r in records if r['family']==f} for f in ('baseline','weighted')}
    if set(byfamily['baseline'])!=set(byfamily['weighted']) or len(byfamily['baseline'])!=5:raise ValueError('Five paired evaluation devices required')
    reference=list(byfamily['baseline'].values());refstat=stats(reference,'one');candidates={}
    for family in ('baseline','weighted'):
        rows=list(byfamily[family].values());value=stats(rows,'two')
        guards=dict(absolute_device_FPR=value['maximum_device_FPR']<=.012,absolute_block_FPR=value['maximum_block_FPR']<=.02,
            overall_macro_recall=refstat['supported_macro_recall']-value['supported_macro_recall']<=.001,
            overall_class_recall=True,unmatched_class_recall=True,own_one_device_recall=True,type_macro_F1=True,
            target_coverage=all(n>=2 for n in value['target_device_coverage'].values()),useful=True)
        failures=[]
        for d,candidate in byfamily[family].items():
            b=byfamily['baseline'][d]['policies']['one'];w=candidate['policies']['two'];own=candidate['policies']['one']
            guards['useful'] &= w['overall']['macro_attack_recall'] is not None and w['overall']['macro_attack_recall']>0
            if b['types'] is not None:guards['type_macro_F1'] &= b['types']['present_class_macro_f1']-w['types']['present_class_macro_f1']<=.01
            for kind in ('overall','unmatched'):
                for cls in CLASSES[1:]:
                    before,after,same=b[kind]['per_class'][cls],w[kind]['per_class'][cls],own[kind]['per_class'][cls]
                    if before['support']!=after['support'] or same['support']!=after['support']:raise ValueError('Candidate class support changed')
                    n=before['support']
                    if n==0 or (kind=='unmatched' and n<20):continue
                    valid=integer_loss_guard(before['alerts'],after['alerts'],n);own_valid=integer_loss_guard(same['alerts'],after['alerts'],n)
                    guards['overall_class_recall' if kind=='overall' else 'unmatched_class_recall'] &= valid
                    guards['own_one_device_recall'] &= own_valid
                    if not valid or not own_valid:failures.append(dict(device=d,class_id=cls,subgroup=kind,support=n,baseline_one_alerts=before['alerts'],own_one_alerts=same['alerts'],two_alerts=after['alerts']))
        gain=value['FP']<refstat['FP']
        if value['worst_target_recall'] is not None and refstat['worst_target_recall'] is not None:
            gain |= value['worst_target_recall']>refstat['worst_target_recall']+1e-12
            gain |= abs(value['worst_target_recall']-refstat['worst_target_recall'])<=1e-12 and value['novel_macro_recall']>refstat['novel_macro_recall']+1e-12
        candidates[family]=dict(eligible=all(guards.values()),improved=bool(gain),guards={k:bool(v) for k,v in guards.items()},summary=value,class_failures=failures)
    eligible=[f for f in candidates if candidates[f]['eligible'] and candidates[f]['improved']]
    def order(f):
        s=candidates[f]['summary']
        return (s['worst_target_recall'],s['novel_macro_recall'],s['supported_macro_recall'],-s['maximum_device_FPR'],f=='baseline')
    selected=max(eligible,key=order) if eligible else None
    return dict(status='candidate_selected' if selected is not None else 'no_eligible_improving_candidate',selected_family=selected,selected_policy='two' if selected is not None else None,
        candidates=candidates,reference=refstat,unqualified_baseline_fallback=False,selection_inputs='original train devices only; no outer results')


def expansion(decisions):
    result={}
    for arm in ('binary','multiclass'):
        rs=[r['decisions'][arm] for r in decisions]
        result[arm]=len(rs)==3 and all(r['status']=='candidate_selected' for r in rs)
    return result
