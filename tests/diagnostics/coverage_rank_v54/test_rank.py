import unittest
import numpy as np
from src.diagnostics.coverage_rank_v54 import methods as m

def cols(values):return np.tile(np.asarray(values,dtype=np.float64)[:,None],(1,85))
class RankTests(unittest.TestCase):
    def test_midrank_exact(self):
        x=cols([0,0,1,3]);f=m.fit_map(x,np.arange(4),'row_ecdf');u,flags=m.map_values(f,cols([-1,0,.5,1,2,3,4]));np.testing.assert_array_equal(u[:,0],[0,.25,.5,.625,.75,.875,1])
    def test_scalar_all_values(self):
        x=cols([0,0,1,3]);g=np.array([1,1,2,3]);q=cols([-2,0,.5,1,4])
        for v in m.VARIANTS:np.testing.assert_array_equal(m.map_values(m.fit_map(x,g,v),q)[0],m.map_ref(x,g,v,q))
    def test_constant_equal_midpoint(self):
        x=cols([5,5,5]);u,flags=m.map_values(m.fit_map(x,np.arange(3),'row_ecdf'),cols([4,5,6]));np.testing.assert_array_equal(u[:,0],[0,.5,1]);self.assertEqual(flags['novel_constant'][:,0].tolist(),[True,False,True])
    def test_out_of_range_counted(self):
        x=cols([0,1]);u,f=m.map_values(m.fit_map(x,np.arange(2),'row_ecdf'),cols([-1,2]));self.assertEqual(int(f['below'].sum()),85);self.assertEqual(int(f['above'].sum()),85)
    def test_rank_collision_explicit(self):
        x=cols([0,1]);u,f=m.map_values(m.fit_map(x,np.arange(2),'row_ecdf'),cols([2,1000]));np.testing.assert_array_equal(u[0],u[1]);self.assertTrue(f['above'].all())
    def test_ties_flag(self):
        x=cols([0,0,1]);u,f=m.map_values(m.fit_map(x,np.arange(3),'row_ecdf'),cols([0,1]));self.assertTrue(f['tied'][0].all());self.assertFalse(f['tied'][1].any())
    def test_row_group_sensitivity(self):
        x=cols([0,0,0,1]);g=np.array([7,7,7,9]);q=cols([0]);a=m.map_values(m.fit_map(x,g,'row_ecdf'),q)[0];b=m.map_values(m.fit_map(x,g,'group_ecdf'),q)[0];self.assertEqual(a[0,0],.375);self.assertEqual(b[0,0],.25)
    def test_group_order_fixed(self):
        x=cols([3,1,3]);g=np.array([9,2,9]);r=m.fit_map(x,g,'group_ecdf');self.assertEqual(r['fit_indices'].tolist(),[1,0])
    def test_group_inconsistency_denied(self):
        with self.assertRaises(ValueError):m.fit_map(cols([0,1]),np.array([7,7]),'group_ecdf')
    def test_missing_group_shape(self):
        with self.assertRaises(ValueError):m.fit_map(cols([0,1]),np.array([7]),'row_ecdf')
    def test_negative_group_denied(self):
        with self.assertRaises(ValueError):m.fit_map(cols([0,1]),np.array([-1,0]),'row_ecdf')
    def test_unknown_variant(self):
        with self.assertRaises(ValueError):m.fit_map(cols([0,1]),np.arange(2),'choose_best')
    def test_empty_fit_denied(self):
        with self.assertRaises(ValueError):m.fit_map(np.zeros((0,85)),np.zeros(0,int),'row_ecdf')
    def test_nan_fit_denied(self):
        with self.assertRaises(ValueError):m.fit_map(cols([0,np.nan]),np.arange(2),'row_ecdf')
    def test_nan_query_denied(self):
        x=cols([0,1])
        with self.assertRaises(ValueError):m.map_values(m.fit_map(x,np.arange(2),'row_ecdf'),cols([np.nan]))
    def test_bad_features(self):
        with self.assertRaises(ValueError):m.fit_map(np.ones((2,84)),np.arange(2),'row_ecdf')
    def test_near_zero_IQR_bounded(self):
        x=cols([0,1e-36,2e-36,3e-36]);q=cols([1e30]);u,f=m.map_values(m.fit_map(x,np.arange(4),'row_ecdf'),q);self.assertTrue(np.all(u==1));self.assertTrue(f['above'].all())
    def test_extreme_float32_finite(self):
        v=float(np.finfo(np.float32).max);x=cols([-v,0,v]);u,_=m.map_values(m.fit_map(x,np.arange(3),'row_ecdf'),x);self.assertTrue(np.isfinite(u).all())
    def test_positive_scale_invariance(self):
        x=cols([0,1e-36,2e-36]);q=cols([.5e-36,4e-36]);g=np.arange(3)
        np.testing.assert_array_equal(m.map_values(m.fit_map(x,g,'row_ecdf'),q)[0],m.map_values(m.fit_map(x*1e36,g,'row_ecdf'),q*1e36)[0])
    def test_affine_invariance(self):
        x=cols([-1,0,2,2]);q=cols([-.5,2,4]);g=np.arange(4)
        np.testing.assert_array_equal(m.map_values(m.fit_map(x,g,'row_ecdf'),q)[0],m.map_values(m.fit_map(2*x+3,g,'row_ecdf'),2*q+3)[0])
    def test_readonly_and_no_mutation(self):
        x=cols([0,1,2]);q=cols([.3,3]);a=x.copy();b=q.copy();x.flags.writeable=False;q.flags.writeable=False;m.map_values(m.fit_map(x,np.arange(3),'row_ecdf'),q);np.testing.assert_array_equal(x,a);np.testing.assert_array_equal(q,b)
    def test_empty_queries(self):
        x=cols([0,1]);u,flags=m.map_values(m.fit_map(x,np.arange(2),'row_ecdf'),np.zeros((0,85)));self.assertEqual(u.shape,(0,85))
    def test_constant_not_dropped(self):self.assertEqual(m.fit_map(cols([0,0]),np.arange(2),'row_ecdf')['sorted_values'].shape[1],85)
    def test_malformed_map_denied(self):
        x=cols([0,1]);f=m.fit_map(x,np.arange(2),'row_ecdf');f['sorted_values'][0,0]=2
        with self.assertRaises(ValueError):m.map_values(f,x)

class GeometryTests(unittest.TestCase):
    def test_postrun_byte_audit_isolated_from_value_guard(self):
        from src.diagnostics.coverage_rank_v54.run import postrun_byte_check,ROOT
        called=[]
        def runner(argv,**kwargs):called.append((argv,kwargs));return 0
        self.assertEqual(postrun_byte_check(runner),0);self.assertEqual(called[0][0][-1],'verify');self.assertEqual(called[0][1]['cwd'],ROOT);self.assertTrue(called[0][1]['check'])
    def test_RMS_bound(self):
        q=np.zeros(85);r=np.ones(85);v=m.contributions(q,r);self.assertAlmostEqual(v['rms'],1.);self.assertAlmostEqual(v['max_single_squared_contribution'],1/85)
    def test_one_feature_relative_share_can_be_one(self):
        q=np.zeros(85);r=np.zeros(85);r[0]=1;v=m.contributions(q,r);self.assertEqual(v['max_fraction_of_total'],1.);self.assertAlmostEqual(v['rms'],np.sqrt(1/85))
    def test_identical_rank_zero_no_fraction(self):
        r=m.contributions(np.zeros(85),np.zeros(85));self.assertEqual(r['rms'],0);self.assertIsNone(r['max_fraction_of_total'])
    def test_outside_unit_denied(self):
        with self.assertRaises(ValueError):m.contributions(np.zeros(85),np.full(85,2.))
    def test_nearest_leave_all_group_out(self):
        x=cols([0,0,.5,.6]);g=np.array([1,1,2,3]);d=np.zeros(4,int);r=m.bounded_nearest(x,x,g,g,d,d,True);self.assertEqual(r[0]['global_index'],2)
    def test_nearest_source_separate(self):
        x=cols([0,.5,.9]);q=cols([.8]);r=m.bounded_nearest(q,x,np.array([9]),np.arange(3),np.array([0]),np.array([0,1,1]),False)[0];self.assertEqual(r['global_index'],2);self.assertEqual(r['source_index'],0)
    def test_no_same_source_neighbor_denied(self):
        with self.assertRaises(ValueError):m.bounded_nearest(cols([0]),cols([1]),np.array([0]),np.array([1]),np.array([0]),np.array([1]),False)
    def test_rank_outside_range_denied(self):
        with self.assertRaises(ValueError):m.bounded_nearest(cols([2]),cols([0]),np.array([0]),np.array([1]),np.array([0]),np.array([0]),False)
    def test_nearest_independent_minima(self):
        x=cols([0,.3,.7,1]);g=np.arange(4);d=np.zeros(4,int);r=m.bounded_nearest(x,x,g,g,d,d,True)
        for i,v in enumerate(r):
            z=m.nearest_ref(x[i],x,g[i],g,d[i],d,True);self.assertAlmostEqual(v['source_distance'],z['source_distance'])
    def test_model_mask_ignored_for_geometry(self):
        x=np.ones((2,115),np.float32);f=dict(classes=np.zeros(2,np.uint8),devices=np.zeros(2,int));a=m.normal_features(f,x,[0]);x[:,:30]=12345;np.testing.assert_array_equal(a,m.normal_features(f,x,[0]))
    def test_attack_feature_denied(self):
        with self.assertRaises(PermissionError):m.normal_features(dict(classes=np.array([1]),devices=np.array([0])),np.ones((1,115),np.float32),[0])
    def test_foreign_source_denied(self):
        with self.assertRaises(PermissionError):m.normal_features(dict(classes=np.array([0]),devices=np.array([1])),np.ones((1,115),np.float32),[0])

if __name__=='__main__':unittest.main()
