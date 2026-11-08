import numpy as np
from sklearn.metrics import pairwise_distances_argmin_min
from threadpoolctl import threadpool_limits

def spaced(mask,maximum=256):
    at=np.flatnonzero(mask)
    return at[np.unique(np.linspace(0,len(at)-1,min(maximum,len(at))).astype(int))] if len(at) else np.empty(0,np.int64)

def percentile_basis(x,active):
    if x.ndim!=2 or not len(x) or not np.isfinite(x).all():raise ValueError('Finite nonempty training matrix required')
    return [np.sort(x[:,int(j)]) for j in active]

def percentile_transform(x,active,basis):
    if len(active)!=len(basis):raise ValueError('Basis/feature mismatch')
    out=np.empty((len(x),len(active)),np.float32)
    for k,(j,a) in enumerate(zip(active,basis)):
        v=x[:,int(j)];out[:,k]=(np.searchsorted(a,v,'left')+np.searchsorted(a,v,'right'))/(2.*len(a))
    return out

def nearest(q,ref):
    if q.ndim!=2 or ref.ndim!=2 or q.shape[1]!=ref.shape[1] or not len(ref):raise ValueError('Aligned reference matrix required')
    if not len(q):return np.empty(0,np.int64),np.empty(0,float)
    with threadpool_limits(limits=2):index,distance=pairwise_distances_argmin_min(q,ref,metric='euclidean')
    return index,distance/np.sqrt(q.shape[1])

def envelope(x,active):
    a=x[:,active];return dict(raw_min=a.min(axis=0),raw_max=a.max(axis=0),q01=np.quantile(a,.01,axis=0),q99=np.quantile(a,.99,axis=0))

def outside(x,active,env):
    a=x[:,active]
    return dict(minmax=np.sum((a<env['raw_min'])|(a>env['raw_max']),axis=1).astype(np.uint8),q01_q99=np.sum((a<env['q01'])|(a>env['q99']),axis=1).astype(np.uint8))

def feature_profile(a,b,selected,full,active,names,basis):
    from scipy.stats import mannwhitneyu,ks_2samp
    pa=percentile_transform(a,active,basis);pb=percentile_transform(b,active,basis);out=[]
    for k,j in enumerate(active):
        av=a[:,j];bv=b[:,j];sv=selected[:,j];fv=full[:,j]
        auc=float(mannwhitneyu(av,bv,method='asymptotic').statistic/(len(av)*len(bv)))
        out.append(dict(feature_index=int(j),feature=names[j],group_n=len(av),control_n=len(bv),group_raw_median=float(np.median(av)),control_raw_median=float(np.median(bv)),selected_same_class_median=float(np.median(sv)),full_same_class_median=float(np.median(fv)),group_zero_fraction=float(np.mean(av==0)),control_zero_fraction=float(np.mean(bv==0)),selected_zero_fraction=float(np.mean(sv==0)),full_zero_fraction=float(np.mean(fv==0)),group_fit_percentile_median=float(np.median(pa[:,k])),control_fit_percentile_median=float(np.median(pb[:,k])),fit_percentile_median_gap=float(np.median(pa[:,k])-np.median(pb[:,k])),univariate_abs_rank_biserial=float(abs(2*auc-1)),KS=float(ks_2samp(av,bv,method='asymp').statistic),small_group=bool(min(len(av),len(bv))<20),association_only=True))
    return out
