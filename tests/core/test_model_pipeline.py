import unittest

import numpy as np
import torch

from src.decision_policy import decide
from src.preprocessing import AEPreprocessor, checked_matrix, signed_log
from src.train_rf import attack_score


class ModelContractTests(unittest.TestCase):
    def setUp(self):
        self.x = np.random.default_rng(42).normal(size=(12, 115)).astype(np.float32)
        self.x[:, 0] = 0
        self.labels = np.zeros(12)
        self.devices = np.repeat(["A", "B"], 6)

    def test_signed_log_and_invalid_input(self):
        x = np.zeros((1, 115), dtype=np.float32)
        x[0, :3] = [-2, 0, 2]
        np.testing.assert_allclose(signed_log(x)[0, :3], [-np.log(3), 0, np.log(3)])
        with self.assertRaises(ValueError):
            checked_matrix(np.ones((2, 116)))
        x[0, 0] = np.nan
        with self.assertRaises(ValueError):
            signed_log(x)

    def test_scaler_fit_contract_and_frozen_inference(self):
        prep = AEPreprocessor().fit(self.x, self.labels, self.devices, ["ae_fit"] * 12)
        mean, scale = prep.scaler.mean_.copy(), prep.scaler.scale_.copy()
        self.assertEqual(scale[0], 1)
        extreme = np.full((1, 115), 1e25, dtype=np.float32)
        transformed = prep.transform(extreme)
        self.assertTrue(np.max(transformed) > 8)  # No silent clipping.
        np.testing.assert_array_equal(mean, prep.scaler.mean_)
        np.testing.assert_array_equal(scale, prep.scaler.scale_)
        with self.assertRaises(ValueError):
            AEPreprocessor().fit(self.x, np.ones(12), self.devices, ["ae_fit"] * 12)
        with self.assertRaises(ValueError):
            AEPreprocessor().fit(self.x, self.labels, self.devices, ["ae_stop"] * 12)
        with self.assertRaises(ValueError):
            AEPreprocessor().fit(self.x, self.labels, ["A"] * 5 + ["B"] * 7, ["ae_fit"] * 12)

    def test_rf_reads_actual_class_order(self):
        class ReorderedRF:
            classes_ = np.array(["attack1", "benign", "attack2"])

            def predict_proba(self, x):
                return np.tile([.2, .3, .5], (len(x), 1))

        np.testing.assert_allclose(attack_score(ReorderedRF(), self.x, "benign"), .7)
        with self.assertRaises(ValueError):
            attack_score(ReorderedRF(), self.x, "missing")

    def test_decision_boundaries_and_failure(self):
        codes, severity = decide([.5, .5, .4, .4, .5], [1, .9, 1, .9, np.nan], .5, 1)
        self.assertEqual(codes.tolist(), ["BOTH_ALERT", "RF_ONLY", "AE_ONLY", "NO_ALERT", "UNEVALUABLE"])
        self.assertEqual(severity[0], "review")
        self.assertEqual(severity[-1], "unevaluable")
        _, high = decide([.5], [1], .5, 1, high_severity_validated=True)
        self.assertEqual(high[0], "high")
        never, _ = decide([1], [1e10], np.inf, np.inf)
        self.assertEqual(never[0], "NO_ALERT")

    def test_ae_rejects_attack_stop_and_device_average(self):
        from src.train_ae import errors, train_ae
        torch.set_num_threads(1)
        fit = self.x
        stop = self.x[:4].copy()
        with self.assertRaises(ValueError):
            train_ae(fit, stop, ["A"] * 4, self.labels, np.ones(4), epochs=1)
        model, history = train_ae(fit, stop, ["A", "A", "A", "B"], self.labels, np.zeros(4), epochs=1)
        loss = errors(model, stop)
        self.assertAlmostEqual(history["best_equal_device_stop_loss"], (loss[:3].mean() + loss[3]) / 2)
        self.assertIsInstance(model.network[-1], torch.nn.Linear)


if __name__ == "__main__":
    unittest.main()
