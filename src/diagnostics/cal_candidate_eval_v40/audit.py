"""Independent row-loop counts/confusions and direct guard arithmetic."""
import math
import numpy as np
from .schema import CLASSES,COMPARISONS

def close(a,b):
    if a is None or b is None:
        if a is not b:raise ArithmeticError('Null metric differs')
    elif not math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-14):raise ArithmeticError('Metric differs')

def audit_metrics(frame,cut,result):
    y=frame['classes'];s=frame['scores'];first=np.unique(frame['group_id'],return_index=True)[1]
    for weighting,indices in [('row_weighted',range(len(y))),('pattern_weighted',first)]:
        support=[0]*11;positive=[0]*11;closed=np.zeros((11,11),np.int64);gated=np.zeros((11,11),np.int64)
        for i in indices:
            cls=int(y[i]);alert=bool(float(s[i])>=cut);support[cls]+=1;positive[cls]+=int(alert)
            closed[cls,int(frame['closed_set'][i])]+=1
            gated[cls,int(frame['candidate_class'][i]) if alert else 0]+=1
        m=result[weighting]['detection'];tp=sum(positive[1:]);fp=positive[0];tn=support[0]-fp;fn=sum(support[1:])-tp
        for key,value in [('rows',sum(support)),('TP',tp),('FP',fp),('TN',tn),('FN',fn)]:
            if m[key]!=value:raise ArithmeticError('Independent detection count differs: '+key)
        div=lambda a,b:a/b if b else None
        for key,value in [('fpr',div(fp,support[0])),('recall',div(tp,sum(support[1:]))),('precision',div(tp,tp+fp)),('f1',div(2*tp,2*tp+fp+fn))]:close(m[key],value)
        rates=[]
        for i,cls in enumerate(CLASSES):
            actual=m['per_class'][cls]
            if (actual['support'],actual['alerts'])!=(support[i],positive[i]):raise ArithmeticError('Independent class counts differ')
            close(actual['alert_rate'],div(positive[i],support[i]))
            if i and support[i]:rates.append(positive[i]/support[i])
        close(m['macro_attack_recall'],sum(rates)/len(rates) if rates else None)
        for name,matrix in [('closed_types',closed),('gated_types',gated)]:
            actual=result[weighting][name]
            if actual['canonical']['confusion_matrix']!=matrix.tolist():raise ArithmeticError('Independent type confusion differs')
            values=[]
            for i in range(11):
                if support[i]:
                    den=int(matrix[i,:].sum()+matrix[:,i].sum());values.append(2*int(matrix[i,i])/den if den else 0.)
            close(actual['present_class_macro_f1'],sum(values)/len(values))
    for block in range(5):
        ids=[i for i in range(len(y)) if int(y[i])==0 and int(frame['blocks'][i])==block]
        fp=sum(float(s[i])>=cut for i in ids);m=result['normal_blocks'][block]
        if (m['block'],m['normal_rows'],m['FP'])!=(block,len(ids),fp):raise ArithmeticError('Independent normal block count differs')
        close(m['FPR'],fp/len(ids))

def audit_assessment(rows,actual):
    devices=sorted({r['evaluation_device'] for r in rows});by={(r['arm'],r['evaluation_device']):r['metrics'] for r in rows}
    checks={k:True for k in ('absolute_device_FPR','absolute_block_FPR','per_class_attack_recall','macro_attack_recall','present_type_macro_F1','useful')}
    rates={arm:{} for arm in ('control','coverage')};fprs={arm:[] for arm in rates};failures=[]
    targets=('gafgyt_tcp','gafgyt_udp','mirai_scan','mirai_udpplain');coverage={c:0 for c in targets}
    for device in devices:
        u=by['control',device];c=by['coverage',device];um=u['row_weighted']['detection'];cm=c['row_weighted']['detection']
        checks['absolute_device_FPR'] &= cm['fpr']<=.012
        checks['absolute_block_FPR'] &= all(b['FPR']<=.02 for b in c['normal_blocks'])
        checks['present_type_macro_F1'] &= u['row_weighted']['closed_types']['present_class_macro_f1']-c['row_weighted']['closed_types']['present_class_macro_f1']<=.01+1e-12
        checks['useful'] &= cm['macro_attack_recall'] is not None and cm['macro_attack_recall']>0
        for cls in CLASSES[1:]:
            before=um['per_class'][cls];after=cm['per_class'][cls];n=before['support']
            if n!=after['support']:raise ArithmeticError('Guard supports differ')
            if n:
                ok=before['alerts']-after['alerts']<=int(math.floor(.01*n+1e-12));checks['per_class_attack_recall'] &= ok
                if not ok:failures.append(dict(device=device,class_id=cls,support=n,before=before['alerts'],after=after['alerts']))
                for arm,m in [('control',before),('coverage',after)]:rates[arm].setdefault(cls,[]).append(m['alert_rate'])
                if cls in targets and n>=20:coverage[cls]+=1
        fprs['control'].append(um['fpr']);fprs['coverage'].append(cm['fpr'])
    macro={arm:sum(sum(v)/len(v) for v in rr.values())/len(rr) for arm,rr in rates.items()}
    checks['macro_attack_recall']=macro['control']-macro['coverage']<=.001+1e-12
    means={arm:sum(v)/len(v) for arm,v in fprs.items()};reduced=means['coverage']<means['control']-1e-12
    sufficient=all(n>=2 for n in coverage.values());passed=all(checks.values()) and reduced and sufficient
    if {k:bool(v) for k,v in checks.items()}!=actual['guards']:raise ArithmeticError('Independent guard flags differ')
    if actual['passed']!=passed or actual['mean_FPR_reduced']!=reduced or actual['target_support_devices']!=coverage:raise ArithmeticError('Independent qualification decision differs')
    if actual['all_guards_passed']!=all(checks.values()) or actual['minimum_two_devices_per_target_passed']!=sufficient:raise ArithmeticError('Guard/support summary differs')
    if actual['class_guard_failures']!=failures:raise ArithmeticError('Independent per-class failure rows differ')
    for arm in rates:
        close(actual['objectives'][arm]['class_balanced_device_balanced_macro_attack_recall'],macro[arm])
        close(actual['objectives'][arm]['mean_device_FPR'],means[arm])
