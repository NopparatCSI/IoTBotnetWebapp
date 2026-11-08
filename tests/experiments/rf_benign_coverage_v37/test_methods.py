import unittest
import numpy as np
from src.experiments.rf_benign_coverage_v37.methods import geometry,farthest_order,combine


class CoverageTests(unittest.TestCase):
    def test_distinct_pattern_representatives(self):
        g,at,z=geometry(np.array([[0.,2],[0,2],[9,2],[3,2]]),np.array([2,2,7,4]),np.array([0,1]))
        np.testing.assert_array_equal(g,[2,4,7]);np.testing.assert_array_equal(at,[0,3,2]);self.assertEqual(z.shape,(3,2))
    def test_geometry_ignores_masked_columns(self):
        x=np.array([[1.,10],[2,20],[3,30]]);g=np.arange(3);a=geometry(x,g,np.array([0]))[2];x[:,1]=999
        np.testing.assert_array_equal(a,geometry(x,g,np.array([0]))[2])
    def test_geometry_is_monotone_scale_invariant(self):
        x=np.array([[1.,2],[1,3],[4,8],[5,9]]);g=np.arange(4)
        np.testing.assert_array_equal(geometry(x,g,np.arange(2))[2],geometry(x*100+5,g,np.arange(2))[2])
    def test_rare_far_pattern_selected(self):
        z=np.array([[.5,.5],[.51,.5],[1.,1.],[.49,.5]])
        np.testing.assert_array_equal(farthest_order(z,2),[0,2])
    def test_prefix_order_and_repeatability(self):
        z=np.random.default_rng(44).random((50,4));a=farthest_order(z,20)
        np.testing.assert_array_equal(a[:10],farthest_order(z,10));self.assertEqual(len(set(a)),20)
    def test_ties_never_duplicate_rows(self):
        np.testing.assert_array_equal(farthest_order(np.ones((5,3))*.5,5),np.arange(5))
    def test_row_order_invariance_when_group_ids_stable(self):
        x=np.array([[1.,2],[2,3],[8,9]]);g=np.array([20,10,30]);perm=np.array([2,0,1])
        a=geometry(x,g,np.arange(2));b=geometry(x[perm],g[perm],np.arange(2))
        np.testing.assert_array_equal(a[0][farthest_order(a[2],2)],b[0][farthest_order(b[2],2)])
    def test_invalid_geometry_quota_rejected(self):
        for z,n in [(np.zeros((0,2)),1),(np.ones((3,2)),4),(np.array([[np.nan,1]]),1),(np.ones((3,2)),0)]:
            with self.assertRaises(ValueError):farthest_order(z,n)
    def test_all_three_comparisons_required(self):
        for name in ('primary','anchor','practical'):
            a={n:dict(passed=n!=name) for n in ('primary','anchor','practical')}
            self.assertFalse(combine(a)['candidate_eligible_for_multiseed_validation'])
        self.assertTrue(combine({n:dict(passed=True) for n in ('primary','anchor','practical')})['candidate_eligible_for_multiseed_validation'])


if __name__=='__main__':unittest.main()
