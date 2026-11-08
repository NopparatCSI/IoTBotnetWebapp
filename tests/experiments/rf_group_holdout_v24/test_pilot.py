import inspect
import unittest
import numpy as np
from src.experiments.rf_group_holdout_v24.sampling import choose
from src.experiments.rf_group_holdout_v24.metrics import collapse, bootstrap, decide, summarize
from rf_inner_device_v4.methods import calibration_cutoff

class PilotTests(unittest.TestCase):
    def test_uniform_exact_budget_without_replacement(self):
        at, _ = choose(np.repeat(np.arange(5), 100), 100, 7)
        self.assertEqual(len(at), 100); self.assertEqual(len(np.unique(at)), 100)

    def test_coverage_minimal_replacement_and_retained_slots(self):
        pool = np.r_[np.zeros(5000, int), np.arange(1, 20)]
        before, _ = choose(pool, 100, 7)
        after, r = choose(pool, 100, 7, True)
        self.assertEqual(len(np.unique(pool[after])), 20)
        self.assertEqual(np.sum(before != after), r['replacements'])
        self.assertEqual(r['replacements'], 20-len(np.unique(pool[before])))
        self.assertTrue(np.isin(pool[before], pool[after]).all())

    def test_sampling_deterministic_and_no_input_mutation(self):
        pool = np.r_[np.zeros(200, int), np.arange(1, 10)]; old = pool.copy()
        a, r = choose(pool, 20, 9, True); b, s = choose(pool, 20, 9, True)
        np.testing.assert_array_equal(a, b); self.assertEqual(r, s)
        np.testing.assert_array_equal(pool, old)

    def test_all_fit_rows_budget(self):
        a, _ = choose(np.arange(20), 20, 2, True)
        np.testing.assert_array_equal(np.sort(a), np.arange(20))

    def test_no_held_scores_labels_or_counts_api(self):
        self.assertEqual(list(inspect.signature(choose).parameters),
                         ['pool_groups', 'budget', 'file_id', 'coverage'])

    def test_invalid_budget_and_uncoverable_pool_fail(self):
        for n in (0, 30, -1):
            with self.assertRaises(ValueError): choose(np.arange(20), n, 2)
        with self.assertRaises(ValueError): choose(np.arange(20), 10, 2, True)

    def test_collapse_one_vote_per_group(self):
        f = {'group_id': np.array([1, 1, 2]), 'classes': np.array([0, 0, 4])}
        at = collapse(f, np.array([.1, .1, .9]), np.array([0, 0, 4]), np.array([1, 1, 4]))
        np.testing.assert_array_equal(at, [0, 2])

    def test_conflicting_group_predictions_rejected(self):
        f = {'group_id': np.array([1, 1]), 'classes': np.array([4, 4])}
        with self.assertRaises(AssertionError):
            collapse(f, np.array([.1, .9]), np.array([4, 4]), np.array([4, 4]))

    def bundles(self, identical=True):
        f = {'group_id': np.array([1, 1, 2, 3]), 'classes': np.full(4, 4)}
        a = np.array([.8, .8, .1, .9]); b = a if identical else np.array([.1, .1, .1, .9])
        return [dict(device=d, frame=f, scores=[a, b], cutoffs=[.5, .5]) for d in ('A', 'B')]

    def test_identical_models_bootstrap_zero(self):
        rows, draws = bootstrap(self.bundles(), 100)
        for r in rows:
            self.assertEqual(r['delta_coverage_minus_uniform'], 0)
            self.assertEqual(r['CI95_lower'], 0); self.assertEqual(r['CI95_upper'], 0)
            self.assertEqual(r['global_groups'], 3)

    def test_same_bootstrap_groups_shared_across_devices(self):
        _, draws = bootstrap(self.bundles(False), 100)
        for a in draws.values(): np.testing.assert_array_equal(a[:, 1], a[:, 2])

    def test_duplicate_rows_change_row_but_not_pattern_weight(self):
        rows, _ = bootstrap(self.bundles(False), 100)
        means = {r['weighting']: r['delta_coverage_minus_uniform']
                 for r in rows if r['device'] == 'mean_present_devices'}
        self.assertAlmostEqual(means['row_weighted'], -.5)
        self.assertAlmostEqual(means['pattern_weighted'], -1/3)

    def test_bootstrap_device_order_deterministic(self):
        a, aa = bootstrap(self.bundles(False), 100)
        b, bb = bootstrap(list(reversed(self.bundles(False))), 100)
        self.assertEqual(a, b)
        for k in aa: np.testing.assert_array_equal(aa[k], bb[k])

    def test_calibration_ties_never_exceed_integer_budget(self):
        scores = np.tile(np.r_[np.repeat(.1, 980), np.repeat(.9, 20)], 5)
        blocks = np.repeat(np.arange(5), 1000)
        cut, groups = calibration_cutoff(scores, blocks)
        self.assertGreater(cut, .9)
        self.assertTrue(all(g['FP'] <= g['FP_budget'] == 10 for g in groups))

    def test_calibration_minimum_not_relaxed(self):
        with self.assertRaises(ValueError):
            calibration_cutoff(np.zeros(4995), np.repeat(np.arange(5), 999))

    def paired_records(self, lost_tcp=False, control_fp=0, candidate_fp=0):
        y = np.r_[np.zeros(1000, np.uint8), np.full(22, 4, np.uint8),
                  np.full(100, 5, np.uint8), np.full(100, 10, np.uint8)]
        frame = dict(classes=y, group_id=np.arange(len(y)),
                     blocks=np.r_[np.repeat(np.arange(5), 200), np.zeros(222, np.uint8)])
        records = []
        for dev in ('A', 'B'):
            for arm, fp in [('uniform10k', control_fp), ('coverage10k', candidate_fp)]:
                s = np.where(y == 0, .1, .9); s[:fp] = .9
                if lost_tcp and arm == 'coverage10k': s[1000] = .1
                closed = np.where(s >= .5, np.where(y > 0, y, 4), 0).astype(np.uint8)
                metrics = summarize(frame, s, closed, np.where(y > 0, y, 4), .5)
                records.append(dict(evaluation_device=dev, arm=arm, metrics=metrics))
        return records

    def test_single_lost_tcp_row_fails_small_support_guard(self):
        result = decide(self.paired_records(lost_tcp=True))
        self.assertFalse(result['pilot_guards']['per_class_attack_recall'])
        self.assertFalse(result['recommend_full_comparison'])

    def test_lower_fp_with_recall_preserved_can_advance_pilot(self):
        result = decide(self.paired_records(control_fp=20, candidate_fp=1))
        self.assertTrue(result['pilot_guards_passed'])
        self.assertTrue(result['recommend_full_comparison'])
        self.assertFalse(result['deployable_selection'])

    def test_equal_candidate_is_not_called_improvement(self):
        result = decide(self.paired_records())
        self.assertTrue(result['pilot_guards_passed'])
        self.assertFalse(result['objective_improved'])
        self.assertEqual(result['preferred_pilot_arm'], 'uniform10k')

if __name__ == '__main__': unittest.main()
