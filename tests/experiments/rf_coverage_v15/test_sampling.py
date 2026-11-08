import unittest
import numpy as np
from src.experiments.rf_coverage_v15.sampling import replace_redundant_rows
from src.experiments.rf_coverage_v15.methods import combine_views


class SamplingTests(unittest.TestCase):
    def test_minimal_swaps_retain_old_patterns_and_fixed_budget(self):
        h=np.array([1]*20+[2]*20+[3,4,4]);old=np.array([0,1,2,3,20,21])
        selected,r=replace_redundant_rows(h,old,[44,7,15],6)
        self.assertEqual(len(selected),6);self.assertEqual(len(np.unique(selected)),6)
        self.assertEqual(set(h[selected]),{1,2,3,4})
        self.assertEqual(r['missing_patterns'],2);self.assertEqual(r['retained_original_rows'],4)
        self.assertEqual(len(r['added_positions']),len(r['removed_positions']))
    def test_seed_is_reproducible(self):
        h=np.array([1]*20+[2]*20+[3]*10);old=np.arange(8)
        a,ra=replace_redundant_rows(h,old,[44,3,15],8)
        b,rb=replace_redundant_rows(h,old,[44,3,15],8)
        np.testing.assert_array_equal(a,b);self.assertEqual(ra,rb)
    def test_complete_original_sample_is_not_changed(self):
        h=np.array([1,1,2,2,3,3]);old=np.array([0,2,4])
        a,r=replace_redundant_rows(h,old,[44,4,15],3)
        np.testing.assert_array_equal(a,old);self.assertEqual(r['missing_patterns'],0)
    def test_insufficient_budget_has_no_silent_sampling_policy_fallback(self):
        with self.assertRaises(ValueError):replace_redundant_rows(np.arange(6),np.arange(3),[44,1,15],3)
    def test_duplicate_original_row_is_rejected(self):
        with self.assertRaises(ValueError):replace_redundant_rows(np.array([1,1,2]),np.array([0,0]),[44,1,15],2)
    def test_source_file_ids_produce_deterministic_independent_seeds(self):
        h=np.array([1]*30+[2]*30+[3]*30);old=np.arange(10)
        a,_=replace_redundant_rows(h,old,[44,1,15],10)
        b,_=replace_redundant_rows(h,old,[44,2,15],10)
        self.assertFalse(np.array_equal(a,b))
    def test_fixed_gain_without_joint_novelty_support_cannot_advance(self):
        fixed=dict(research_comparison=dict(preferred_research_family='mask_coverage'),qualified_families=['mask_coverage'])
        joint=dict(research_comparison=dict(admissible_for_research_advancement=False),qualified_families=[])
        result=combine_views(fixed,joint,joint)
        self.assertEqual(result['preferred_research_family'],'mask_mih');self.assertIsNone(result['selected_qualified_family'])
    def test_supported_qualified_gain_is_recommendation_not_deployment(self):
        fixed=dict(research_comparison=dict(preferred_research_family='mask_coverage'),qualified_families=['mask_coverage'])
        joint=dict(research_comparison=dict(admissible_for_research_advancement=True),qualified_families=['mask_coverage'])
        result=combine_views(fixed,joint,joint)
        self.assertEqual(result['selected_qualified_family'],'mask_coverage');self.assertFalse(result['deployable_selection'])


if __name__=='__main__':unittest.main()
