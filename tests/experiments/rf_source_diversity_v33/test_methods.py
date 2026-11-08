import unittest
import numpy as np
from src.experiments.rf_source_diversity_v33.methods import equal_quotas, select_fit


class ReadinessPolicyTests(unittest.TestCase):
    def test_benign_budget_largest_remainder_and_device_order(self):
        expected = {'A': 1300, 'B': 1300, 'C': 1299, 'D': 1299}
        self.assertEqual(equal_quotas(5198, dict(D=3000, B=3000, A=3000, C=3000)), expected)

    def test_missing_class_has_only_real_sources(self):
        self.assertEqual(equal_quotas(10000, dict(Danmini=10000, SimpleHome=10000)),
                         dict(Danmini=5000, SimpleHome=5000))

    def test_capacity_failure_does_not_silently_redistribute(self):
        with self.assertRaises(ValueError):
            equal_quotas(10, dict(A=4, B=20))

    def test_invalid_budgets_and_pools(self):
        for total, caps in [(0, {'A': 10}), (1.5, {'A': 10}), (10, {}),
                            (1, {'A': 0}), (1, {'A': 2, 'B': 2})]:
            with self.assertRaises(ValueError): equal_quotas(total, caps)

    def test_rare_pattern_preserved_when_budget_can_cover_all(self):
        groups = np.r_[np.zeros(1000, int), 1, 2, 3]
        selected, record = select_fit(groups, 12, 7)
        np.testing.assert_array_equal(np.unique(groups[selected]), np.arange(4))
        self.assertEqual(len(set(selected)), 12)
        self.assertTrue(record['all_patterns_fit_in_budget'])

    def test_budget_smaller_than_unique_groups_is_explicit(self):
        selected, record = select_fit(np.arange(100), 12, 7)
        self.assertEqual(len(set(selected)), 12)
        self.assertEqual(record['policy'], 'uniform_budget_limited')
        self.assertFalse(record['all_patterns_fit_in_budget'])

    def test_repeatability_and_no_replacement(self):
        groups = np.repeat(np.arange(9), 100)
        a, _ = select_fit(groups, 50, 3)
        b, _ = select_fit(groups, 50, 3)
        np.testing.assert_array_equal(a, b)
        self.assertEqual(len(set(a)), 50)
        with self.assertRaises(ValueError): select_fit(groups, 901, 3)


if __name__ == '__main__': unittest.main()
