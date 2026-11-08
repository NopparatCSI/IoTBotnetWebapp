import unittest
import numpy as np
from src.diagnostics.score_threshold_v19.methods import budget_floor,block_floor,gate_floor,ceiling,counts,crossover

class ExactBoundsTests(unittest.TestCase):
    def test_ties_and_inclusive_comparator(self):
        s=np.array([0,0,.5,.5,1,1.]);t=budget_floor(s,.2)
        self.assertEqual(int((s>=t).sum()),0)
        self.assertGreater(int((s>=np.nextafter(t,-np.inf)).sum()),1)
    def test_zero_budget_and_upper_boundary(self):
        self.assertEqual(budget_floor([0,1],0),np.nextafter(1.,np.inf))
    def test_block_floor_is_more_restrictive_than_pooled(self):
        s=np.r_[np.zeros(80),np.ones(20)];b=np.repeat(np.arange(5),20)
        self.assertGreaterEqual(block_floor(s,b,.02),budget_floor(s,.02))
        t=gate_floor(s,b);self.assertLessEqual(int((s>=t).sum()),1)
    def test_recall_ceiling_keeps_ties_and_next_value_fails(self):
        s=np.array([.1,.5,.5,.9]);q=ceiling(s,3,0)
        self.assertEqual(q['ceiling'],.5)
        self.assertGreaterEqual(int((s>=q['ceiling']).sum()),q['required'])
        self.assertLess(int((s>=np.nextafter(q['ceiling'],np.inf)).sum()),q['required'])
    def test_zero_required_has_no_upper_bound(self):self.assertIsNone(ceiling([.1,.2],0,.01)['ceiling'])
    def test_integer_recall_loss(self):self.assertEqual(ceiling(np.arange(99.),90,.01)['allowed_loss'],0)
    def test_class_counts_include_zero_support(self):
        r=counts(np.array([0,0,4,5]),np.array([.1,.7,.6,.2]),np.ones(4,bool),.5)
        self.assertEqual((r['FP'],r['FN']),(1,1));self.assertEqual(len(r['per_class']),11);self.assertIsNone(r['per_class'][10]['recall'])
    def test_crossover_components_sum_exactly(self):
        q=crossover(np.array([.1,.4,.7]),np.array([.2,.6,.8]),.5,.7)
        self.assertEqual(q['FP_change'],q['average_order_score_component']+q['average_order_cut_component'])
    def test_invalid_inputs(self):
        for a in ([],[float('nan')],[[1.]]):
            with self.assertRaises(ValueError):budget_floor(a,.01)
        with self.assertRaises(ValueError):block_floor(np.ones(5),np.zeros(5))

if __name__=='__main__':unittest.main()
