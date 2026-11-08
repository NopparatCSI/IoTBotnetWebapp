import numpy as np
from sklearn.base import BaseEstimator,TransformerMixin

class MaskMIH(TransformerMixin,BaseEstimator):
    """Mask in a persisted pipeline; never modify callers' raw arrays."""
    def __init__(self,indices=()):self.indices=indices
    def fit(self,x,y=None):
        self._validate(x);self.n_features_in_=115;return self
    def _validate(self,x):
        if np.ndim(x)!=2 or np.shape(x)[1]!=115:raise ValueError('Ordered 115-feature input required')
        if len(self.indices)!=30 or len(set(self.indices))!=30 or min(self.indices)<0 or max(self.indices)>=115:raise ValueError('Exactly 30 distinct MI_dir/H indices required')
    def transform(self,x):
        self._validate(x);out=np.array(x,dtype=np.float32,copy=True)
        if not np.isfinite(out).all():raise ValueError('Finite features required')
        out[:,self.indices]=0;return out

def indices_from_names(names):
    if len(names)!=115 or len(set(names))!=115:raise ValueError('Canonical ordered schema required')
    indices=tuple(i for i,n in enumerate(names) if n.startswith(('MI_dir_','H_')))
    if len(indices)!=30:raise ValueError('MI_dir/H must have 30 features')
    return indices

def collision_summary(h,y):
    unique,inverse=np.unique(h,return_inverse=True);low=np.full(len(unique),255,np.uint8);high=np.zeros(len(unique),np.uint8)
    np.minimum.at(low,inverse,np.asarray(y,np.uint8));np.maximum.at(high,inverse,np.asarray(y,np.uint8));conflict=low!=high
    return dict(rows=len(y),unique_patterns=len(unique),conflicting_label_patterns=int(conflict.sum()),rows_in_conflicting_patterns=int(conflict[inverse].sum()))
