import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from src.diagnostics.cal_group_bootstrap_v39.methods import (
    draw_multiplicities, make_block, block_result, fold_result, paired_result,
    summarize, distribution, weights_array)
from src.diagnostics.cal_group_bootstrap_v39.audit import independent_block, audit_pair, audit_summary, source_safety
from src.diagnostics.cal_group_bootstrap_v39.inputs import CALAccess, FoldData, score_allowlist
from src.diagnostics.cal_group_bootstrap_v39.storage import write_json, write_npz, read_record, safe_path, sha256


def grid(rows=1000, high=.8):
    g = np.r_[np.zeros(rows - 1, dtype=np.int64), 1]
    s = np.where(g == 0, .1, high)
    return [make_block(source, b, g, s) for source in ('A', 'B', 'C', 'D') for b in range(5)]


def workspace_temp():
    base = Path(__file__).resolve().parents[3] / 'tools/_runtime'
    base.mkdir(parents=True, exist_ok=True)
    temporary = tempfile.TemporaryDirectory(prefix='v39_test_', dir=base)
    if not Path(temporary.name).resolve().is_relative_to(base.resolve()):
        raise ValueError('Test temporary directory escaped workspace runtime folder')
    return temporary


class ArithmeticTests(unittest.TestCase):
    def test_global_group_multiplicity_shared_across_sources_blocks(self):
        blocks = grid(); result = fold_result(blocks, np.array([2, 0]))
        self.assertTrue(result['valid'])
        self.assertEqual({b['rows'] for b in result['blocks']}, {1998})
        self.assertEqual({b['groups_selected'] for b in result['blocks']}, {1})
        self.assertEqual({b['original_rows_selected'] for b in result['blocks']}, {999})

    def test_group_rows_not_reduced_to_one_pattern(self):
        b = make_block('A', 0, np.r_[np.zeros(12, int), np.ones(3, int)], np.zeros(15))
        r = block_result(b, np.array([2, 2])); self.assertEqual(r['rows'], 30)
        self.assertEqual(r['groups_selected'], 2); self.assertEqual(r['original_rows_selected'], 15)

    def test_support_boundary_999_1000(self):
        for n, valid in ((999, False), (1000, True)):
            r = block_result(grid(n)[0], np.ones(2, int))
            self.assertEqual(r['valid'], valid)
            if not valid:self.assertIsNone(r['cut'])

    def test_one_missing_block_invalidates_whole_fold(self):
        blocks = grid(); blocks[7] = grid(999)[7]
        r = fold_result(blocks, np.ones(2, int))
        self.assertFalse(r['valid']); self.assertIsNone(r['cut']); self.assertIsNone(r['bindings'])
        self.assertEqual(sum(b['valid'] for b in r['blocks']), 19)

    def test_all_zero_weights_retained_as_invalid(self):
        r = block_result(grid()[0], np.zeros(2, int))
        self.assertEqual(r['rows'], 0); self.assertIsNone(r['G_eff']); self.assertIsNone(r['max_group_row_share'])
        independent_block(grid()[0], np.zeros(2, int), r)

    def test_score_one_nextafter_not_clipped(self):
        b = make_block('A', 0, np.zeros(1000, int), np.ones(1000))
        r = block_result(b, np.ones(1, int))
        self.assertGreater(r['cut'], 1); self.assertEqual(r['weighted_FP'], 0)
        independent_block(b, np.ones(1, int), r)

    def test_tie_boundary_and_greater_equal(self):
        g = np.arange(1000); s = np.r_[np.zeros(980), np.full(20, .5)]
        b = make_block('A', 0, g, s); r = block_result(b, np.ones(1000, int))
        self.assertEqual(r['boundary'], .5); self.assertEqual(r['weighted_FP'], 0)
        self.assertEqual(r['cut'], np.nextafter(.5, np.inf))

    def test_weighted_order_stat_matches_expanded_rows(self):
        rng = np.random.default_rng(3901)
        for _ in range(60):
            groups = rng.integers(0, 12, 1000); scores = (groups % 5) / 4
            weights = rng.integers(0, 5, 12)
            b = make_block('A', 0, groups, scores); result = block_result(b, weights)
            expanded = np.repeat(scores, weights[groups])
            independent_block(b, weights, result)
            if len(expanded) >= 1000:
                budget = int(np.floor(.01 * len(expanded) + 1e-12))
                expected = np.nextafter(np.sort(expanded)[len(expanded) - budget - 1], np.inf)
                self.assertEqual(float(expected).hex(), result['cut'].hex())
                self.assertEqual(result['weighted_FP'], int((expanded >= expected).sum()))

    def test_integer_budget_at_non_multiple_of_100(self):
        b = grid(1099)[0]; r = block_result(b, np.ones(2, int))
        self.assertEqual(r['budget'], 10)

    def test_scores_finite_and_unit_interval(self):
        for score in (float('nan'), float('inf'), -.1, 1.1):
            with self.assertRaises(ValueError):make_block('A', 0, np.array([0]), np.array([score]))

    def test_bad_weights_and_group_ranges_rejected(self):
        for weights in ([-1, 1], [.5, 1.5], [[1, 2]], [True, False]):
            with self.assertRaises(ValueError):weights_array(weights)
        with self.assertRaises(ValueError):block_result(grid()[0], np.ones(1, int))
        with self.assertRaises(ValueError):weights_array(np.array([2**63], dtype=np.uint64))

    def test_incomplete_or_duplicate_grid_rejected(self):
        with self.assertRaises(ValueError):fold_result(grid()[:-1], np.ones(2, int))
        b = grid(); b[-1] = b[0]
        with self.assertRaises(ValueError):fold_result(b, np.ones(2, int))

    def test_paired_mask_mismatch_fatal(self):
        b = grid(); b[0] = grid(999)[0]
        with self.assertRaises(ValueError):paired_result(grid(), b, np.ones(2, int), 0)

    def test_paired_delta_and_independent_full_audit(self):
        a = grid()
        # Keep row/group metadata identical for legitimate paired models.
        b = [make_block(x.source, x.block, np.r_[np.zeros(999, int), 1], np.full(1000, .05)) for x in a]
        w = np.ones(2, int); pair = paired_result(a, b, w, 0)
        fold = FoldData('synthetic', 0, 'held', np.arange(2), {'V36': a, 'V37': b}, {})
        audit_pair(fold, w, pair); self.assertLess(pair['delta'], 0)
        pair['V36']['blocks'][0]['cut'] = .9
        with self.assertRaises(ValueError):audit_pair(fold, w, pair)


class RNGTests(unittest.TestCase):
    def test_repeatable_integer_group_counts(self):
        a = draw_multiplicities(7, 0, 12); b = draw_multiplicities(7, 0, 12)
        np.testing.assert_array_equal(a, b); self.assertEqual(a.dtype, np.uint32); self.assertEqual(int(a.sum()), 7)

    def test_chunk_and_resume_order_independent(self):
        forward = {i: draw_multiplicities(11, 1, i) for i in range(9)}
        resumed = {i: draw_multiplicities(11, 1, i) for i in [7, 8, 0, 1, 2, 3, 4, 5, 6]}
        for i in forward:np.testing.assert_array_equal(forward[i], resumed[i])

    def test_exact_seed_rule(self):
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([44, 39, 20261028, 2, 4])))
        np.testing.assert_array_equal(draw_multiplicities(9, 2, 4), rng.multinomial(9, np.full(9, 1/9, dtype=np.float64)))

    def test_bad_seed_indices_rejected(self):
        for args in ((0, 0, 0), (7, 3, 0), (7, 0, 5000), (7, 0, -1), (7, True, 0)):
            with self.assertRaises(ValueError):draw_multiplicities(*args)


class SummaryTests(unittest.TestCase):
    def attempts(self):
        blocks = grid(); invalid = paired_result(blocks, blocks, np.zeros(2, int), 0)
        first = paired_result(blocks, blocks, np.ones(2, int), 1)
        second = copy.deepcopy(first); second['replicate_index'] = 2500
        return [invalid, first, second]

    def test_ties_fractional_and_any_binding_denominators(self):
        data = self.attempts(); result = summarize(data, {'V36': .2, 'V37': .2}); audit_summary(data, result)
        binding = result['V36']['binding']
        self.assertEqual(binding['denominator_valid_attempts'], 2); self.assertEqual(binding['tie_counts'], {20: 2})
        self.assertEqual(sum(s['any_binding_frequency'] for s in binding['sources']), 4)
        self.assertAlmostEqual(sum(s['fractional_frequency'] for s in binding['sources']), 1)
        self.assertAlmostEqual(binding['blocks'][0]['fractional_frequency'], .05)

    def test_zero_and_one_valid_quantiles_null(self):
        data = self.attempts()
        for selected in (data[:1], data[:2]):
            result = summarize(selected, {'V36': .2, 'V37': .2});audit_summary(selected, result)
            self.assertIsNone(result['V36']['cut']['quantiles']); self.assertIsNone(result['paired_delta']['interval_95'])
            self.assertTrue(result['support_unstable'])

    def test_valid_block_denominator_distinct_from_full_fold(self):
        a = grid(); a[-1] = grid(999)[-1]
        pair = paired_result(a, a, np.ones(2, int), 0)
        result = summarize([pair], {'V36': .2, 'V37': .2})
        self.assertEqual(result['valid'], 0); self.assertEqual(result['V36']['blocks'][0]['valid'], 1)
        self.assertEqual(result['invalid_block_count_distribution'], {'1': 1})

    def test_paired_distribution_and_half_windows(self):
        result = summarize(self.attempts(), {'V36': .2, 'V37': .2})
        self.assertEqual(result['paired_delta']['quantiles'], [0]*5)
        self.assertEqual([h['attempts'] for h in result['halves']], [2, 1])
        self.assertIsNone(result['half_quantile_difference_second_minus_first']['V36'])

    def test_duplicate_attempt_ids_rejected(self):
        a = self.attempts()[1]
        with self.assertRaises(ValueError):summarize([a, a], {'V36': .2, 'V37': .2})

    def test_quantile_and_json_nonfinite_rejected(self):
        with self.assertRaises(ValueError):distribution([float('nan')])
        with workspace_temp() as d:
            path = Path(d)/'bad.json'
            with self.assertRaises(ValueError):write_json(path, {'x': float('nan')})
            self.assertFalse(path.exists())


class BoundaryTests(unittest.TestCase):
    def test_changed_CAL_file_rejected_before_loading(self):
        with workspace_temp() as d:
            root=Path(d);path=root/'CAL.npz';write_npz(path,scores=np.zeros(3))
            access=CALAccess(root,{'CAL.npz':sha256(path)})
            path.write_bytes(path.read_bytes()+b'changed')
            with patch('numpy.load',side_effect=AssertionError('SHA check must come first')):
                with self.assertRaises(ValueError):access.npz('CAL.npz',['scores'])
            self.assertEqual(access.loaded,[])

    def test_eval_path_rejected_before_numpy_load(self):
        access = CALAccess(Path('.'), {'allowed/CAL/rows.npz': 'x'})
        with patch('numpy.load', side_effect=AssertionError('must not load')):
            with self.assertRaises(ValueError):access.npz('held/EVAL/scores.npz', ['scores'])
        self.assertEqual(access.loaded, [])

    def test_held_or_eval_score_inventory_rejected(self):
        specs = [dict(fold_id=f'inner_{f:02d}', calibration_devices=['A','B','C','D'], evaluation_devices=['H']) for f in range(3)]
        units = []
        for spec in specs:
            for v, folder, arm in [('V36','rf_benign_diversity_v36','hybrid'),('V37','rf_benign_coverage_v37','coverage')]:
                for s in spec['calibration_devices']:
                    units.append(dict(version=v,fold_id=spec['fold_id'],source_device=s,role='CAL',path=f"results/{folder}/scores/{spec['fold_id']}/{arm}/{s}/CAL/scores.npz",sha256='x'))
        self.assertEqual(len(score_allowlist({'folds':specs},{'score_inputs':units})),24)
        wrong = copy.deepcopy(units);wrong[0]['path'] = wrong[0]['path'].replace('/CAL/', '/EVAL/')
        with self.assertRaises(ValueError):score_allowlist({'folds':specs},{'score_inputs':wrong})
        specs[0]['calibration_devices'][0] = 'H'
        with self.assertRaises(ValueError):score_allowlist({'folds':specs},{'score_inputs':units})

    def test_exclusive_outputs_and_corruption_detection(self):
        with workspace_temp() as d:
            p=Path(d)/'lock.json';write_json(p,{'good':True},sealed=True);self.assertTrue(read_record(p)['good'])
            original=p.read_bytes()
            with self.assertRaises(FileExistsError):write_json(p,{'good':False})
            self.assertEqual(p.read_bytes(),original)
            p.write_text('{"good":false,"sha256":"bad"}',encoding='utf-8')
            with self.assertRaises(ValueError):read_record(p)
            z=Path(d)/'rows.npz';write_npz(z,x=np.arange(3));h=sha256(z)
            with self.assertRaises(FileExistsError):write_npz(z,x=np.arange(4))
            self.assertEqual(sha256(z),h)

    def test_path_escape_rejected(self):
        with workspace_temp() as d:
            for name in ('../outside',str(Path(d).resolve())):
                with self.assertRaises(ValueError):safe_path(d,name)

    def test_model_calls_and_parent_helpers_forbidden(self):
        with workspace_temp() as d:
            p=Path(d)/'unsafe.py'
            for source in ('model.predict(x)', 'from src.diagnostics.cal_transfer_v38.run import analyze', 'import joblib'):
                p.write_text(source,encoding='utf-8')
                with self.assertRaises(ValueError):source_safety(d)


if __name__ == '__main__':
    unittest.main()
