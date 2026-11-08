import unittest
import numpy as np
from src.diagnostics.benign_shift_v17.methods import transitions,tails,ks_direction,crossover,envelope,range_counts,spaced_positions,feature_contrast

class DiagnosticTests(unittest.TestCase):
    def test_partition_and_inclusive_cut(self):
        a=transitions(np.array([0,.5,.6,0]),np.array([.5,0,.5,0]),.5,.5)
        self.assertEqual({k:int(v.sum()) for k,v in a.items()},dict(added_FP=1,resolved_FP=1,persistent_FP=1,stable_TN=1))
    def test_delta_counts_identity(self):
        old=np.array([0,.5,.5,.8]);new=np.array([.7,.8,.9,0]);a=transitions(old,new,.5,.6)
        self.assertEqual(int(a['added_FP'].sum()-a['resolved_FP'].sum()),int((new>=.6).sum()-(old>=.5).sum()))
    def test_tails_include_all_ties(self):np.testing.assert_array_equal(tails(np.array([0,.5,.5,1]),np.array([0,.5,1,2])),[1,.75,.25,0])
    def test_ks_right_direction(self):
        a=ks_direction([0,0],[1,1]);self.assertEqual(a['target_right_shift_gap'],1);self.assertEqual(a['target_left_shift_gap'],0)
    def test_ks_equal(self):self.assertEqual(ks_direction([0,.5,1],[0,.5,1])['KS'],0)
    def test_crossover_order_average_is_exact(self):
        a=crossover(np.array([0,.6,.9]),np.array([.5,.8,1]),.5,.9);self.assertEqual(a['FP_change'],-1);self.assertEqual(a['average_order_score_component'],.5);self.assertEqual(a['average_order_cut_component'],-1.5)
    def test_masked_columns_do_not_enter_envelope_counts(self):
        env=envelope(np.array([[0,0],[1,1]],float));r=range_counts(np.array([[.5,1e9]]),env,[0]);self.assertEqual(r['outside_minmax'].tolist(),[0])
    def test_constant_feature_and_negative_log(self):
        env=envelope(np.array([[-2,0],[-2,0]],float));r=range_counts(np.array([[-3,1],[-2,0]]),env,[0,1]);self.assertEqual(r['outside_minmax'].tolist(),[2,0])
    def test_examples_reproducible_and_subset(self):
        mask=np.array([False,True]*50);a=spaced_positions(mask,12);np.testing.assert_array_equal(a,spaced_positions(mask,12));self.assertEqual(len(np.unique(a)),12);self.assertTrue(mask[a].all())
    def test_empty_examples(self):self.assertEqual(len(spaced_positions(np.zeros(10,bool))),0)
    def test_small_groups_not_ranked(self):
        x=np.zeros((10,2));self.assertEqual(feature_contrast(x,np.arange(10)<5,np.arange(10)>=5,envelope(x),[0,1],['a','b']),[])

if __name__=='__main__':unittest.main()
