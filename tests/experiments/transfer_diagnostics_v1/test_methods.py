import unittest
import numpy as np
from sklearn.metrics import roc_auc_score
from transfer_diagnostics_v1.methods import cutoff,rank_auc,ks_distance


class DiagnosticMethods(unittest.TestCase):
    def test_tied_boundary_is_excluded(self):
        x=np.tile(np.array([0.]*98+[.5,.5]),5);b=np.repeat(np.arange(5),100)
        cut=cutoff(x,b,minimum=100)
        self.assertGreater(cut,.5);self.assertEqual(np.sum(x>=cut),0)

    def test_worst_block_sets_threshold(self):
        b=np.repeat(np.arange(5),100);x=np.concatenate([np.linspace(0,.1+i*.1,100) for i in range(5)])
        c=cutoff(x,b,minimum=100)
        for i in range(5):self.assertLessEqual(np.sum(x[b==i]>=c),1)
        previous=np.max(x[x<c]);self.assertGreater(np.sum(x[b==4]>=previous),1)

    def test_auc_ties_and_order(self):
        a=np.array([0.,.2,.2,.8]);p=np.array([.2,.8,1.])
        expected=roc_auc_score([0]*len(a)+[1]*len(p),np.r_[a,p])
        self.assertEqual(rank_auc(a,p),expected)
        self.assertEqual(rank_auc([0,0],[0,0]),.5)
        self.assertEqual(rank_auc([0,0],[1,1]),1.)
        self.assertEqual(rank_auc([1,1],[0,0]),0.)
        self.assertIsNone(rank_auc(a,[]))

    def test_KS_identity_and_shift(self):
        self.assertEqual(ks_distance([0,1],[0,1])['distance'],0)
        self.assertEqual(ks_distance([0,0],[1,1])['distance'],1)

    def test_invalid_calibration(self):
        with self.assertRaises(ValueError):cutoff([0.],[0],minimum=1)
        with self.assertRaises(ValueError):cutoff(np.full(5,np.nan),np.arange(5),minimum=1)
        with self.assertRaises(ValueError):cutoff(np.zeros(5),np.arange(5),minimum=2)


if __name__=='__main__':unittest.main()
