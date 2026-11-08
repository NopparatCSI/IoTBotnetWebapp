import unittest
import numpy as np
from rf11_transfer_v11.methods import budget_floor,target_gate_floor,recall_ceiling

class Bounds(unittest.TestCase):
    def test_tied_budget_boundary(self):
        t=budget_floor(np.ones(1000),.01);self.assertGreater(t,1)
        self.assertEqual(int(np.sum(np.ones(1000)>=t)),0)
    def test_exact_counts_minimality(self):
        x=np.arange(1000)/1000;t=budget_floor(x,.012)
        self.assertEqual(int(np.sum(x>=t)),12)
        self.assertEqual(int(np.sum(x>=np.nextafter(t,-np.inf))),13)
    def test_target_gate_with_block_shift(self):
        b=np.repeat(np.arange(5),1000);x=np.tile(np.arange(1000)/1000,5);x[b==4]=1
        t=target_gate_floor(x,b);self.assertGreater(t,1)
        self.assertTrue(all(np.sum(x[b==i]>=t)<=20 for i in range(5)))
    def test_recall_ties_inclusive_ceiling(self):
        s=np.array([.1,.5,.5,.9]);r=recall_ceiling(s,3)
        self.assertEqual(r['ceiling'],.5);self.assertEqual(np.sum(s>=r['ceiling']),3)
        self.assertLess(np.sum(s>=np.nextafter(r['ceiling'],np.inf)),3)
    def test_small_support_and_zero_required(self):
        r=recall_ceiling(np.zeros(89),85);self.assertEqual(r['allowed_alert_loss'],0)
        r=recall_ceiling(np.zeros(100),1);self.assertEqual(r['minimum_alerts'],0);self.assertIsNone(r['ceiling'])
    def test_infeasible_bounds_proof(self):
        s=np.array([.1,.2,.3]);u=recall_ceiling(s,3)['ceiling'];floor=budget_floor(np.ones(1000)*.4,.01)
        self.assertGreater(floor,u);self.assertLess(np.sum(s>=floor),3)

if __name__=='__main__':unittest.main()
