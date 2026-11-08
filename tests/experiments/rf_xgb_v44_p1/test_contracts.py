import copy,tempfile,unittest
from pathlib import Path
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from src.experiments.rf_xgb_v44_p1.native import NativeXGB11,shared_weights,native_params
from src.experiments.rf_xgb_v44_p1.contracts import Mask115,outputs,audit_outputs,authorize,xgb_params
from src.experiments.rf_xgb_v44.feasibility import weights
from src.experiments.rf_benign_density_coverage_v42.contracts import calibrate
from src.experiments.rf_benign_density_coverage_v42_p3.audit import calibration_audit


class Tests(unittest.TestCase):
    def probs(self):return np.full((2,11),1/11,dtype=np.float64)
    def test_ties_lowest_class_id(self):
        p=self.probs();r=outputs(p,np.arange(11),'rf_fixed');self.assertTrue(np.all(r['closed_set']==0));self.assertTrue(np.all(r['candidate_class']==1));audit_outputs(p,np.arange(11),r)
    def test_permuted_classes_aligned(self):
        p=self.probs();p[0]=0;p[0,3]=1;perm=np.arange(10,-1,-1)
        self.assertEqual(outputs(p[:,perm],perm,'rf_fixed')['closed_set'][0],3)
    def test_cast_before_subtraction(self):
        p=np.full((1,11),np.float32(1/11));r=outputs(p,np.arange(11),'xgb')
        self.assertEqual(r['scores'][0],1-float(p[0,0]));audit_outputs(p,np.arange(11),r)
    def test_invalid_probability_sums(self):self.assertRaises(ValueError,outputs,self.probs()*2,np.arange(11),'xgb')
    def test_nonfinite_probability(self):
        p=self.probs();p[0,0]=np.nan;self.assertRaises(ValueError,outputs,p,np.arange(11),'xgb')
    def test_negative_probability(self):
        p=self.probs();p[0,0]=-.1;self.assertRaises(ValueError,outputs,p,np.arange(11),'xgb')
    def test_missing_canonical_class_refused(self):self.assertRaises(ValueError,outputs,self.probs()[:,:10],np.arange(10),'xgb')
    def test_duplicate_class_refused(self):self.assertRaises(ValueError,outputs,self.probs(),np.zeros(11,dtype=int),'rf_fixed')
    def test_wrong_arm_refused(self):self.assertRaises(ValueError,outputs,self.probs(),np.arange(11),'binary')
    def test_independent_outputs_catches_corruption(self):
        p=self.probs();r=outputs(p,np.arange(11),'rf_fixed');r['scores'][0]=0;self.assertRaises(ValueError,audit_outputs,p,np.arange(11),r)
    def test_mask_preserves_input_active_columns(self):
        x=np.arange(230,dtype=np.float32).reshape(2,115);before=x.copy();z=Mask115().fit_transform(x)
        np.testing.assert_array_equal(x,before);self.assertTrue(np.all(z[:,:30]==0));np.testing.assert_array_equal(z[:,30:],x[:,30:])
    def test_nonfloat32_refused(self):self.assertRaises(ValueError,Mask115().transform,np.zeros((1,115),float))
    def test_wrong_feature_count_refused(self):self.assertRaises(ValueError,Mask115().transform,np.zeros((1,85),np.float32))
    def test_nan_features_refused(self):
        x=np.zeros((1,115),np.float32);x[0,40]=np.nan;self.assertRaises(ValueError,Mask115().transform,x)
    def test_eval_before_cuts_refused(self):self.assertRaises(PermissionError,authorize,'EVAL','held',dict(evaluation_devices=['held']))
    def test_held_in_FIT_refused(self):self.assertRaises(PermissionError,authorize,'FIT','held',dict(fit_devices=['source']))
    def test_unknown_role_refused(self):self.assertRaises(PermissionError,authorize,'TEST','held',{})
    def test_eval_after_all_cuts_allowed(self):authorize('EVAL','held',dict(evaluation_devices=['held']),True)
    def test_CAL_ties_nextafter_budget_and_audit(self):
        scores=np.tile(np.linspace(0,1,1000),20);blocks=np.repeat(np.arange(20),1000)
        cut,rows=calibrate(scores,blocks);self.assertTrue(cut>np.sort(scores[:1000])[-11]);calibration_audit(scores,blocks,cut,rows)
    def test_CAL_small_block_refused(self):self.assertRaises(ValueError,calibrate,np.zeros(20),np.arange(20))
    def test_recipe_has_no_eval_set_or_earlystop(self):
        p=xgb_params();self.assertEqual(p['n_estimators'],300);self.assertFalse(any(k in p for k in ['eval_set','early_stopping_rounds']))
    def test_real_estimators_synthetic_roundtrip_mask_and_weights(self):
        rng=np.random.default_rng(44);x=rng.normal(size=(220,115)).astype(np.float32);y=np.tile(np.arange(11),20);x[:,30]=y;w=shared_weights(y)
        base=Path(__file__).resolve().parent;t=tempfile.TemporaryDirectory(dir=base)
        try:
            for arm,model in [('rf_fixed',RandomForestClassifier(n_estimators=10,random_state=44,n_jobs=1,class_weight=None)),('xgb',NativeXGB11(n_estimators=10))]:
                pipe=Pipeline([('mask',Mask115()),('learner',model)]);pipe.fit(x,y,learner__sample_weight=w)
                p=pipe.predict_proba(x);r=outputs(p,model.classes_,arm);audit_outputs(p,model.classes_,r)
                changed=x.copy();changed[:,:30]=123456;np.testing.assert_array_equal(p,pipe.predict_proba(changed))
                dst=Path(t.name)/(arm+'.joblib');joblib.dump(pipe,dst);np.testing.assert_array_equal(p,joblib.load(dst).predict_proba(x))
                if arm=='xgb':
                    dst=Path(t.name)/'model.ubj';model.save_native(dst);new=NativeXGB11().load_native(dst)
                    np.testing.assert_array_equal(p,new.predict_proba(Mask115().transform(x)))
        finally:
            assert Path(t.name).resolve().is_relative_to(base);t.cleanup()

    def test_shared_weights_exact_float32_values(self):
        y=np.concatenate([np.full(i+1,i,dtype=np.int64) for i in range(11)]);w=shared_weights(y)
        np.testing.assert_array_equal(w,w.astype(np.float32).astype(np.float64));self.assertEqual(w.dtype,np.float64)
    def test_native_mapping_preserves_declared_recipe(self):
        p=native_params();self.assertEqual(p['seed'],44);self.assertEqual(p['nthread'],1);self.assertFalse('n_estimators' in p)


if __name__=='__main__':unittest.main()
