"""Vectorized exact-count C1-C4 / E1-E5 calibration, with no test access."""
import math
import numpy as np
from src.common import CLASSES
from src.calibrate_thresholds import threshold_json
from src.evaluate import predictions,binary_metrics
from .data import subset,identity_digest

POLICIES=('C1_primary','C2_pooled','C3_device_max','C4_device_block_max')


def validate(bundle):
    required={'rf','ae','classes','devices','blocks','roles','file_id','row_index','rank'}
    if set(bundle)!=required:raise ValueError('Canonical score bundle required')
    n=len(bundle['classes'])
    if not n or any(np.asarray(v).ndim!=1 or len(v)!=n for v in bundle.values()):raise ValueError('Aligned nonempty score arrays required')
    if not np.all(bundle['roles']=='validation_threshold'):raise PermissionError('Calibration accepts only threshold-validation scores')
    if not np.isfinite(bundle['rf']).all() or not np.isfinite(bundle['ae']).all() or np.any(bundle['rf']<0) or np.any(bundle['rf']>1) or np.any(bundle['ae']<0):raise ValueError('Invalid model scores')
    if bundle['classes'].dtype.kind not in 'iu' or np.any(bundle['classes']<0) or np.any(bundle['classes']>10):raise ValueError('Invalid canonical classes')
    if bundle['blocks'].dtype.kind not in 'iu' or np.any(bundle['blocks']<0) or np.any(bundle['blocks']>4):raise ValueError('Invalid blocks')
    for d in np.unique(bundle['devices']):
        if set(bundle['classes'][bundle['devices']==d].tolist())!=set(range(11)):raise ValueError('Calibration device class coverage incomplete')


def groups(bundle,policy,primary):
    if policy not in POLICIES:raise ValueError('Unknown calibration policy')
    y,d,b=bundle['classes'],bundle['devices'],bundle['blocks']
    if primary not in np.unique(d):raise ValueError('Primary device absent')
    if policy=='C1_primary':result=[('primary',(y==0)&(d==primary))]
    elif policy=='C2_pooled':result=[('pooled',y==0)]
    elif policy=='C3_device_max':result=[(f'device_{device}',(y==0)&(d==device)) for device in np.unique(d)]
    else:result=[(f'device_{device}/block_{block}',(y==0)&(d==device)&(b==block)) for device in np.unique(d) for block in np.unique(b[d==device])]
    if any(not mask.any() for name,mask in result):raise ValueError('Benign constraint group has no support')
    return result


def exact(values,budget):
    values=np.asarray(values,dtype=float)
    if not len(values) or not np.isfinite(values).all() or not 0<=budget<1:raise ValueError('Invalid benign cutoff inputs')
    k=math.floor(budget*len(values)+1e-12)
    return float(np.nextafter(np.sort(values)[len(values)-k-1],np.inf))


def axes(bundle,primary,config,c1=False):
    all_groups=groups(bundle,'C1_primary',primary) if c1 else (groups(bundle,'C2_pooled',primary)+groups(bundle,'C3_device_max',primary)+groups(bundle,'C4_device_block_max',primary))
    rf=[np.linspace(0,1,config['rf_grid']['steps']+1),np.array([np.inf])]
    ae=[np.array([0.,np.inf])]
    qcfg=config['ae_quantiles'];quant=np.linspace(qcfg['start'],qcfg['stop'],qcfg['steps']+1)
    quantile_groups=groups(bundle,'C1_primary',primary) if c1 else groups(bundle,'C3_device_max',primary)
    for name,mask in quantile_groups:
        values=np.quantile(bundle['ae'][mask],quant);ae.extend([values,np.nextafter(values,np.inf)])
    for name,mask in all_groups:
        rf.append(np.array([exact(bundle['rf'][mask],budget) for budget in config['budgets']]))
        ae.append(np.array([exact(bundle['ae'][mask],budget) for budget in config['budgets']]))
    return np.unique(np.concatenate(rf)),np.unique(np.concatenate(ae))


def planes(ranks,mask,nr,na):
    rr,ar=ranks
    h=np.bincount(rr[mask]*(na+1)+ar[mask],minlength=(nr+1)*(na+1)).reshape(nr+1,na+1)
    both=h[::-1,::-1].cumsum(0).cumsum(1)[::-1,::-1][1:,1:]
    rf=h.sum(1)[::-1].cumsum()[::-1][1:];ae=h.sum(0)[::-1].cumsum()[::-1][1:]
    return rf[:,None]+ae[None,:]-both,both


def joint_surfaces(bundle,rf_axis,ae_axis):
    ranks=(np.searchsorted(rf_axis,bundle['rf'],side='right'),np.searchsorted(ae_axis,bundle['ae'],side='right'))
    objective={method:np.zeros((len(rf_axis),len(ae_axis))) for method in ('OR','AND')}
    devices=np.unique(bundle['devices'])
    for d in devices:
        for cls in range(1,11):
            mask=(bundle['devices']==d)&(bundle['classes']==cls);n=int(mask.sum())
            if not n:raise ValueError('Missing calibration attack class')
            o,a=planes(ranks,mask,len(rf_axis),len(ae_axis))
            objective['OR']+=o/(n*10*len(devices));objective['AND']+=a/(n*10*len(devices))
    return ranks,objective


def measurements(bundle,point,group_masks):
    pred=predictions(bundle['rf'],bundle['ae'],point)
    per_device=[]
    for d in np.unique(bundle['devices']):
        recalls=[float(np.mean(pred[(bundle['devices']==d)&(bundle['classes']==cls)])) for cls in range(1,11)]
        per_device.append(float(np.mean(recalls)))
    counts=[dict(group=name,benign_rows=int(mask.sum()),FP=int(np.sum(pred&mask))) for name,mask in group_masks]
    benign=bundle['classes']==0
    return dict(macro_device_attack_recall=float(np.mean(per_device)),worst_group_fpr=max(r['FP']/r['benign_rows'] for r in counts),
        pooled_fpr=float(np.mean(pred[benign])),useful=bool(np.mean(per_device)>0),group_counts=counts)


def calibrate(bundle,primary,config,policies=None):
    policies=list(policies or config['policies'])
    if any(p not in POLICIES for p in policies):raise ValueError('Unknown calibration policy')
    results={};common=None;common_surfaces=None
    for policy in policies:
        # C1 selection cannot see any secondary scores, labels, or axis candidates.
        state=subset(bundle,bundle['devices']==primary) if policy=='C1_primary' else bundle
        validate(state)
        if policy!='C1_primary' and len(np.unique(state['devices']))!=2:raise ValueError('Two calibration devices required')
        g=groups(state,policy,primary)
        if any(int(mask.sum())<config['minimum_calibration_benign_rows'] for name,mask in g):raise ValueError('Insufficient benign calibration support')
        if policy=='C1_primary':
            ra,aa=axes(state,primary,config,True);ranks,obj=joint_surfaces(state,ra,aa)
        else:
            if common is None:common=axes(state,primary,config);common_surfaces=joint_surfaces(state,*common)
            ra,aa=common;ranks,obj=common_surfaces
        shape=(len(ra),len(aa));worst={m:np.zeros(shape) for m in ('OR','AND')}
        valid={float(b):{m:np.ones(shape,dtype=bool) for m in ('OR','AND')} for b in config['budgets']}
        for name,mask in g:
            o,a=planes(ranks,mask,len(ra),len(aa));n=int(mask.sum())
            for method,count in [('OR',o),('AND',a)]:
                np.maximum(worst[method],count/n,out=worst[method])
                for budget in config['budgets']:valid[float(budget)][method]&=count<=math.floor(budget*n+1e-12)
        pooled_counts=dict(zip(('OR','AND'),planes(ranks,state['classes']==0,len(ra),len(aa))))
        benign_n=int(np.sum(state['classes']==0));rt=np.repeat(ra,len(aa));at=np.tile(aa,len(ra));budgets={}
        for budget in config['budgets']:
            points={}
            for key,field,method in [('E1','rf','RF'),('E2','ae','AE')]:
                cutoff=max(exact(state[field][mask],budget) for name,mask in g)
                point=dict(method=method,rf_threshold=threshold_json(cutoff) if field=='rf' else None,
                    ae_threshold=threshold_json(cutoff) if field=='ae' else None)
                point.update(measurements(state,point,g));points[key]=point
            for method,key,other in [('OR','E3','AND'),('AND','E5','OR')]:
                ids=np.flatnonzero(valid[float(budget)][method])
                if not len(ids):raise ValueError('No feasible pair; never-alert boundary missing')
                order=np.lexsort((-at[ids],-rt[ids],-np.round(obj[other].ravel()[ids],12),pooled_counts[method].ravel()[ids]/benign_n,
                    worst[method].ravel()[ids],-np.round(obj[method].ravel()[ids],12)))
                flat=int(ids[order[0]]);i,j=np.unravel_index(flat,shape)
                point=dict(method=method,rf_threshold=threshold_json(ra[i]),ae_threshold=threshold_json(aa[j]))
                point.update(measurements(state,point,g));points[key]=point
            e4=dict(method='AND_at_OR_thresholds',rf_threshold=points['E3']['rf_threshold'],ae_threshold=points['E3']['ae_threshold'])
            e4.update(measurements(state,e4,g));points['E4']=e4
            for point in points.values():
                if any(r['FP']>math.floor(budget*r['benign_rows']+1e-12) for r in point['group_counts']):raise AssertionError('Direct selected-policy FP budget exceeded')
            budgets[str(budget)]={key:points[key] for key in ('E1','E2','E3','E4','E5')}
        results[policy]=dict(budgets=budgets,axes=dict(rf=[threshold_json(v) for v in ra],ae=[threshold_json(v) for v in aa]),
            source_identity_sha256=identity_digest(state),rows=len(state['classes']),comparator='>=',
            single_model_selection='benign_only_exact_integer_budget',joint_selection='supervised_equal_device_macro_attack_recall')
    return results


def metrics(bundle,point,mask=None):
    mask=np.ones(len(bundle['classes']),dtype=bool) if mask is None else mask
    pred=predictions(bundle['rf'],bundle['ae'],point)[mask];labels=bundle['classes'][mask]
    result=binary_metrics(labels!=0,pred)
    result['per_class']={CLASSES[c]:dict(support=int(np.sum(labels==c)),alert_rate=float(np.mean(pred[labels==c])) if np.any(labels==c) else None) for c in range(11)}
    result['macro_attack_recall']=float(np.mean([v['alert_rate'] for c,v in result['per_class'].items() if c!='benign' and v['support']])) if np.any(labels!=0) else None
    return result
