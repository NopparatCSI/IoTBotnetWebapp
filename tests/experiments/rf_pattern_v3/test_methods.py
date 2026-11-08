import unittest,hashlib
import numpy as np
from rf_pattern_v3.methods import pattern_weights,selection_metrics,choose_model
from rf_pattern_v3.data import guard


def hashed(names):return np.array([hashlib.blake2b(str(n).encode(),digest_size=16).digest() for n in names],dtype='V16')


class RFPattern(unittest.TestCase):
    def test_weights_positive_bounded_and_group_sum(self):
        h=hashed([0]*1000+list(range(1,31))+[99]*5);f=np.r_[np.zeros(1030,dtype=int),np.ones(5,dtype=int)];w,s=pattern_weights(h,f)
        self.assertTrue(np.all((w>=.25)&(w<=4)));self.assertGreater(w[1000],w[0])
        for k in np.unique(f):self.assertAlmostEqual(float(w[f==k].sum()),float(np.sum(f==k)),9)
    def test_all_unique_and_all_identical(self):
        for h in (hashed(range(20)),hashed([1]*20)):
            w,s=pattern_weights(h,np.zeros(20));np.testing.assert_allclose(w,1,atol=1e-14)
    def test_train_frequency_group_separation(self):
        h=hashed([1]*10+[2]+[1,2]);f=np.r_[np.zeros(11),np.ones(2)];w,s=pattern_weights(h,f)
        self.assertAlmostEqual(w[-2],1);self.assertAlmostEqual(w[-1],1)
    def test_weight_permutation(self):
        h=hashed([1]*9+[2]+[3]*5);f=np.array([0]*10+[1]*5);w,_=pattern_weights(h,f);p=np.random.default_rng(42).permutation(15);v,_=pattern_weights(h[p],f[p]);np.testing.assert_allclose(v,w[p])
    def test_feature_role_and_freeze_guard(self):
        m={'entries':[dict(source_file='a/a.csv',role='validation_threshold')]}
        with self.assertRaises(PermissionError):guard(m,'a/a.csv','validation_threshold')
        guard(m,'a/a.csv','validation_threshold',True)
        m['entries'][0]['role']='test'
        with self.assertRaises(PermissionError):guard(m,'a/a.csv','test',True)
        with self.assertRaises(PermissionError):guard(m,'a/a.csv','train',True)
    def fixture(self):
        y=np.r_[np.zeros(100,dtype=np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),20)];scores=np.where(y==0,.5,.9);return y,scores,np.zeros(len(y),dtype=bool)
    def test_equal_models_fallback(self):
        y,s,m=self.fixture();v=selection_metrics(s,y,m);r=choose_model(v,v);self.assertEqual(r['selected_variant'],'baseline');self.assertFalse(r['threshold_devices_used'])
    def test_novel_gain_can_select_weighted(self):
        y,s,m=self.fixture();b=s.copy();b[y==1]=.4;w=s.copy();w[y==1]=.8
        r=choose_model(selection_metrics(b,y,m),selection_metrics(w,y,m));self.assertEqual(r['selected_variant'],'weighted')
    def test_novel_or_type_harm_rejected(self):
        y,s,m=self.fixture();b=selection_metrics(s,y,m,.99);w=s.copy();w[y==4]=.4;r=choose_model(b,selection_metrics(w,y,m,.98));self.assertEqual(r['selected_variant'],'baseline')
        v=selection_metrics(s,y,m,.9);r=choose_model(b,v);self.assertFalse(r['guards']['type_macro_f1'])
    def test_absent_novel_target_not_zero_recall(self):
        y,s,m=self.fixture();v=selection_metrics(s,y,np.ones(len(y),dtype=bool));self.assertIsNone(v['worst_target_recall']);self.assertEqual(choose_model(v,v)['selected_variant'],'baseline')
    def test_subgroup_support_must_match(self):
        y,s,m=self.fixture();b=selection_metrics(s,y,m);m[100]=True;w=selection_metrics(s,y,m)
        with self.assertRaises(ValueError):choose_model(b,w)


if __name__=='__main__':unittest.main()
