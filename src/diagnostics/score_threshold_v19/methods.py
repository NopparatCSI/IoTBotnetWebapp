"""Exact empirical counts; every target-derived cutoff is diagnostic only."""
import numpy as np

def valid(values):
    a=np.asarray(values,dtype=float)
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all():raise ValueError('Nonempty finite vector required')
    return a

def budget_floor(values,rate):
    a=np.sort(valid(values))
    if not 0<=rate<1:raise ValueError('Rate outside [0,1)')
    allowed=int(np.floor(rate*len(a)+1e-12))
    return float(np.nextafter(a[len(a)-allowed-1],np.inf))

def block_floor(scores,blocks,rate=.01):
    scores=valid(scores);blocks=np.asarray(blocks)
    if blocks.shape!=scores.shape or set(np.unique(blocks))!=set(range(5)):raise ValueError('Aligned five blocks required')
    return max(budget_floor(scores[blocks==b],rate) for b in range(5))

def gate_floor(scores,blocks):
    return max(budget_floor(scores,.012),block_floor(scores,blocks,.02))

def ceiling(scores,alerts,loss_rate):
    a=np.sort(valid(scores));n=len(a)
    if not 0<=alerts<=n or not 0<=loss_rate<1:raise ValueError('Invalid baseline alerts/loss')
    loss=int(np.floor(loss_rate*n+1e-12));required=max(0,int(alerts)-loss)
    return dict(support=n,reference_alerts=int(alerts),allowed_loss=loss,required=required,ceiling=float(a[n-required]) if required else None)

def counts(classes,scores,mask,t):
    pred=scores>=t;rows=[]
    for k in range(11):
        sel=mask&(classes==k);n=int(sel.sum());hit=int(np.sum(sel&pred));rows.append(dict(class_index=k,support=n,alerts=hit,recall=float(hit/n) if n else None))
    attack=sum(q['support'] for q in rows[1:]);fn=sum(q['support']-q['alerts'] for q in rows[1:]);benign=rows[0]['support'];fp=rows[0]['alerts']
    return dict(FP=fp,FN=fn,normal_rows=benign,attack_rows=attack,FPR=float(fp/benign) if benign else None,attack_recall=float(1-fn/attack) if attack else None,per_class=rows)

def summary(a):
    a=valid(a);return dict(n=len(a),mean=float(a.mean()),**{'q'+str(q):float(v) for q,v in zip((0,.01,.25,.5,.75,.95,.99,.999,1),np.quantile(a,(0,.01,.25,.5,.75,.95,.99,.999,1)))})

def ks(source,target):
    a=np.sort(valid(source));b=np.sort(valid(target));grid=np.union1d(a,b);gap=np.searchsorted(a,grid,'right')/len(a)-np.searchsorted(b,grid,'right')/len(b)
    return dict(KS=float(np.max(np.abs(gap))),target_right_shift_gap=float(np.max(gap)))

def crossover(old,new,t_old,t_new):
    a=int(np.sum(old>=t_old));b=int(np.sum(new>=t_old));c=int(np.sum(new>=t_new));d=int(np.sum(old>=t_new))
    return dict(old_scores_old_cut=a,new_scores_old_cut=b,new_scores_new_cut=c,old_scores_new_cut=d,FP_change=c-a,average_order_score_component=((b-a)+(c-d))/2,average_order_cut_component=((d-a)+(c-b))/2)
