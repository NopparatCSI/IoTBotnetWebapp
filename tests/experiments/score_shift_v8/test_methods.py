import unittest
import numpy as np
from score_shift_v8.methods import cutoff,transitions,rank_auc

class Methods(unittest.TestCase):
    def test_tied_boundary_excludes_equal_scores(self):
        s=np.ones(5000); b=np.repeat(np.arange(5),1000);t=cutoff(s,b)
        self.assertGreater(t,1);self.assertEqual(int(np.sum(s>=t)),0)
    def test_budget_and_greater_equal(self):
        s=np.tile(np.arange(1000)/1000,5);b=np.repeat(np.arange(5),1000)
        t=cutoff(s,b)
        self.assertEqual(int(np.sum(s>=t)),50)
        self.assertEqual(int(np.sum(np.array([t])>=t)),1)
    def test_partition(self):
        n=np.array([1,1,1,1,0],bool);a=np.array([1,0,1,0,1],bool);b=np.array([1,1,0,0,1],bool)
        groups=transitions(n,a,b)
        np.testing.assert_array_equal(sum(v.astype(int) for v in groups.values()),n.astype(int))
        self.assertEqual([int(v.sum()) for v in groups.values()],[1,1,1,1])
    def test_auc_ties(self):
        self.assertEqual(rank_auc(np.array([0.,1.]),np.array([1.])),.75)
        self.assertIsNone(rank_auc(np.array([0.]),np.array([])))

if __name__=='__main__':unittest.main()
