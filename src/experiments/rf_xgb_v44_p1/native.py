import numpy as np
from sklearn.base import BaseEstimator,ClassifierMixin
from xgboost import Booster,DMatrix,train
from .contracts import xgb_params
from src.experiments.rf_xgb_v44.feasibility import weights


def shared_weights(y):
    canonical=weights(y).astype(np.float32)
    return canonical.astype(np.float64)


def native_params():
    p=xgb_params();p.pop('n_estimators');p['seed']=p.pop('random_state');p['nthread']=p.pop('n_jobs')
    return p


class NativeXGB11(ClassifierMixin,BaseEstimator):
    def __init__(self,n_estimators=300):self.n_estimators=n_estimators
    def fit(self,x,y,sample_weight):
        if set(np.unique(y))!=set(range(11)):raise ValueError('All 11 classes required')
        expected=shared_weights(y)
        if not np.array_equal(sample_weight,expected):raise ValueError('Canonical shared weights required')
        data=DMatrix(x,label=y,weight=sample_weight,nthread=1)
        np.testing.assert_array_equal(data.get_weight(),expected.astype(np.float32))
        self.weight_parity_verified_=True
        self.booster_=train(native_params(),data,num_boost_round=self.n_estimators)
        self.classes_=np.arange(11);self.n_features_in_=x.shape[1];return self
    def predict_proba(self,x):
        if x.shape[1]!=self.n_features_in_:raise ValueError('Feature width changed')
        return self.booster_.predict(DMatrix(x,nthread=1))
    def save_native(self,path):self.booster_.save_model(path)
    def load_native(self,path):
        self.booster_=Booster();self.booster_.load_model(path);self.booster_.set_param({'nthread':1,'device':'cpu'})
        self.classes_=np.arange(11);self.n_features_in_=self.booster_.num_features();return self
