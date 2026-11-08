import unittest
import numpy as np
from src.diagnostics.source_diversity_v35.methods import partition,matched_controls,attack_control,loss_attribution


class DiagnosticTests(unittest.TestCase):
    def test_lost_and_recovered_are_not_net_fn(self):
        p=partition(np.ones(4,int),np.array([1,1,1,0.]),np.array([0,0,0,1.]),.5,.5)
        self.assertEqual(int(p['lost_attack'].sum()),3);self.assertEqual(int(p['recovered_attack'].sum()),1)
    def test_cut_tie_uses_greater_equal(self):
        p=partition(np.array([0,1]),np.array([.5,.5]),np.array([.5,.5]),.5,.5)
        self.assertEqual(p['FP'].tolist(),[True,False]);self.assertTrue(p['retained_TP'][1])
    def test_normal_partition(self):
        p=partition(np.zeros(4,int),np.array([0,1,0,1]),np.array([0,0,1,1]),.5,.5)
        np.testing.assert_array_equal(sum(p[n].astype(int) for n in ('stable_TN','new_FP','persistent_FP','resolved_FP')),np.ones(4,int))
    def test_matched_control_block_counts_and_repeatability(self):
        blocks=np.repeat(np.arange(5),20);fp=np.tile(np.r_[np.ones(2,bool),np.zeros(18,bool)],5);tn=~fp
        a=matched_controls(fp,tn,blocks);np.testing.assert_array_equal(a,matched_controls(fp,tn,blocks))
        self.assertFalse(np.any(a&fp));self.assertEqual([int(np.sum(a&(blocks==b))) for b in range(5)],[2]*5)
    def test_insufficient_block_controls_fail(self):
        with self.assertRaises(ValueError):matched_controls(np.ones(5,bool),np.zeros(5,bool),np.arange(5))
    def test_attack_controls_same_class_and_block(self):
        f=dict(classes=np.array([2,2,2,3]),row_index=np.array([10,12,8,11]),blocks=np.array([0,1,0,0]))
        p,same=attack_control(f,0,np.array([False,True,True,True]),set());self.assertEqual(p,2);self.assertTrue(same)
    def test_counterfactual_separates_score_and_cut(self):
        self.assertEqual(loss_attribution(.3,.5,.6),'score_below_original_cut')
        self.assertEqual(loss_attribution(.55,.5,.6),'alert_at_original_cut_but_missed_at_new_cut')
        with self.assertRaises(ValueError):loss_attribution(.6,.5,.6)


if __name__=='__main__':unittest.main()
