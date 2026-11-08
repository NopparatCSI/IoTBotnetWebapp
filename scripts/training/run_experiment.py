"""Prepare by default. Real benchmark execution requires `run --execute`."""
from __future__ import annotations

import argparse
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from time import perf_counter
import traceback

import numpy as np

from src.benchmark_protocol import (check_seal, completion_record, prepare, sha256,
                                    verify_completion, verify_preparation)
from src.common import CLASSES, ROOT, digest, read_json, write_csv, write_json


def completed_attempt(job_dir, protocol_sha256):
    completed = [p for p in sorted(Path(job_dir).glob("attempt_*")) if verify_completion(p, protocol_sha256)]
    if len(completed) > 1:
        raise ValueError("Multiple completed attempts: refusing to choose a favorable run")
    return completed[0] if completed else None


def execute_job(preparation, job_id, output):
    """Called only by the explicitly activated worker, once per process."""
    from src.analyze_duplicate_extent import load_manifest
    from src.benchmark_data import BenchmarkData
    from src.benchmark_reporting import report_role
    from src.benchmark_training import fit_development, scores
    from src.train_ae import errors
    from src.train_rf import attack_score
    from run_pilot import peak_working_set

    preparation, output = Path(preparation), Path(output)
    verified = verify_preparation(preparation)
    lock = read_json(preparation / "protocol_lock.json")
    config = lock["config"]
    jobs = read_json(preparation / "jobs.json")
    job = next(j for j in jobs if j["job_id"] == job_id)
    # Reserved multiclass-comparison jobs are intentionally absent from jobs.json.
    if job["reserved_comparison"] or job["split_mode"] != "binary":
        raise ValueError("Only primary binary jobs are implemented by this command")
    output.mkdir(parents=True, exist_ok=False)
    started = perf_counter()
    try:
        manifest_path, rows_path = ROOT / job["manifest_path"], ROOT / job["rows_path"]
        manifest = read_json(manifest_path)
        original_manifest_sha256 = manifest.pop("sha256")
        manifest.update(original_diagnostic_manifest_sha256=original_manifest_sha256,
                        original_diagnostic_training_data_ready=manifest["training_data_ready"],
                        training_data_ready=True, training_readiness_scope="device_benchmark_recording_independence_unverified",
                        protocol_sha256=verified["protocol_sha256"])
        manifest["sha256"] = digest(manifest)
        audit, inventory = load_manifest(ROOT / config["audit_dir"])
        schema = read_json(ROOT / config["audit_dir"] / "feature_schema.json")
        shutil.copyfile(rows_path, output / "row_manifest.npz")
        write_json(output / "split_manifest.json", manifest)
        shutil.copytree(preparation / "source_snapshot", output / "source_snapshot")
        write_json(output / "run_config.json", dict(config=config, original_plan=lock["original_plan"],
                   protocol_sha256=verified["protocol_sha256"], job=job))
        write_json(output / "environment.json", dict(python=platform.python_version(), platform=platform.platform(),
                   executable=sys.executable, logical_cpus=os.cpu_count(),
                   packages={p: importlib.metadata.version(p) for p in ("numpy", "scikit-learn", "torch", "joblib")}))
        write_csv(output / "source_inventory.csv", inventory)
        context = dict(protocol_sha256=verified["protocol_sha256"], job_id=job_id, fold_id=job["fold_id"],
                       seed=job["seed"], devices=manifest["devices"], split_manifest_sha256=manifest["sha256"],
                       row_manifest_sha256=sha256(output / "row_manifest.npz"),
                       audit_manifest_sha256=audit["manifest_sha256"])
        data = BenchmarkData(lock["data_root"], manifest, output / "row_manifest.npz", inventory,
                             schema["feature_names"], output, config["chunk_rows"])
        state = fit_development(data, lock["original_plan"], config, schema, context)
        development_seconds = state["development_seconds"]
        for role in ("validation_model", "validation_threshold"):
            r, a = scores(state["rf"], state["ae"], state["prep"], state[role], config["inference_batch"])
            report_role(output, role, state[role], r, a, state, config)
        check_seal(output / "artifacts", state["seal"])
        write_json(output / "progress.json", dict(stage="frozen_before_test", test_outcomes_opened=False))
        data.unlock_test(output / "artifacts", state["seal"])
        before_test = perf_counter()
        test = data.test_cache()
        test_cache_seconds = perf_counter() - before_test
        began_inference = perf_counter()
        r, a = scores(state["rf"], state["ae"], state["prep"], test, config["inference_batch"])
        test_inference_seconds = perf_counter() - began_inference
        metrics, comparison = report_role(output, "test", test, r, a, state, config)
        check_seal(output / "artifacts", state["seal"])
        coverage = []
        for role, cache in [(u, state["train"][u]) for u in ("rf_train", "ae_fit", "ae_stop")] + [
                ("validation_model", state["validation_model"]), ("validation_threshold", state["validation_threshold"]), ("test", test)]:
            coverage.extend(dict(role=role, class_id=name, evaluated_rows=int(np.sum(cache["classes"] == cls)))
                            for cls, name in enumerate(CLASSES))
        write_csv(output / "coverage.csv", coverage)
        timings = []
        for n, repeats in ((1, 100), (min(1000, len(test["x"])), 10)):
            x = np.asarray(test["x"][:n])
            durations = []
            for _ in range(repeats):
                began = perf_counter()
                attack_score(state["rf"], x)
                errors(state["ae"], state["prep"].transform(x), config["inference_batch"])
                durations.append(perf_counter() - began)
            timings.append(dict(batch=n, repeats=repeats, p50_seconds=float(np.quantile(durations, .5)),
                                p95_seconds=float(np.quantile(durations, .95)), rows_per_second=n / float(np.mean(durations))))
        write_json(output / "performance.json", dict(total_pipeline_seconds=perf_counter() - started,
                   development_seconds=development_seconds, test_cache_seconds=test_cache_seconds,
                   test_inference_seconds=test_inference_seconds, latency=timings,
                   peak_working_set_bytes=peak_working_set(),
                   artifacts_bytes=sum(p.stat().st_size for p in (output / "artifacts").iterdir()),
                   excludes_packet_feature_extraction=True))
        write_json(output / "result.json", dict(fold_id=job["fold_id"], seed=job["seed"], test_device=job["test_device"],
                   job_id=job_id, metrics=metrics, comparison=comparison, protocol_sha256=verified["protocol_sha256"],
                   source_rows_modified=False, physical_recording_independence="unverified", deployment_ready=False))
        check_seal(output / "artifacts", state["seal"])
        verify_preparation(preparation)
        completion_record(output, verified["protocol_sha256"])
    except Exception:
        write_json(output / "failure.json", dict(status="failed", traceback=traceback.format_exc(),
                   note="Incomplete attempt; never include in summary or select the best retry"))
        raise


def run_benchmark(preparation, execute=False):
    if not execute:
        raise PermissionError("Preparation only. Real benchmark needs run --execute after it is requested.")
    preparation = Path(preparation).resolve()
    verified = verify_preparation(preparation)
    lock = read_json(preparation / "protocol_lock.json")
    jobs = read_json(preparation / "jobs.json")
    output = ROOT / lock["config"]["benchmark_output"]
    output.mkdir(parents=True, exist_ok=True)
    identity_path = output / "run_identity.json"
    identity = dict(protocol_sha256=verified["protocol_sha256"], preparation=str(preparation))
    if identity_path.exists() and read_json(identity_path) != identity:
        raise ValueError("Output belongs to another locked protocol; use a new output version")
    write_json(identity_path, identity)
    for job in jobs:
        job_dir = output / job["fold_id"] / f"seed_{job['seed']}"
        if completed_attempt(job_dir, verified["protocol_sha256"]):
            print(f"Verified complete; skip {job['job_id']}", flush=True)
            continue
        job_dir.mkdir(parents=True, exist_ok=True)
        # Directory allocation never overwrites an earlier failed attempt.
        attempts = [int(p.name.removeprefix("attempt_")) for p in job_dir.glob("attempt_*") if p.is_dir()]
        attempt = job_dir / f"attempt_{max(attempts, default=0) + 1:03d}"
        subprocess.run([sys.executable, str(ROOT / "run_experiment.py"), "_job", "--execute",
                        "--preparation", str(preparation), "--job-id", job["job_id"], "--output", str(attempt)],
                       cwd=ROOT, check=True)
    return summarize(preparation)


def summarize(preparation):
    from src.benchmark_reporting import aggregate_runs
    preparation = Path(preparation)
    verified = verify_preparation(preparation)
    lock = read_json(preparation / "protocol_lock.json")
    output = ROOT / lock["config"]["benchmark_output"]
    runs = []
    for job in read_json(preparation / "jobs.json"):
        attempt = completed_attempt(output / job["fold_id"] / f"seed_{job['seed']}", verified["protocol_sha256"])
        if attempt is None:
            raise ValueError(f"Incomplete benchmark; missing {job['job_id']}. No partial headline summary.")
        result = read_json(attempt / "result.json")
        if result["job_id"] != job["job_id"] or result["protocol_sha256"] != verified["protocol_sha256"]:
            raise ValueError("Result identity differs from expected job")
        result["performance"] = read_json(attempt / "performance.json")
        runs.append(result)
    result = aggregate_runs(runs, output / "summary", lock["config"]["seeds"])
    write_json(output / "summary" / "status.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["prepare", "verify", "run", "summarize", "_job"], default="prepare")
    parser.add_argument("--config", type=Path, default=ROOT / "configs/benchmark_binary_v1.json")
    parser.add_argument("--preparation", type=Path, default=ROOT / "results/benchmark_preparation_v1")
    parser.add_argument("--execute", action="store_true", help="Explicitly activate a real benchmark; not needed for preparation")
    parser.add_argument("--job-id")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        result = prepare(args.config)
    elif args.command == "verify":
        result = verify_preparation(args.preparation)
    elif args.command == "run":
        result = run_benchmark(args.preparation, args.execute)
    elif args.command == "summarize":
        result = summarize(args.preparation)
    else:
        if not args.execute or not args.job_id or not args.output:
            parser.error("Worker needs --execute, --job-id and --output")
        result = execute_job(args.preparation, args.job_id, args.output)
    print(result, flush=True)


if __name__ == "__main__":
    main()
