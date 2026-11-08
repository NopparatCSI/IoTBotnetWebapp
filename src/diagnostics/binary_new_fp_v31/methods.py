import numpy as np


def masks(classes,rf11,binary,cut11,cutbin):
    y=np.asarray(classes);a=np.asarray(rf11);b=np.asarray(binary)
    if y.ndim!=1 or y.shape!=a.shape or a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Aligned finite canonical scores required')
    normal=y==0;old=a>=cut11;new=b>=cutbin
    return dict(new_FP=normal&~old&new,persistent_FP=normal&old&new,resolved_FP=normal&old&~new,stable_TN=normal&~old&~new,lost_attack=(y>0)&old&~new)


def matched(new_fp,stable_tn,blocks,fold_index):
    out=np.zeros(len(new_fp),bool)
    for block in range(5):
        n=int(np.sum(new_fp&(blocks==block)));pool=np.flatnonzero(stable_tn&(blocks==block))
        if len(pool)<n:raise ValueError('Insufficient prespecified stable TN support')
        at=np.random.default_rng([44,31,fold_index,block]).choice(pool,n,replace=False);out[at]=True
    return out


def unique_positions(groups):return np.unique(groups,return_index=True)[1]


def quantiles(values):
    x=np.asarray(values,dtype=np.float64)
    if x.ndim!=1 or not np.isfinite(x).all():raise ValueError('Finite vector required')
    keys=('min','q01','q25','median','q75','q99','max')
    return dict(n=len(x),**{k:float(v) for k,v in zip(keys,np.quantile(x,[0,.01,.25,.5,.75,.99,1]))}) if len(x) else dict(n=0,**{k:None for k in keys})


def rank_effect(a,b):
    a=np.asarray(a);b=np.sort(np.asarray(b))
    if not len(a) or not len(b):raise ValueError('Nonempty comparison groups required')
    return float((np.searchsorted(b,a,'left').sum(dtype=np.int64)+np.searchsorted(b,a,'right').sum(dtype=np.int64))/(len(a)*len(b))-1)


def locate(frame,file_id,raw_row):
    at=np.flatnonzero((frame['file_id']==file_id)&(frame['row_index']==raw_row))
    if len(at)!=1:raise ValueError('Exactly one file plus raw-row identity required')
    return int(at[0])


def reference_guard(query_groups,ref_groups,roles,expected_role):
    if not np.all(roles[ref_groups]==expected_role) or np.intersect1d(query_groups,ref_groups).size:raise ValueError('Reference roles overlap evaluated groups')
