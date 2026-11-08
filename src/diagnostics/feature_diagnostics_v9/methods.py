"""Descriptive feature contrasts; no model fitting, inference or feature changes."""
import numpy as np

QUANTILES=(0,.01,.1,.25,.5,.75,.9,.99,1)
QKEYS=('minimum','q01','q10','q25','median','q75','q90','q99','maximum')

def prefix(name):
    for p in ('HH_jit','MI_dir','HpHp','HH','H'):
        if name.startswith(p+'_'):return p
    raise ValueError(name)

def auc_greater(a,b):
    """P(A>B)+.5P(A=B), treating float32 feature ties exactly."""
    if not len(a) or not len(b):return None
    b=np.sort(b);lo=np.searchsorted(b,a,'left');hi=np.searchsorted(b,a,'right')
    return float(np.sum(lo.astype(float)+.5*(hi-lo))/(len(a)*len(b)))

def ks_sorted(a,b):
    if not len(a) or not len(b):return None
    axis=np.unique(np.r_[a,b]);diff=np.searchsorted(a,axis,'right')/len(a)-np.searchsorted(b,axis,'right')/len(b)
    return float(np.max(np.abs(diff)))

def cohort(x,hashes):
    assert x.ndim==2 and x.shape[1]==115 and len(x)==len(hashes) and np.isfinite(x).all()
    idx=np.unique(hashes,return_index=True)[1]
    ux=x[idx]
    return dict(x=x,unique_x=ux,hashes=hashes,rows=len(x),unique_patterns=len(idx),
                sorted=np.sort(x,axis=0),unique_sorted=np.sort(ux,axis=0))

def feature_profiles(g,names,reference=None):
    x=g['x'];ux=g['unique_x'];n=len(x)
    q=np.quantile(x,QUANTILES,axis=0) if n else None
    uq=np.quantile(ux,[.1,.5,.9],axis=0) if len(ux) else None
    rows=[]
    for j,name in enumerate(names):
        row=dict(feature=name,prefix=prefix(name),rows=n,unique_patterns=len(ux))
        row.update({k:float(q[i,j]) if n else None for i,k in enumerate(QKEYS)})
        row.update(zero_fraction=float(np.mean(x[:,j]==0)) if n else None,
                   unique_q10=float(uq[0,j]) if n else None,unique_median=float(uq[1,j]) if n else None,
                   unique_q90=float(uq[2,j]) if n else None)
        if reference is not None:
            row.update(fit_envelope_low=float(reference['low'][j]),fit_envelope_high=float(reference['high'][j]),
                outside_fit_01_99_envelope=float(np.mean((x[:,j]<reference['low'][j])|(x[:,j]>reference['high'][j]))) if n else None,
                outside_fit_full_minmax=float(np.mean((x[:,j]<reference['minimum'][j])|(x[:,j]>reference['maximum'][j]))) if n else None)
        rows.append(row)
    return rows

def contrasts(a,b,names):
    rows=[]
    for j,name in enumerate(names):
        av=a['sorted'][:,j];bv=b['sorted'][:,j];au=auc_greater(av,bv);u=auc_greater(a['unique_sorted'][:,j],b['unique_sorted'][:,j])
        rows.append(dict(feature=name,prefix=prefix(name),A_rows=a['rows'],B_rows=b['rows'],A_unique=a['unique_patterns'],B_unique=b['unique_patterns'],
            feature_AUC_A_greater_B=au,cliff_delta=2*au-1 if au is not None else None,
            unique_cliff_delta=2*u-1 if u is not None else None,KS=ks_sorted(av,bv),
            median_A=float(np.median(av)) if len(av) else None,median_B=float(np.median(bv)) if len(bv) else None,
            small_group=min(a['rows'],b['rows'])<20))
    return rows

def masks(e,threshold,baseline_scores,baseline_threshold):
    normal=e['classes']==0;p=e['scores']>=threshold;b=baseline_scores>=baseline_threshold
    out={'benign_all':normal,'FP':normal&p,'TN':normal&~p,
         'persisted_FP':normal&p&b,'new_FP':normal&p&~b,'rescued_FP':normal&~p&b,'both_correct':normal&~p&~b}
    for label,idx in [('TCP',4),('UDP',5)]:
        c=(e['classes']==idx)&e['common_unmatched'];out[label+'_all']=c;out[label+'_FN']=c&~p;out[label+'_TP']=c&p
    return out

def envelope(groups):
    # The envelope spans per-device q01/q99: each of the 3 fit devices has equal status.
    return dict(low=np.min([np.quantile(g['x'],.01,axis=0) for g in groups],axis=0),
                high=np.max([np.quantile(g['x'],.99,axis=0) for g in groups],axis=0),
                minimum=np.min([g['x'].min(axis=0) for g in groups],axis=0),
                maximum=np.max([g['x'].max(axis=0) for g in groups],axis=0))
