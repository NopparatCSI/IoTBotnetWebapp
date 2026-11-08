import unittest
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from rf_group_mask_v10.pipeline import MaskMIH
from rf_masked_weights_v13.weights import effective_bootstrap_weights
from src.experiments.rf_benign_weight_v18.weights import benign_weights
from src.experiments.rf_benign_weight_v18.methods import combine_views

def view(prefer=True,preserve=True,admissible=True,qualified=True):
    return dict(preserves_10k_recall_and_type=preserve,comparison_to_current_2k=dict(research_comparison=dict(preferred_research_family='mask_benign2' if prefer else 'mask_mih',admissible_for_research_advancement=admissible),qualified_families=['mask_benign2'] if qualified else []))

class WeightTests(unittest.TestCase):
    def test_only_benign_doubles(self):np.testing.assert_array_equal(benign_weights(np.array([0,1,10,0],np.uint8)),[2,1,1,2])
    def test_does_not_modify_labels(self):
        y=np.array([0,2,5]);old=y.copy();w=benign_weights(y);np.testing.assert_array_equal(y,old);self.assertEqual(w.dtype,np.float64)
    def test_invalid_labels_rejected(self):
        for y in (np.array([],int),np.array([0.,1.]),np.array([-1,0]),np.array([11]),np.array([[0,1]])):
            with self.assertRaises(ValueError):benign_weights(y)
    def test_weight_route_bootstrap_product_and_mask_are_real(self):
        rng=np.random.default_rng(44);y=np.tile(np.arange(11,dtype=np.uint8),80);x=rng.normal(size=(len(y),115)).astype(np.float32);original=x.copy();w=benign_weights(y);before=w.copy();pipe=Pipeline([('mask',MaskMIH(tuple(range(30)))),('rf',RandomForestClassifier(n_estimators=3,max_depth=3,max_features='sqrt',class_weight='balanced_subsample',random_state=44,n_jobs=1))]);pipe.fit(x,y,rf__sample_weight=w)
        np.testing.assert_array_equal(x,original);np.testing.assert_array_equal(w,before)
        for tree in pipe.named_steps['rf'].estimators_:
            expected=effective_bootstrap_weights(tree,y,w);self.assertAlmostEqual(expected.sum(),tree.tree_.weighted_n_node_samples[0],places=7);root=tree.tree_.value[0,0];p=root/root.sum();np.testing.assert_allclose(p,np.r_[1/6,np.repeat(1/12,10)],rtol=1e-10,atol=1e-10);self.assertFalse(np.isin(tree.tree_.feature,np.arange(30)).any())
    def test_10k_recall_loss_blocks_research_advancement(self):
        v={k:view() for k in ('fixed_raw','joint_raw','joint_effective')};v['joint_effective']=view(preserve=False);r=combine_views(v);self.assertEqual(r['preferred_research_family'],'mask_mih');self.assertIsNone(r['selected_qualified_family'])
    def test_unsupported_joint_gain_blocks_advancement(self):
        v={k:view() for k in ('fixed_raw','joint_raw','joint_effective')};v['joint_raw']=view(admissible=False,qualified=False);r=combine_views(v);self.assertEqual(r['preferred_research_family'],'mask_mih')
    def test_supported_gain_can_be_research_only(self):
        r=combine_views({k:view(qualified=False) for k in ('fixed_raw','joint_raw','joint_effective')});self.assertEqual(r['preferred_research_family'],'mask_benign2');self.assertIsNone(r['selected_qualified_family']);self.assertFalse(r['deployable_selection'])
    def test_supported_qualified_gain(self):self.assertEqual(combine_views({k:view() for k in ('fixed_raw','joint_raw','joint_effective')})['selected_qualified_family'],'mask_benign2')

if __name__=='__main__':unittest.main()
