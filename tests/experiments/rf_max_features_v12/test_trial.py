import io,unittest
from copy import deepcopy
import numpy as np,joblib
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from src.common import ROOT,read_json
from rf_group_mask_v10.pipeline import MaskMIH,indices_from_names
from rf_max_features_v12.methods import select,research_choice,RECALL_GUARDS

class Trial(unittest.TestCase):
    def test_only_RF_factor_and_persisted_mask(self):
        names=read_json(ROOT/'results/multidevice_preparation_v1/feature_schema.json')['feature_names'];idx=indices_from_names(names)
        rng=np.random.default_rng(44);x=rng.normal(size=(100,115)).astype(np.float32);raw=x.copy();y=(x[:,50]>0).astype(np.uint8)
        control=Pipeline([('mask',MaskMIH(idx)),('rf',RandomForestClassifier(n_estimators=6,random_state=44,max_features='sqrt',n_jobs=1))]);candidate=clone(control).set_params(rf__max_features=.30).fit(x,y)
        changed={k for k in control.named_steps['rf'].get_params() if control.named_steps['rf'].get_params()[k]!=candidate.named_steps['rf'].get_params()[k]};self.assertEqual(changed,{'max_features'})
        self.assertTrue(all(t.max_features_==34 for t in candidate.named_steps['rf'].estimators_));np.testing.assert_array_equal(x,raw)
        altered=x.copy();altered[:,idx]=9999;np.testing.assert_array_equal(candidate.predict_proba(x),candidate.predict_proba(altered))
        buf=io.BytesIO();joblib.dump(candidate,buf);buf.seek(0);np.testing.assert_array_equal(joblib.load(buf).predict_proba(x),candidate.predict_proba(x))
    def test_selector_identical_reference_and_no_tie_promotion(self):
        rr=[r for r in read_json(ROOT/'results/rf_group_mask_v10/route_metrics.json') if r['arm']=='multiclass'];new=[dict(r,family='mask_mf030') for r in rr if r['family']=='mask_mih'];d=select(rr+new)
        self.assertEqual(d['original_quality_assessments']['mask_mih'],d['original_quality_assessments']['mask_mf030']);self.assertIsNone(d['selected_qualified_family']);self.assertEqual(d['research_comparison']['preferred_research_family'],'mask_mih')
        with self.assertRaises(ValueError):select(rr+new[:-1])
    def test_preservation_blocks_regression(self):
        s=dict(maximum_device_FPR=.06,maximum_block_FPR=.12,worst_common_target_recall=.60,common_macro_recall=.96);g={k:True for k in RECALL_GUARDS};w=s|{'worst_common_target_recall':.70,'maximum_device_FPR':.05}
        self.assertEqual(research_choice(s,w,g)['preferred_research_family'],'mask_mf030')
        g['common_unmatched_recall']=False;self.assertEqual(research_choice(s,w,g)['preferred_research_family'],'mask_mih')
        g['common_unmatched_recall']=True;w['maximum_block_FPR']=.13;self.assertEqual(research_choice(s,w,g)['preferred_research_family'],'mask_mih')

if __name__=='__main__':unittest.main()
