import io,unittest
import numpy as np,joblib
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from src.common import ROOT,read_json
from src.overlap import fingerprints
from rf_group_mask_v10.pipeline import MaskMIH,indices_from_names
from rf_masked_weights_v13.weights import pattern_weights,validate_file_weights,effective_bootstrap_weights
from rf_masked_weights_v13.methods import select,research_choice,RECALL_GUARDS

class WeightedTrial(unittest.TestCase):
    def test_effective_input_frequency_not_raw(self):
        idx=indices_from_names(read_json(ROOT/'results/multidevice_preparation_v1/feature_schema.json')['feature_names']);x=np.zeros((10,115),np.float32);x[:,idx[0]]=np.arange(10);x[-2:,80]=1
        raw=fingerprints(x,'<f4');effective=fingerprints(MaskMIH(idx).transform(x),'<f4');files=np.zeros(10,np.uint16);w,_=pattern_weights(effective,files);old,_=pattern_weights(raw,files)
        validate_file_weights(effective,files,w);self.assertEqual(len(np.unique(effective)),2);self.assertGreater(w[-1],w[0]);np.testing.assert_allclose(old,np.ones(10))
    def test_source_file_isolation(self):
        h=np.array([b'a']*99+[b'b',b'a',b'b'],dtype='V16');f=np.r_[np.zeros(100,int),np.ones(2,int)];w,_=pattern_weights(h,f);validate_file_weights(h,f,w)
        self.assertGreater(w[99],w[0]);np.testing.assert_allclose(w[-2:],1);self.assertAlmostEqual(w[:100].mean(),1)
    def test_clip_and_normalization(self):
        h=np.array([b'a']*100+[f'b{i:014d}'.encode() for i in range(1000)],dtype='V16');f=np.zeros(1100,int);w,_=pattern_weights(h,f);validate_file_weights(h,f,w);self.assertEqual(w[0],.25);self.assertAlmostEqual(w.mean(),1);self.assertLessEqual(w.max(),4)
    def test_pipeline_weight_routing_and_bootstrap_product(self):
        idx=indices_from_names(read_json(ROOT/'results/multidevice_preparation_v1/feature_schema.json')['feature_names']);rng=np.random.default_rng(44);x=rng.normal(size=(100,115)).astype(np.float32);before=x.copy();y=(x[:,50]>0).astype(np.uint8);w=np.linspace(.25,4,100)
        p=Pipeline([('mask',MaskMIH(idx)),('rf',RandomForestClassifier(n_estimators=6,random_state=44,class_weight='balanced_subsample',n_jobs=1))]).fit(x,y,rf__sample_weight=w)
        for tree in p.named_steps['rf'].estimators_:
            expected=effective_bootstrap_weights(tree,y,w).sum();self.assertAlmostEqual(tree.tree_.weighted_n_node_samples[0],expected,places=8);self.assertGreater(abs(expected-len(y)),10)
            self.assertEqual(tree.max_features_,10);self.assertFalse(np.isin(tree.tree_.feature,idx).any())
        np.testing.assert_array_equal(x,before);changed=x.copy();changed[:,idx]=9999;np.testing.assert_array_equal(p.predict_proba(x),p.predict_proba(changed));buf=io.BytesIO();joblib.dump(p,buf);buf.seek(0);np.testing.assert_array_equal(joblib.load(buf).predict_proba(x),p.predict_proba(x))
    def test_selection_ties_and_preservation(self):
        r=[q for q in read_json(ROOT/'results/rf_group_mask_v10/route_metrics.json') if q['arm']=='multiclass'];new=[dict(q,family='mask_weighted') for q in r if q['family']=='mask_mih'];d=select(r+new);self.assertEqual(d['research_comparison']['preferred_research_family'],'mask_mih');self.assertIsNone(d['selected_qualified_family'])
        with self.assertRaises(ValueError):select(r+new[:-1])
        s=dict(maximum_device_FPR=.06,maximum_block_FPR=.12,worst_common_target_recall=.6,common_macro_recall=.96);g={k:True for k in RECALL_GUARDS};t=s|{'worst_common_target_recall':.7};self.assertEqual(research_choice(s,t,g)['preferred_research_family'],'mask_weighted');g['class_recall']=False;self.assertEqual(research_choice(s,t,g)['preferred_research_family'],'mask_mih')

if __name__=='__main__':unittest.main()
