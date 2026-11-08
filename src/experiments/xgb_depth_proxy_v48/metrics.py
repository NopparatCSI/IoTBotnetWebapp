from collections import Counter,defaultdict
import math
import numpy as np
from .common import CLASSES


def confusion(y,pred):
    mat=np.bincount(y.astype(np.int64)*11+pred.astype(np.int64),minlength=121).reshape(11,11)
    support=mat.sum(1);denom=support+mat.sum(0);f1=np.divide(2*np.diag(mat),denom,out=np.zeros(11,float),where=denom>0)
    return dict(confusion_matrix=mat.tolist(),present_macro_F1=float(f1[support>0].mean()) if np.any(support) else None,
        actual_type_errors=int(len(y)-np.trace(mat)))


def detection(y,s,cut):
    a=s>=cut;attack=y>0;per={}
    for i,name in enumerate(CLASSES):
        mask=y==i;n=int(mask.sum());alerts=int(np.sum(a&mask));per[name]=dict(support=n,alerts=alerts,recall=alerts/n if n else None)
    present=[r['recall'] for name,r in per.items() if name!='benign' and r['support']]
    return dict(TP=int(np.sum(attack&a)),FN=int(np.sum(attack&~a)),FP=int(np.sum(~attack&a)),TN=int(np.sum(~attack&~a)),
        per_class=per,macro_attack_recall=float(np.mean(present)) if present else None)


def binary_pattern(y,s,cut):
    r=detection(y,s,cut);n=r['FP']+r['TN'];p=r['TP']+r['FN']
    return dict(TP=r['TP'],FN=r['FN'],FP=r['FP'],TN=r['TN'],FPR=r['FP']/n if n else None,recall=r['TP']/p if p else None)


def summarize(f,scores,closed,candidate,cut,source_codes):
    y=np.asarray(f['classes']);s=np.asarray(scores);closed=np.asarray(closed);candidate=np.asarray(candidate);n=len(y)
    if not n or y.dtype.kind not in 'iu' or any(np.asarray(v).shape!=(n,) for v in [s,closed,candidate,*f.values()]):raise ValueError('Aligned nonempty metrics frame')
    if not np.isfinite(cut) or not 0<=cut<=np.nextafter(1.,np.inf) or not np.isfinite(s).all() or np.any(s<0) or np.any(s>1):raise ValueError('Invalid scores/cut')
    for v in (y,closed,candidate):
        if v.dtype.kind not in 'iu' or np.any(v<0) or np.any(v>10):raise ValueError('Canonical integer class')
    if np.any(candidate==0):raise ValueError('Attack candidate required')
    groups,first,inverse=np.unique(f['group_id'],return_index=True,return_inverse=True)
    for v in (y>0,s,closed,candidate):
        if not np.array_equal(v,v[first][inverse]):raise ValueError('Group binary label/prediction changed')
    sources=[]
    if set(np.unique(f['devices']))!=set(source_codes):raise ValueError('Missing/unexpected source')
    for d in sorted(source_codes):
        at=f['devices']==d;normal=at&(y==0);nn=int(normal.sum())
        if not nn:raise ValueError('Missing source normal support')
        dd=detection(y[at],s[at],cut)
        sources.append(dict(device_code=int(d),normal_rows=nn,normal_groups=int(len(np.unique(f['group_id'][normal]))),FPR=int(np.sum((s>=cut)&normal))/nn,
            TP=dd['TP'],FN=dd['FN'],FP=dd['FP'],TN=dd['TN']))
    pairs=np.rec.fromarrays([f['group_id'],y]);_,pair_first=np.unique(pairs,return_index=True)
    labels=defaultdict(Counter)
    for g,c in zip(f['group_id'],y):labels[int(g)][int(c)]+=1
    bound=sum(sum(v.values())-max(v.values()) for v in labels.values() if len(v)>1)
    return dict(rows=n,unique_input_groups=len(groups),group_class_pairs=len(pair_first),
        row_detection=detection(y,s,cut),row_closed=confusion(y,closed),sources=sources,
        row_class_groups={name:int(len(np.unique(f['group_id'][y==i]))) for i,name in enumerate(CLASSES)},
        pattern_binary=binary_pattern((y[first]>0).astype(np.uint8),s[first],cut),
        pattern_subtypes=confusion(y[pair_first],closed[pair_first]),
        mixed_input_groups=sum(len(v)>1 for v in labels.values()),type_error_rows_lower_bound=int(bound))


def assess(records):
    if len(records)!=6 or {(r['fold_id'],r['depth']) for r in records}!={(f,d) for f in {r['fold_id'] for r in records} for d in (3,6)} or len({r['fold_id'] for r in records})!=3:raise ValueError('Exactly3folds x2depths')
    checks=dict(source_FPR=True,per_class_recall=True,macro_attack_recall=True,present_type_F1=True);fprs={3:[],6:[]};recalls={3:defaultdict(list),6:defaultdict(list)};failures=[]
    for fold in sorted({r['fold_id'] for r in records}):
        a,b=[next(r['metrics'] for r in records if r['fold_id']==fold and r['depth']==d) for d in (3,6)]
        if {r['device_code'] for r in a['sources']}!={r['device_code'] for r in b['sources']} or len(a['sources'])!=4 or len(b['sources'])!=4:raise ValueError('Four matched source cells required')
        for r in a['sources']:
            old=next(s for s in b['sources'] if s['device_code']==r['device_code'])
            if (r['normal_rows'],r['normal_groups'])!=(old['normal_rows'],old['normal_groups']):raise ValueError('Paired normal support differs')
        if a['row_detection']['per_class']['benign']['support']!=b['row_detection']['per_class']['benign']['support']:raise ValueError('Paired benign support differs')
        for depth,m in [(3,a),(6,b)]:
            for r in m['sources']:
                if r['normal_rows']<=0 or r['normal_groups']<100 or not math.isfinite(r['FPR']) or not 0<=r['FPR']<=1:raise ValueError('Source support/FPR invalid')
                fprs[depth].append(r['FPR'])
                if depth==3:checks['source_FPR']&=r['FPR']<=.012
            for c in CLASSES:
                r=m['row_detection']['per_class'][c]
                if not isinstance(r['support'],int) or r['support']<20 or m['row_class_groups'][c]<20 or not isinstance(r['alerts'],int) or not 0<=r['alerts']<=r['support']:raise ValueError('Missing class/group support')
                if c!='benign':recalls[depth][c].append(r['alerts']/r['support'])
            if not math.isfinite(m['row_closed']['present_macro_F1']) or not 0<=m['row_closed']['present_macro_F1']<=1:raise ValueError('Invalid F1')
        for c in CLASSES[1:]:
            old=b['row_detection']['per_class'][c];new=a['row_detection']['per_class'][c]
            if old['support']!=new['support']:raise ValueError('Paired class support differs')
            loss=old['alerts']-new['alerts'];allowed=new['support']//100
            if loss>allowed:checks['per_class_recall']=False;failures.append(dict(fold_id=fold,class_id=c,lost_alerts=loss,allowed=allowed))
        checks['present_type_F1']&=b['row_closed']['present_macro_F1']-a['row_closed']['present_macro_F1']<=.01+1e-12
    macro={d:float(np.mean([np.mean(v) for v in recalls[d].values()])) for d in (3,6)};means={d:float(np.mean(v)) for d,v in fprs.items()}
    checks['macro_attack_recall']=macro[6]-macro[3]<=.001+1e-12
    reduced=means[3]<means[6]-1e-12;passed=bool(all(checks.values()) and reduced)
    return dict(guards={k:bool(v) for k,v in checks.items()},mean_source_FPR={str(k):v for k,v in means.items()},
        class_fold_balanced_macro_recall={str(k):v for k,v in macro.items()},mean_FPR_reduced=bool(reduced),class_failures=failures,
        depth3_proxy_passed=passed,selected_global_depth=3 if passed else 6,eligible_for_future_full_refit=passed,
        actual_full_refit_started=False,reference_changed=False,new_method_promoted=False,production_ready=False)
