import unittest
import numpy as np
from src.diagnostics.binary_new_fp_v31.methods import masks,matched,quantiles,rank_effect,locate,reference_guard
class DiagnosticInvariants(unittest.TestCase):
    def test_four_normal_states_and_lost_attack(self):
        r=masks(np.array([0,0,0,0,6]),np.array([.1,.8,.8,.1,.8]),np.array([.8,.8,.1,.1,.1]),.5,.5)
        for name,i in [('new_FP',0),('persistent_FP',1),('resolved_FP',2),('stable_TN',3),('lost_attack',4)]:self.assertEqual(np.flatnonzero(r[name]).tolist(),[i])
    def test_exact_cutoff_is_alert(self):
        r=masks(np.array([0]),np.array([.4]),np.array([.5]),.5,.5);self.assertTrue(r['new_FP'][0])
    def test_mismatched_scores_rejected(self):
        with self.assertRaises(ValueError):masks([0,0],[.1],[.1],.5,.5)
    def test_matched_blocks_and_seed_reproducible(self):
        b=np.repeat(np.arange(5),20);fp=np.tile([True]+[False]*19,5);tn=~fp;r=matched(fp,tn,b,1);np.testing.assert_array_equal(r,matched(fp,tn,b,1));self.assertFalse(np.any(r&fp));self.assertTrue(all(np.sum(r&(b==k))==1 for k in range(5)))
    def test_insufficient_matching_rejected(self):
        with self.assertRaises(ValueError):matched(np.ones(5,bool),np.zeros(5,bool),np.arange(5),0)
    def test_rank_effect_with_ties(self):
        self.assertEqual(rank_effect([2,2],[1,2]),.5);self.assertEqual(rank_effect([1,2],[2,2]),-.5);self.assertEqual(rank_effect([1,1],[1,1]),0)
    def test_float32_midpoint_quantile_uses_float64(self):
        a=np.array([16777216,16777218],np.float32);self.assertEqual(quantiles(a)['median'],16777217.)
    def test_nonfinite_quantile_rejected(self):
        with self.assertRaises(ValueError):quantiles([1,np.nan])
    def test_row_id_requires_file_id(self):
        f=dict(file_id=np.array([1,2]),row_index=np.array([7,7]));self.assertEqual(locate(f,2,7),1)
    def test_reference_overlap_or_role_rejected(self):
        roles=np.array([0,1,2]);reference_guard(np.array([2]),np.array([0]),roles,0)
        with self.assertRaises(ValueError):reference_guard(np.array([2]),np.array([2]),roles,2)
        with self.assertRaises(ValueError):reference_guard(np.array([2]),np.array([1]),roles,0)
if __name__=='__main__':unittest.main()
