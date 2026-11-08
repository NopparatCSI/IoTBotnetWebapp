import numpy as np
from sklearn.base import BaseEstimator,TransformerMixin


class Mask115(TransformerMixin,BaseEstimator):
    def fit(self,x,y=None):self.transform(x);return self
    def transform(self,x):
        x=np.asarray(x)
        if x.ndim!=2 or x.shape[1]!=115 or x.dtype!=np.float32 or not np.isfinite(x).all():raise ValueError('115 finite float32 features required')
        result=x.copy();result[:,:30]=0;return result


def outputs(p,classes,arm):
    p=np.asarray(p);classes=np.asarray(classes)
    if arm not in ('rf_fixed','xgb'):raise ValueError('Unknown arm')
    if p.ndim!=2 or p.shape[1]!=11 or len(p)==0 or classes.shape!=(11,) or classes.dtype.kind not in 'iu' or set(classes.tolist())!=set(range(11)):
        raise ValueError('All eleven aligned canonical probabilities required')
    if p.dtype.kind!='f' or not np.isfinite(p).all() or np.any(p<0) or np.any(p>1):raise ValueError('Invalid probabilities')
    tol=2e-6 if arm=='xgb' else 1e-10
    q=p.astype(np.float64)[:,np.argsort(classes)]
    if not np.allclose(q.sum(1),1,rtol=0,atol=tol):raise ValueError('Probability sums invalid')
    # Cast first; retain native float32 probabilities without renormalization.
    attack=q[:,1:];candidate=(1+np.argmax(attack,axis=1)).astype(np.uint8)
    ranked=np.partition(attack,-2,axis=1)[:,-2:]
    return dict(scores=1.-q[:,0],closed_set=np.argmax(q,axis=1).astype(np.uint8),candidate_class=candidate,
        candidate_score=q[np.arange(len(q)),candidate],class_margin=ranked[:,1]-ranked[:,0])


def audit_outputs(p,classes,result):
    order=[list(classes).index(i) for i in range(11)]
    for i,row in enumerate(p):
        q=[float(row[j]) for j in order];best=max(range(11),key=lambda j:q[j]);attack=max(range(1,11),key=lambda j:q[j])
        top=sorted(q[1:],reverse=True)
        for key,value in dict(scores=1.-q[0],closed_set=best,candidate_class=attack,candidate_score=q[attack],class_margin=top[0]-top[1]).items():
            if result[key][i]!=value:raise ValueError('Independent output mismatch: '+key)
    return True


def authorize(role,device,fold,cuts_ready=False):
    if role=='FIT':allowed=fold['fit_devices']
    elif role=='CAL':allowed=fold['calibration_devices']
    elif role=='EVAL':
        if not cuts_ready:raise PermissionError('All six model-specific CAL cuts must freeze before EVAL')
        allowed=fold['evaluation_devices']
    else:raise PermissionError('Unknown role')
    if device not in allowed:raise PermissionError('Device not authorized for this role')


def xgb_params():
    return dict(objective='multi:softprob',num_class=11,tree_method='hist',device='cpu',n_estimators=300,max_depth=6,
        learning_rate=.05,min_child_weight=1,gamma=0,subsample=1.,colsample_bytree=1.,reg_alpha=0.,reg_lambda=1.,max_bin=256,
        random_state=44,n_jobs=1,eval_metric='mlogloss',validate_parameters=True)
