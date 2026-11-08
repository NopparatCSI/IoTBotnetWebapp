"""Sorted lists, scalar comparisons and Counter reference implementation."""
from collections import Counter
import math,statistics

NAMES=['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']
def qref(values):
    s=sorted(map(float,values));out={}
    for name,p in [('q50',.5),('q90',.9),('q95',.95),('q99',.99),('q999',.999),('maximum',1.)]:
        if not s:out[name]=None;continue
        at=(len(s)-1)*p;lo=math.floor(at);hi=math.ceil(at);fraction=at-lo
        out[name]=s[lo]+(s[hi]-s[lo])*fraction
    return out


def equal(actual,expected,path=''):
    if isinstance(expected,dict):
        if set(actual)!=set(expected):raise ValueError('Independent keys differ: '+path)
        for k,v in expected.items():equal(actual[k],v,path+'/'+k)
    elif isinstance(expected,float):
        if not isinstance(actual,(int,float)) or not math.isclose(actual,expected,rel_tol=1e-14,abs_tol=1e-15):raise ValueError('Independent numeric mismatch: '+path)
    elif actual!=expected:raise ValueError('Independent value mismatch: '+path)


def describe_ref(f,cut):
    s=list(map(float,f['scores']));indices=[i for i,x in enumerate(s) if x>=cut];fp=[s[i] for i in indices];margin=[s[i]-cut for i in indices]
    def heads(key,at):return dict(Counter(NAMES[int(f[key][i])] for i in at))
    return dict(rows=len(s),FP=len(indices),FPR=len(indices)/len(s) if s else None,score_quantiles=qref(s),
        closed_heads=heads('closed_set',range(len(s))),candidate_heads=heads('candidate_class',range(len(s))),
        FP_closed_heads=heads('closed_set',indices),FP_candidate_heads=heads('candidate_class',indices),
        FP_score_ge_05=sum(x>=.5 for x in fp),FP_score_quantiles=qref(fp),FP_margin_quantiles=qref(margin),
        FP_margin_0_to_001=sum(x<=.01 for x in margin),FP_margin_001_to_01=sum(.01<x<=.1 for x in margin),FP_margin_gt_01=sum(x>.1 for x in margin))


def tail_ref(cal,held,cut):
    # Scalar bisect_left counts all ties without scanning every reference per case.
    import bisect
    ref=sorted(map(float,cal['scores']));q=qref(ref);fp=[float(s) for s in held['scores'] if float(s)>=cut]
    counts=[len(ref)-bisect.bisect_left(ref,s) for s in fp]
    return dict(CAL_rows=len(ref),held_FP=len(fp),CAL_quantiles=q,FP_above_CAL_max=sum(x>max(ref) for x in fp),
        FP_above_CAL_q99=sum(x>q['q99'] for x in fp),FP_above_CAL_q999=sum(x>q['q999'] for x in fp),
        CAL_at_least_FP_score_min=min(counts) if fp else None,CAL_at_least_FP_score_median=float(statistics.median(counts)) if fp else None,
        CAL_at_least_FP_score_max=max(counts) if fp else None)


def calibration_ref(frames,official,rows):
    expected=[]
    for si,d in enumerate(sorted(frames)):
        f=frames[d]
        for b in range(5):
            s=sorted((float(x) for x,block in zip(f['scores'],f['blocks']) if int(block)==b),reverse=True);n=len(s)
            assert n>=1000;budget=n//100;boundary=s[budget];cut=math.nextafter(boundary,math.inf)
            expected.append(dict(device=d,source_block=b,block=5*si+b,rows=n,budget=budget,boundary=boundary,cutoff=cut,
                FP_at_block_cut=sum(x>=cut for x in s),FP_at_official_cut=sum(x>=official for x in s)))
    assert official==max(r['cutoff'] for r in expected)
    for a,b in zip(rows,expected):equal(a,b)
    assert len(rows)==len(expected)==20
    return True


def state_ref(y,a,b,ca,cb):
    old=float(a)>=ca;new=float(b)>=cb
    if int(y)==0:return {(True,True):'shared_FP',(False,True):'new_XGB_FP',(True,False):'resolved_RF_FP',(False,False):'both_correct'}[old,new]
    return {(False,False):'shared_FN',(True,False):'new_XGB_FN',(False,True):'recovered_RF_FN',(True,True):'both_detected'}[old,new]
