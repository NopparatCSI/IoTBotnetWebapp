import numpy as np


def replace_redundant_rows(hashes, selected_positions, seed, budget=2000):
    """Add one representative of every missing masked pattern, minimally.

    Only the caller's single fit-source file is visible. Keep one original row
    per represented pattern; remove exactly as many other original rows as new
    representatives. The remaining original sample is left intact.
    """
    hashes=np.asarray(hashes);old=np.asarray(selected_positions,dtype=np.int64)
    if hashes.ndim!=1 or len(old)!=budget or len(np.unique(old))!=budget or np.any(old<0) or np.any(old>=len(hashes)):
        raise ValueError('Unique valid original rows and exact original budget required')
    unique,inverse,counts=np.unique(hashes,return_inverse=True,return_counts=True)
    if len(unique)>budget:raise ValueError('All-pattern candidate exceeds fixed budget; no fallback')
    represented=np.unique(inverse[old]);missing=np.setdiff1d(np.arange(len(unique)),represented)
    rng=np.random.default_rng(seed)
    added=np.array([rng.choice(np.flatnonzero(inverse==group)) for group in missing],np.int64)
    keepers=np.array([rng.choice(old[inverse[old]==group]) for group in represented],np.int64)
    donors=np.setdiff1d(old,keepers)
    removed=np.sort(rng.choice(donors,len(added),replace=False)) if len(added) else np.empty(0,np.int64)
    chosen=np.sort(np.r_[np.setdiff1d(old,removed),added])
    assert len(chosen)==budget and len(np.unique(chosen))==budget
    assert np.array_equal(np.unique(hashes[chosen]),unique)
    assert np.isin(hashes[old],hashes[chosen]).all()
    return chosen,dict(pool_rows=len(hashes),pool_patterns=len(unique),old_patterns=len(represented),new_patterns=len(unique),
        missing_patterns=len(missing),added_positions=added.tolist(),removed_positions=removed.tolist(),
        retained_original_rows=int(np.isin(chosen,old).sum()),budget=budget,seed=[int(v) for v in seed],
        added_pattern_frequencies=counts[missing].tolist())
