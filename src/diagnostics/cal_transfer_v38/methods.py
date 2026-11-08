import numpy as np


def counts(labels,scores,cut):
    y=np.asarray(labels);s=np.asarray(scores)
    if y.ndim!=1 or y.shape!=s.shape or not len(y) or not np.isfinite(s).all() or np.any(s<0) or np.any(s>1):raise ValueError('Finite aligned nonempty canonical scores required')
    p=s>=cut
    return dict(rows=len(y),normal_rows=int(np.sum(y==0)),attack_rows=int(np.sum(y>0)),
                FP=int(np.sum((y==0)&p)),FN=int(np.sum((y>0)&~p)),TP=int(np.sum((y>0)&p)),TN=int(np.sum((y==0)&~p)))


def decomposition(labels,score36,score37,cut36,cut37):
    a=counts(labels,score36,cut36);b=counts(labels,score37,cut36);c=counts(labels,score37,cut37)
    return dict(baseline36=a,new37_at_old_cut=b,official37=c,
                score_component_FP=b['FP']-a['FP'],score_component_FN=b['FN']-a['FN'],
                cut_component_FP=c['FP']-b['FP'],cut_component_FN=c['FN']-b['FN'],
                total_FP_delta=c['FP']-a['FP'],total_FN_delta=c['FN']-a['FN'])


def cal_blocks(scores,labels,blocks,role,minimum=1000):
    s=np.asarray(scores);y=np.asarray(labels);b=np.asarray(blocks)
    if role!='CAL' or s.ndim!=1 or y.shape!=s.shape or b.shape!=s.shape or not np.all(y==0) or not np.isfinite(s).all() or np.any(s<0) or np.any(s>1) or set(b.tolist())!=set(range(5)):raise ValueError('Only benign source CAL with all five blocks may derive diagnostic cuts')
    out=[]
    for block in range(5):
        values=s[b==block];n=len(values)
        if n<minimum:raise ValueError('CAL minimum support cannot be relaxed')
        budget=int(np.floor(.01*n+1e-12));boundary=float(np.sort(values)[n-budget-1]);cut=float(np.nextafter(boundary,np.inf))
        assert int(np.sum(values>=cut))<=budget
        out.append(dict(block=block,rows=n,budget=budget,boundary=boundary,diagnostic_cut=cut))
    return out


def score_quantiles(scores):
    s=np.asarray(scores,np.float64)
    if s.ndim!=1 or not len(s) or not np.isfinite(s).all():raise ValueError('Finite nonempty score vector required')
    return {k:float(v) for k,v in zip(('q50','q90','q95','q99','q995','q999','maximum'),np.quantile(s,[.5,.9,.95,.99,.995,.999,1]))}


def metrics(scores,labels,cut):
    r=counts(labels,scores,cut);r['FPR']=r['FP']/r['normal_rows'] if r['normal_rows'] else None
    return r


def unique_first(groups):return np.unique(groups,return_index=True)[1]
