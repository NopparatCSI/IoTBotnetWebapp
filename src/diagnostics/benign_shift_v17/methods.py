import numpy as np

QUANTILES=(0,.01,.25,.5,.75,.9,.95,.99,.995,.999,1)

def transitions(old,new,old_cut,new_cut):
    a=np.asarray(old)>=old_cut;b=np.asarray(new)>=new_cut
    if a.shape!=b.shape:raise ValueError('Aligned scores required')
    groups=dict(added_FP=~a&b,resolved_FP=a&~b,persistent_FP=a&b,stable_TN=~a&~b)
    assert np.all(sum(v.astype(int) for v in groups.values())==1)
    return groups

def distribution(values):
    a=np.asarray(values,dtype=float)
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all():raise ValueError('Finite nonempty vector required')
    return dict(n=len(a),mean=float(a.mean()),**{'q'+str(q):float(v) for q,v in zip(QUANTILES,np.quantile(a,QUANTILES))})

def tails(reference,values):
    """Inclusive empirical source tail; ties are counted as >=."""
    a=np.sort(reference)
    if not len(a):raise ValueError('Nonempty source required')
    return (len(a)-np.searchsorted(a,values,side='left'))/len(a)

def ks_direction(source,target):
    a=np.sort(source);b=np.sort(target)
    if not len(a) or not len(b):raise ValueError('Both groups required')
    grid=np.union1d(a,b);fa=np.searchsorted(a,grid,side='right')/len(a);fb=np.searchsorted(b,grid,side='right')/len(b)
    right=float(np.max(fa-fb));left=float(np.max(fb-fa))
    return dict(KS=max(right,left),target_right_shift_gap=right,target_left_shift_gap=left)

def crossover(old,new,t_old,t_new):
    A=int(np.sum(old>=t_old));B=int(np.sum(new>=t_old));C=int(np.sum(new>=t_new));D=int(np.sum(old>=t_new))
    score=((B-A)+(C-D))/2;cut=((D-A)+(C-B))/2;assert score+cut==C-A
    return dict(old_score_old_cut=A,new_score_old_cut=B,new_score_new_cut=C,old_score_new_cut=D,FP_change=C-A,score_first_component=B-A,cut_after_score_component=C-B,cut_first_component=D-A,score_after_cut_component=C-D,average_order_score_component=score,average_order_cut_component=cut)

def log_values(x):
    a=np.asarray(x,dtype=np.float64);return np.sign(a)*np.log1p(np.abs(a))

def envelope(x):
    z=log_values(x);q=np.quantile(z,[0,.01,.25,.5,.75,.99,1],axis=0)
    return dict(n=len(z),raw_min=np.min(x,axis=0),raw_max=np.max(x,axis=0),log_quantiles=q)

def range_counts(x,env,active):
    a=np.asarray(x)[:,active];q=env['log_quantiles'];z=log_values(a)
    return dict(outside_minmax=np.sum((a<env['raw_min'][active])|(a>env['raw_max'][active]),axis=1),outside_q01_q99=np.sum((z<q[1,active])|(z>q[5,active]),axis=1))

def spaced_positions(mask,maximum=12):
    at=np.flatnonzero(mask)
    return at[np.linspace(0,len(at)-1,min(maximum,len(at)),dtype=int)] if len(at) else np.empty(0,np.int64)

def feature_contrast(x,added,tn,env,active,names,minimum=20):
    if int(added.sum())<minimum or int(tn.sum())<minimum:return []
    z=log_values(x[:,active]);a=np.median(z[added],axis=0);b=np.median(z[tn],axis=0);q=env['log_quantiles'];iqr=q[4,active]-q[2,active];wide=q[5,active]-q[1,active];scale=np.where(iqr>1e-12,iqr,np.where(wide>1e-12,wide,1.));contrast=np.abs(a-b)/scale
    order=np.argsort(-contrast,kind='stable')
    return [dict(rank=rank+1,feature_index=int(active[j]),feature=names[active[j]],family=names[active[j]].split('_L')[0],added_FP_rows=int(added.sum()),stable_TN_rows=int(tn.sum()),added_median_signed_log=float(a[j]),TN_median_signed_log=float(b[j]),fit_benign_log_IQR=float(iqr[j]),scale_used=float(scale[j]),absolute_median_gap_scaled=float(contrast[j]),constant_fit_IQR=bool(iqr[j]<=1e-12),association_only=True) for rank,j in enumerate(order)]
