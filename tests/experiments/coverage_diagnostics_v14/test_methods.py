import unittest
import numpy as np
from coverage_diagnostics_v14.methods import partition,feature_ranges
from src.overlap import fingerprints
from rf_group_mask_v10.pipeline import MaskMIH


class CoverageTests(unittest.TestCase):
    def test_common_pattern_can_hide_missing_rare_patterns(self):
        h=np.array([b'a']*100+[b'b',b'c',b'd'],dtype='S1');s=np.zeros(103,bool);s[:4]=True
        r,_=partition(h,s)
        self.assertEqual(r['pattern_coverage'],.25)
        self.assertEqual(r['remaining_missing_rows'],3)
        self.assertEqual(r['additional_patterns_upper_bound'],3)
        self.assertEqual(r['max_pool_covered_rows_at_same_budget'],103)
        self.assertGreater(r['remaining_row_coverage'],.96)

    def test_remaining_rows_exclude_actual_training_rows(self):
        h=np.array([1,1,2,3,3]);s=np.array([1,0,1,0,0],bool);r,_=partition(h,s)
        self.assertEqual((r['remaining_rows'],r['remaining_covered_rows'],r['remaining_missing_rows']),(3,1,2))
        self.assertEqual(r['max_patterns_at_same_budget'],2)

    def test_full_selection_has_no_remainder_rate(self):
        r,_=partition(np.array([1,2]),np.ones(2,bool))
        self.assertIsNone(r['remaining_row_coverage'])

    def test_mask_merges_patterns_without_mutating_source(self):
        x=np.zeros((3,115),np.float32);x[1,0]=8;x[2,50]=2;before=x.copy()
        raw=fingerprints(x,'<f4');masked=fingerprints(MaskMIH(tuple(range(30))).transform(x),'<f4')
        s=np.array([1,0,0],bool)
        self.assertEqual(partition(raw,s)[0]['remaining_missing_rows'],2)
        self.assertEqual(partition(masked,s)[0]['remaining_missing_rows'],1)
        np.testing.assert_array_equal(x,before)

    def test_marginal_ranges_do_not_measure_joint_support(self):
        x=np.array([[0,0],[1,1],[0,1],[2,0]],np.float32);s=np.array([1,1,0,0],bool)
        lo,hi,n,any_n=feature_ranges(x,s,1)
        np.testing.assert_array_equal(n,[1,0]);self.assertEqual(any_n,1)
        self.assertTrue(np.all((x[2]>=lo)&(x[2]<=hi)))


if __name__=='__main__':unittest.main()
