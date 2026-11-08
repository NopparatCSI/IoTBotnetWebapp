import unittest
import numpy as np
from sklearn.metrics import roc_auc_score,average_precision_score
from measurements_4_6_v1.ranking import ranking
from measurements_4_6_v1.uncertainty import intervals,group_estimate
from measurements_4_6_v1.training import authorized


class Measurements(unittest.TestCase):
    def test_rank_ties_and_reversed(self):
        y=np.array([0,1,0,1,1,0,0]);s=np.array([.1,.5,.5,.9,.5,.2,.9])
        for scores in [s,-s,np.ones(len(s)),np.arange(len(s))]:
            m,c=ranking(y,scores)
            self.assertAlmostEqual(m['auc'],roc_auc_score(y,scores),13)
            self.assertAlmostEqual(m['AP'],average_precision_score(y,scores),13)
            self.assertEqual(c['TP'][-1],3);self.assertEqual(c['FP'][-1],4)
            self.assertTrue(np.all(np.diff(c['TP'])>=0));self.assertTrue(np.all(np.diff(c['FP'])>=0))
    def test_balanced_ap_prevalence(self):
        m,_=ranking([0,0,1],[.5,.5,.5]);self.assertAlmostEqual(m['AP'],1/3);self.assertEqual(m['balanced_AP'],.5)
    def test_missing_class(self):
        m,c=ranking([0,0],[1,2]);self.assertIsNone(m['auc']);self.assertIsNone(c)
    def test_invalid_score(self):
        with self.assertRaises(ValueError):ranking([0,1],[1,np.nan])
    def test_equal_device_not_pooled(self):
        self.assertEqual(group_estimate([0,0,0,1],['a','a','a','b']),.5)
    def test_constant_and_paired_zero(self):
        m,s=intervals([.4]*6,['a','a','a','b','b','b'],[1,1,2,2,3,3],[42,43,44,42,43,44],200)
        np.testing.assert_allclose(s,.4);self.assertAlmostEqual(m['estimate'],.4)
        m,s=intervals([0]*6,['a','a','a','b','b','b'],[1,1,2,2,3,3],[42,43,44,42,43,44],200);np.testing.assert_array_equal(s,0)
    def test_resampling_reproducible_and_bounded(self):
        args=([0,.1,.5,1],['a','a','b','b'],[1,2,1,2],[42,43,42,43],300)
        a,x=intervals(*args);b,y=intervals(*args);self.assertEqual(a,b);np.testing.assert_array_equal(x,y);self.assertTrue(np.all((x>=0)&(x<=1)))
    def test_training_guard(self):
        m={'entries':[dict(source_file='a/benign_traffic.csv',role='train',use='rf_train',count=2)]}
        authorized(m,'a/benign_traffic.csv',np.array([1,3]),'rf_train',np.array([1,3]))
        with self.assertRaises(PermissionError):authorized(m,'a/benign_traffic.csv',np.array([1,2]),'rf_train',np.array([1,3]))
        m['entries'][0]['role']='test'
        with self.assertRaises(PermissionError):authorized(m,'a/benign_traffic.csv',np.array([1,3]),'rf_train',np.array([1,3]))


if __name__=='__main__':unittest.main()
