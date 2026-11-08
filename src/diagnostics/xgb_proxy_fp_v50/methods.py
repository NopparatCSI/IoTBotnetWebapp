from collections import Counter
import numpy as np
from src.diagnostics.xgb_cal_transfer_v45.methods import META,FIELDS,CLASSES,quantiles,describe,tail_support,subset,paired

def validate(f,role):
    if role not in ('PROXY_CAL','MODEL_DEV'):raise PermissionError('Only49 cached local proxy scores')
    if set(f)!=set(FIELDS):raise ValueError('Exact cached score schema')
    n=len(f['scores'])
    if not n:raise ValueError('Empty input bundle')
    for k,v in f.items():
        if v.shape!=(n,) or not np.isfinite(v).all():raise ValueError('Nonfinite/unaligned field')
        if k in (*META,'closed_set','candidate_class') and (v.dtype.kind not in 'iu' or np.any(v<0)):raise ValueError('Nonnegative integer identity/head')
    if f['scores'].dtype!=np.float64:raise ValueError('Frozenfloat64score')
    if np.any(f['classes']>10) or np.any(f['closed_set']>10) or np.any(f['candidate_class']<1) or np.any(f['candidate_class']>10):raise ValueError('Canonical11class')
    for k in ('scores','candidate_score','class_margin'):
        if np.any(f[k]<0) or np.any(f[k]>1):raise ValueError('Probability range')
    if role=='PROXY_CAL' and np.any(f['classes']!=0):raise PermissionError('PurebenignPROXY_CAL')
    if len(np.unique(np.rec.fromarrays([f['file_id'],f['row_index']])))!=n:raise ValueError('Duplicate raw identity')
    _,first,inverse=np.unique(f['group_id'],return_index=True,return_inverse=True)
    for v in [f['classes']>0,*[f[k] for k in FIELDS if k not in META]]:
        if not np.array_equal(v,v[first][inverse]):raise ValueError('Group binary label/score/head inconsistent')
    p0=1.-f['scores'];normal=f['closed_set']==0;eps=4*np.finfo(float).eps
    if np.any(p0[normal]+eps<f['candidate_score'][normal]) or np.any(p0[~normal]-eps>f['candidate_score'][~normal]):raise ValueError('Closed/benign head relation')
    if not np.array_equal(f['closed_set'][~normal],f['candidate_class'][~normal]) or np.any(f['class_margin']>f['candidate_score']):raise ValueError('Candidate head relation')

def profile(f,cut):
    if np.any(f['classes']!=0):raise ValueError('Normal profile only')
    if not np.isfinite(cut) or not 0<=cut<=np.nextafter(1.,np.inf):raise ValueError('Finite frozen cut')
    result=describe(f,cut)
    groups,first=np.unique(f['group_id'],return_index=True);fp=f['scores']>=cut;pattern_fp=int(np.sum(f['scores'][first]>=cut))
    counts=Counter(map(int,f['group_id'][fp]))
    result.update(groups=len(groups),FP_groups=pattern_fp,pattern_FPR=pattern_fp/len(groups) if len(groups) else None,
        repeated_FP_rows=int(fp.sum())-len(counts),largest_FP_group_rows=max(counts.values(),default=0),
        FP_groups_ranked=[dict(group_id=g,rows=n) for g,n in sorted(counts.items(),key=lambda r:(-r[1],r[0]))])
    return result

def calibrate(f,cut):
    if len(f['scores'])<500 or np.any(f['classes']!=0):raise ValueError('Existing pooled proxyCAL >=500normal rows')
    n=len(f['scores']);budget=n//100;boundary=float(np.sort(f['scores'])[n-budget-1]);expected=float(np.nextafter(boundary,np.inf))
    if cut!=expected:raise ValueError('Frozen49cut not reproduced')
    return dict(rows=n,budget=budget,boundary=boundary,threshold=cut,FP=int(np.sum(f['scores']>=cut)))

def transitions(a,b,cut3,cut6):
    paired(a,b);normal=a['classes']==0;new=a['scores']>=cut3;old=b['scores']>=cut6
    state=np.empty(len(normal),dtype='<U24')
    for name,mask in [('shared_FP',normal&new&old),('new_depth3_FP',normal&new&~old),('resolved_depth3_FP',normal&~new&old),('both_normal',normal&~new&~old),
        ('shared_FN',~normal&~new&~old),('new_depth3_FN',~normal&~new&old),('recovered_depth3_FN',~normal&new&~old),('both_detected',~normal&new&old)]:state[mask]=name
    return state

def cases(a,b,cut3,cut6):
    states=transitions(a,b,cut3,cut6);out=[]
    for i in np.flatnonzero(~np.isin(states,['both_normal','both_detected'])):
        c=dict(**{k:int(a[k][i]) for k in META},state=str(states[i]))
        for depth,f,cut in [(3,a,cut3),(6,b,cut6)]:
            c[str(depth)]=dict(score=float(f['scores'][i]),cut=cut,margin=float(f['scores'][i]-cut),closed_set=int(f['closed_set'][i]),
                candidate_class=int(f['candidate_class'][i]),candidate_score=float(f['candidate_score'][i]),class_margin=float(f['class_margin'][i]))
        out.append(c)
    return out

def closed_pairs(f):
    counts=Counter((int(y),int(p)) for y,p in zip(f['classes'],f['closed_set']) if y!=p)
    return [dict(actual_class=CLASSES[y],predicted_class=CLASSES[p],rows=n,groups=int(len(np.unique(f['group_id'][(f['classes']==y)&(f['closed_set']==p)]))))
        for (y,p),n in sorted(counts.items(),key=lambda r:(-r[1],r[0]))]
