import numpy as np
from src.common import CLASSES


def bootstrap(bundles,replicates=2000):
    """Frozen V24 resampling semantics, batched, with explicit empty intervals."""
    bundles=sorted(bundles,key=lambda b:b["device"]);results=[];saved={}
    for cls in (0,4,5,7,10):
        active=[b for b in bundles if np.any(b["frame"]["classes"]==cls)]
        if not active:continue
        groups=np.unique(np.concatenate([b["frame"]["group_id"][b["frame"]["classes"]==cls] for b in active]))
        n,d=len(groups),len(active);den=np.zeros((d,n));num=np.zeros((2,d,n))
        for j,b in enumerate(active):
            mask=b["frame"]["classes"]==cls;ix=np.searchsorted(groups,b["frame"]["group_id"][mask])
            np.add.at(den[j],ix,1)
            for arm in (0,1):np.add.at(num[arm,j],ix,(b["scores"][arm][mask]>=b["cutoffs"][arm]).astype(float))
        pattern=np.divide(num,den[None],out=np.zeros_like(num),where=den[None]>0)
        if not np.isin(pattern,[0.,1.]).all():raise ValueError("Group decisions inconsistent")
        modes=[("row_weighted",den,num),("pattern_weighted",(den>0).astype(float),pattern)]
        point={};draws={name:[] for name,_,_ in modes}
        for name,dd,nn in modes:
            rates=nn.sum(2)/dd.sum(1)[None];delta=rates[1]-rates[0];point[name]=np.r_[delta.mean(),delta]
        rng=np.random.default_rng([44,24,2400,cls])
        for start in range(0,replicates,50):
            multiplicity=rng.multinomial(n,np.full(n,1/n),size=min(50,replicates-start))
            for name,dd,nn in modes:
                denominator=multiplicity@dd.T
                numerator=(multiplicity@nn.reshape(2*d,n).T).reshape(-1,2,d)
                rate=np.divide(numerator,denominator[:,None],out=np.full_like(numerator,np.nan),where=denominator[:,None]>0)
                delta=rate[:,1]-rate[:,0];draws[name].append(np.c_[np.nanmean(delta,axis=1),delta])
        for name in draws:
            values=np.concatenate(draws[name]);saved[f"class_{cls}_{name}"]=values
            for j,device in enumerate(["mean_present_devices"]+[b["device"] for b in active]):
                valid=values[:,j][np.isfinite(values[:,j])];lo,hi=np.quantile(valid,[.025,.975]).tolist() if len(valid) else [None,None]
                results.append(dict(class_id=CLASSES[cls],metric="FPR" if cls==0 else "attack_recall",weighting=name,
                    device=device,global_groups=n,delta_candidate_minus_control=float(point[name][j]),CI95_lower=lo,CI95_upper=hi,
                    replicates=replicates,valid_replicates=len(valid),invalid_replicates=replicates-len(valid),
                    shared_group_multiplicities_across_arms_and_devices=True,conditional_on_fixed_models_thresholds_and_split=True))
    return results,saved
