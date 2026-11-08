"""Independent-process verification of the trusted artifacts made by run_pilot.py."""
import argparse
import hashlib
from pathlib import Path

import joblib
import numpy as np
import torch

from src.common import ROOT, read_json, write_json
from src.evaluate import binary_metrics, predictions
from src.train_ae import Autoencoder, errors
from src.train_rf import attack_score


def verify(directory):
    directory = Path(directory).resolve()
    registry = read_json(directory / "artifact_manifest.json")
    config = read_json(directory / "run_config.json")
    for name, expected in registry["files"].items():
        with (directory / "artifacts" / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(f"Artifact checksum mismatch: {name}")
    for source, expected in config["source_sha256"].items():
        snapshot = directory / "source_snapshot" / source
        with (snapshot if snapshot.exists() else ROOT / source).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(f"Training source changed since run: {source}")
    torch.set_num_threads(config["torch_threads"])
    artifacts = directory / "artifacts"
    rf = joblib.load(artifacts / "rf_binary.joblib")
    prep = joblib.load(artifacts / "ae_preprocessing.joblib")
    ae = Autoencoder(read_json(artifacts / "ae_architecture.json"))
    ae.load_state_dict(torch.load(artifacts / "ae_weights.pt", map_location="cpu", weights_only=True))
    with np.load(directory / "roundtrip_reference.npz", allow_pickle=False) as data:
        np.testing.assert_array_equal(data["rf_score"], attack_score(rf, data["x"]))
        np.testing.assert_allclose(data["ae_error"], errors(ae, prep.transform(data["x"]), config["inference_batch"]),
                                   rtol=1e-6, atol=1e-7)
        reference_rows = len(data["x"])
    thresholds = read_json(artifacts / "thresholds.json")
    recorded = read_json(directory / "validation_metrics.json")["validation_threshold"]
    with np.load(directory / "validation_threshold_predictions.npz", allow_pickle=False) as data:
        for budget, methods in thresholds["budgets"].items():
            for key, point in methods.items():
                predicted = predictions(data["rf_score"], data["ae_error"], point)
                actual = binary_metrics(data["classes"] != 0, predicted)
                assert actual["fpr"] <= float(budget)
                assert actual["fpr"] == point["fpr"]
                for count in ("TP", "FP", "TN", "FN"):
                    assert actual[count] == recorded[budget][key][count]
    log = read_json(directory / "data_access_log.json")
    assert not log["test_features_read"] and all(r["role"] != "test" for r in log["reads"])
    assert not read_json(directory / "pilot_summary.json")["test_outcomes_opened"]
    result = dict(status="passed", verification_process="independent", artifact_hashes_checked=True,
                  recorded_training_source_hashes_checked=True, roundtrip_rows=reference_rows,
                  rf_score_tolerance="exact", ae_rtol=1e-6, ae_atol=1e-7,
                  all_five_methods_all_three_budgets_recounted=True, test_features_read=False)
    write_json(directory / "independent_artifact_verification.json", result)
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "results/pilot_binary_v1")
    verify(parser.parse_args().run)
