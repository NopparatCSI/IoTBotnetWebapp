import unittest
import numpy as np
from sklearn.metrics import roc_auc_score
from fit_device_comparison_v1.methods import aligned,cohorts,auc_sorted,model_metrics


class PairedMethods(unittest.TestCase):
    def test_fixed_cohorts_partition_and_subset(self):
        r=cohorts([1,0,0,0],[1,1,0,0]);np.testing.assert_array_equal(r['common_unmatched'],[0,0,1,1])
        np.testing.assert_array_equal(r['matched_both'].astype(int)+r['newly_covered_by_fit3']+r['common_unmatched'],np.ones(4,dtype=int))
        with self.assertRaises(ValueError):cohorts([1,0],[0,0])
    def test_identity_requires_order(self):
        aligned(dict(rows=np.array([0,1])),dict(rows=np.array([0,1])),['rows'])
        with self.assertRaises(ValueError):aligned(dict(rows=np.array([0,1])),dict(rows=np.array([1,0])),['rows'])
    def test_AUC_ties_matches_sklearn(self):
        n=np.array([0.,.2,.2,.8]);p=np.array([.2,.8,1.]);self.assertAlmostEqual(auc_sorted(n,p),roc_auc_score([0]*4+[1]*3,np.r_[n,p]))
        self.assertIsNone(auc_sorted(n,[]));self.assertEqual(auc_sorted(np.array([0.,0.]),np.array([0.])),.5)
    def test_threshold_independent_ranking(self):
        n=np.array([.1,.2]);p=np.array([.3,.4]);self.assertEqual(auc_sorted(n,p),auc_sorted(n**2,p**2))
    def test_absent_classes_NA_and_exact_tie_budget(self):
        y=np.r_[np.zeros(5000,dtype=np.uint8),np.full(40,4,dtype=np.uint8)];b=np.r_[np.repeat(range(5),1000),np.zeros(40,dtype=np.uint8)]
        s=np.where(y==0,.1,.9);cal=np.zeros(5000);cb=np.repeat(range(5),1000);masks=cohorts(np.zeros(len(y),bool),np.zeros(len(y),bool))
        result=model_metrics(s,y,b,cal,cb,float(np.nextafter(0.,np.inf)),masks)
        self.assertIsNone(result['rankings']['all']['classes']['1']['auc']);self.assertEqual(result['rankings']['all']['classes']['4']['auc'],1.)
        for row in result['operating_points']['target_benign_oracle']['normal_blocks']:self.assertEqual(row['FP'],0)
        with self.assertRaises(ValueError):model_metrics(s,y,b,cal,cb,.2,masks)


if __name__=='__main__':unittest.main()
