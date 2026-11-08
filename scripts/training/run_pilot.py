"""Exploratory RF binary + AE pilot. Test feature access is prohibited."""
from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil
from time import perf_counter

import joblib
import numpy as np
import torch

from src.analyze_duplicate_extent import load_manifest
from src.calibrate_thresholds import calibrate, select_single
from src.common import ROOT, CLASSES, digest, read_csv, read_json, write_csv, write_json
from src.decision_policy import decide
from src.evaluate import binary_metrics, evaluate, predictions
from src.overlap import overlap_counts
from src.pilot_data import PilotData
from src.preprocessing import AEPreprocessor
from src.train_ae import Autoencoder, errors, train_ae
from src.train_rf import attack_score, train_rf


def file_hash(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def peak_working_set():
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
                    *[(name, ctypes.c_size_t) for name in ("peak", "working", "peak_pool", "pool",
                                                          "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile")]]
    counts = Counters()
    counts.cb = ctypes.sizeof(counts)
    process = ctypes.windll.kernel32.GetCurrentProcess
    process.restype = wintypes.HANDLE
    query = ctypes.windll.psapi.GetProcessMemoryInfo
    query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    return int(counts.peak) if query(process(), ctypes.byref(counts), counts.cb) else None


def score_rf(model, cache, batch):
    out = np.empty(len(cache["x"]), dtype=np.float64)
    for start in range(0, len(out), batch):
        out[start:start + batch] = attack_score(model, cache["x"][start:start + batch])
    return out


def score_ae(model, prep, cache, batch):
    out = np.empty(len(cache["x"]), dtype=np.float64)
    for start in range(0, len(out), batch):
        out[start:start + batch] = errors(model, prep.transform(cache["x"][start:start + batch]), batch)
    return out


def run(config_path):
    config = read_json(config_path)
    if not config["pilot_allowed"] or config["benchmark_allowed"] or config["test_inference_allowed"]:
        raise ValueError("Only the explicitly permitted no-test pilot may run")
    plan = read_json(ROOT / "experiment_plan.json")
    recheck = read_json(ROOT / config["recheck_dir"] / "recheck_summary.json")
    if not recheck["prior_data_findings_applicable"] or recheck["byte_identical_csv_files"] != 89:
        raise ValueError("Pilot requires verified current dataset identity")
    audit, inventory = load_manifest(ROOT / config["audit_dir"])
    manifest_dir = ROOT / config["manifest_dir"]
    manifest = read_json(manifest_dir / "split_manifest.json")
    expected = manifest.pop("sha256")
    if digest(manifest) != expected:
        raise ValueError("Row manifest has changed")
    manifest["sha256"] = expected
    if (manifest["seed"] != config["seed"] or manifest["fold_id"] != config["fold_id"]
            or manifest["split_mode"] != "binary" or manifest["audit_manifest_sha256"] != audit["manifest_sha256"]):
        raise ValueError("Unexpected pilot identity or split")
    output = ROOT / config["output"]
    if output.exists():
        raise FileExistsError(f"Use a new pilot output directory: {output}")
    output.mkdir(parents=True)
    artifacts, candidates = output / "artifacts", output / "candidates"
    artifacts.mkdir()
    candidates.mkdir()
    start_run = perf_counter()
    torch.set_num_threads(config["torch_threads"])
    source_hashes = {p.relative_to(ROOT).as_posix(): file_hash(p) for p in [*sorted((ROOT / "src").glob("*.py")), ROOT / "run_pilot.py"]}
    run_config = dict(config, original_plan=plan, source_sha256=source_hashes,
                      addendum_sha256=file_hash(ROOT / config["addendum"]),
                      input_recheck_sha256=file_hash(ROOT / config["recheck_dir"] / "recheck_summary.json"),
                      row_manifest_npz_sha256=file_hash(manifest_dir / "row_manifest.npz"),
                      run_kind="exploratory_pilot_not_independent_test_result",
                      rf_fit_threads=config["rf_n_jobs"], rf_inference_threads=1)
    write_json(output / "run_config.json", run_config)
    run_manifest = dict(manifest, pilot_allowed=True, benchmark_allowed=False, test_inference_allowed=False,
                        training_data_ready=True, training_readiness_scope="exploratory_pilot_only",
                        original_diagnostic_training_data_ready=manifest["training_data_ready"],
                        original_diagnostic_manifest_sha256=expected, permission_basis=config["protocol_version"],
                        data_root=recheck["extracted_inspection_root"])
    run_manifest.pop("sha256")
    run_manifest["sha256"] = digest(run_manifest)
    write_json(output / "split_manifest.json", run_manifest)
    shutil.copyfile(manifest_dir / "row_manifest.npz", output / "row_manifest.npz")
    write_json(output / "protocol_lock.json", dict(version=config["protocol_version"], config_sha256=digest(run_config),
               addendum_sha256=run_config["addendum_sha256"], pilot_allowed=True, benchmark_allowed=False,
               test_inference_allowed=False, test_outcomes_opened=False))
    write_json(output / "environment.json", dict(python=platform.python_version(), platform=platform.platform(),
               executable=__import__("sys").executable, logical_cpus=os.cpu_count(),
               torch_threads=torch.get_num_threads(),
               packages={name: importlib.metadata.version(name) for name in ("numpy", "scikit-learn", "torch", "joblib")}))

    def progress(stage, **values):
        write_json(output / "progress.json", dict(stage=stage, elapsed_seconds=perf_counter() - start_run,
                                                  test_outcomes_opened=False, **values))

    schema = read_json(ROOT / config["audit_dir"] / "feature_schema.json")
    data = PilotData(recheck["extracted_inspection_root"], manifest, output / "row_manifest.npz", inventory,
                     schema["feature_names"], output, config["chunk_rows"])
    progress("building_train_cache")
    train = data.train_caches()
    progress("building_validation_model_cache")
    vm = data.validation_cache("validation_model")
    coverage = []
    for role, cache in [*train.items(), ("validation_model", vm)]:
        for cls, name in enumerate(CLASSES):
            coverage.append(dict(role=role, class_id=name, rows=int(np.sum(cache["classes"] == cls))))
    selection, timings = [], {}
    batch = config["inference_batch"]
    for depth in plan["rf"]["max_depth_candidates"]:
        for leaf in plan["rf"]["min_samples_leaf_candidates"]:
            name = f"rf_depth_{depth}_leaf_{leaf}"
            progress("training_RF_candidate", candidate=name)
            began = perf_counter()
            model = train_rf(train["rf_train"]["x"], (train["rf_train"]["classes"] != 0).astype(np.uint8),
                             seed=config["seed"], n_estimators=plan["rf"]["n_estimators"], max_depth=depth,
                             min_samples_leaf=leaf, n_jobs=config["rf_n_jobs"])
            model.n_jobs = 1  # Stable summation order for exact score round-trip and boundary handling.
            fit_seconds = perf_counter() - began
            scores = score_rf(model, vm, batch)
            np.save(candidates / f"{name}_validation_model_scores.npy", scores)
            point, search = select_single(scores, vm["classes"], "RF", config["primary_fpr_budget"])
            write_csv(candidates / f"{name}_temporary_threshold_search.csv", search)
            size = sum(tree.tree_.node_count for tree in model.estimators_)
            joblib.dump(model, candidates / f"{name}.joblib", compress=3)
            selection.append(dict(kind="RF", candidate=name, **point, size=size, fit_seconds=fit_seconds,
                                  architecture=f"depth={depth},leaf={leaf}", candidate_order=len(selection)))
            write_csv(output / "model_selection.csv", selection)
            print(f"RF candidate {name}: macro recall={point['macro_attack_recall']:.6f}, FPR={point['fpr']:.6f}", flush=True)
            del model, scores
            gc.collect()
    best_rf = min([r for r in selection if r["kind"] == "RF"],
                  key=lambda r: (-r["macro_attack_recall"], r["size"], r["candidate_order"]))
    progress("fitting_train_benign_preprocessing")
    fit, stop = train["ae_fit"], train["ae_stop"]
    prep = AEPreprocessor().fit(fit["x"], fit["classes"], fit["devices"], ["ae_fit"] * len(fit["x"]))
    joblib.dump(prep, artifacts / "ae_preprocessing.joblib")
    fit_z, stop_z = prep.transform(fit["x"]), prep.transform(stop["x"])
    ae_cfg = plan["ae"]
    for architecture in ae_cfg["architecture_candidates"]:
        name = "ae_" + "_".join(map(str, architecture))
        began = perf_counter()
        def epoch_callback(info):
            progress("training_AE_candidate", candidate=name, **info)
            if info["epoch"] == 1 or info["epoch"] % 10 == 0:
                print(f"{name} epoch {info['epoch']}: stop loss={info['equal_device_stop_loss']:.6f}", flush=True)
        model, history = train_ae(fit_z, stop_z, stop["devices"], fit["classes"], stop["classes"],
                                  architecture=architecture, seed=config["seed"], epochs=ae_cfg["max_epochs"],
                                  patience=ae_cfg["patience"], batch_size=ae_cfg["batch_size"],
                                  learning_rate=ae_cfg["learning_rate"], progress_callback=epoch_callback)
        fit_seconds = perf_counter() - began
        scores = score_ae(model, prep, vm, batch)
        np.save(candidates / f"{name}_validation_model_scores.npy", scores)
        point, search = select_single(scores, vm["classes"], "AE", config["primary_fpr_budget"])
        write_csv(candidates / f"{name}_temporary_threshold_search.csv", search)
        write_json(candidates / f"{name}_history.json", history)
        torch.save(model.state_dict(), candidates / f"{name}.pt")
        size = sum(p.numel() for p in model.parameters())
        selection.append(dict(kind="AE", candidate=name, **point, size=size, fit_seconds=fit_seconds,
                              architecture="_".join(map(str, architecture)), candidate_order=len(selection)))
        write_csv(output / "model_selection.csv", selection)
        print(f"AE candidate {name}: macro recall={point['macro_attack_recall']:.6f}, FPR={point['fpr']:.6f}", flush=True)
        del model, scores
        gc.collect()
    del fit_z, stop_z
    best_ae = min([r for r in selection if r["kind"] == "AE"],
                  key=lambda r: (-r["macro_attack_recall"], r["size"], r["candidate_order"]))
    selected_architecture = list(map(int, best_ae["architecture"].split("_")))
    shutil.copyfile(candidates / f"{best_rf['candidate']}.joblib", artifacts / "rf_binary.joblib")
    shutil.copyfile(candidates / f"{best_ae['candidate']}.pt", artifacts / "ae_weights.pt")
    write_json(artifacts / "ae_architecture.json", selected_architecture)
    write_json(artifacts / "feature_schema.json", schema)
    rf = joblib.load(artifacts / "rf_binary.joblib")
    ae = Autoencoder(selected_architecture)
    ae.load_state_dict(torch.load(artifacts / "ae_weights.pt", map_location="cpu", weights_only=True))
    write_json(output / "selected_models.json", dict(RF=best_rf, AE=best_ae, scaler_sha256=prep.sha256,
               selection_role="validation_model", primary_budget=config["primary_fpr_budget"],
               missing_validation_model_classes=[CLASSES[i] for i in range(11) if not np.any(vm["classes"] == i)],
               weights_frozen_before_validation_threshold=True))
    frozen_artifacts = {p.name: file_hash(p) for p in artifacts.iterdir()}
    progress("building_validation_threshold_cache_after_selection")
    vt = data.validation_cache("validation_threshold")
    coverage.extend(dict(role="validation_threshold", class_id=name, rows=int(np.sum(vt["classes"] == cls)))
                    for cls, name in enumerate(CLASSES))
    write_csv(output / "training_and_validation_counts.csv", coverage)
    progress("calibrating_thresholds")
    rf_vt, ae_vt = score_rf(rf, vt, batch), score_ae(ae, prep, vt, batch)
    rf_vm = np.load(candidates / f"{best_rf['candidate']}_validation_model_scores.npy")
    ae_vm = np.load(candidates / f"{best_ae['candidate']}_validation_model_scores.npy")
    thresholds, search = calibrate(rf_vt, ae_vt, vt["classes"], config["fpr_budgets"])
    write_csv(output / "threshold_search.csv", search)
    write_json(artifacts / "thresholds.json", thresholds)
    primary = thresholds["budgets"][str(config["primary_fpr_budget"]) ]
    validation_metrics = {role: {budget: evaluate(r, a, cache["classes"], points)
                                for budget, points in thresholds["budgets"].items()}
                          for role, cache, r, a in (("validation_model", vm, rf_vm, ae_vm),
                                                    ("validation_threshold", vt, rf_vt, ae_vt))}
    write_json(output / "validation_metrics.json", validation_metrics)
    both = validation_metrics["validation_threshold"][str(config["primary_fpr_budget"])]["E4"]
    high = both["fpr"] <= .001 and both["precision"] is not None and both["precision"] >= .95 and both["TP"] + both["FP"] >= 100
    policy = dict(version="ML1-pilot-policy-v2", comparator=">=", model_version=config["protocol_version"],
                  high_severity_validated=bool(high), validation_group_support=both["TP"] + both["FP"],
                  validation_group_metrics=both, deployment_ready=False,
                  note="Experimental policy evidence from threshold-selection data only; no independent test evaluation")
    write_json(artifacts / "policy.json", policy)
    overlap_rows, subgroup_rows = [], []
    for role, cache, r, a in (("validation_model", vm, rf_vm, ae_vm), ("validation_threshold", vt, rf_vt, ae_vt)):
        for precision, hash_name in (("float64", "hash64"), ("float32_before_AE_transform", "hash32")):
            references = {u: train[u][hash_name] for u in ("rf_train", "ae_fit", "ae_stop")}
            references["union_train_uses"] = np.concatenate(list(references.values()))
            if role == "validation_threshold":
                references["validation_model_used_for_selection"] = vm[hash_name]
                references["all_prior_development_exposure"] = np.r_[references["union_train_uses"], vm[hash_name]]
            for name, ref in references.items():
                mask, records = overlap_counts(cache[hash_name], cache["classes"], ref, CLASSES)
                overlap_rows.extend(dict(role=role, precision=precision, reference=name, **record) for record in records)
                if precision == "float32_before_AE_transform":
                    np.save(output / "cache" / role / f"overlap_{name}.npy", mask)
                    for group, subset in (("matching", mask), ("nonmatching", ~mask)):
                        for method, point in primary.items():
                            pred = predictions(r, a, point)
                            subgroup_rows.append(dict(role=role, reference=name, group=group, method=method,
                                                      **binary_metrics(cache["classes"][subset] != 0, pred[subset])))
                            for cls, class_name in enumerate(CLASSES):
                                selected = subset & (cache["classes"] == cls)
                                n = int(selected.sum())
                                subgroup_rows.append(dict(role=role, reference=name, group=group + ":" + class_name,
                                                          method=method, **binary_metrics(cache["classes"][selected] != 0, pred[selected])))
    write_csv(output / "actual_sample_overlap.csv", overlap_rows)
    write_csv(output / "validation_subgroup_metrics.csv", subgroup_rows)
    for role, cache, r, a in (("validation_model", vm, rf_vm, ae_vm), ("validation_threshold", vt, rf_vt, ae_vt)):
        np.savez_compressed(output / f"{role}_predictions.npz", file_id=cache["file_id"], row_index=cache["row_index"],
                            classes=cache["classes"], rf_score=r, ae_error=a)
    codes, _ = decide(rf_vt, ae_vt, float(primary["E3"]["rf_threshold"]), float(primary["E3"]["ae_threshold"]), high)
    alert_rows = []
    for code in ("BOTH_ALERT", "RF_ONLY", "AE_ONLY", "NO_ALERT"):
        group = codes == code
        metric = binary_metrics(vt["classes"] != 0, group)
        alert_rows.append(dict(decision_code=code, support=int(group.sum()), **metric))
    write_csv(output / "alert_groups.csv", alert_rows)
    indices = np.linspace(0, len(vm["x"]) - 1, min(1000, len(vm["x"])), dtype=int)
    x = np.asarray(vm["x"][indices])
    before_rf = attack_score(rf, x)
    before_ae = errors(ae, prep.transform(x), batch)
    restored_rf, restored_prep = joblib.load(artifacts / "rf_binary.joblib"), joblib.load(artifacts / "ae_preprocessing.joblib")
    restored_ae = Autoencoder(selected_architecture)
    restored_ae.load_state_dict(torch.load(artifacts / "ae_weights.pt", map_location="cpu", weights_only=True))
    np.testing.assert_array_equal(before_rf, attack_score(restored_rf, x))
    np.testing.assert_allclose(before_ae, errors(restored_ae, restored_prep.transform(x), batch), rtol=1e-6, atol=1e-7)
    for name, sha in frozen_artifacts.items():
        if file_hash(artifacts / name) != sha:
            raise ValueError("Model/scaler/schema artifact changed during calibration")
    np.savez_compressed(output / "roundtrip_reference.npz", x=x, rf_score=before_rf, ae_error=before_ae)
    write_json(output / "artifact_roundtrip.json", dict(status="passed", rows=len(x), rf="exact", ae_rtol=1e-6,
               ae_atol=1e-7, weights_and_scaler_unchanged_during_validation=True))
    # Inference measurements exclude CSV IO. Complete pipeline time is separately recorded.
    timing_rows = []
    for n, repeats in ((1, 100), (min(1000, len(x)), 10)):
        durations = []
        for _ in range(repeats):
            began = perf_counter()
            attack_score(rf, x[:n])
            errors(ae, prep.transform(x[:n]), batch)
            durations.append(perf_counter() - began)
        timing_rows.append(dict(batch_size=n, repeats=repeats, p50_seconds=float(np.quantile(durations, .5)),
                                p95_seconds=float(np.quantile(durations, .95)),
                                rows_per_second=n / float(np.mean(durations))))
    performance = dict(total_pipeline_seconds=perf_counter() - start_run, inference=timing_rows,
                       peak_working_set_bytes=peak_working_set(), artifacts_bytes=sum(p.stat().st_size for p in artifacts.iterdir()),
                       rf_fit_threads=config["rf_n_jobs"], rf_inference_threads=1, torch_threads=config["torch_threads"])
    write_json(output / "performance.json", performance)
    write_json(output / "artifact_manifest.json", dict(files={p.name: file_hash(p) for p in artifacts.iterdir()},
               deployment_ready=False, test_evaluated=False, protocol_version=config["protocol_version"]))
    if any(read["role"] == "test" for read in data.accesses):
        raise AssertionError("Test was accessed")
    write_json(output / "pilot_summary.json", dict(status="complete", selected_RF=best_rf["candidate"],
               selected_AE=best_ae["candidate"], run_kind="exploratory_pilot", test_outcomes_opened=False,
               source_rows_modified=False, benchmark_complete=False, deployment_ready=False,
               training_counts={u: len(cache["x"]) for u, cache in train.items()},
               validation_counts=dict(validation_model=len(vm["x"]), validation_threshold=len(vt["x"])),
               primary_thresholds=primary, primary_validation_threshold_metrics=validation_metrics["validation_threshold"]["0.01"],
               limitations=["No held-out test evaluated", "Recording independence unverified despite disjoint device IDs",
                            "Model-selection validation has no Mirai", "Calibration metrics are selection-biased development metrics"],
               elapsed_seconds=performance["total_pipeline_seconds"]))
    progress("complete")
    print(f"Pilot complete: {output}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/pilot_binary_v1.json")
    args = parser.parse_args()
    run(args.config)
