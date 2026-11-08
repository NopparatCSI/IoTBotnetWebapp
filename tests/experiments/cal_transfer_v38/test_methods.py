import unittest
import numpy as np
from src.diagnostics.cal_transfer_v38.methods import counts,decomposition,cal_blocks,score_quantiles


class TransferTests(unittest.TestCase):
    def test_decomposition_is_additive_for_lower_cut(self):
        d=decomposition(np.array([0,0,1,1]),np.array([.3,.8,.7,.2]),np.array([.4,.6,.5,.3]),.6,.4)
        for m in ('FP','FN'):self.assertEqual(d['score_component_'+m]+d['cut_component_'+m],d['total_'+m+'_delta'])
    def test_decomposition_is_additive_for_higher_cut(self):
        d=decomposition(np.array([0,1]),np.array([.6,.6]),np.array([.7,.7]),.5,.8)
        self.assertEqual(d['cut_component_FP'],-1);self.assertEqual(d['cut_component_FN'],1)
    def test_equal_cut_has_no_cut_component(self):
        d=decomposition(np.array([0,1]),np.array([.3,.6]),np.array([.2,.8]),.5,.5)
        self.assertEqual(d['cut_component_FP'],0);self.assertEqual(d['cut_component_FN'],0)
    def test_ties_use_greater_equal(self):self.assertEqual(counts(np.array([0,1]),np.array([.5,.5]),.5)['FP'],1)
    def test_source_block_integer_budget_and_nextafter(self):
        s=np.tile(np.linspace(0,1,1000),5);b=np.repeat(np.arange(5),1000)
        rr=cal_blocks(s,np.zeros(5000,int),b,'CAL')
        for r in rr:self.assertEqual(r['budget'],10);self.assertGreater(r['diagnostic_cut'],r['boundary'])
    def test_eval_cannot_derive_cut(self):
        with self.assertRaises(ValueError):cal_blocks(np.zeros(5000),np.zeros(5000),np.repeat(np.arange(5),1000),'EVAL')
    def test_attack_rows_rejected_for_CAL(self):
        with self.assertRaises(ValueError):cal_blocks(np.zeros(5000),np.ones(5000),np.repeat(np.arange(5),1000),'CAL')
    def test_small_CAL_blocks_rejected(self):
        with self.assertRaises(ValueError):cal_blocks(np.zeros(4995),np.zeros(4995),np.repeat(np.arange(5),999),'CAL')
    def test_nonfinite_scores_rejected(self):
        with self.assertRaises(ValueError):score_quantiles(np.array([np.nan]))


if __name__=='__main__':unittest.main()
