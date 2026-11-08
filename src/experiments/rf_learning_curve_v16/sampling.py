import numpy as np

CAPS=(2000,5000,10000)

def nested_samples(pool_size,old_positions,seed,caps=CAPS):
    old=np.asarray(old_positions,dtype=np.int64)
    if pool_size<1 or old.ndim!=1 or len(np.unique(old))!=len(old) or np.any(old<0) or np.any(old>=pool_size):raise ValueError('Unique valid original positions required')
    if tuple(caps)!=tuple(sorted(set(caps))) or not caps or len(old)!=min(caps[0],pool_size):raise ValueError('Increasing caps and exact original budget required')
    old=np.sort(old);available=np.setdiff1d(np.arange(pool_size,dtype=np.int64),old)
    extra=np.random.default_rng(seed).choice(available,min(caps[-1],pool_size)-len(old),replace=False)
    out={cap:np.sort(np.r_[old,extra[:min(cap,pool_size)-len(old)]]) for cap in caps}
    for cap,positions in out.items():assert len(positions)==min(cap,pool_size) and len(np.unique(positions))==len(positions) and np.isin(old,positions).all()
    for low,high in zip(caps,caps[1:]):assert np.isin(out[low],out[high]).all()
    return out
