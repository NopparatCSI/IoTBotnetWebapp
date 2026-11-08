from collections import defaultdict
import math
import numpy as np
from src.diagnostics.xgb_proxy_fp_v50.methods import META,CLASSES,validate
from src.experiments.xgb_depth_proxy_v48.metrics import summarize
from src.experiments.xgb_depth_proxy_v48.audit import metrics_ref,compare

def pooled(scores):
    s=np.asarray(scores)
    if s.ndim!=1 or not len(s) or not np.isfinite(s).all() or np.any(s<0) or np.any(s>1):raise ValueError('Finite nonempty scores')
    n=len(s);b=n//100;boundary=float(np.sort(s)[n-b-1]);cut=float(np.nextafter(boundary,np.inf))
    return dict(rows=n,budget=b,boundary=boundary,cut=cut,FP=int(np.sum(s>=cut)))

def source_cut(f,codes):
    validate(f,'PROXY_CAL')
    if len(codes)!=4 or len(set(codes))!=4 or set(np.unique(f['devices']))!=set(codes):raise ValueError('Four exactsources')
    if len(f['scores'])<500 or len(np.unique(f['group_id']))<200:raise ValueError('Pooled500rows200groups')
    rows=[]
    for code in sorted(codes):
        at=f['devices']==code
        if int(at.sum())<100 or len(np.unique(f['group_id'][at]))<100:raise ValueError('100rows/groups per source')
        rows.append(dict(device_code=int(code),**pooled(f['scores'][at])))
    cut=max(r['cut'] for r in rows);old=pooled(f['scores'])
    if cut<old['cut']:raise ValueError('Nonmonotonic sourcecut')
    for r in rows:
        r['FP_at_source_max']=int(np.sum(f['scores'][f['devices']==r['device_code']]>=cut))
        if r['FP_at_source_max']>r['budget']:raise ValueError('Source budget exceeded')
    return dict(baseline=old,candidate_cut=cut,threshold_hex=cut.hex(),sources=rows)

def source_cut_ref(f,codes):
    def one(values):
        s=sorted(map(float,values),reverse=True);n=len(s);b=n//100;x=s[b];c=math.nextafter(x,math.inf)
        return dict(rows=n,budget=b,boundary=x,cut=c,FP=sum(v>=c for v in s))
    rows=[dict(device_code=int(d),**one([v for v,code in zip(f['scores'],f['devices']) if int(code)==d])) for d in sorted(codes)]
    cut=max(r['cut'] for r in rows)
    for r in rows:r['FP_at_source_max']=sum(float(v)>=cut for v,d in zip(f['scores'],f['devices']) if int(d)==r['device_code'])
    return dict(baseline=one(f['scores']),candidate_cut=cut,threshold_hex=cut.hex(),sources=rows)

def metrics(f,cut,codes):
    r=summarize({k:f[k] for k in META},f['scores'],f['closed_set'],f['candidate_class'],cut,codes)
    compare(r,metrics_ref(f,f['scores'],f['closed_set'],f['candidate_class'],cut,codes));return r

def assess(rows):
    if len(rows)!=3 or len({r['fold_id'] for r in rows})!=3:raise ValueError('Three exactfolds')
    guards=dict(source_FPR=True,per_class_recall=True,macro_attack_recall=True,closed_F1_invariant=True)
    rates={p:[] for p in ('pooled','source_max')};recalls={p:[] for p in rates};failures=[]
    for r in rows:
        old,new=r['pooled'],r['source_max']
        if old['row_closed']!=new['row_closed']:guards['closed_F1_invariant']=False
        for policy,m in [('pooled',old),('source_max',new)]:
            if len(m['sources'])!=4 or len({s['device_code'] for s in m['sources']})!=4:raise ValueError('Four sourcecells')
            for s in m['sources']:
                if s['normal_groups']<100 or not math.isfinite(s['FPR']):raise ValueError('Source support/finite')
                rates[policy].append(s['FPR'])
                if policy=='source_max':guards['source_FPR'] &= s['FPR']<=.012
            for name in CLASSES:
                c=m['row_detection']['per_class'][name]
                if c['support']<20 or m['row_class_groups'][name]<20:raise ValueError('Classsupport20groups')
                if name!='benign':recalls[policy].append(c['alerts']/c['support'])
        if {s['device_code'] for s in old['sources']}!={s['device_code'] for s in new['sources']}:raise ValueError('Sourcepairs')
        for c in CLASSES[1:]:
            a,b=old['row_detection']['per_class'][c],new['row_detection']['per_class'][c]
            if a['support']!=b['support']:raise ValueError('Classpair support')
            loss=a['alerts']-b['alerts'];allowed=b['support']//100
            if loss>allowed:guards['per_class_recall']=False;failures.append(dict(fold_id=r['fold_id'],class_id=c,lost_alerts=loss,allowed=allowed))
        if new['row_detection']['FP']>old['row_detection']['FP'] or new['row_detection']['FN']<old['row_detection']['FN']:raise ValueError('Fixedscore monotonicity')
    mean={p:float(np.mean(v)) for p,v in rates.items()};macro={p:float(np.mean(v)) for p,v in recalls.items()}
    guards['macro_attack_recall']=macro['pooled']-macro['source_max']<=.001+1e-12
    reduced=mean['source_max']<mean['pooled']-1e-12
    return dict(guards={k:bool(v) for k,v in guards.items()},mean_source_FPR=mean,balanced_macro_attack_recall=macro,
        mean_FPR_reduced=bool(reduced),class_failures=failures,proxy_policy_passed=bool(all(guards.values()) and reduced),
        official_cut_changed=False,new_model_trained=False,production_ready=False)

def assess_ref(rows):
    guards=dict(source_FPR=True,per_class_recall=True,macro_attack_recall=True,closed_F1_invariant=True);fail=[];rates={'pooled':[],'source_max':[]};recalls={p:[] for p in rates}
    for r in rows:
        old,new=r['pooled'],r['source_max'];guards['closed_F1_invariant'] &= old['row_closed']==new['row_closed']
        for p in rates:
            m=r[p]
            for s in m['sources']:
                rates[p].append(s['FPR'])
                if p=='source_max' and s['FPR']>.012:guards['source_FPR']=False
            for c in CLASSES[1:]:
                v=m['row_detection']['per_class'][c];recalls[p].append(v['alerts']/v['support'])
        for c in CLASSES[1:]:
            a,b=old['row_detection']['per_class'][c],new['row_detection']['per_class'][c];loss=a['alerts']-b['alerts'];allowed=b['support']//100
            if loss>allowed:guards['per_class_recall']=False;fail.append(dict(fold_id=r['fold_id'],class_id=c,lost_alerts=loss,allowed=allowed))
    mean={p:sum(v)/len(v) for p,v in rates.items()};macro={p:sum(v)/len(v) for p,v in recalls.items()};guards['macro_attack_recall']=macro['pooled']-macro['source_max']<=.001+1e-12
    reduced=mean['source_max']<mean['pooled']-1e-12
    return dict(guards=guards,mean_source_FPR=mean,balanced_macro_attack_recall=macro,mean_FPR_reduced=reduced,class_failures=fail,
        proxy_policy_passed=all(guards.values()) and reduced,official_cut_changed=False,new_model_trained=False,production_ready=False)
