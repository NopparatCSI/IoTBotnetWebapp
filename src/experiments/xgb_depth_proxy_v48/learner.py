import json
import numpy as np
from xgboost import Booster,DMatrix,train
from src.experiments.rf_xgb_v44_p1.contracts import Mask115,outputs,audit_outputs
from .common import arrsha

BASE_PARAMS=dict(objective='multi:softprob',num_class=11,tree_method='hist',device='cpu',learning_rate=.05,min_child_weight=1,gamma=0,
    subsample=1.,colsample_bytree=1.,reg_alpha=0.,reg_lambda=1.,max_bin=256,eval_metric='mlogloss',validate_parameters=True,seed=44,nthread=1)
def parameters(depth):
    if depth not in (3,6):raise ValueError('Only depth3/6')
    return dict(BASE_PARAMS,max_depth=depth)


def fit_model(x,y,w,params,rounds,expected_weight_sha,synthetic=False):
    if params!=parameters(params.get('max_depth')):raise ValueError('Only frozen47recipe, no parameter search')
    if params.get('max_depth') not in (3,6) or params.get('objective')!='multi:softprob' or params.get('num_class')!=11 or params.get('nthread')!=1 or params.get('seed')!=44 or params.get('tree_method')!='hist' or params.get('device')!='cpu':raise ValueError('Declared native recipe required')
    if any(k in params for k in ('early_stopping_rounds','eval_set','evals')):raise PermissionError('No earlystop/evaldata')
    if rounds!=300 and not synthetic:raise PermissionError('Realrecipe300rounds')
    if not isinstance(rounds,int) or rounds<1 or np.asarray(y).dtype.kind not in 'iu' or set(np.unique(y))!=set(range(11)):raise ValueError('Canonical11classes/positive rounds')
    if w.shape!=(len(y),) or w.dtype!=np.float64 or not np.isfinite(w).all() or np.any(w<=0) or arrsha(w)!=expected_weight_sha:raise ValueError('Frozen subsetweights changed')
    if not np.array_equal(w,w.astype(np.float32).astype(np.float64)):raise ValueError('Weights must preserve44float32canonicalvalues')
    before=arrsha(x);values=Mask115().transform(x);data=DMatrix(values,label=y,weight=w,nthread=1)
    np.testing.assert_array_equal(data.get_weight(),w.astype(np.float32));np.testing.assert_array_equal(data.get_label(),y.astype(np.float32))
    model=train(params,data,num_boost_round=rounds)
    if model.num_boosted_rounds()!=rounds or len(model.get_dump())!=rounds*11 or any(not 30<=int(key[1:])<115 for key in model.get_score()):raise ValueError('Round/mask invariant changed')
    if arrsha(x)!=before:raise ValueError('Fit mutatedinput')
    return model,dict(weights_sha256=arrsha(w),DMatrix_weight_parity=True,rounds=rounds,trees=len(model.get_dump()),native_config=json.loads(model.save_config()),input_sha256=before)


def predict(model,x):
    masked=Mask115().transform(x);p=model.predict(DMatrix(masked,nthread=1));again=model.predict(DMatrix(masked,nthread=1));np.testing.assert_array_equal(p,again)
    r=outputs(p,np.arange(11),'xgb');audit_outputs(p,np.arange(11),r)
    return r


def save_roundtrip(model,path,probe):
    before=predict(model,probe);model.save_model(path);copy=Booster();copy.load_model(path);copy.set_param({'nthread':1,'device':'cpu'});after=predict(copy,probe)
    for key in before:np.testing.assert_array_equal(before[key],after[key])
    changed=probe.copy();changed[:,:30]=123456
    for key,value in predict(copy,changed).items():np.testing.assert_array_equal(value,before[key])
    return copy
