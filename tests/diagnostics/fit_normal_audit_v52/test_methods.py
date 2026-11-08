import unittest
import numpy as np
from src.diagnostics.fit_normal_audit_v52 import methods as m
from src.experiments.xgb_depth_proxy_v48.audit import compare

class FeatureTests(unittest.TestCase):
    def setUp(self):self.f=dict(classes=np.zeros(4,np.uint8),devices=np.array([0,0,1,1]));self.x=np.arange(4*115,dtype=np.float32).reshape(4,115)
    def test_normal_only_active85(self):r=m.normal_features(self.f,self.x,[0,1]);np.testing.assert_array_equal(r,self.x[:,30:]);self.assertEqual(r.dtype,np.float64)
    def test_attack_feature_denied(self):
        self.f['classes'][0]=4
        with self.assertRaises(PermissionError):m.normal_features(self.f,self.x,[0,1])
    def test_heldsource_denied(self):
        with self.assertRaises(PermissionError):m.normal_features(self.f,self.x,[0])
    def test_dtype_denied(self):
        with self.assertRaises(ValueError):m.normal_features(self.f,self.x.astype(float),[0,1])
    def test_shape_denied(self):
        with self.assertRaises(ValueError):m.normal_features(self.f,self.x[:,:114],[0,1])
    def test_nan_denied(self):
        self.x[0,30]=np.nan
        with self.assertRaises(ValueError):m.normal_features(self.f,self.x,[0,1])
    def test_maskedcolumns_ignored(self):
        before=m.normal_features(self.f,self.x,[0,1]);self.x[:,:30]=123;np.testing.assert_array_equal(before,m.normal_features(self.f,self.x,[0,1]))
    def test_zero_IQR_scale_one(self):
        med,scale,iqr=m.transform(np.ones((10,85)));np.testing.assert_array_equal(scale,np.ones(85));self.assertTrue(np.all(iqr==0))
    def test_known_median_iqr(self):
        med,scale,iqr=m.transform(np.tile(np.arange(5)[:,None],(1,85)));self.assertEqual(med[0],2);self.assertEqual(scale[0],2)
    def test_transform_input_unchanged(self):
        x=np.ones((10,85));copy=x.copy();m.transform(x);np.testing.assert_array_equal(x,copy)
    def test_bad_dimension(self):
        with self.assertRaises(ValueError):m.transform(np.zeros((2,84)))
    def test_empty_reference(self):
        with self.assertRaises(ValueError):m.transform(np.zeros((0,85)))

class NeighborTests(unittest.TestCase):
    def base(self):return np.array([[0.,0.],[1.,0.],[4.,0.],[5.,0.]]),np.array([10,11,12,13]),np.array([0,0,1,1])
    def test_LOO_excludes_same_group(self):
        x,g,d=self.base();r=m.nearest(x,x,g,g,d,d,True);self.assertEqual(r[0]['global_index'],1);self.assertEqual(r[2]['source_index'],3)
    def test_excludes_all_group_duplicates(self):
        x,g,d=self.base();x[1]=x[0];g[1]=g[0]
        with self.assertRaises(ValueError):m.nearest(x,x,g,g,d,d,True)
    def test_global_source_separate(self):
        x,g,d=self.base();r=m.nearest(np.array([[3.9,0.]]),x,np.array([99]),g,np.array([0]),d)[0];self.assertEqual(r['global_index'],2);self.assertEqual(r['source_index'],1)
    def test_independent_reference(self):
        x,g,d=self.base();r=m.nearest(x,x,g,g,d,d,True)
        for i,v in enumerate(r):compare(v,m.nearest_ref(x[i],x,g[i],g,d[i],d,True))
    def test_high_dynamic_range_stable(self):
        x=np.array([[1e15,0.],[1e15+1,0.],[1e15+2,0.]]);g=np.arange(3);d=np.zeros(3);r=m.nearest(x,x,g,g,d,d,True);self.assertAlmostEqual(r[0]['global_distance'],np.sqrt(.5))
    def test_exact_tie_first(self):
        x=np.array([[-1.,0.],[1.,0.]]);r=m.nearest(np.zeros((1,2)),x,np.array([9]),np.arange(2),np.array([0]),np.zeros(2))[0];self.assertEqual(r['global_index'],0)
    def test_rms_not_sum(self):
        x=np.ones((2,85));q=np.zeros((1,85));r=m.nearest(q,x,np.array([9]),np.arange(2),np.array([0]),np.zeros(2))[0];self.assertEqual(r['global_distance'],1.)
    def test_reference_empty_denied(self):
        with self.assertRaises(ValueError):m.nearest(np.zeros((1,2)),np.zeros((0,2)),np.array([1]),np.array([]),np.array([0]),np.array([]))
    def test_missing_source_denied(self):
        with self.assertRaises(ValueError):m.nearest(np.zeros((1,2)),np.zeros((2,2)),np.array([3]),np.arange(2),np.array([1]),np.zeros(2))

class WeightTests(unittest.TestCase):
    def test_scalar_mass_parity(self):y=np.array([0,0,4,5]);g=np.array([1,2,7,7]);w=np.array([1.,2.,3.,4.]);compare(m.mass(y,g,w),m.mass_ref(y,g,w))
    def test_mixed_labels_preserved(self):
        r=m.mass(np.array([4,5]),np.array([7,7]),np.ones(2));self.assertEqual(r['4']['groups'],1);self.assertEqual(r['5']['groups'],1)
    def test_zero_absent_class(self):r=m.mass(np.zeros(2,int),np.arange(2),np.ones(2));self.assertEqual(r['4']['weight_mass'],0.)
    def test_negative_weight_denied(self):
        with self.assertRaises(ValueError):m.mass(np.zeros(2,int),np.arange(2),np.array([1.,-1.]))
    def test_float32_weight_denied(self):
        with self.assertRaises(ValueError):m.mass(np.zeros(2,int),np.arange(2),np.ones(2,np.float32))
    def test_subset_mass_not_reweighted(self):
        y=np.array([0,0,1,1]);w=np.array([2.,2.,1.,1.]);at=np.array([0,2,3]);r=m.mass(y[at],at,w[at]);self.assertEqual(r['0']['weight_mass'],2);self.assertEqual(r['1']['weight_mass'],2)

if __name__=='__main__':unittest.main()
