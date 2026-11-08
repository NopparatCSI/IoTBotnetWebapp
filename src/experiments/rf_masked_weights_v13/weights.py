import numpy as np
from sklearn.ensemble._forest import _generate_sample_indices,_get_n_samples_bootstrap
from sklearn.utils.class_weight import compute_sample_weight
from rf_pattern_v3.methods import pattern_weights

def effective_bootstrap_weights(tree,y,weights,max_samples=None):
    """Independently reproduce the installed RF bootstrap/class-weight product."""
    n=len(y);nboot=_get_n_samples_bootstrap(n,max_samples);ids=_generate_sample_indices(tree.random_state,n,nboot)
    counts=np.bincount(ids,minlength=n);effective=np.asarray(weights,dtype=float).copy();effective*=counts
    effective*=compute_sample_weight('balanced',y,indices=ids)
    return effective

def validate_file_weights(hashes,files,weights):
    assert len(hashes)==len(files)==len(weights) and np.isfinite(weights).all() and np.all((weights>=.25)&(weights<=4))
    for fid in np.unique(files):
        sel=files==fid;_,inv,counts=np.unique(hashes[sel],return_inverse=True,return_counts=True);w=weights[sel]
        assert abs(float(w.mean())-1)<1e-12
        # All identical effective inputs in this file receive the same weight;
        # more frequent patterns cannot receive a higher weight than rarer ones.
        bypattern=np.full(len(counts),np.inf);highest=np.full(len(counts),-np.inf)
        np.minimum.at(bypattern,inv,w);np.maximum.at(highest,inv,w);assert np.array_equal(bypattern,highest);order=np.argsort(counts)
        assert np.all(np.diff(bypattern[order])<=1e-12)
