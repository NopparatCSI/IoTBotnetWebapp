"""Synthetic-only model smoke test. Never reads dataset features or held-out test outcomes."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
from pathlib import Path
import platform
from time import perf_counter

import joblib
import numpy as np
import torch

from src.common import ROOT, write_json
from src.decision_policy import decide
from src.preprocessing import AEPreprocessor
from src.train_ae import Autoencoder, errors, train_ae
from src.train_rf import attack_score, train_rf


def smoke(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Use a new smoke output directory: {output}")
    output.mkdir(parents=True)
    artifact_dir = output / "artifacts"
    artifact_dir.mkdir()
    started = perf_counter()
    torch.set_num_threads(2)
    rng = np.random.default_rng(42)
    # Six train devices with exactly equal contributions to AE fit and stopping.
    fit = rng.normal(size=(6 * 128, 115)).astype(np.float32)
    stop = rng.normal(size=(6 * 32, 115)).astype(np.float32)
    fit[:, 0], stop[:, 0] = 0, 0
    fit_devices = np.repeat(np.arange(6), 128)
    stop_devices = np.repeat(np.arange(6), 32)
    scaler = AEPreprocessor().fit(fit, np.zeros(len(fit)), fit_devices, ["ae_fit"] * len(fit))
    assert scaler.scaler.scale_[0] == 1
    frozen_hash = scaler.sha256
    zfit, zstop = scaler.transform(fit), scaler.transform(stop)
    model, history = train_ae(zfit, zstop, stop_devices, np.zeros(len(fit)), np.zeros(len(stop)),
                              epochs=3, patience=2, batch_size=128)
    attacks = rng.normal(2, 1, size=(6 * 128, 115)).astype(np.float32)
    xrf = np.concatenate([fit, attacks])
    labels = np.r_[np.zeros(len(fit), dtype=int), np.ones(len(attacks), dtype=int)]
    rf = train_rf(xrf, labels, n_estimators=12, max_depth=6, n_jobs=2)
    # Exercise actual classes_ mapping; string benign is not at index zero here.
    multiclass_labels = np.r_[np.repeat("z_benign", len(fit)),
                              np.asarray([f"a_attack_{i % 10}" for i in range(len(attacks))])]
    multi = train_rf(xrf, multiclass_labels, n_estimators=12, max_depth=6, n_jobs=2)
    assert list(multi.classes_).index("z_benign") != 0
    development = rng.normal(size=(64, 115)).astype(np.float32)
    before_rf = attack_score(rf, development)
    before_multi = attack_score(multi, development, "z_benign")
    before_ae = errors(model, scaler.transform(development))
    scaler.transform(np.full((2, 115), 1e20, dtype=np.float32))
    assert scaler.sha256 == frozen_hash
    joblib.dump(rf, artifact_dir / "rf_binary.joblib")
    joblib.dump(multi, artifact_dir / "rf_multiclass.joblib")
    joblib.dump(scaler, artifact_dir / "ae_preprocessing.joblib")
    torch.save(model.state_dict(), artifact_dir / "ae_weights.pt")
    restored = Autoencoder(model.architecture)
    restored.load_state_dict(torch.load(artifact_dir / "ae_weights.pt", map_location="cpu", weights_only=True))
    loaded_scaler = joblib.load(artifact_dir / "ae_preprocessing.joblib")
    after_ae = errors(restored, loaded_scaler.transform(development))
    np.testing.assert_allclose(before_ae, after_ae, rtol=1e-6, atol=1e-7)
    np.testing.assert_array_equal(before_rf, attack_score(joblib.load(artifact_dir / "rf_binary.joblib"), development))
    np.testing.assert_array_equal(before_multi, attack_score(joblib.load(artifact_dir / "rf_multiclass.joblib"),
                                                          development, "z_benign"))
    codes, _ = decide([.5, .5, .49, .49, np.nan], [1., .9, 1., .9, 1.], .5, 1.)
    assert codes.tolist() == ["BOTH_ALERT", "RF_ONLY", "AE_ONLY", "NO_ALERT", "UNEVALUABLE"]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in artifact_dir.iterdir()}
    report = dict(status="passed", run_kind="synthetic_smoke_only_not_research_result",
                  dataset_features_read=False, test_outcomes_opened=False, deployment_ready=False,
                  seed=42, rf_trees=12, ae_max_epochs=3, architecture=model.architecture,
                  scaler_sha256=scaler.sha256, artifact_hashes=hashes, ae_training=history,
                  round_trip_tolerance=dict(ae_rtol=1e-6, ae_atol=1e-7, rf="exact"),
                  elapsed_seconds=perf_counter() - started,
                  python=platform.python_version(), executable=__import__("sys").executable,
                  packages={name: importlib.metadata.version(name) for name in ("numpy", "scikit-learn", "torch", "joblib")},
                  checks=["binary_rf", "eleven_class_rf_real_classes_order", "benign_only_ae",
                          "equal_device_scaler", "zero_variance_scale_one", "no_inference_refit_or_clipping",
                          "artifact_round_trip", "four_decisions_inclusive_threshold", "missing_score_unevaluable"])
    write_json(output / "smoke_report.json", report)
    print(f"Synthetic smoke passed: {output / 'smoke_report.json'}", flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "smoke_v1")
    args = parser.parse_args()
    smoke(args.output)
