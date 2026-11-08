import numpy as np


def partition(hashes, selected):
    """All denominators refer to a single, labelled source file."""
    hashes=np.asarray(hashes);selected=np.asarray(selected,bool)
    if hashes.ndim!=1 or selected.shape!=hashes.shape or not selected.any():
        raise ValueError('Nonempty selected sample and matching one-dimensional arrays required')
    unique,inverse,counts=np.unique(hashes,return_inverse=True,return_counts=True)
    chosen=np.bincount(inverse[selected],minlength=len(unique))
    seen=chosen>0;covered=seen[inverse];remaining=~selected
    n=int(selected.sum());u=len(unique);su=int(seen.sum())
    # Optimistic exact-pattern row coverage; no alternative sample is selected.
    bound=int(np.sort(counts)[-min(n,u):].sum())
    row=dict(pool_rows=len(hashes),selected_rows=n,remaining_rows=int(remaining.sum()),
             pool_patterns=u,selected_patterns=su,missing_patterns=u-su,
             pattern_coverage=su/u,remaining_covered_rows=int(np.sum(remaining&covered)),
             remaining_missing_rows=int(np.sum(remaining&~covered)),
             remaining_row_coverage=float(covered[remaining].mean()) if remaining.any() else None,
             pool_covered_rows=int(covered.sum()),sample_repeated_rows=n-su,
             max_patterns_at_same_budget=min(n,u),additional_patterns_upper_bound=min(n,u)-su,
             max_pool_covered_rows_at_same_budget=bound,
             all_patterns_fit_same_budget=u<=n)
    assert row['remaining_missing_rows']==int(counts[~seen].sum())
    return row,dict(unique=unique,inverse=inverse,counts=counts,seen=seen,covered=covered)


def feature_ranges(x,selected,chunk=10000):
    """Coordinate-wise support only, never a claim about joint support."""
    selected=np.asarray(selected,bool);fit=np.asarray(x[selected])
    lo=fit.min(axis=0);hi=fit.max(axis=0);del fit
    outside=np.zeros(x.shape[1],np.int64);any_outside=0
    for start in range(0,len(x),chunk):
        keep=~selected[start:start+chunk];v=np.asarray(x[start:start+chunk])[keep]
        m=(v<lo)|(v>hi);outside+=m.sum(axis=0);any_outside+=int(m.any(axis=1).sum())
    return lo,hi,outside,any_outside
