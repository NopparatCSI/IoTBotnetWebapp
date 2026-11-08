"""A selector that receives only the current outer calibration portion."""
from collections import defaultdict
import math
import numpy as np
from src.common import CLASSES
from src.calibrate_thresholds import threshold_json
from multidevice_v1.data import subset,identity_digest
from measurements_v1.metrics import from_counts,neighboring_probes,TailCounts

FAMILIES=('C4_reference','C4_reserve_half','C4_reserve_quarter','C4_reserve_tenth','C4_one_benign_group_guard')
BUDGETS=(.01,.005,.0025,.001)
GATES=dict(max_block_fpr=.02,max_device_fpr=.012,max_macro_recall_drop=.001,max_class_recall_drop=.01)


def validate(cal):
    required={'rf','classes','devices','blocks','roles','file_id','row_index','rank'}
    if set(cal)!=required or not len(cal['classes']):raise ValueError('Canonical nonempty calibration portion required')
    n=len(cal['classes'])
    if any(np.asarray(v).ndim!=1 or len(v)!=n for v in cal.values()):raise ValueError('Aligned arrays required')
    if not np.all(cal['roles']=='validation_threshold'):raise PermissionError('Selector accepts threshold calibration roles only')
    if not np.isfinite(cal['rf']).all() or np.any(cal['rf']<0) or np.any(cal['rf']>1):raise ValueError('Invalid RF scores')
    if cal['classes'].dtype.kind not in 'iu' or np.any(cal['classes']>10) or np.any(cal['classes']<0):raise ValueError('Canonical classes required')


def exact_sorted(values,budget):
    if not len(values) or not 0<=budget<1:raise ValueError('Invalid benign budget inputs')
    return float(np.nextafter(values[len(values)-math.floor(budget*len(values)+1e-12)-1],np.inf))


def fit(cal,primary,minimum=1000):
    validate(cal);y,d,b,s=(cal[k] for k in ('classes','devices','blocks','rf'));groups=[]
    for dev in np.unique(d):
        for block in np.unique(b[d==dev]):
            v=np.sort(s[(y==0)&(d==dev)&(b==block)])
            if len(v)<minimum:raise ValueError('Insufficient benign fit support; do not reduce gap/minimum')
            groups.append((int(dev),int(block),v))
    cuts=[max(exact_sorted(v,budget) for dev,block,v in groups) for budget in BUDGETS]
    benign=np.unique(s[y==0]);included=benign[benign>=cuts[0]];guard=float(np.nextafter(included[0],np.inf)) if len(included) else cuts[0]
    cuts.append(guard);effective=primary if primary in np.unique(d) else int(np.unique(d)[0]);pc=np.sort(s[(y==0)&(d==effective)])
    out={}
    for family,cut in zip(FAMILIES,cuts):
        counts=[dict(device=dev,block=block,normal_rows=len(v),FP=int(len(v)-np.searchsorted(v,cut,side='left')),main_FP_budget=math.floor(.01*len(v)+1e-12)) for dev,block,v in groups]
        if any(r['FP']>r['main_FP_budget'] for r in counts):raise AssertionError('Main calibration budget violated')
        out[family]=dict(cutoff=cut,group_counts=counts,guard_exhausted=bool(family==FAMILIES[-1] and not len(included)))
    return out,exact_sorted(pc,.01),effective


def inner_splits(cal,gap=1000):
    validate(cal);d,b=cal['devices'],cal['blocks']
    if len(np.unique(d))!=2:raise ValueError('Outer calibration requires two devices')
    for dev in np.unique(d):
        ev=d==dev;fitmask=~ev
        yield dict(kind='LODO',omitted_device=int(dev),held_block=None),fitmask,ev
    for block in np.unique(b):
        ev=b==block;fitmask=np.ones(len(b),dtype=bool)
        for file in np.unique(cal['file_id']):
            group=cal['file_id']==file;sel=group&ev
            if not sel.any():raise ValueError('Inner block missing from a source')
            lo=int(cal['rank'][sel].min());hi=int(cal['rank'][sel].max())+1
            fitmask[group&(cal['rank']>=max(0,lo-gap))&(cal['rank']<hi+gap)]=False
        if np.any(fitmask&ev):raise AssertionError('Inner held overlap')
        yield dict(kind='LBO',omitted_device=None,held_block=int(block)),fitmask,ev


class Curves:
    def __init__(self,cal):
        self.parts={}
        for d in np.unique(cal['devices']):
            for b in np.unique(cal['blocks'][cal['devices']==d]):
                mask=(cal['devices']==d)&(cal['blocks']==b)
                self.parts[(int(d),int(b))]=TailCounts(cal['rf'][mask],cal['classes'][mask])
    def evaluated(self,cut,devices=None,blocks=None):
        result=[]
        for (dev,block),curve in self.parts.items():
            if (devices is not None and dev not in devices) or (blocks is not None and block not in blocks):continue
            result.append(dict(device=dev,block=block,**curve.evaluate(cut)))
        return result


def summed(records):
    n=np.array([sum(r['per_class'][c]['support'] for r in records) for c in CLASSES],dtype=np.int64)
    a=np.array([sum(r['per_class'][c]['alerts'] for r in records) for c in CLASSES],dtype=np.int64)
    return from_counts(n,a)


def inner_gate(rows):
    if not rows:raise ValueError('Inner rows required')
    maximum_block=max(r['fpr'] for r in rows);maximum_device=0;drops=[];macro=[];recalls=[];useful=True;coverage=True
    for kind in ('LODO','LBO'):
        bydev=defaultdict(list)
        for r in rows:
            if r['inner_kind']==kind:bydev[r['device']].append(r)
        if not bydev:coverage=False;continue
        kindmacro=[];kindrecall=[]
        for dev,values in bydev.items():
            candidate=summed(values);control=summed([r['control'] for r in values]);maximum_device=max(maximum_device,candidate['fpr'])
            kindmacro.append(control['macro_attack_recall']-candidate['macro_attack_recall']);kindrecall.append(candidate['macro_attack_recall']);useful &= candidate['macro_attack_recall']>0
            drops.extend(control['per_class'][c]['alert_rate']-candidate['per_class'][c]['alert_rate'] for c in CLASSES[1:] if candidate['per_class'][c]['support'])
        macro.append(float(np.mean(kindmacro)));recalls.append(float(np.mean(kindrecall)))
    drop=max(drops);md=max(macro)
    passed=coverage and useful and maximum_block<=GATES['max_block_fpr'] and maximum_device<=GATES['max_device_fpr'] and md<=GATES['max_macro_recall_drop'] and drop<=GATES['max_class_recall_drop']
    return dict(passed=bool(passed),maximum_block_FPR=maximum_block,maximum_device_aggregate_FPR=maximum_device,macro_recall_drop=md,maximum_class_recall_drop=drop,
        macro_attack_recall=float(np.mean(recalls)),useful=bool(useful),inner_kind_coverage_complete=coverage)


def sensitivity(cal,cut,curves=None):
    curves=curves or Curves(cal);baseline={(r['device'],r['block']):r for r in curves.evaluated(cut)};records=[]
    for probe in neighboring_probes(cal['rf'],cut):
        if probe['probe'] not in ('relax_1_score_groups','strict_1_score_groups'):continue
        for r in curves.evaluated(probe['cutoff']):
            old=baseline[(r['device'],r['block'])]
            records.append(dict(probe=probe['probe'],cutoff=threshold_json(probe['cutoff']),device=r['device'],block=r['block'],FPR_delta=r['fpr']-old['fpr'],
                max_class_change=max(abs(r['per_class'][c]['alert_rate']-old['per_class'][c]['alert_rate']) for c in CLASSES[1:] if r['per_class'][c]['support'])))
    return dict(maximum_FPR_change=max((abs(r['FPR_delta']) for r in records),default=0.),maximum_class_change=max((r['max_class_change'] for r in records),default=0.),probes=records)


def choose(gates,sens):
    eligible=[f for f in FAMILIES if gates[f]['passed']]
    if not eligible:return FAMILIES[0],'fallback_no_inner_candidate_passed'
    winner=min(eligible,key=lambda f:(gates[f]['maximum_block_FPR'],-gates[f]['macro_attack_recall'],sens[f]['maximum_FPR_change'],FAMILIES.index(f)))
    return winner,'inner_eligible_selected'


def select(cal,primary,gap=1000,minimum=1000):
    validate(cal);curves=Curves(cal);final,c1,effective=fit(cal,primary,minimum);rows={f:[] for f in FAMILIES};splits=[]
    for definition,fitmask,evmask in inner_splits(cal,gap):
        if definition['kind']=='LBO':
            counts=[int(np.sum(fitmask&(cal['classes']==0)&(cal['devices']==d)&(cal['blocks']==b))) for d in np.unique(cal['devices']) for b in np.unique(cal['blocks'][fitmask&(cal['devices']==d)])]
            if min(counts)<minimum:
                splits.append(dict(definition,status='skipped_insufficient_benign_support',minimum_fit_group_normal_rows=min(counts),required_minimum=minimum,gap=gap));continue
        fitted,control,p=fit(subset(cal,fitmask),primary,minimum)
        devices=[definition['omitted_device']] if definition['kind']=='LODO' else None;blocks=[definition['held_block']] if definition['kind']=='LBO' else None
        controls={(r['device'],r['block']):r for r in curves.evaluated(control,devices,blocks)}
        splits.append(dict(definition,fit_identity_sha256=identity_digest(cal,fitmask),evaluation_identity_sha256=identity_digest(cal,evmask),fit_rows=int(fitmask.sum()),evaluation_rows=int(evmask.sum()),effective_primary=p,
            control_cutoff=threshold_json(control),candidate_cutoffs={f:threshold_json(v['cutoff']) for f,v in fitted.items()}))
        for family,point in fitted.items():
            for r in curves.evaluated(point['cutoff'],devices,blocks):rows[family].append(dict(r,inner_kind=definition['kind'],control=controls[(r['device'],r['block'])]))
    gates={f:inner_gate(rows[f]) for f in FAMILIES};sens={f:sensitivity(cal,final[f]['cutoff'],curves) for f in FAMILIES};winner,status=choose(gates,sens)
    full_useful={f:summed(curves.evaluated(final[f]['cutoff']))['macro_attack_recall']>0 for f in FAMILIES}
    for f in final:final[f]['cutoff']=threshold_json(final[f]['cutoff'])
    return dict(calibration_identity_sha256=identity_digest(cal),rows=len(cal['classes']),selected_family=winner,status=status,final_candidates=final,
        inner_gates=gates,inner_splits=splits,inner_evaluations=rows,calibration_sensitivity=sens,selection_uses='calibration_only_supervised_family_selection',
        outer_evaluation_used_for_selection=False,C1_inner_full_cutoff=threshold_json(c1),effective_primary=effective,full_calibration_useful=full_useful)
