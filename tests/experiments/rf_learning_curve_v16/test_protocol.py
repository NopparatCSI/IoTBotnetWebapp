import unittest
import numpy as np
from src.experiments.rf_learning_curve_v16.sampling import nested_samples
from src.experiments.rf_learning_curve_v16.resources import peak_rss_bytes
from src.experiments.rf_learning_curve_v16.methods import combine_views

def view(family='mask_n5000',admissible=True,qualified=False):
    return dict(research_comparison=dict(preferred_research_family=family,admissible_for_research_advancement=admissible),qualified_families=[family,'mask_mih'] if qualified else [])

class ProtocolTests(unittest.TestCase):
    def test_original_rows_are_exactly_preserved(self):
        old=np.array([8,1,4]);r=nested_samples(15,old,[44,2,16],(3,6,12));np.testing.assert_array_equal(r[3],[1,4,8]);self.assertTrue(np.isin(old,r[12]).all())
    def test_cap_increases_are_nested_and_unique(self):
        r=nested_samples(19,[2,4,6],[44,5,16],(3,8,17));self.assertTrue(np.isin(r[3],r[8]).all());self.assertTrue(np.isin(r[8],r[17]).all());self.assertEqual(len(np.unique(r[17])),17)
    def test_small_files_use_all_valid_rows(self):
        r=nested_samples(5,[1,3],[44,1,16],(2,4,10));np.testing.assert_array_equal(r[10],np.arange(5))
    def test_already_full_small_original_file(self):
        r=nested_samples(2,[0,1],[44,1,16]);self.assertTrue(all(np.array_equal(v,[0,1]) for v in r.values()))
    def test_reproducible_per_file_seed(self):
        a=nested_samples(100,[1,4],[44,5,16],(2,10,20));b=nested_samples(100,[1,4],[44,5,16],(2,10,20));self.assertTrue(all(np.array_equal(a[k],b[k]) for k in a))
    def test_file_seeds_are_independent(self):
        a=nested_samples(100,[1,4],[44,5,16],(2,10,20));b=nested_samples(100,[1,4],[44,6,16],(2,10,20));self.assertFalse(np.array_equal(a[20],b[20]))
    def test_duplicate_original_rows_are_rejected(self):
        with self.assertRaises(ValueError):nested_samples(10,[1,1],[44],(2,5))
    def test_wrong_original_budget_is_rejected(self):
        with self.assertRaises(ValueError):nested_samples(10,[1,2,3],[44],(2,5))
    def test_out_of_range_is_rejected(self):
        with self.assertRaises(ValueError):nested_samples(10,[1,10],[44],(2,5))
    def test_decreasing_or_duplicate_caps_are_rejected(self):
        for caps in ((2,5,4),(2,5,5)):
            with self.assertRaises(ValueError):nested_samples(10,[1,2],[44],caps)
    def test_joint_support_failure_blocks_advancement(self):
        a=combine_views('mask_n5000',[view(),view(admissible=False),view()]);self.assertFalse(a['admissible_research_improvement']);self.assertFalse(a['qualified_candidate'])
    def test_supported_gain_can_advance_without_deployment(self):
        a=combine_views('mask_n5000',[view(qualified=True)]*3);self.assertTrue(a['admissible_research_improvement']);self.assertTrue(a['qualified_candidate'])
    def test_process_peak_RSS_available_without_extra_packages(self):self.assertGreater(peak_rss_bytes(),0)

if __name__=='__main__':unittest.main()
