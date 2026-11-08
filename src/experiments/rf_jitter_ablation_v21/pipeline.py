import numpy as np
from sklearn.base import BaseEstimator,TransformerMixin

class MaskMIHPlusJitter(TransformerMixin,BaseEstimator):
    """Persisted mask of the original30 MI_dir/H columns plus index78 only."""
    def __init__(self,indices=()):self.indices=indices
    def _validate(self,x):
        if np.ndim(x)!=2 or np.shape(x)[1]!=115:raise ValueError('Ordered115 input columns required')
        if len(self.indices)!=31 or len(set(self.indices))!=31 or 78 not in self.indices or min(self.indices)<0 or max(self.indices)>=115:raise ValueError('31 distinct mask indices including78 required')
        if not np.isfinite(x).all():raise ValueError('Finite inputs required')
    def fit(self,x,y=None):self._validate(x);self.n_features_in_=115;return self
    def transform(self,x):
        self._validate(x);out=np.array(x,dtype=np.float32,copy=True);out[:,self.indices]=0;return out
