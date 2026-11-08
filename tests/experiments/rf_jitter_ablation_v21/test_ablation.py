import io,unittest
import numpy as np,joblib
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from src.overlap import fingerprints
from rf_group_mask_v10.pipeline import indices_from_names
from src.common import read_json
from src.experiments.rf_jitter_ablation_v21.pipeline import MaskMIHPlusJitter
from src.experiments.rf_jitter_ablation_v21.common import BASE
from src.experiments.rf_jitter_ablation_v21.methods import combine_views

NAMES=read_json(BASE/'feature_schema.json')['feature_names'];INDICES=tuple(sorted((*indices_from_names(NAMES),78)))
def view(supported=True,preserve=True,qualified=True):return dict(preserves_10k_recall_and_type=preserve,comparison_to_current_2k=dict(research_comparison=dict(admissible_for_research_advancement=supported,preferred_research_family='mask_jit_mean'),qualified_families=['mask_jit_mean'] if qualified else []))

class AblationTests(unittest.TestCase):
    def test_correct_schema_and_exactly_one_extra_feature(self):self.assertEqual(NAMES[78],'HH_jit_L0.01_mean');self.assertEqual(len(INDICES),31);self.assertEqual(len(set(INDICES)-set(indices_from_names(NAMES))),1)
    def test_mask_does_not_mutate_or_change_other_columns(self):
        x=np.arange(230,dtype=np.float32).reshape(2,115);old=x.copy();y=MaskMIHPlusJitter(INDICES).fit_transform(x);np.testing.assert_array_equal(x,old);np.testing.assert_array_equal(y[:,INDICES],0);active=[i for i in range(115) if i not in INDICES];np.testing.assert_array_equal(y[:,active],x[:,active])
    def test_invalid_mask_and_schema_rejected(self):
        for idx,x in [(INDICES[:-1],np.zeros((1,115))),((0,)*31,np.zeros((1,115))),(INDICES,np.zeros((1,114))),(INDICES,np.full((1,115),np.nan))]:
            with self.assertRaises(ValueError):MaskMIHPlusJitter(idx).fit_transform(x)
    def test_actual_pipeline_roundtrip_and_balanced_root(self):
        rng=np.random.default_rng(44);x=rng.normal(size=(1100,115)).astype(np.float32);y=np.tile(np.arange(11),100);original=x.copy();p=Pipeline([('mask',MaskMIHPlusJitter(INDICES)),('rf',RandomForestClassifier(n_estimators=3,max_depth=5,max_features='sqrt',class_weight='balanced_subsample',random_state=44,n_jobs=1))]);p.fit(x,y);changed=x.copy();changed[:,INDICES]=123456;np.testing.assert_array_equal(p.predict_proba(x),p.predict_proba(changed));np.testing.assert_array_equal(x,original)
        for tree in p['rf'].estimators_:self.assertFalse(np.isin(tree.tree_.feature,INDICES).any());v=tree.tree_.value[0,0];np.testing.assert_allclose(v/v.sum(),np.repeat(1/11,11),atol=1e-10);self.assertEqual(tree.max_features_,10)
        stream=io.BytesIO();joblib.dump(p,stream);stream.seek(0);np.testing.assert_array_equal(joblib.load(stream).predict_proba(x),p.predict_proba(x))
    def test_projection_can_collapse85_novelty(self):
        a=np.zeros((2,115),np.float32);a[1,78]=10;old=a.copy();old[:,indices_from_names(NAMES)]=0;self.assertNotEqual(fingerprints(old,'<f4')[0],fingerprints(old,'<f4')[1]);h=fingerprints(MaskMIHPlusJitter(INDICES).transform(a),'<f4');self.assertEqual(h[0],h[1])
    def test_missing_new_novel_support_prevents_advancement(self):
        v={k:view() for k in ('fixed_raw','joint_raw','joint_effective84')};v['joint_effective84']=view(supported=False,qualified=False);r=combine_views(v);self.assertEqual(r['preferred_research_family'],'mask_mih');self.assertIsNone(r['selected_qualified_family'])
    def test_10k_recall_loss_prevents_advancement(self):
        v={k:view() for k in ('fixed_raw','joint_raw','joint_effective84')};v['joint_raw']=view(preserve=False);self.assertIsNone(combine_views(v)['selected_qualified_family'])
    def test_supported_research_only_and_qualified(self):
        v={k:view(qualified=False) for k in ('fixed_raw','joint_raw','joint_effective84')};r=combine_views(v);self.assertEqual(r['preferred_research_family'],'mask_jit_mean');self.assertIsNone(r['selected_qualified_family']);v={k:view() for k in v};self.assertEqual(combine_views(v)['selected_qualified_family'],'mask_jit_mean')

if __name__=='__main__':unittest.main()
