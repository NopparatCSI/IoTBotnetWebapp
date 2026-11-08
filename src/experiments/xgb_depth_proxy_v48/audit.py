"""Scalar reference metrics, calibration and global decision."""
from collections import Counter,defaultdict
import math
from .common import CLASSES


def compare(a,b,path=''):
    if isinstance(b,dict):
        if set(a)!=set(b):raise ValueError('Audit keys differ:'+path)
        for k,v in b.items():compare(a[k],v,path+'/'+str(k))
    elif isinstance(b,list):
        if len(a)!=len(b):raise ValueError('Audit size differs:'+path)
        for i,v in enumerate(b):compare(a[i],v,path+'/'+str(i))
    elif isinstance(b,float):
        if not isinstance(a,(int,float)) or not math.isfinite(a) or not math.isclose(a,b,abs_tol=1e-12,rel_tol=1e-12):raise ValueError('Audit number differs:'+path)
    elif a!=b:raise ValueError('Audit value differs:'+path)


def det_ref(y,s,cut):
    rows=list(zip(map(int,y),map(float,s)));counts=Counter((c>0,v>=cut) for c,v in rows);classes={}
    for c,name in enumerate(CLASSES):
        vals=[v for cls,v in rows if cls==c];alerts=sum(v>=cut for v in vals);classes[name]=dict(support=len(vals),alerts=alerts,recall=alerts/len(vals) if vals else None)
    rates=[r['recall'] for name,r in classes.items() if name!='benign' and r['support']]
    return dict(TP=counts[True,True],FN=counts[True,False],FP=counts[False,True],TN=counts[False,False],per_class=classes,macro_attack_recall=sum(rates)/len(rates) if rates else None)


def confusion_ref(y,p):
    matrix=[[0]*11 for _ in range(11)]
    for cls,pred in zip(y,p):matrix[int(cls)][int(pred)]+=1
    f1=[]
    for c in range(11):
        support=sum(matrix[c]);denom=support+sum(matrix[r][c] for r in range(11))
        if support:f1.append(2*matrix[c][c]/denom if denom else 0.)
    return dict(confusion_matrix=matrix,present_macro_F1=sum(f1)/len(f1) if f1 else None,actual_type_errors=len(y)-sum(matrix[i][i] for i in range(11)))


def metrics_ref(f,s,closed,candidate,cut,codes):
    y=f['classes'];first={};pairs={};labels=defaultdict(Counter);classgroups=defaultdict(set)
    for i,(g,c) in enumerate(zip(f['group_id'],y)):
        gid=int(g);c=int(c);labels[gid][c]+=1;classgroups[c].add(gid);pairs.setdefault((gid,c),i)
        if gid in first:
            j=first[gid]
            if (bool(y[j]>0),float(s[j]),int(closed[j]),int(candidate[j]))!=(c>0,float(s[i]),int(closed[i]),int(candidate[i])):raise ValueError('Scalar group inconsistency')
        first.setdefault(gid,i)
    sources=[]
    for code in sorted(codes):
        at=[i for i,d in enumerate(f['devices']) if int(d)==code];norm=[i for i in at if int(y[i])==0];r=det_ref(y[at],s[at],cut)
        if not norm:raise ValueError('Scalar source absent')
        sources.append(dict(device_code=int(code),normal_rows=len(norm),normal_groups=len({int(f['group_id'][i]) for i in norm}),FPR=sum(float(s[i])>=cut for i in norm)/len(norm),TP=r['TP'],FN=r['FN'],FP=r['FP'],TN=r['TN']))
    at=list(first.values());p=list(pairs.values());binary=det_ref(y[at],s[at],cut);normal=binary['FP']+binary['TN'];attack=binary['TP']+binary['FN']
    pb={k:binary[k] for k in ('TP','FN','FP','TN')};pb.update(FPR=binary['FP']/normal if normal else None,recall=binary['TP']/attack if attack else None)
    return dict(rows=len(y),unique_input_groups=len(first),group_class_pairs=len(p),row_detection=det_ref(y,s,cut),row_closed=confusion_ref(y,closed),sources=sources,
        row_class_groups={name:len(classgroups[i]) for i,name in enumerate(CLASSES)},pattern_binary=pb,pattern_subtypes=confusion_ref(y[p],closed[p]),
        mixed_input_groups=sum(len(v)>1 for v in labels.values()),type_error_rows_lower_bound=sum(sum(v.values())-max(v.values()) for v in labels.values() if len(v)>1))


def calibration_ref(scores,cut,report):
    values=sorted(map(float,scores),reverse=True);n=len(values);budget=n//100
    if n<500:raise ValueError('Scalar proxy support below500')
    boundary=values[budget];expected=math.nextafter(boundary,math.inf)
    compare(report,dict(rows=n,budget=budget,boundary=boundary,threshold=expected,FP=sum(x>=expected for x in values)))
    if cut!=expected:raise ValueError('Scalar cut differs')


def decision_ref(records):
    guards=dict(source_FPR=True,per_class_recall=True,macro_attack_recall=True,present_type_F1=True);rates={3:[],6:[]};recalls={3:defaultdict(list),6:defaultdict(list)};failures=[]
    for fold in sorted({r['fold_id'] for r in records}):
        new,old=[next(r['metrics'] for r in records if r['fold_id']==fold and r['depth']==d) for d in (3,6)]
        for d,m in [(3,new),(6,old)]:
            for r in m['sources']:
                rates[d].append(r['FPR'])
                if d==3 and r['FPR']>.012:guards['source_FPR']=False
            for cls in CLASSES[1:]:
                r=m['row_detection']['per_class'][cls];recalls[d][cls].append(r['alerts']/r['support'])
        for cls in CLASSES[1:]:
            b=old['row_detection']['per_class'][cls];a=new['row_detection']['per_class'][cls];loss=b['alerts']-a['alerts'];budget=a['support']//100
            if loss>budget:guards['per_class_recall']=False;failures.append(dict(fold_id=fold,class_id=cls,lost_alerts=loss,allowed=budget))
        if old['row_closed']['present_macro_F1']-new['row_closed']['present_macro_F1']>.01+1e-12:guards['present_type_F1']=False
    mean={d:sum(v)/len(v) for d,v in rates.items()};macro={d:sum(sum(v)/len(v) for v in rr.values())/len(rr) for d,rr in recalls.items()}
    guards['macro_attack_recall']=macro[6]-macro[3]<=.001+1e-12;reduced=mean[3]<mean[6]-1e-12;passed=all(guards.values()) and reduced
    return dict(guards=guards,mean_source_FPR={str(k):v for k,v in mean.items()},class_fold_balanced_macro_recall={str(k):v for k,v in macro.items()},mean_FPR_reduced=reduced,class_failures=failures,
        depth3_proxy_passed=passed,selected_global_depth=3 if passed else 6,eligible_for_future_full_refit=passed,actual_full_refit_started=False,reference_changed=False,new_method_promoted=False,production_ready=False)
