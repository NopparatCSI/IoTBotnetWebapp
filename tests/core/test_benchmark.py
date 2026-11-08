"""Synthetic end-to-end benchmark checks; never use real dataset features."""
import copy
import csv
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import joblib
import numpy as np
import torch

from src.benchmark_data import BenchmarkData
from src.benchmark_protocol import (check_seal, prepare, seal_artifacts, sha256, validate_rows,
                                    verify_completion, verify_preparation)
from src.benchmark_reporting import aggregate_runs, metrics_from_counts
from src.benchmark_training import fit_development, load_models, scores
from src.common import CLASSES, ROOT, digest, read_csv, read_json, write_json
from src.data_inventory import audit
from src.prepare_splits import prepare as prepare_rows
from tests.test_data_protocol import workspace_temp


def synthetic_fixture(directory):
    """Nine synthetic devices, 115 features, eleven classes, deliberately tiny fits."""
    directory = Path(directory)
    data_root = directory / "synthetic_data"
    rng = np.random.default_rng(884)
    features = [f"f{i}" for i in range(115)]
    devices = [f"Device_{i}" for i in range(9)]
    for device in devices:
        for cls, name in enumerate(CLASSES):
            source = (Path(device) / "benign_traffic.csv" if cls == 0 else
                      Path(device) / ("gafgyt_attacks" if name.startswith("gafgyt") else "mirai_attacks") /
                      f"{name.split('_', 1)[1]}.csv")
            path = data_root / source
            path.parent.mkdir(parents=True, exist_ok=True)
            x = rng.normal(loc=0 if cls == 0 else 3, size=(40 if cls == 0 else 3, 115))
            with path.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(features)
                writer.writerows(x)
    audit_dir = directory / "audit"
    summary = audit(data_root, audit_dir, chunk_rows=50, buckets=4)
    plan = read_json(ROOT / "experiment_plan.json")
    plan["split"]["manifest"] = str(directory / "split_plan.csv")
    with (directory / "split_plan.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=["fold_id", "device", "role"])
        writer.writeheader()
        for i, test in enumerate(devices):
            for device in devices:
                role = ("test" if device == test else "validation_threshold" if device == devices[(i+1) % 9]
                        else "validation_model" if device == devices[(i+2) % 9] else "train")
                writer.writerow(dict(fold_id=f"fold_{i+1:02d}", device=device, role=role))
    plan["ae_early_stopping_split"].update(excluded_rows_before_boundary=2, minimum_fit_rows_after_gap=4, minimum_stop_rows=2)
    plan["pilot_sampling_caps"].update(rf_train_benign_per_device=8, rf_train_attack_per_file=2,
                                     ae_fit_benign_per_device=8, ae_stop_benign_per_device=4)
    plan["rf"]["n_estimators"] = 3
    plan["ae"].update(max_epochs=1, patience=1)
    write_json(directory / "experiment_plan.json", plan)
    with patch("src.prepare_splits.ROOT", directory):
        prepare_rows(audit_dir, directory / "splits")
    recheck_dir = directory / "recheck"
    write_json(recheck_dir / "recheck_summary.json", dict(previous_manifest_sha256=summary["manifest_sha256"],
               byte_identical_csv_files=99, extracted_inspection_root=str(data_root)))
    write_json(recheck_dir / "supplied_source_manifest.json", [])
    config = read_json(ROOT / "configs/benchmark_binary_v1.json")
    config.update(original_plan=str(directory / "experiment_plan.json"), audit_dir=str(audit_dir),
                  split_dir=str(directory / "splits"), recheck_dir=str(recheck_dir),
                  preparation_output=str(directory / "preparation"), benchmark_output=str(directory / "benchmark"),
                  rf_n_jobs=1, torch_threads=1, inference_batch=50, chunk_rows=50)
    config_path = directory / "config.json"
    write_json(config_path, config)
    return config_path, plan, config


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_context = workspace_temp()
        cls.directory = Path(cls.temp_context.__enter__())
        cls.config_path, cls.plan, cls.config = synthetic_fixture(cls.directory)
        with patch("src.pilot_data.PilotData.chunks", side_effect=AssertionError("Preparation must not load features")):
            cls.prepared = prepare(cls.config_path)

    @classmethod
    def tearDownClass(cls):
        cls.temp_context.__exit__(None, None, None)

    def make_data(self, output_name):
        manifest_dir = self.directory / "splits/binary/fold_01/seed_42"
        manifest = read_json(manifest_dir / "split_manifest.json")
        inventory = read_csv(self.directory / "audit/data_manifest.csv")
        output = self.directory / output_name
        output.mkdir()
        data = BenchmarkData(self.directory / "synthetic_data", manifest, manifest_dir / "row_manifest.npz",
                             inventory, [f"f{i}" for i in range(115)], output, 50)
        context = dict(split_manifest_sha256=manifest["sha256"], devices=manifest["devices"], fold_id="fold_01",
                       seed=42, row_manifest_sha256=sha256(manifest_dir / "row_manifest.npz"))
        return data, context

    def test_preparation_has_27_primary_and_27_reserved_no_features(self):
        self.assertEqual(self.prepared["primary_jobs"], 27)
        self.assertEqual(self.prepared["reserved_comparison_jobs"], 27)
        self.assertFalse(self.prepared["dataset_features_read"])
        coverage = read_csv(self.directory / "preparation/class_coverage.csv")
        self.assertTrue(all(r["present"] == "True" for r in coverage if r["split_mode"] == "multiclass" and r["role"].startswith("validation")))

    def test_lock_rejects_changed_config_and_rows(self):
        original = self.config_path.read_bytes()
        try:
            self.config_path.write_bytes(original + b" ")
            with self.assertRaises(ValueError):
                verify_preparation(self.directory / "preparation")
        finally:
            self.config_path.write_bytes(original)
        self.assertEqual(verify_preparation(self.directory / "preparation")["status"], "verified")
        path = self.directory / "splits/binary/fold_01/seed_42/row_manifest.npz"
        original = path.read_bytes()
        try:
            path.write_bytes(original + b"changed")
            with self.assertRaises(ValueError):
                verify_preparation(self.directory / "preparation")
        finally:
            path.write_bytes(original)

    def test_locked_runtime_versions_required(self):
        with patch("src.benchmark_protocol.runtime_versions", return_value={"python": "different"}):
            with self.assertRaises(ValueError):
                verify_preparation(self.directory / "preparation")

    def test_test_guard_before_file_open_and_unsealed_cache(self):
        data, _ = self.make_data("guard")
        with patch.object(Path, "open", side_effect=AssertionError("Must deny before file open")):
            with self.assertRaises(PermissionError):
                next(data.chunks("Device_0/benign_traffic.csv"))
            with self.assertRaises(PermissionError):
                data.test_cache()
        data.arrays.close()

    def test_execute_opt_in_required_before_reading_lock(self):
        from run_experiment import run_benchmark
        with self.assertRaises(PermissionError):
            run_benchmark(self.directory / "does_not_exist")

    def test_changed_test_cannot_change_fitted_models_scaler_or_thresholds(self):
        # Fit twice with identical development data; radically alter every held-out
        # test value in between. This stage must never open those files.
        data1, context1 = self.make_data("invariance_a")
        schema = read_json(self.directory / "audit/feature_schema.json")
        state1 = fit_development(data1, self.plan, self.config, schema, context1)
        test_paths = list((self.directory / "synthetic_data/Device_0").rglob("*.csv"))
        originals = {p: p.read_bytes() for p in test_paths}
        try:
            for path in test_paths:
                path.write_text(",".join(f"f{i}" for i in range(115)) + "\n" + ",".join(["1e20"] * 115) + "\n")
            data2, context2 = self.make_data("invariance_b")
            state2 = fit_development(data2, self.plan, self.config, schema, context2)
            self.assertFalse(any(r["role"] == "test" for r in data1.accesses + data2.accesses))
            self.assertEqual(state1["prep"].sha256, state2["prep"].sha256)
            self.assertEqual(state1["thresholds"], state2["thresholds"])
            self.assertEqual(read_json(data1.output / "selected_models.json")["selected"]["RF"]["candidate"],
                             read_json(data2.output / "selected_models.json")["selected"]["RF"]["candidate"])
            for key, value in state1["ae"].state_dict().items():
                self.assertTrue(torch.equal(value, state2["ae"].state_dict()[key]))
            for first, second in zip(scores(state1["rf"], state1["ae"], state1["prep"], state1["validation_model"], 50),
                                     scores(state2["rf"], state2["ae"], state2["prep"], state2["validation_model"], 50)):
                np.testing.assert_array_equal(first, second)
        finally:
            for path, original in originals.items():
                path.write_bytes(original)
        # Now verify test can open after sealing, and tampering blocks it again.
        data1.unlock_test(data1.output / "artifacts", state1["seal"])
        test = data1.test_cache()
        self.assertEqual(len(test["x"]), 70)
        self.assertTrue(read_json(data1.output / "data_access_log.json")["test_features_read"])
        artifact = data1.output / "artifacts/thresholds.json"
        original = artifact.read_bytes()
        artifact.write_bytes(original + b" ")
        try:
            with self.assertRaises(ValueError):
                next(data1.chunks("Device_0/benign_traffic.csv"))
        finally:
            artifact.write_bytes(original)
        data1.arrays.close()
        data2.arrays.close()

    def test_full_worker_metrics_predictions_and_safe_resume(self):
        from run_experiment import completed_attempt, execute_job
        output = self.directory / "worker/attempt_001"
        execute_job(self.directory / "preparation", "binary/fold_01/seed_42", output)
        self.assertTrue(verify_completion(output, self.prepared["protocol_sha256"]))
        self.assertEqual(completed_attempt(output.parent, self.prepared["protocol_sha256"]), output)
        marker = read_json(output / "test_metrics.json")
        self.assertEqual(marker["0.01"]["E1"]["rows"], 70)
        index = read_json(output / "predictions/test/index.json")
        self.assertEqual(sum(p["rows"] for p in index["partitions"]), 70)
        with np.load(output / "predictions/test" / index["partitions"][0]["file"]) as part:
            self.assertIn("decision_0.01_E5", part.files)
            self.assertIn("overlap_float64_rf_train", part.files)
            self.assertIn("alert_group_0.01", part.files)
        # Recount subgroup confusion numbers directly from saved scores/masks.
        all_parts = [np.load(output / "predictions/test" / row["file"]) for row in index["partitions"]]
        try:
            labels = np.concatenate([p["classes"] for p in all_parts])
            pred = np.concatenate([p["decision_0.01_E1"] for p in all_parts])
            mask = np.concatenate([p["overlap_float64_rf_train"] for p in all_parts])
        finally:
            for part in all_parts:
                part.close()
        subgroup = next(r for r in read_csv(output / "test_subgroup_metrics.csv")
                        if r["feature_precision"] == "float64" and r["reference"] == "rf_train"
                        and r["group"] == "nonmatching" and r["class_id"] == "all"
                        and r["budget"] == "0.01" and r["method"] == "E1")
        from src.evaluate import binary_metrics
        direct = binary_metrics(labels[~mask] != 0, pred[~mask])
        for key in ("TP", "FP", "TN", "FN", "rows"):
            self.assertEqual(int(subgroup[key]), direct[key])
        changed = output / "test_metrics.json"
        original = changed.read_bytes()
        changed.write_bytes(original + b" ")
        try:
            with self.assertRaises(ValueError):
                completed_attempt(output.parent, self.prepared["protocol_sha256"])
        finally:
            changed.write_bytes(original)

    def test_subgroup_absent_benign_is_NA_and_no_rows_dropped(self):
        from src.evaluate import binary_metrics
        value = binary_metrics(np.ones(3), np.ones(3))
        self.assertIsNone(value["fpr"])
        self.assertEqual(value["TP"], 3)

    def test_summary_requires_complete_grid_and_aggregates_seed_then_device(self):
        base = dict(metrics_from_counts(dict(TP=8, FP=1, TN=9, FN=2)), macro_attack_recall=.8,
                    per_class={str(i): dict(support=10 if i in (0, 1) else 0,
                                           alert_rate=.1 if i == 0 else .8 if i == 1 else None) for i in range(11)})
        runs = [dict(fold_id=f"fold_{i:02d}", seed=seed, test_device=f"D{i}",
                     metrics={"0.01": {"E1": copy.deepcopy(base)}})
                for i in range(1, 10) for seed in (42, 43, 44)]
        with self.assertRaises(ValueError):
            aggregate_runs(runs[:-1], self.directory / "bad_summary", [42, 43, 44])
        # Different seed recalls must contribute equally, including the worst seed.
        runs[0]["metrics"]["0.01"]["E1"]["recall"] = .2
        aggregate_runs(runs, self.directory / "summary", [42, 43, 44])
        rows = read_csv(self.directory / "summary/metrics_by_device.csv")
        d1 = next(r for r in rows if r["device"] == "D1" and r["metric"] == "recall")
        self.assertAlmostEqual(float(d1["mean"]), .6)
        micro = read_csv(self.directory / "summary/micro_metrics_by_seed.csv")
        self.assertAlmostEqual(float(micro[0]["recall"]), .8)


if __name__ == "__main__":
    unittest.main()
