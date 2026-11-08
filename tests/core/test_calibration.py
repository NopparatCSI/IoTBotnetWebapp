import unittest
import numpy as np

from src.calibrate_thresholds import calibrate, surfaces, select_single
from src.evaluate import predictions, binary_metrics
from src.overlap import fingerprints, match_rows
from src.pilot_data import PilotData


class CalibrationTests(unittest.TestCase):
    def test_grid_counts_match_brute_force_including_equalities_and_infinity(self):
        rng = np.random.default_rng(17)
        rf = rng.choice([0, .2, .5, 1], size=120)
        ae = rng.choice([0, 1, 2, 3], size=120)
        classes = rng.integers(0, 4, size=120)
        rt, at = np.array([0, .2, .5, 1, np.inf]), np.array([0, 1, 2, 3, np.inf])
        result = surfaces(rf, ae, classes, rt, at)
        for cls in range(4):
            mask = classes == cls
            for i, r in enumerate(rt):
                for j, a in enumerate(at):
                    self.assertEqual(result["OR"][cls, i, j], np.sum(mask & ((rf >= r) | (ae >= a))))
                    self.assertEqual(result["AND"][cls, i, j], np.sum(mask & ((rf >= r) & (ae >= a))))

    def test_joint_or_budget_not_separate_model_budgets(self):
        rf = np.r_[.9, 0, 0, 0, .9, .9, 0, 0]
        ae = np.r_[0, .9, 0, 0, 0, 0, .9, .9]
        classes = np.array([0, 0, 0, 0, 1, 1, 2, 2])
        result, _ = calibrate(rf, ae, classes, [.25])
        for point in result["budgets"]["0.25"].values():
            metric = binary_metrics(classes != 0, predictions(rf, ae, point))
            self.assertLessEqual(metric["fpr"], .25)
            self.assertAlmostEqual(metric["fpr"], point["fpr"])
        self.assertLess(result["budgets"]["0.25"]["E3"]["macro_attack_recall"], 1)

    def test_single_no_false_positive_success_without_recall(self):
        point, _ = select_single(np.array([1., 1.]), np.array([0, 1]), "RF", 0)
        self.assertEqual(point["threshold"], "inf")
        self.assertFalse(point["useful"])

    def test_precision_and_matching_use_all_features_not_labels(self):
        a = np.zeros((2, 115), dtype=np.float64)
        a[0, 0] = 1
        a[1, 0] = 1 + 1e-10
        self.assertFalse(match_rows(fingerprints(a[1:], "<f8"), fingerprints(a[:1], "<f8"))[0])
        self.assertTrue(match_rows(fingerprints(a[1:], "<f4"), fingerprints(a[:1], "<f4"))[0])

    def test_test_device_access_guard(self):
        data = object.__new__(PilotData)
        data.manifest = {"devices": {"heldout": "test", "train": "train"}}
        with self.assertRaises(PermissionError):
            data.guard("heldout/benign_traffic.csv")
        data.guard("train/benign_traffic.csv")


if __name__ == "__main__":
    unittest.main()
