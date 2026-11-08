import copy
from dataclasses import replace
import itertools
import os
from pathlib import Path
import pickle
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from src.experiments.rf_benign_density_coverage_v42 import selector as s
from src.experiments.rf_benign_density_coverage_v42 import audit as a
from src.experiments.rf_benign_density_coverage_v42 import contracts as c
from src.experiments.rf_benign_density_coverage_v42.stages import (
    AccessGate, create_stage, seal_stage, verify_environment, file_sha)
from src.experiments.rf_benign_coverage_v37.methods import farthest_order as old_farthest


def pool(counts=(10, 8, 6, 5, 4, 4, 3, 3, 3, 2, 2, 2), device=1):
    groups = np.repeat(np.arange(len(counts)) * 7 + 10, counts).astype(np.int64)
    n = len(groups)
    x = np.zeros((n, 115), np.float32)
    for j in range(30, 115):
        x[:, j] = groups * (1 + j % 3)
    return s.Pool(x, groups, np.arange(n), np.zeros(n, int), np.zeros(n, int),
                  np.full(n, device), np.full(n, 4), device)


def allocation_fixture():
    return s.allocate_rows([10, 20, 30], [list(range(6)), [6, 7], [8, 9]], [0, 0, 1], [10, 30], 5)


def comparisons():
    device = dict(normal_rows=1000, FP=20, block_FPR=[.02] * 5, closed_F1=.9,
                  classes={cl: [100, 100] for cl in range(1, 11)})
    before = dict(devices={"a": copy.deepcopy(device), "b": copy.deepcopy(device)}, macro_recall=1.)
    after = copy.deepcopy(before)
    for value in after["devices"].values():
        value["FP"] = 5
        value["block_FPR"] = [.005] * 5
    return {key: dict(before=copy.deepcopy(before), after=copy.deepcopy(after),
                      before_cohort="fixed-synthetic-cohort", after_cohort="fixed-synthetic-cohort")
            for key in ("primary", "anchor", "practical")}


class MockProbabilityModel:
    def __init__(self, probabilities, classes):
        self.values, self.classes_ = probabilities, classes

    def predict_proba(self, unused):
        return self.values.copy()


class SelectorTests(unittest.TestCase):
    def temporary(self):
        directory = os.environ.get("RF42_SYNTHETIC_TMP")
        if not directory:
            raise RuntimeError("Use the guarded synthetic runner")
        temp = tempfile.TemporaryDirectory(dir=directory)
        self.addCleanup(temp.cleanup)
        return Path(temp.name)

    def test_T01_invalid_input(self):
        p = pool()
        for x in (p.x[:, :85], np.full(p.x.shape, True), np.full(p.x.shape, np.nan),
                  np.full(p.x.shape, np.inf), np.full(p.x.shape, 1e100),
                  np.full(p.x.shape, "1")):
            with self.subTest(dtype=x.dtype, shape=x.shape), self.assertRaises(ValueError):
                s.select(replace(p, x=x), 20)
        negative = p.x.copy()
        negative[:, 31] *= -1
        self.assertEqual(len(s.select(replace(p, x=negative), 20)["selected_rows"]), 20)

    def test_T02_role_access(self):
        class Bomb:
            def __array__(self, *args):
                raise AssertionError("Numerical object accessed before role rejection")
        p = pool()
        for role in ("CAL", "EVAL"):
            with self.assertRaises(ValueError):
                s.select(replace(p, x=Bomb(), declared_role=role), 20)
        with self.assertRaises(ValueError):
            s.select(replace(p, x=Bomb(), roles=np.ones(len(p.x), int)), 20)

    def test_T03_source_identity(self):
        p = pool()
        invalid = [dict(devices=np.full(len(p.x), 2)), dict(classes=np.ones(len(p.x), int)),
                   dict(file_id=np.arange(len(p.x))), dict(row_index=np.zeros(len(p.x), int)),
                   dict(group_id=np.asarray(p.group_id, float)), dict(source_device=True),
                   dict(group_id=np.full(len(p.x), 2**63, np.uint64))]
        for changes in invalid:
            with self.subTest(changes=list(changes)), self.assertRaises(ValueError):
                s.select(replace(p, **changes), 20)
        x = p.x.copy()
        x[0, 30] += 1
        with self.assertRaises(ValueError):
            s.select(replace(p, x=x), 20)

    def test_T04_capacity(self):
        for p, q in ((pool(), 1000), (pool([60]), 10), (pool(), 0), (pool(), True)):
            with self.assertRaises(ValueError):
                s.select(p, q)

    def test_T05_canonical_order(self):
        p = pool()
        expected = s.select(p, 24)
        order = np.random.default_rng(42).permutation(len(p.x))
        shuffled = replace(p, **{k: getattr(p, k)[order] for k in
                                ("x", "group_id", "row_index", "roles", "classes", "devices", "file_id")})
        original = p.x.copy()
        self.assertEqual(expected, s.select(shuffled, 24))
        np.testing.assert_array_equal(p.x, original)
        self.assertEqual(a.audit_selection(shuffled, 24, expected)["status"], "passed")

    def test_T06_midrank(self):
        p = pool([3, 1, 1])
        x = p.x.copy()
        x[:, 31] = 9
        ids, first, z = s.geometry(x, p.group_id)
        expected = np.array([.3, .7, .9], np.float32).astype(np.float64)
        np.testing.assert_array_equal(z[:, 0], expected)
        np.testing.assert_array_equal(z[:, 1], [.5] * 3)
        np.testing.assert_array_equal(z, a.reference_geometry(x, p.group_id)[2])
        np.testing.assert_array_equal(first, [0, 3, 4])

    def test_T07_mask(self):
        p = pool()
        x = p.x.copy()
        x[:, :30] = np.arange(len(x))[:, None] * -17
        self.assertEqual(s.select(p, 25), s.select(replace(p, x=x), 25))

    def test_T08_source_basis(self):
        source = pool()
        expected = s.select(source, 20)
        other = pool([5] * 30, device=3)
        s.select(other, 20)
        changed = other.x.copy()
        changed[:, 30:] = changed[:, 30:] ** 2 * 100
        s.select(replace(other, x=changed), 20)
        self.assertEqual(expected, s.select(source, 20))

    def test_T09_farthest_order(self):
        for z in (np.full((8, 85), .5), np.random.default_rng(42).random((50, 85))):
            for count in (1, 5, 8):
                np.testing.assert_array_equal(s.farthest_order(z, count), old_farthest(z, count))
        np.testing.assert_array_equal(s.farthest_order(np.full((5, 85), .5), 5), range(5))

    def test_T10_anchor_self_ownership(self):
        z = np.full((3, 85), .5)
        owner = s.owners(z, [10, 20, 30], [10, 20])
        np.testing.assert_array_equal(owner, [0, 1, 0])
        result = s.allocate_rows([10, 20, 30], [[0], [1], [2]], owner, [10, 20], 3)
        self.assertEqual(result["selected_rows"], [0, 1, 2])
        self.assertEqual(result["cell_mass"], [2, 1])

    def test_T11_owner_ties(self):
        z = np.array([[0.] * 85, [.5] * 85, [1.] * 85])
        np.testing.assert_array_equal(s.owners(z, [10, 20, 30], [10, 30]), [0, 0, 1])

    def test_T12_bounded_memory(self):
        z = np.random.default_rng(42).random((41, 85))
        gids = np.arange(41) * 3
        anchors = gids[[1, 9, 15, 32]]
        expected = [list(anchors).index(g) if g in anchors else
                    min(range(len(anchors)), key=lambda j: (a._distance(z[i], z[np.searchsorted(gids, anchors[j])]), int(anchors[j])))
                    for i, g in enumerate(gids)]
        for block in (1, 7, 256):
            np.testing.assert_array_equal(s.owners(z, gids, anchors, block), expected)
        with self.assertRaises(ValueError):
            s.owners(z, gids, anchors, 0)

    def test_T13_H_zero(self):
        self.assertEqual(s.hamilton(0, [], []), [])
        self.assertEqual(s.hamilton(0, [0, 0], [1, 2]), [0, 0])
        with self.assertRaises(ValueError):
            s.hamilton(1, [0, 0], [1, 2])

    def test_T14_H_capacity(self):
        for total, weights, keys in ((-1, [2], [1]), (3, [2], [1]), (1, [-1], [1]),
                                     (1, [1., 2], [1, 2]), (1, [True], [1]),
                                     (1.0, [3], [1]), (1, [1, 2], [1, 1])):
            with self.assertRaises(ValueError):
                s.hamilton(total, weights, keys)

    def test_T15_H_remainders(self):
        self.assertEqual(s.hamilton(2, [1, 1, 1], [30, 10, 20]), [0, 1, 1])
        self.assertEqual(s.hamilton(3, [7, 1], [10, 20]), [3, 0])

    def test_T16_H_zero_weights(self):
        self.assertEqual(s.hamilton(2, [0, 5, 0, 1], [1, 2, 3, 4]), [0, 2, 0, 0])
        self.assertEqual(s.hamilton(6, [0, 5, 0, 1], [1, 2, 3, 4]), [0, 5, 0, 1])

    def test_T17_H_overflow(self):
        weights = [2**100, 2**90, 1]
        total = 2**70 + 1
        out = s.hamilton(total, weights, [9, 2, 7])
        self.assertEqual(out, a.reference_hamilton(total, weights, [9, 2, 7]))
        self.assertEqual(sum(out), total)

    def test_T18_H_small_exhaustive(self):
        for size in range(1, 5):
            for weights in itertools.product(range(4), repeat=size):
                keys = list(reversed(range(size)))
                for total in range(sum(weights) + 1):
                    out = s.hamilton(total, weights, keys)
                    self.assertEqual(out, a.reference_hamilton(total, weights, keys))
                    self.assertEqual(sum(out), total)
                    for take, weight in zip(out, weights):
                        self.assertTrue(0 <= take <= weight)
                        if sum(weights):
                            self.assertLess(abs(take * sum(weights) - total * weight), sum(weights))

    def test_T19_cell_allocation(self):
        result = allocation_fixture()
        self.assertEqual(result["cell_mass"], [8, 2])
        self.assertEqual(result["cell_extra"], [3, 0])
        self.assertEqual(result["group_remaining"], [5, 2, 1])

    def test_T20_group_allocation(self):
        result = s.allocate_rows([10, 20], [[0], [1, 2]], [0, 0], [10], 2)
        self.assertEqual(result["group_remaining"], [0, 2])
        self.assertEqual(result["selected_group_counts"], [1, 1])
        self.assertEqual(result["selected_rows"], [0, 2])

    def test_T21_rare_cell(self):
        result = s.allocate_rows([10, 20], [[0], list(range(1, 11))], [0, 1], [10, 20], 6)
        self.assertEqual(result["cell_extra"], [0, 4])
        self.assertIn(0, result["selected_rows"])

    def test_T22_all_rows(self):
        p = pool([6, 4, 5])
        result = s.select(p, len(p.x))
        self.assertEqual(result["selected_rows"], list(range(len(p.x))))
        self.assertEqual(a.audit_selection(p, len(p.x), result)["status"], "passed")

    def test_T23_quota_boundary(self):
        p = pool([5] * 260)
        small, large = s.select(p, 1299), s.select(p, 1300)
        for result, q, k in ((small, 1299, 259), (large, 1300, 260)):
            self.assertEqual(len(result["anchor_ids"]), k)
            self.assertEqual(len(result["selected_rows"]), q)
            self.assertEqual(sum(result["cell_extra"]), 1040)
            self.assertEqual(len(result["cell_mass"]), k)
        self.assertEqual(large["selected_rows"], list(range(1300)))

    def test_T24_worked_fixture(self):
        result = allocation_fixture()
        self.assertEqual(result["selected_rows"], [0, 2, 4, 7, 8])
        self.assertEqual(result["selected_group_counts"], [3, 1, 1])
        self.assertEqual([1 + n for n in result["cell_extra"]], [4, 1])

    def test_T25_midpoint_fixture(self):
        self.assertEqual([list(range(1, 6))[j] for j in s.midpoint_indices(5, 2)], [2, 4])
        self.assertEqual([[6, 7][j] for j in s.midpoint_indices(2, 1)], [7])

    def test_T26_row_midpoints(self):
        for capacity in range(51):
            for count in range(capacity + 1):
                at = s.midpoint_indices(capacity, count)
                self.assertEqual(len(at), count)
                self.assertEqual(at, sorted(set(at)))
                self.assertTrue(all(0 <= j < capacity for j in at))
        self.assertEqual(s.midpoint_indices(5, 5), list(range(5)))
        self.assertEqual(len(s.midpoint_indices(2**90, 3)), 3)
        with self.assertRaises(ValueError):
            s.midpoint_indices(1, 2)

    def test_T27_natural_duplicates(self):
        p = pool([40, 20, 10, 10])
        result = s.select(p, 20)
        self.assertEqual(len(set(result["selected_rows"])), 20)
        self.assertLess(len(set(p.group_id[result["selected_rows"]])), 20)
        self.assertEqual(sum(result["selected_group_counts"]), 20)

    def test_T28_slots(self):
        frame = {k: np.array(v, np.int64) for k, v in dict(
            classes=[0, 4, 0, 0, 5, 0], devices=[0, 0, 1, 0, 1, 1],
            file_id=[10, 12, 11, 10, 13, 11], row_index=[100, 101, 200, 102, 201, 202],
            group_id=[1, 2, 3, 4, 5, 6], blocks=[0, 1, 0, 1, 1, 0]).items()}
        replacements = {}
        for device, rows, file_id in ((0, [9, 2], 10), (1, [7, 3], 11)):
            replacements[device] = dict(classes=np.zeros(2, int), devices=np.full(2, device),
                file_id=np.full(2, file_id), row_index=np.array(rows), group_id=np.array(rows) + 20,
                blocks=np.zeros(2, int))
        out = c.replace_benign_slots(frame, replacements)
        attacks = frame["classes"] != 0
        for key in frame:
            self.assertEqual(out[key][attacks].tobytes(), frame[key][attacks].tobytes())
        np.testing.assert_array_equal(out["classes"], frame["classes"])
        np.testing.assert_array_equal(out["row_index"], [2, 101, 3, 9, 201, 7])
        bad = copy.deepcopy(replacements)
        bad[0]["row_index"] = np.array([2])
        with self.assertRaises(ValueError):
            c.replace_benign_slots(frame, bad)

    def test_T29_cross_role(self):
        c.validate_roles([1, 2], [3], [4], {1: 0, 2: 0, 3: 1, 4: 2})
        for fit, cal, ev, roles in (([1], [1], [2], {1: 0, 2: 2}),
                                    ([1], [2], [3], {1: 0, 2: 0, 3: 2})):
            with self.assertRaises(ValueError):
                c.validate_roles(fit, cal, ev, roles)

    def test_T30_source_exclusion(self):
        good = dict(fit_devices=[1, 2, 3, 4], calibration_devices=[1, 2, 3, 4], evaluation_devices=[5])
        c.validate_fold(good)
        for field in ("fit_devices", "calibration_devices"):
            bad = copy.deepcopy(good)
            bad[field][-1] = 5
            with self.assertRaises(ValueError):
                c.validate_fold(bad)

    def test_T31_hash(self):
        path = self.temporary() / "synthetic.json"
        path.write_text("{}", encoding="utf-8")
        expected = file_sha(path)
        verify_environment({"python": "synthetic"}, {"python": "synthetic"}, {path: expected})
        with self.assertRaises(ValueError):
            verify_environment({"python": "a"}, {"python": "b"}, {path: expected})
        path.write_text('{"changed":true}', encoding="utf-8")
        with self.assertRaises(ValueError):
            verify_environment({}, {}, {path: expected})

    def test_T32_config(self):
        self.assertEqual(s.Config.from_dict({}), s.Config())
        for config in ({"alpha": .3}, {"coverage_divisor": 4}, {"candidate_count": 2},
                       {"candidate_count": True}, {"coverage_divisor": 5.0}):
            with self.assertRaises(ValueError):
                s.Config.from_dict(config)

    def test_T33_exclusive_output(self):
        workspace = self.temporary()
        path = create_stage(workspace / "unit", workspace)
        (path / "fixture.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            create_stage(path, workspace)
        with self.assertRaises(ValueError):
            create_stage(path, workspace, resume=True, lock_sha="a")
        seal_stage(path, "a")
        self.assertEqual(create_stage(path, workspace, resume=True, lock_sha="a"), path)
        with self.assertRaises(ValueError):
            create_stage(path, workspace, resume=True, lock_sha="b")
        (path / "fixture.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(ValueError):
            create_stage(path, workspace, resume=True, lock_sha="a")
        with self.assertRaises(ValueError):
            create_stage(workspace.parent / "outside", workspace)

    def test_T34_FIT_diagnostics(self):
        z = np.repeat(np.array([[0.], [1.], [2.]]), 85, axis=1)
        actual = c.diagnostics(z, np.array([90, 9, 1]), np.array([5, 0, 0]))
        expected = a.reference_diagnostics(z, [90, 9, 1], [5, 0, 0])
        for key in expected:
            self.assertAlmostEqual(actual[key], expected[key], places=14)
        self.assertAlmostEqual(actual["group_mass_TV"], .1)
        self.assertEqual(actual["row_q95"], 1.)
        self.assertEqual(actual["pattern_q95"], 2.)

    def test_T35_probability(self):
        p = np.zeros((3, 11))
        p[0, :6] = [.4, .2, .1, .1, .1, .1]
        p[1, 0] = 1
        p[2, :3] = [.2, .4, .4]
        classes = np.arange(11)[::-1]
        model = MockProbabilityModel(p[:, ::-1], classes)
        restored = pickle.loads(pickle.dumps(model))
        scored = c.score_probabilities(restored.predict_proba(None), restored.classes_, .53)
        np.testing.assert_array_equal(scored["score"], 1. - p[:, 0])
        np.testing.assert_array_equal(scored["closed"], [0, 0, 1])
        np.testing.assert_array_equal(scored["candidate"], [1, 1, 1])
        np.testing.assert_array_equal(scored["gated"], [1, 0, 1])
        self.assertTrue(scored["alert"][0])  # Closed benign and alert can coexist.
        with self.assertRaises(ValueError):
            c.score_probabilities(np.full((1, 11), np.nan), classes, .5)

    def test_T36_cut_boundary(self):
        blocks = np.repeat(np.arange(20), 1000)
        for boundary in (.4, .5, .6):
            one = np.r_[np.zeros(989), boundary, np.full(10, .9)]
            values = np.tile(one, 20)
            cut, rows = c.calibrate(values, blocks)
            self.assertEqual(cut, np.nextafter(boundary, np.inf))
            self.assertTrue(all(row["FP"] <= row["budget"] == 10 for row in rows))
            for block in range(20):
                independent = sorted(values[blocks == block], reverse=True)[10]
                self.assertEqual(cut, float(np.nextafter(independent, np.inf)))
        for cut, expected in ((.5, True), (np.nextafter(.5, np.inf), False)):
            p = np.zeros((1, 11))
            p[0, :2] = [.5, .5]
            self.assertEqual(bool(c.score_probabilities(p, np.arange(11), cut)["alert"][0]), expected)
        cut, _ = c.calibrate(np.ones(20000), blocks)
        p = np.zeros((1, 11)); p[0, 1] = 1
        self.assertFalse(c.score_probabilities(p, np.arange(11), cut)["alert"][0])

    def test_T37_CAL_support(self):
        blocks = np.repeat(np.arange(20), 1000)
        with self.assertRaises(ValueError):
            c.calibrate(np.zeros(19999), blocks[1:])
        cut, rows = c.calibrate(np.zeros(20000), blocks)
        self.assertTrue(all(row["rows"] == 1000 for row in rows))
        self.assertEqual(cut, np.nextafter(0., np.inf))

    def test_T38_guards(self):
        self.assertFalse(c.lost_alerts_pass(27, 26, 27))
        self.assertTrue(c.lost_alerts_pass(100, 99, 100))
        self.assertTrue(c.require_comparisons(comparisons()))
        for change in ("FPR", "block", "F1", "class", "macro", "useful", "target", "mean"):
            pairs = comparisons()
            pair = pairs["primary"]
            item = pair["after"]["devices"]["a"]
            if change == "FPR": item["FP"] = 13
            if change == "block": item["block_FPR"][0] = .02001
            if change == "F1": item["closed_F1"] = .88
            if change == "class": item["classes"][4] = [100, 98]
            if change == "macro": pair["after"]["macro_recall"] = .998
            if change == "useful": pair["after"]["macro_recall"] = 0
            if change == "target":
                item["classes"][4] = [19, 19]
                pair["before"]["devices"]["a"]["classes"][4] = [19, 19]
            if change == "mean":
                for arm in ("before", "after"):
                    for dev in pair[arm]["devices"].values(): dev["FP"] = 5
            with self.subTest(change=change):
                self.assertFalse(c.require_comparisons(pairs))
        mean = np.mean([1 / 100, 10 / 10000])
        pooled = 11 / 10100
        self.assertNotEqual(mean, pooled)

    def test_T39_controls(self):
        for missing in ("primary", "anchor", "practical"):
            pairs = comparisons(); del pairs[missing]
            with self.assertRaises(ValueError): c.require_comparisons(pairs)
        pairs = comparisons(); pairs["anchor"]["after_cohort"] = "different"
        with self.assertRaises(ValueError): c.require_comparisons(pairs)
        pairs = comparisons(); pairs["primary"]["after"]["devices"]["a"]["classes"][4][0] = 101
        with self.assertRaises(ValueError): c.require_comparisons(pairs)
        pairs = comparisons(); del pairs["primary"]["after"]["devices"]["a"]["classes"][1]
        with self.assertRaises(ValueError): c.require_comparisons(pairs)
        for change in ("fractional_FP", "invalid_block", "missing_block"):
            pairs = comparisons(); item = pairs["primary"]["after"]["devices"]["a"]
            if change == "fractional_FP": item["FP"] = 1.5
            if change == "invalid_block": item["block_FPR"][0] = -1
            if change == "missing_block": item["block_FPR"][0] = np.nan
            with self.subTest(change=change), self.assertRaises(ValueError): c.require_comparisons(pairs)

    def test_T40_bootstrap(self):
        groups = np.array([1, 1, 1, 2, 3])
        classes = np.zeros(5, int)
        devices = np.array([0, 0, 1, 0, 1])
        alerts = np.array([[0, 0, 0, 0, 0], [1, 1, 1, 0, 0]])
        result = c.paired_bootstrap(groups, classes, devices, alerts, 64)[0]
        np.testing.assert_array_equal(result["multiplicities"],
            c.paired_bootstrap(groups, classes, devices, alerts, 64)[0]["multiplicities"])
        for weighting in ("row_weighted", "pattern_weighted"):
            expected = []
            for draw in result["multiplicities"]:
                rates = []
                for dev in (0, 1):
                    rows = [i for i, d in enumerate(devices) if d == dev]
                    if weighting == "pattern_weighted":
                        rows = list({int(groups[i]): i for i in rows}.values())
                    mass = sum(int(draw[int(groups[i]) - 1]) for i in rows)
                    rates.append(sum(int(draw[int(groups[i]) - 1]) * alerts[1, i] for i in rows) / mass if mass else np.nan)
                expected.append([np.nanmean(rates), *rates])
            np.testing.assert_allclose(result["draws"][weighting], expected, equal_nan=True)
        self.assertFalse(np.allclose(result["draws"]["row_weighted"], result["draws"]["pattern_weighted"], equal_nan=True))
        self.assertTrue(any(v["invalid"] > 0 for v in result["intervals"]["row_weighted"]))
        self.assertEqual(c.interval([np.nan] * 3), dict(lower=None, upper=None, valid=0, invalid=3))

    def test_T41_access_order(self):
        gate = AccessGate()
        called = []
        for role in ("FIT", "CAL", "EVAL"):
            with self.assertRaises(PermissionError):
                gate.load(role, lambda: called.append(role), synthetic=False, cuts_frozen=True)
        self.assertEqual(called, [])
        with self.assertRaises(PermissionError): gate.request("EVAL", synthetic=True)
        with self.assertRaises(PermissionError): gate.request("EVAL", synthetic=True, cuts_frozen=True, operation="calibrate")
        with self.assertRaises(PermissionError): gate.request("CAL", synthetic=True, operation="selector")
        gate.request("EVAL", synthetic=True, cuts_frozen=True, operation="score")
        with self.assertRaises(ValueError):
            c.calibrate(object(), object(), role="EVAL")

    def test_T42_independent_audit(self):
        p = pool()
        result = s.select(p, 25)
        with patch.object(s, "hamilton", side_effect=AssertionError("production disabled")), \
             patch.object(s, "geometry", side_effect=AssertionError("production disabled")), \
             patch.object(s, "farthest_order", side_effect=AssertionError("production disabled")):
            self.assertEqual(a.audit_selection(p, 25, result)["status"], "passed")
        for key in ("selected_rows", "anchor_rows", "cell_mass", "cell_extra", "group_remaining",
                    "selected_group_counts", "owner", "representative_rows", "farthest_group_ids", "anchor_ids"):
            corrupted = copy.deepcopy(result); corrupted[key][0] += 1
            with self.subTest(key=key), self.assertRaises(ValueError): a.audit_selection(p, 25, corrupted)
        corrupted = copy.deepcopy(result); corrupted["geometry"][0][0] += .01
        with self.assertRaises(ValueError): a.audit_selection(p, 25, corrupted)
        for seed in range(6):
            random = np.random.default_rng(seed)
            fixture = pool([2, 3, 4, 5, 6, 7, 8, 9])
            group_values = random.integers(-20, 20, size=(8, 85)).astype(np.float32)
            x = fixture.x.copy()
            x[:, 30:] = group_values[np.searchsorted(np.unique(fixture.group_id), fixture.group_id)]
            fixture = replace(fixture, x=x)
            for q in (5, 10, 25):
                with self.subTest(seed=seed, quota=q):
                    self.assertEqual(a.audit_selection(fixture, q, s.select(fixture, q))["status"], "passed")
        # Verify the process-wide barrier with a fake generated file, never a real FIT path.
        fake = self.temporary() / "fake.npz"
        fake.write_bytes(b"synthetic-not-a-dataset")
        with self.assertRaises(PermissionError):
            np.load(fake, allow_pickle=False)


if __name__ == "__main__":
    unittest.main()
