"""Full streaming audit. Row indexes are zero based; CSV line = row_index + 2.

Only numeric, unquoted, one-record-per-line CSV is accepted. Invalid records are
quarantined by identity; no test row is removed because of a duplicate.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
from itertools import islice
from pathlib import Path
from time import perf_counter

import numpy as np

from .common import ROOT, CLASSES, digest, file_identity, write_csv, write_json

HASH_DTYPE = np.dtype([("hash", "V16"), ("file", "<u2"), ("row", "<u8")])


def header(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


def numeric_block(lines, width):
    """Fast common path; fallback records precise invalid reasons and positions."""
    good_width = np.fromiter((line.count(b",") == width - 1 and b'"' not in line
                             for line in lines), bool, len(lines))
    indices = np.flatnonzero(good_width)
    bad = {int(i): "column_count_or_quoted_record" for i in np.flatnonzero(~good_width)}
    values = np.empty((0, width), dtype=np.float64)
    if len(indices):
        try:
            values = np.loadtxt(io.BytesIO(b"".join(lines[i] for i in indices)),
                                delimiter=",", dtype=np.float64, ndmin=2)
            if values.shape != (len(indices), width):
                raise ValueError("Unexpected numeric shape")
        except (ValueError, TypeError):
            parsed, accepted = [], []
            for i in indices:
                try:
                    cells = lines[i].strip().split(b",")
                    numbers = np.asarray([float(cell) for cell in cells], dtype=np.float64)
                    if len(numbers) != width:
                        raise ValueError("width")
                    parsed.append(numbers)
                    accepted.append(i)
                except (ValueError, OverflowError):
                    bad[int(i)] = "non_numeric_or_missing_value"
            values = np.asarray(parsed, dtype=np.float64).reshape(-1, width)
            indices = np.asarray(accepted, dtype=np.int64)
    with np.errstate(over="ignore", invalid="ignore"):
        finite64 = np.isfinite(values).all(axis=1)
        finite32 = np.isfinite(values.astype(np.float32)).all(axis=1)
    for i in np.flatnonzero(~finite64):
        bad[int(indices[i])] = "nan_or_inf"
    for i in np.flatnonzero(finite64 & ~finite32):
        bad[int(indices[i])] = "float32_overflow"
    keep = finite64 & finite32
    return indices[keep], values[keep], bad


def iter_numeric(path, expected_header, chunk_rows=5000):
    """Yield identities and valid float32 features; never silently skip a row."""
    if header(path) != expected_header:
        raise ValueError(f"Schema mismatch: {path}")
    with Path(path).open("rb") as f:
        f.readline()
        offset = 0
        while lines := list(islice(f, chunk_rows)):
            indices, values, bad = numeric_block(lines, len(expected_header))
            yield offset + indices, values.astype(np.float32), {offset + i: r for i, r in bad.items()}
            offset += len(lines)


def audit(data_root, output, chunk_rows=5000, buckets=64):
    data_root, output = Path(data_root).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Use a new audit output directory: {output}")
    files = sorted(p for device in sorted(data_root.iterdir()) if device.is_dir()
                   for p in device.rglob("*.csv"))
    if not files:
        raise ValueError("No device CSV files")
    identities = [file_identity(p, data_root) for p in files]
    features = header(files[0])
    if len(features) != 115 or len(set(features)) != 115:
        raise ValueError("Expected 115 unique features")
    if any(header(p) != features for p in files):
        raise ValueError("All source headers must match names and order before auditing")
    output.mkdir(parents=True)
    (output / "invalid_indices").mkdir()
    scratch = output / "fingerprint_buckets"
    scratch.mkdir()
    handles = [(scratch / f"{i:03d}.bin").open("wb") for i in range(buckets)]
    schema = dict(version="ML1-schema-v1", feature_count=115, feature_names=features,
                  dtype="float32", rf_transform="none", ae_transform="signed_log1p_then_standard_scaler",
                  row_index_base=0, metadata_is_model_input=False)
    schema["sha256"] = digest(schema)
    write_json(output / "feature_schema.json", schema)
    write_json(output / "class_schema.json", dict(version="ML1-classes-v1", classes=CLASSES))
    started, inventory = perf_counter(), []
    with (output / "invalid_rows.csv").open("w", newline="", encoding="utf-8-sig") as invalid_out:
        writer = csv.writer(invalid_out)
        writer.writerow(["source_file", "row_index", "csv_line", "reason"])
        try:
            for file_id, (path, identity) in enumerate(zip(files, identities)):
                before = path.stat()
                sha = hashlib.sha256()
                n_rows, n_valid = 0, 0
                invalid, reason_counts = [], Counter()
                minima = np.full(115, np.inf)
                maxima = np.full(115, -np.inf)
                negatives = np.zeros(115, dtype=np.int64)
                with path.open("rb") as f:
                    sha.update(f.readline())
                    while lines := list(islice(f, chunk_rows)):
                        sha.update(b"".join(lines))
                        indices, values, bad = numeric_block(lines, 115)
                        for i, reason in sorted(bad.items()):
                            row_index = n_rows + i
                            invalid.append(row_index)
                            reason_counts[reason] += 1
                            writer.writerow([identity["source_file"], row_index, row_index + 2, reason])
                        if len(values):
                            minima = np.minimum(minima, values.min(axis=0))
                            maxima = np.maximum(maxima, values.max(axis=0))
                            negatives += (values < 0).sum(axis=0)
                            # Numeric equality at float64 precision, including +/-0.
                            values[values == 0] = 0
                            raw = np.ascontiguousarray(values, dtype="<f8")
                            fingerprints = np.empty(len(raw), dtype=HASH_DTYPE)
                            fingerprints["hash"] = [hashlib.blake2b(row.tobytes(), digest_size=16).digest()
                                                     for row in raw]
                            fingerprints["file"] = file_id
                            fingerprints["row"] = n_rows + indices
                            bucket_ids = np.frombuffer(fingerprints["hash"].tobytes(), dtype="u1").reshape(-1, 16)[:, 0] % buckets
                            for b in np.unique(bucket_ids):
                                fingerprints[bucket_ids == b].tofile(handles[int(b)])
                        n_rows += len(lines)
                        n_valid += len(indices)
                after = path.stat()
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise RuntimeError(f"Source changed during audit: {path}")
                invalid_path = output / "invalid_indices" / f"{file_id:03d}.npy"
                np.save(invalid_path, np.asarray(invalid, dtype=np.int64))
                stats_path = output / "feature_stats" / f"{file_id:03d}.json"
                write_json(stats_path, dict(minimum=[float(v) if np.isfinite(v) else None for v in minima],
                                           maximum=[float(v) if np.isfinite(v) else None for v in maxima],
                                           negative_counts=negatives.tolist(), invalid_reasons=dict(reason_counts)))
                record = dict(file_id=file_id, **identity, bytes=before.st_size, mtime_ns=before.st_mtime_ns,
                              sha256=sha.hexdigest(), row_count=n_rows, valid_rows=n_valid,
                              invalid_rows=n_rows - n_valid, schema_valid=True,
                              invalid_indices_path=str(invalid_path), feature_stats_path=str(stats_path))
                inventory.append(record)
                write_json(output / "audit_progress.json", dict(status="auditing", files_done=len(inventory),
                                                               files_total=len(files), last_file=record))
                print(f"[{file_id + 1}/{len(files)}] {identity['source_file']}: {n_rows:,} rows, "
                      f"{n_rows - n_valid:,} invalid", flush=True)
        finally:
            for f in handles:
                f.close()
    # External hash partitioning bounds memory; no quadratic pair enumeration.
    duplicate_groups, within_repeats, cross_groups = 0, Counter(), Counter()
    by_device_set, examples = Counter(), []
    for bucket in sorted(scratch.glob("*.bin")):
        rows = np.fromfile(bucket, dtype=HASH_DTYPE)
        if len(rows):
            rows.sort(order=["hash", "file", "row"])
            bounds = np.r_[0, np.flatnonzero(rows["hash"][1:] != rows["hash"][:-1]) + 1, len(rows)]
            for left, right in zip(bounds[:-1], bounds[1:]):
                if right - left < 2:
                    continue
                group = rows[left:right]
                duplicate_groups += 1
                ids, counts = np.unique(group["file"], return_counts=True)
                for file_id, count in zip(ids, counts):
                    within_repeats[int(file_id)] += int(count) - 1
                devices = tuple(sorted({inventory[int(i)]["device_id"] for i in ids}))
                if len(ids) > 1:
                    cross_groups[tuple(int(i) for i in ids)] += 1
                if len(devices) > 1:
                    by_device_set[devices] += 1
                if len(examples) < 100:
                    examples.append(dict(fingerprint=bytes(group[0]["hash"]).hex(), support=len(group),
                                         rows=[dict(source_file=inventory[int(x["file"])]["source_file"],
                                                    row_index=int(x["row"])) for x in group[:10]]))
        bucket.unlink()
    scratch.rmdir()
    duplicates = dict(method="BLAKE2b-128 of canonical little-endian float64 numeric rows; signed zero normalized",
                      scope="all valid source rows, before sampling; fingerprint matches, not provenance proof",
                      hash_collision_caveat="128-bit collisions are possible; matches do not establish common recording provenance",
                      duplicate_fingerprint_groups=duplicate_groups,
                      within_file_repeated_rows={inventory[i]["source_file"]: n for i, n in within_repeats.items()},
                      cross_file_groups=[dict(file_ids=list(ids), fingerprint_groups=n) for ids, n in cross_groups.items()],
                      cross_device_groups=[dict(devices=list(devices), fingerprint_groups=n) for devices, n in by_device_set.items()],
                      examples=examples, action="report_only_do_not_remove_test_rows")
    checksums = defaultdict(list)
    for row in inventory:
        checksums[row["sha256"]].append(row["source_file"])
    copies = [paths for paths in checksums.values() if len(paths) > 1]
    write_csv(output / "data_manifest.csv", inventory)
    write_json(output / "duplicate_report.json", duplicates)
    summary = dict(status="complete" if not copies else "blocked_identical_files_review_provenance",
                   data_root=str(data_root), file_count=len(files), device_count=len({r["device_id"] for r in inventory}),
                   total_bytes=sum(r["bytes"] for r in inventory), total_rows=sum(r["row_count"] for r in inventory),
                   valid_rows=sum(r["valid_rows"] for r in inventory), invalid_rows=sum(r["invalid_rows"] for r in inventory),
                   schema_sha256=schema["sha256"], manifest_sha256=digest(inventory),
                   identical_file_groups=copies, excluded_root_csv=[p.name for p in data_root.glob("*.csv")],
                   elapsed_seconds=perf_counter() - started,
                   source_mutation_checked=True, test_outcomes_opened=False)
    write_json(output / "audit_summary.json", summary)
    write_json(output / "audit_progress.json", summary)
    print(f"Audit complete: {summary['total_rows']:,} rows in {summary['elapsed_seconds']:.1f}s", flush=True)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=ROOT / "DatasetsIoTBotnet")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "audit_v1")
    parser.add_argument("--chunk-rows", type=int, default=5000)
    args = parser.parse_args()
    if args.chunk_rows <= 0:
        parser.error("chunk-rows must be positive")
    audit(args.data_root, args.output, args.chunk_rows)


if __name__ == "__main__":
    main()
