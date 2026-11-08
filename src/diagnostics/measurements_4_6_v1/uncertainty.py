"""Exploratory crossed-group uncertainty; never bootstrap individual flow rows."""
import numpy as np


def group_estimate(values,device,weights=None):
    v=np.asarray(values,dtype=float);d=np.asarray(device);w=np.ones(len(v)) if weights is None else np.asarray(weights)
    means=[np.sum(v[d==k]*w[d==k])/np.sum(w[d==k]) for k in np.unique(d)]
    return float(np.mean(means))


def intervals(values,devices,folds,seeds,reps=10000,seed=20261025):
    v=np.asarray(values,dtype=float);d=np.asarray(devices);f=np.asarray(folds);s=np.asarray(seeds)
    if len(v)==0 or not np.isfinite(v).all() or any(len(x)!=len(v) for x in (d,f,s)):raise ValueError('Finite aligned context values required')
    dl,di=np.unique(d,return_inverse=True);fl,fi=np.unique(f,return_inverse=True);sl,si=np.unique(s,return_inverse=True)
    rng=np.random.default_rng(seed)
    # Positive factor weights avoid undefined means in the sparse device/fold incidence matrix.
    dw=rng.exponential(size=(reps,len(dl)));fw=rng.exponential(size=(reps,len(fl)));sw=rng.exponential(size=(reps,len(sl)))
    context=fw[:,fi]*sw[:,si]
    dm=np.column_stack([np.sum(context[:,di==i]*v[di==i],axis=1)/np.sum(context[:,di==i],axis=1) for i in range(len(dl))])
    samples=np.sum(dm*dw,axis=1)/dw.sum(axis=1)
    original_dm=np.array([v[di==i].mean() for i in range(len(dl))])
    # Device-only ordinary cluster resampling is a companion, conditional on the fitted contexts.
    device_samples=original_dm[rng.integers(len(dl),size=(reps,len(dl)))].mean(axis=1)
    omit_device=[group_estimate(v[d!=x],d[d!=x]) for x in dl] if len(dl)>1 else []
    omit_fold=[group_estimate(v[f!=x],d[f!=x]) for x in fl] if len(fl)>1 else []
    q=lambda a:list(map(float,np.quantile(a,[.025,.975]))) if len(a) else None
    return dict(estimate=group_estimate(v,d),crossed_95_percentile=q(samples),device_cluster_95_percentile=q(device_samples),
        leave_one_device_range=[min(omit_device),max(omit_device)] if omit_device else None,
        leave_one_fold_range=[min(omit_fold),max(omit_fold)] if omit_fold else None,
        devices=len(dl),folds=len(fl),seeds=len(sl),contexts=len(v),replicates=reps,random_seed=seed,
        interpretation='exploratory conditional uncertainty; not a certified population confidence interval'),samples
