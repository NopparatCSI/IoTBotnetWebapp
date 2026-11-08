import unittest
import numpy as np
from scipy.spatial.distance import cdist
from src.diagnostics.feature_coverage_v20.methods import percentile_basis,percentile_transform,nearest,envelope,outside,spaced,feature_profile

class FeatureCoverageTests(unittest.TestCase):
    def test_midrank_ties_and_outside_values(self):
        train=np.array([[0.],[0.],[1.],[3.]]);basis=percentile_basis(train,[0]);q=np.array([[-1.],[0.],[.5],[1.],[4.]])
        np.testing.assert_array_equal(percentile_transform(q,[0],basis).ravel(),[0,.25,.5,.625,1])
    def test_tiny_feature_range_cannot_explode(self):
        x=np.array([[0,0],[1e-15,1],[2e-15,2]],float);q=np.array([[1e9,1e9]])
        np.testing.assert_array_equal(percentile_transform(q,[0,1],percentile_basis(x,[0,1])),[[1,1]])
    def test_basis_is_unchanged_by_target(self):
        x=np.arange(12.).reshape(6,2);b=percentile_basis(x,[0,1]);old=[v.copy() for v in b];percentile_transform(np.ones((2,2))*1e6,[0,1],b)
        for a,c in zip(b,old):np.testing.assert_array_equal(a,c)
    def test_nearest_matches_independent_distance_matrix(self):
        rng=np.random.default_rng(44);r=rng.random((31,5),dtype=np.float32);q=rng.random((9,5),dtype=np.float32);idx,d=nearest(q,r);matrix=cdist(q,r)/np.sqrt(5)
        np.testing.assert_array_equal(idx,np.argmin(matrix,axis=1));np.testing.assert_allclose(d,np.min(matrix,axis=1),rtol=2e-5,atol=1e-7)
    def test_more_reference_rows_cannot_increase_minimum_distance(self):
        q=np.array([[.1,.8]],np.float32);ref=np.array([[0,0],[1,1],[.1,.8]],np.float32)
        self.assertLessEqual(nearest(q,ref)[1][0],nearest(q,ref[:2])[1][0])
    def test_marginal_range_does_not_prove_joint_coverage(self):
        x=np.array([[0,0],[1,1]],float);q=np.array([[0,1]],float);env=envelope(x,[0,1]);self.assertEqual(outside(q,[0,1],env)['minmax'][0],0);self.assertGreater(nearest(q,x)[1][0],0)
    def test_deterministic_spread_and_empty_groups(self):
        np.testing.assert_array_equal(spaced(np.ones(10,bool),3),[0,4,9]);self.assertEqual(len(spaced(np.zeros(4,bool))),0)
    def test_profiles_flag_small_groups(self):
        x=np.array([[0.],[1.],[2.],[3.]]);q=feature_profile(x[:1],x[1:],x,x,[0],['x'],percentile_basis(x,[0]))[0];self.assertTrue(q['small_group']);self.assertTrue(q['association_only']);self.assertLessEqual(q['univariate_abs_rank_biserial'],1)

if __name__=='__main__':unittest.main()
