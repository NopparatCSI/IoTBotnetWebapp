"""Freeze device splits and reproducible row identities without loading features."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from .common import (ROOT, CLASSES, digest, read_csv, read_json, valid_indices,
                     validate_splits, write_csv, write_json)


def multiclass_split(manifest, devices):
    coverage = {device: {r["class_id"] for r in manifest if r["device_id"] == device
                         and int(r["valid_rows"]) > 0} for device in devices}
    result = []
    for i, test in enumerate(devices):
        circular = devices[i + 1:] + devices[:i]
        full = [d for d in circular if coverage[d] == set(CLASSES)]
        if len(full) < 2:
            raise ValueError(f"Insufficient full-class validation devices for {test}")
        for device in devices:
            role = ("test" if device == test else "validation_threshold" if device == full[0]
                    else "validation_model" if device == full[1] else "train")
            result.append(dict(fold_id=f"fold_{i + 1:02d}", device=device, role=role))
    return result


def check_binary_rotation(splits, devices):
    for i, device in enumerate(devices):
        roles = {r["device"]: r["role"] for r in splits if r["fold_id"] == f"fold_{i + 1:02d}"}
        if (roles[device] != "test" or roles[devices[(i + 1) % len(devices)]] != "validation_threshold"
                or roles[devices[(i + 2) % len(devices)]] != "validation_model"):
            raise ValueError("Binary split does not match predeclared circular rotation")


def prepare(audit_dir, output, seeds=(42, 43, 44), modes=("binary", "multiclass")):
    audit_dir, output = Path(audit_dir).resolve(), Path(output).resolve()
    summary = read_json(audit_dir / "audit_summary.json")
    if summary["status"] != "complete":
        raise ValueError("Complete provenance audit required before row sampling")
    manifest = read_csv(audit_dir / "data_manifest.csv")
    # CSV serializes numeric fields; normalize to match the audited digest.
    for r in manifest:
        for key in ("file_id", "label", "bytes", "mtime_ns", "row_count", "valid_rows", "invalid_rows"):
            r[key] = int(r[key])
        r["schema_valid"] = r["schema_valid"] == "True"
    if digest(manifest) != summary["manifest_sha256"]:
        raise ValueError("Audit manifest has been changed")
    config = read_json(ROOT / "experiment_plan.json")
    devices = sorted({r["device_id"] for r in manifest})
    binary = read_csv(ROOT / config["split"]["manifest"])
    validate_splits(binary, devices)
    check_binary_rotation(binary, devices)
    multi = multiclass_split(manifest, devices)
    validate_splits(multi, devices)
    if output.exists():
        raise FileExistsError(f"Use a new split output directory: {output}")
    output.mkdir(parents=True)
    write_csv(output / "split_plan_binary.csv", binary)
    write_csv(output / "split_plan_multiclass.csv", multi)
    validity = {r["source_file"]: valid_indices(r) for r in manifest}
    coverage = []
    duplicates = read_json(audit_dir / "duplicate_report.json")
    provenance_path = audit_dir / "provenance_review.json"
    provenance = read_json(provenance_path) if provenance_path.exists() else None
    if provenance and provenance["audit_manifest_sha256"] != summary["manifest_sha256"]:
        raise ValueError("Provenance review does not match this audit")
    training_ready = not duplicates["cross_device_groups"] or bool(provenance and provenance["training_data_ready"])
    overlap = []
    for mode in modes:
        splits = binary if mode == "binary" else multi
        for fold in validate_splits(splits, devices):
            roles = {r["device"]: r["role"] for r in splits if r["fold_id"] == fold}
            for role in ("train", "validation_model", "validation_threshold", "test"):
                counts = Counter()
                for row in manifest:
                    if roles[row["device_id"]] == role:
                        counts[row["class_id"]] += row["valid_rows"]
                coverage.extend(dict(mode=mode, fold_id=fold, role=role, class_id=c,
                                     valid_rows=counts[c], present=counts[c] > 0) for c in CLASSES)
            for group in duplicates["cross_device_groups"]:
                group_roles = sorted({roles[d] for d in group["devices"]})
                if len(group_roles) > 1:
                    overlap.append(dict(mode=mode, fold_id=fold, roles="|".join(group_roles),
                                        devices="|".join(group["devices"]),
                                        fingerprint_groups=group["fingerprint_groups"]))
            train = [r for r in manifest if roles[r["device_id"]] == "train"]
            ranges = {}
            stop_cfg = config["ae_early_stopping_split"]
            for row in train:
                if row["label"]:
                    continue
                boundary = int(row["row_count"] * stop_cfg["boundary_fraction"])
                fit_end = boundary - stop_cfg["excluded_rows_before_boundary"]
                valid = validity[row["source_file"]]
                fit = valid[valid < fit_end]
                stop = valid[valid >= boundary]
                if (len(fit) < stop_cfg["minimum_fit_rows_after_gap"]
                        or len(stop) < stop_cfg["minimum_stop_rows"]):
                    raise ValueError(f"Insufficient benign fit/stop rows; protocol review required: {row['source_file']}")
                ranges[row["source_file"]] = (fit, stop, fit_end, boundary)
            caps = config["pilot_sampling_caps"]
            fit_cap = min(caps["ae_fit_benign_per_device"], *(len(v[0]) for v in ranges.values()))
            stop_cap = min(caps["ae_stop_benign_per_device"], *(len(v[1]) for v in ranges.values()))
            class_caps = {c: min(caps["rf_train_benign_per_device"] if c == "benign"
                                 else caps["rf_train_attack_per_file"],
                                 *(row["valid_rows"] for row in train if row["class_id"] == c))
                          for c in CLASSES if any(row["class_id"] == c for row in train)}
            for seed in seeds:
                rng = np.random.default_rng(seed)
                entries, arrays = [], {}

                def add(row, use, candidates=None, cap=None, span=None):
                    entry = {k: row[k] for k in ("source_file", "device_id", "label", "class_id", "sha256")}
                    entry.update(role=roles[row["device_id"]], use=use)
                    if candidates is not None:
                        positions = (np.sort(rng.choice(candidates, min(cap, len(candidates)), replace=False))
                                     if cap is not None else candidates)
                        key = f"rows_{len(arrays):03d}"
                        arrays[key] = positions
                        entry.update(rows_key=key, count=len(positions))
                    else:
                        entry.update(all_valid_rows=True, count=row["valid_rows"])
                    if span is not None:
                        entry["raw_row_span_half_open"] = list(span)
                    entries.append(entry)

                for row in manifest:
                    if roles[row["device_id"]] != "train":
                        add(row, "evaluation_full_valid")
                        continue
                    valid = validity[row["source_file"]]
                    add(row, "rf_train", valid, class_caps[row["class_id"]])
                    if row["label"] == 0:
                        fit, stop, fit_end, boundary = ranges[row["source_file"]]
                        add(row, "ae_fit", fit, fit_cap, (0, fit_end))
                        add(row, "ae_stop", stop, stop_cap, (boundary, row["row_count"]))
                        add(row, "ae_gap", np.arange(fit_end, boundary, dtype=np.int64),
                            span=(fit_end, boundary))
                dest = output / mode / fold / f"seed_{seed}"
                dest.mkdir(parents=True)
                np.savez_compressed(dest / "row_manifest.npz", **arrays)
                record = dict(version="ML1-row-manifest-v1", split_mode=mode, fold_id=fold, seed=seed,
                              training_data_ready=training_ready,
                              audit_manifest_sha256=summary["manifest_sha256"], schema_sha256=summary["schema_sha256"],
                              devices=roles, row_index_base=0, csv_line_offset=2, entries=entries,
                              ae_equal_device_counts=dict(fit=fit_cap, stop=stop_cap), rf_class_caps=class_caps,
                              sampling="uniform_without_replacement_after_device_and_benign_block_split",
                              validation_and_test="all_valid_rows_no_downsampling",
                              no_test_outcomes_opened=True)
                record["sha256"] = digest(record)
                write_json(dest / "split_manifest.json", record)
    write_csv(output / "class_coverage.csv", coverage)
    write_csv(output / "duplicate_role_overlap.csv", overlap,
              ["mode", "fold_id", "roles", "devices", "fingerprint_groups"])
    write_json(output / "protocol_lock.json", dict(version="ML1-protocol-lock-v1", seeds=list(seeds), modes=list(modes),
               status="sampling_ready" if training_ready else "diagnostic_only_pending_provenance_review",
               training_data_ready=training_ready, benchmark_allowed=False,
               source_plan=config, audit_manifest_sha256=summary["manifest_sha256"],
               binary_split_sha256=digest(binary), multiclass_split_sha256=digest(multi),
               note="Data/sampling lock only. Model selection and benchmark are not yet complete.",
               caveats=["Numeric duplicate fingerprints do not prove a shared recording; no duplicate test rows filtered.",
                        "Multiclass validation favors Mirai-capable devices; compare binary on identical splits.",
                        "Audit may inspect test input quality, never test model outcomes."]))
    print(f"Prepared {len(modes) * len(devices) * len(seeds)} row manifests: {output}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=ROOT / "results" / "audit_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "splits_v1")
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 43, 44])
    args = parser.parse_args()
    prepare(args.audit, args.output, args.seeds)


if __name__ == "__main__":
    main()
