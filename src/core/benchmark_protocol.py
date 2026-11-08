"""Prepare and verify benchmark locks using metadata/row identities only."""
from collections import Counter
import hashlib
import importlib.metadata
from pathlib import Path
import platform
import shutil

import numpy as np

from .analyze_duplicate_extent import load_manifest
from .common import CLASSES, ROOT, digest, read_csv, read_json, validate_splits, write_csv, write_json
from .prepare_splits import check_binary_rotation, multiclass_split


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def runtime_versions():
    return dict(python=platform.python_version(),
                packages={p: importlib.metadata.version(p) for p in ("numpy", "scikit-learn", "torch", "joblib")})


def verify_record(record):
    value = dict(record)
    expected = value.pop("sha256")
    if digest(value) != expected:
        raise ValueError("Manifest/lock digest changed")
    return record


def validate_rows(manifest, rows_path, inventory, plan):
    """Validate provenance, exact role coverage, sampling bounds and AE gap."""
    verify_record(manifest)
    by_source = {r["source_file"]: r for r in inventory}
    roles = manifest["devices"]
    expected_uses = {"rf_train", "ae_fit", "ae_stop", "ae_gap", "evaluation_full_valid"}
    keys, seen, ae_counts = set(), set(), {"ae_fit": [], "ae_stop": []}
    with np.load(rows_path, allow_pickle=False) as arrays:
        for entry in manifest["entries"]:
            source, use = entry["source_file"], entry["use"]
            identity = (source, use)
            if identity in seen or use not in expected_uses:
                raise ValueError("Duplicate/unexpected manifest entry")
            seen.add(identity)
            audited = by_source[source]
            for field in ("device_id", "class_id", "sha256", "label"):
                if entry[field] != audited[field]:
                    raise ValueError(f"Entry differs from audit: {source}, {field}")
            role = roles[entry["device_id"]]
            if entry["role"] != role:
                raise ValueError("Row role differs from device split")
            if role != "train":
                if (use != "evaluation_full_valid" or not entry.get("all_valid_rows")
                        or entry["count"] != audited["valid_rows"] or "rows_key" in entry):
                    raise ValueError("Evaluation must include all valid rows")
                continue
            if use == "evaluation_full_valid":
                raise ValueError("Train entry incorrectly marked evaluation")
            key = entry["rows_key"]
            if key in keys:
                raise ValueError("Sampling array key reused")
            keys.add(key)
            positions = arrays[key]
            if (positions.dtype.kind not in "iu" or positions.ndim != 1 or len(positions) != entry["count"]
                    or not len(positions) or np.any(np.diff(positions.astype(np.int64)) <= 0)
                    or positions[0] < 0 or positions[-1] >= audited["row_count"]):
                raise ValueError("Invalid, duplicate, unordered or out-of-range sampled row")
            invalid = np.load(audited["invalid_indices_path"], allow_pickle=False)
            if use != "ae_gap" and np.intersect1d(positions, invalid).size:
                raise ValueError("Invalid rows were sampled for training")
            if use == "rf_train":
                cap = manifest["rf_class_caps"][entry["class_id"]]
                if entry["count"] != cap:
                    raise ValueError("RF class/device sampling no longer balanced")
            else:
                if entry["label"] != 0:
                    raise ValueError("AE fit/stop/gap must be benign")
                boundary = int(audited["row_count"] * plan["ae_early_stopping_split"]["boundary_fraction"])
                fit_end = boundary - plan["ae_early_stopping_split"]["excluded_rows_before_boundary"]
                spans = {"ae_fit": [0, fit_end], "ae_stop": [boundary, audited["row_count"]],
                         "ae_gap": [fit_end, boundary]}
                lo, hi = spans[use]
                if entry["raw_row_span_half_open"] != [lo, hi] or positions[0] < lo or positions[-1] >= hi:
                    raise ValueError("AE fit/stop/gap boundary violation")
                if use == "ae_gap":
                    if not np.array_equal(positions, np.arange(lo, hi)):
                        raise ValueError("AE gap changed")
                else:
                    ae_counts[use].append(len(positions))
        if keys != set(arrays.files):
            raise ValueError("Unreferenced/missing row identity arrays")
    expected = set()
    for row in inventory:
        role = roles[row["device_id"]]
        expected.add((row["source_file"], "rf_train" if role == "train" else "evaluation_full_valid"))
        if role == "train" and row["label"] == 0:
            expected.update((row["source_file"], use) for use in ("ae_fit", "ae_stop", "ae_gap"))
    if seen != expected:
        raise ValueError("Missing or extra source/use entries")
    for use, counts in ae_counts.items():
        if len(counts) != 6 or len(set(counts)) != 1:
            raise ValueError("AE sampling must have six equally represented training devices")
        cap_name = "ae_fit_benign_per_device" if use == "ae_fit" else "ae_stop_benign_per_device"
        if counts[0] > plan["pilot_sampling_caps"][cap_name]:
            raise ValueError("AE sampling exceeds original planned cap")
    for name, count in manifest["rf_class_caps"].items():
        cap_name = "rf_train_benign_per_device" if name == "benign" else "rf_train_attack_per_file"
        if count > plan["pilot_sampling_caps"][cap_name]:
            raise ValueError("RF sampling exceeds original planned cap")


def prepare(config_path, root=ROOT):
    root, config_path = Path(root), Path(config_path).resolve()
    config = read_json(config_path)
    plan_path = root / config["original_plan"]
    plan = read_json(plan_path)
    if config["seeds"] != plan["seeds"]["benchmark"] or config["primary_split_mode"] != "binary":
        raise ValueError("Unexpected benchmark seeds or primary split")
    if config["fpr_budgets"] != plan["threshold_selection"]["sensitivity_fpr_budgets"]:
        raise ValueError("Benchmark FPR budgets differ from original plan")
    audit_dir, split_dir = root / config["audit_dir"], root / config["split_dir"]
    audit, inventory = load_manifest(audit_dir)
    if audit["status"] != "complete":
        raise ValueError("Complete audited metadata required")
    recheck = read_json(root / config["recheck_dir"] / "recheck_summary.json")
    if recheck["previous_manifest_sha256"] != audit["manifest_sha256"] or recheck["byte_identical_csv_files"] != len(inventory):
        raise ValueError("Dataset recheck does not match audit")
    devices = sorted({r["device_id"] for r in inventory})
    binary = read_csv(split_dir / "split_plan_binary.csv")
    multi = read_csv(split_dir / "split_plan_multiclass.csv")
    validate_splits(binary, devices)
    validate_splits(multi, devices)
    check_binary_rotation(binary, devices)
    if binary != read_csv(root / plan["split"]["manifest"]) or multi != multiclass_split(inventory, devices):
        raise ValueError("Saved splits differ from predeclared split rules")
    output = root / config["preparation_output"]
    if output.exists():
        raise FileExistsError("Preparation exists; verify it or use a new version")
    jobs, reserved, coverage, bound_paths = [], [], [], []
    modes = ("binary", "multiclass") if config["reserve_multiclass_comparison_splits"] else ("binary",)
    for mode in modes:
        splits = binary if mode == "binary" else multi
        for fold in sorted({r["fold_id"] for r in splits}):
            roles = {r["device"]: r["role"] for r in splits if r["fold_id"] == fold}
            for role in ("train", "validation_model", "validation_threshold", "test"):
                counts = Counter()
                for row in inventory:
                    if roles[row["device_id"]] == role:
                        counts[row["class_id"]] += row["valid_rows"]
                coverage.extend(dict(split_mode=mode, fold_id=fold, role=role, class_id=c,
                                     rows=counts[c], present=bool(counts[c])) for c in CLASSES)
            for seed in config["seeds"]:
                manifest_dir = split_dir / mode / fold / f"seed_{seed}"
                manifest_path, rows_path = manifest_dir / "split_manifest.json", manifest_dir / "row_manifest.npz"
                manifest = read_json(manifest_path)
                if (manifest["devices"] != roles or manifest["seed"] != seed or manifest["fold_id"] != fold
                        or manifest["split_mode"] != mode or manifest["audit_manifest_sha256"] != audit["manifest_sha256"]
                        or manifest["schema_sha256"] != audit["schema_sha256"]):
                    raise ValueError("Saved row manifest identity mismatch")
                validate_rows(manifest, rows_path, inventory, plan)
                job = dict(job_id=f"{mode}/{fold}/seed_{seed}", split_mode=mode, fold_id=fold, seed=seed,
                           manifest_path=manifest_path.relative_to(root).as_posix(),
                           rows_path=rows_path.relative_to(root).as_posix(),
                           test_device=next(d for d, r in roles.items() if r == "test"),
                           model_kind="binary_RF_plus_AE", reserved_comparison=(mode != "binary"))
                (jobs if mode == "binary" else reserved).append(job)
                bound_paths.extend([manifest_path, rows_path])
    source_paths = [*sorted((root / "src").glob("*.py")), *sorted((root / "tests").glob("*.py")),
                    root / "run_experiment.py", root / "run_pilot.py", config_path, plan_path,
                    root / config["protocol_document"], root / "PLAN_TH.md", root / "MULTICLASS_PLAN_TH.md"]
    bound_paths.extend([*source_paths, audit_dir / "audit_summary.json", audit_dir / "data_manifest.csv",
                        audit_dir / "feature_schema.json", split_dir / "split_plan_binary.csv",
                        split_dir / "split_plan_multiclass.csv", root / plan["split"]["manifest"],
                        root / config["recheck_dir"] / "recheck_summary.json",
                        root / config["recheck_dir"] / "supplied_source_manifest.json"])
    bound_paths.extend(Path(r["invalid_indices_path"]) for r in inventory)
    bindings = {str(p.resolve()): sha256(p) for p in sorted(set(bound_paths))}
    output.mkdir(parents=True)
    write_json(output / "jobs.json", jobs)
    write_json(output / "reserved_comparison_jobs.json", reserved)
    write_csv(output / "class_coverage.csv", coverage)
    write_csv(output / "split_plan_binary.csv", binary)
    write_csv(output / "split_plan_multiclass.csv", multi)
    write_json(output / "class_schema.json", dict(version="N-BaIoT-11-v1", classes=CLASSES,
               benign_index=0, metadata_is_model_input=False, multiclass_training_implemented=False))
    for p in source_paths:
        dest = output / "source_snapshot" / p.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dest)
    for p in output.rglob("*"):
        if p.is_file():
            bindings[str(p.resolve())] = sha256(p)
    lock = dict(version=config["protocol_version"], status="prepared_not_executed", config=config,
                original_plan=plan, data_root=recheck["extracted_inspection_root"],
                audit_manifest_sha256=audit["manifest_sha256"], primary_jobs=len(jobs), reserved_jobs=len(reserved),
                bindings=bindings, runtime_versions=runtime_versions(),
                prepared_without_dataset_feature_reads=True, test_outcomes_opened=False,
                physical_recording_independence="unverified", deployment_ready=False)
    lock["sha256"] = digest(lock)
    write_json(output / "protocol_lock.json", lock)
    return verify_preparation(output)


def verify_preparation(preparation):
    preparation = Path(preparation)
    lock = verify_record(read_json(preparation / "protocol_lock.json"))
    if lock["runtime_versions"] != runtime_versions():
        raise ValueError("Python/package versions differ from locked preparation runtime")
    for name, expected in lock["bindings"].items():
        if sha256(name) != expected:
            raise ValueError(f"Locked input/output changed: {name}. Create a new protocol version.")
    return dict(status="verified", primary_jobs=lock["primary_jobs"], reserved_comparison_jobs=lock["reserved_jobs"],
                bound_files=len(lock["bindings"]), protocol_sha256=lock["sha256"],
                dataset_features_read=False, test_outcomes_opened=False)


def seal_artifacts(directory):
    directory = Path(directory)
    files = {p.name: sha256(p) for p in sorted(directory.iterdir()) if p.is_file()}
    required = {"rf_binary.joblib", "ae_weights.pt", "ae_architecture.json", "ae_preprocessing.joblib",
                "feature_schema.json", "thresholds.json", "policy.json", "run_context.json"}
    if not required.issubset(files):
        raise ValueError("Cannot open test before models, thresholds, schema, policy and context are frozen")
    record = dict(version="benchmark-frozen-artifacts-v1", files=files)
    record["sha256"] = digest(record)
    return record


def check_seal(directory, seal):
    verify_record(seal)
    if seal_artifacts(directory) != seal:
        raise ValueError("Frozen artifact changed; test access denied")


def completion_record(directory, protocol_sha256):
    directory = Path(directory)
    files = {p.relative_to(directory).as_posix(): sha256(p) for p in directory.rglob("*")
             if p.is_file() and p.name != "completion.json" and "cache" not in p.relative_to(directory).parts}
    record = dict(status="complete", protocol_sha256=protocol_sha256, files=files)
    record["sha256"] = digest(record)
    write_json(directory / "completion.json", record)


def verify_completion(directory, protocol_sha256):
    directory = Path(directory)
    marker = directory / "completion.json"
    if not marker.exists():
        return False
    record = verify_record(read_json(marker))
    if record["status"] != "complete" or record["protocol_sha256"] != protocol_sha256:
        raise ValueError("Completed job belongs to a different protocol")
    for name, expected in record["files"].items():
        if sha256(directory / name) != expected:
            raise ValueError(f"Completed output changed: {name}")
    return True
