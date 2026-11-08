import io,unittest
from copy import deepcopy
from pathlib import Path
import numpy as np,joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from src.common import ROOT,read_json
from rf_group_mask_v10.pipeline import MaskMIH,indices_from_names,collision_summary
from rf_group_mask_v10.methods import select
from rf_rotation_v6.methods import select as original_select
from rf_inner_device_v4.methods import calibration_cutoff

class MaskTests(unittest.TestCase):
    def setUp(self):self.names=read_json(ROOT/'results/multidevice_preparation_v1/feature_schema.json')['feature_names'];self.idx=indices_from_names(self.names)
    def test_exact_groups_copy_and_constant(self):
        rng=np.random.default_rng(44);x=rng.normal(size=(40,115)).astype(np.float32);original=x.copy();m=MaskMIH(self.idx);z=m.fit_transform(x)
        np.testing.assert_array_equal(x,original);np.testing.assert_array_equal(z[:,self.idx],np.zeros((40,30)))
        kept=[i for i in range(115) if i not in self.idx];np.testing.assert_array_equal(z[:,kept],x[:,kept]);self.assertEqual(len(kept),85)
        self.assertTrue(all(self.names[i].startswith(('MI_dir_','H_')) for i in self.idx))
    def test_persisted_mask_invariance(self):
        rng=np.random.default_rng(1);x=rng.normal(size=(50,115)).astype(np.float32);y=(x[:,50]>0).astype(np.uint8)
        m=Pipeline([('mask',MaskMIH(self.idx)),('rf',RandomForestClassifier(n_estimators=5,random_state=44,n_jobs=1))]).fit(x,y)
        changed=x.copy();changed[:,self.idx]=10000
        np.testing.assert_array_equal(m.predict_proba(x),m.predict_proba(changed))
        stream=io.BytesIO();joblib.dump(m,stream);stream.seek(0);restored=joblib.load(stream);np.testing.assert_array_equal(restored.predict_proba(x),m.predict_proba(x))
        used=np.concatenate([tr.tree_.feature for tr in m.named_steps['rf'].estimators_]);self.assertFalse(np.isin(used,self.idx).any())
    def test_invalid_width_and_mask_rejected(self):
        with self.assertRaises(ValueError):MaskMIH(self.idx).fit_transform(np.ones((3,85)))
        with self.assertRaises(ValueError):MaskMIH((0,)).fit_transform(np.ones((3,115)))
    def test_label_collisions(self):
        a=collision_summary(np.array([b'a',b'a',b'b'],dtype='V1'),np.array([0,1,1],np.uint8));self.assertEqual(a['conflicting_label_patterns'],1);self.assertEqual(a['rows_in_conflicting_patterns'],2)
    def test_identical_quality_gates_and_no_fallback(self):
        old=[r for r in read_json(ROOT/'results/rf_rotation_v6/route_metrics.json') if r['arm']=='binary' and r['family']=='baseline'];records=old+[dict(r,family='mask_mih') for r in old]
        actual=select(records);expected=original_select(old+[dict(r,family='weighted') for r in old]);self.assertEqual(actual['candidates']['baseline'],expected['candidates']['baseline']);self.assertEqual(actual['candidates']['mask_mih'],expected['candidates']['weighted']);self.assertIsNone(actual['selected_family'])
        with self.assertRaises(ValueError):select(records[:-1])
    def test_tie_cutoff_and_budget(self):
        x=np.ones(5000);blocks=np.repeat(np.arange(5),1000);t,g=calibration_cutoff(x,blocks);self.assertGreater(t,1);self.assertTrue(all(r['FP']==0 for r in g))

if __name__=='__main__':unittest.main()
