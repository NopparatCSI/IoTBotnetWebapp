"""Measure shared-row intervals and hypothetical retention without editing data.

Equality is canonical float64 numeric equality across all 115 features, using
BLAKE2b-128 fingerprints. SHA-256 of original row text separately indexes exact
text sequences. Fingerprints do not establish physical recording provenance.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
from itertools import islice
from pathlib import Path
from time import perf_counter

import numpy as np

from .common import CLASSES, ROOT, digest, read_csv, read_json, write_csv, write_json
from .data_inventory import HASH_DTYPE, numeric_block

VALID, SHARED_DEVICE, REPRESENTATIVE, CLASS_CONFLICT = 1, 2, 4, 8


def maximal_run(mask, center):
    """Half-open maximal True interval containing center; never bridges gaps."""
    if not 0 <= center < len(mask) or not mask[center]:
        raise ValueError("The anchor must be a matching valid row")
    mismatches = np.flatnonzero(~mask)
    before, after = mismatches[mismatches < center], mismatches[mismatches > center]
    return (int(before[-1]) + 1 if len(before) else 0,
            int(after[0]) if len(after) else len(mask))


def runs(mask):
    changes = np.diff(np.r_[False, mask, False].astype(np.int8))
    return zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1))


def group_bucket(rows, file_device, file_class):
    """Vectorized group labels, per-class representatives, per-file uniques."""
    rows.sort(order=["hash", "file", "row"])
    if not len(rows):
        return None
    bounds = np.r_[0, np.flatnonzero(rows["hash"][1:] != rows["hash"][:-1]) + 1]
    sizes = np.diff(np.r_[bounds, len(rows)])
    devices = file_device[rows["file"]]
    classes = file_class[rows["file"]]
    shared_group = np.minimum.reduceat(devices, bounds) != np.maximum.reduceat(devices, bounds)
    conflict_group = np.minimum.reduceat(classes, bounds) != np.maximum.reduceat(classes, bounds)
    shared = np.repeat(shared_group, sizes)
    conflict = np.repeat(conflict_group, sizes)
    # One representative per (numeric fingerprint, class), never arbitrarily relabel.
    class_key = np.empty(len(rows), dtype=[("hash", "V16"), ("class", "u1")])
    class_key["hash"], class_key["class"] = rows["hash"], classes
    _, representatives = np.unique(class_key, return_index=True)
    representative = np.zeros(len(rows), dtype=bool)
    representative[representatives] = True
    file_key = np.empty(len(rows), dtype=[("hash", "V16"), ("file", "<u2")])
    file_key["hash"], file_key["file"] = rows["hash"], rows["file"]
    unique_file = np.unique(file_key)
    return dict(shared=shared, conflict=conflict, representative=representative,
                unique_per_file=np.bincount(unique_file["file"], minlength=len(file_device)),
                duplicate_groups=int(np.sum(sizes > 1)),
                shared_groups=int(shared_group.sum()), conflict_groups=int(conflict_group.sum()))


def load_manifest(audit_dir):
    summary = read_json(audit_dir / "audit_summary.json")
    manifest = read_csv(audit_dir / "data_manifest.csv")
    for row in manifest:
        for key in ("file_id", "label", "bytes", "mtime_ns", "row_count", "valid_rows", "invalid_rows"):
            row[key] = int(row[key])
        row["schema_valid"] = row["schema_valid"] == "True"
    if digest(manifest) != summary["manifest_sha256"]:
        raise ValueError("Audit manifest has changed")
    if [r["file_id"] for r in manifest] != list(range(len(manifest))):
        raise ValueError("Expected consecutive audit file IDs")
    return summary, manifest


def direct_compare(path_a, start_a, path_b, start_b, length):
    """Independent byte comparison of every row in a reported exemplar interval."""
    with path_a.open("rb") as a, path_b.open("rb") as b:
        a.readline()
        b.readline()
        aa, bb = islice(a, start_a, start_a + length), islice(b, start_b, start_b + length)
        count = 0
        for left, right in zip(aa, bb):
            if left.rstrip(b"\r\n") != right.rstrip(b"\r\n"):
                return False
            count += 1
        return count == length


def analyze(audit_dir, output, chunk_rows=5000, buckets=64):
    audit_dir, output = Path(audit_dir).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Use a new analysis output: {output}")
    summary, manifest = load_manifest(audit_dir)
    root = Path(summary["data_root"])
    schema = read_json(audit_dir / "feature_schema.json")
    output.mkdir(parents=True)
    index_dir, bucket_dir = output / "row_index", output / "buckets"
    index_dir.mkdir()
    bucket_dir.mkdir()
    devices = sorted({r["device_id"] for r in manifest})
    file_device = np.array([devices.index(r["device_id"]) for r in manifest], dtype=np.uint8)
    file_class = np.array([CLASSES.index(r["class_id"]) for r in manifest], dtype=np.uint8)
    flags, numeric, raw = [], [], []
    started = perf_counter()
    handles = [(bucket_dir / f"{i:03d}.bin").open("wb") for i in range(buckets)]
    try:
        for row in manifest:
            file_id = row["file_id"]
            path = root / row["source_file"]
            before = path.stat()
            if (before.st_size, before.st_mtime_ns) != (row["bytes"], row["mtime_ns"]):
                raise ValueError(f"Source changed since audit: {path}")
            shape = (row["row_count"],)
            fl = np.lib.format.open_memmap(index_dir / f"{file_id:03d}_flags.npy", mode="w+", dtype="u1", shape=shape)
            nu = np.lib.format.open_memmap(index_dir / f"{file_id:03d}_numeric.npy", mode="w+", dtype="V16", shape=shape)
            ra = np.lib.format.open_memmap(index_dir / f"{file_id:03d}_raw.npy", mode="w+", dtype="V32", shape=shape)
            fl[:] = 0
            sha, count, valid_count = hashlib.sha256(), 0, 0
            with path.open("rb") as f:
                header = f.readline()
                sha.update(header)
                if next(csv.reader([header.decode("utf-8-sig").strip()])) != schema["feature_names"]:
                    raise ValueError(f"Schema changed: {path}")
                while lines := list(islice(f, chunk_rows)):
                    sha.update(b"".join(lines))
                    positions, values, _ = numeric_block(lines, 115)
                    values[values == 0] = 0
                    values = np.ascontiguousarray(values, dtype="<f8")
                    local = count + positions
                    rec = np.empty(len(local), dtype=HASH_DTYPE)
                    rec["hash"] = [hashlib.blake2b(x.tobytes(), digest_size=16).digest() for x in values]
                    rec["file"], rec["row"] = file_id, local
                    fl[local] = VALID
                    nu[local] = rec["hash"]
                    ra[local] = [hashlib.sha256(lines[int(i)].rstrip(b"\r\n")).digest() for i in positions]
                    bucket_ids = np.frombuffer(rec["hash"].tobytes(), dtype="u1").reshape(-1, 16)[:, 0] % buckets
                    for bucket in np.unique(bucket_ids):
                        rec[bucket_ids == bucket].tofile(handles[int(bucket)])
                    count += len(lines)
                    valid_count += len(local)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError(f"Source changed while reading: {path}")
            if count != row["row_count"] or valid_count != row["valid_rows"] or sha.hexdigest() != row["sha256"]:
                raise ValueError(f"Source content/count changed: {path}")
            for array in (fl, nu, ra):
                array.flush()
            flags.append(fl)
            numeric.append(nu)
            raw.append(ra)
            write_json(output / "progress.json", dict(stage="indexing", files_done=file_id + 1,
                                                       files_total=len(manifest), last_file=row["source_file"]))
            print(f"[{file_id + 1}/{len(manifest)}] Indexed {row['source_file']}", flush=True)
    finally:
        for handle in handles:
            handle.close()
    unique_per_file = np.zeros(len(manifest), dtype=np.int64)
    group_totals = Counter()
    for b, bucket in enumerate(sorted(bucket_dir.glob("*.bin"))):
        rows = np.fromfile(bucket, dtype=HASH_DTYPE)
        grouped = group_bucket(rows, file_device, file_class)
        if grouped is not None:
            unique_per_file += grouped["unique_per_file"]
            for key in ("duplicate_groups", "shared_groups", "conflict_groups"):
                group_totals[key] += grouped[key]
            bits = (grouped["shared"].astype(np.uint8) * SHARED_DEVICE
                    | grouped["representative"].astype(np.uint8) * REPRESENTATIVE
                    | grouped["conflict"].astype(np.uint8) * CLASS_CONFLICT)
            for file_id in np.unique(rows["file"]):
                selected = rows["file"] == file_id
                flags[int(file_id)][rows["row"][selected]] |= bits[selected]
        bucket.unlink()
        write_json(output / "progress.json", dict(stage="grouping", buckets_done=b + 1, buckets_total=buckets))
    bucket_dir.rmdir()
    file_rows, class_rows, device_class_rows = [], [], []
    spans_path = output / "shared_intervals.csv"
    interval_counts = Counter()
    with spans_path.open("w", newline="", encoding="utf-8-sig") as f:
        fields = ["file_id", "device_id", "class_id", "source_file", "start_row_index", "end_row_index",
                  "start_csv_line", "end_csv_line", "rows", "interpretation"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row, fl in zip(manifest, flags):
            fl.flush()
            valid, shared = (fl & VALID) > 0, (fl & SHARED_DEVICE) > 0
            representative, conflict = (fl & REPRESENTATIVE) > 0, (fl & CLASS_CONFLICT) > 0
            values = dict(file_id=row["file_id"], device_id=row["device_id"], class_id=row["class_id"],
                          source_file=row["source_file"], valid_rows=int(valid.sum()),
                          unique_values_within_file=int(unique_per_file[row["file_id"]]),
                          cross_device_shared_rows=int(shared.sum()),
                          remaining_after_excluding_cross_device=int(np.sum(valid & ~shared)),
                          keep_one_per_value_per_class=int(representative.sum()),
                          unique_remaining_after_exclusion=int(np.sum(representative & ~shared)),
                          cross_class_conflicting_rows=int(conflict.sum()))
            lengths = []
            for left, right in runs(shared):
                n = int(right - left)
                lengths.append(n)
                writer.writerow(dict(file_id=row["file_id"], device_id=row["device_id"], class_id=row["class_id"],
                                     source_file=row["source_file"], start_row_index=int(left), end_row_index=int(right) - 1,
                                     start_csv_line=int(left) + 2, end_csv_line=int(right) + 1, rows=n,
                                     interpretation="each row appears in another device; counterpart may change inside interval"))
            values.update(shared_intervals=len(lengths), longest_shared_interval=max(lengths, default=0))
            interval_counts[row["class_id"]] += len(lengths)
            file_rows.append(values)
    summed_fields = ["valid_rows", "cross_device_shared_rows", "remaining_after_excluding_cross_device",
                     "keep_one_per_value_per_class", "unique_remaining_after_exclusion", "cross_class_conflicting_rows"]
    for class_id in CLASSES:
        rows = [r for r in file_rows if r["class_id"] == class_id]
        record = dict(class_id=class_id, **{k: sum(r[k] for r in rows) for k in summed_fields})
        record.update(devices_before=len(rows),
                      devices_remaining=sum(r["remaining_after_excluding_cross_device"] > 0 for r in rows),
                      shared_intervals=interval_counts[class_id],
                      excluded_fraction=record["cross_device_shared_rows"] / record["valid_rows"] if record["valid_rows"] else None)
        class_rows.append(record)
        for r in rows:
            device_class_rows.append({k: r[k] for k in ("device_id", "class_id", *summed_fields)})
    write_csv(output / "counts_by_file.csv", file_rows)
    write_csv(output / "counts_by_class.csv", class_rows)
    write_csv(output / "counts_by_device_class.csv", device_class_rows)
    # Exact maximal aligned sequences at every previously retained witness anchor.
    witnesses = read_json(audit_dir / "provenance_review.json")["witnesses"]
    by_source = {row["source_file"]: row for row in manifest}
    aligned, seen = [], set()
    for witness in witnesses:
        a = witness["anchor"]
        for b in witness["comparisons"]:
            ia, ib = by_source[a["source_file"]]["file_id"], by_source[b["source_file"]]["file_id"]
            ca, cb = a["row_index"], b["row_index"]
            left = min(ca, cb)
            right = min(len(flags[ia]) - ca, len(flags[ib]) - cb)
            start_a, start_b = ca - left, cb - left
            va, vb = flags[ia][start_a:ca + right], flags[ib][start_b:cb + right]
            valid = ((va & VALID) > 0) & ((vb & VALID) > 0)
            numeric_match = valid & (numeric[ia][start_a:ca + right] == numeric[ib][start_b:cb + right])
            raw_match = valid & (raw[ia][start_a:ca + right] == raw[ib][start_b:cb + right])
            for equality, mask in (("numeric_float64", numeric_match), ("original_row_text", raw_match)):
                if not mask[left]:
                    raise ValueError("Retained witness no longer matches")
                lo, hi = maximal_run(mask, left)
                key = (ia, ib, start_a + lo, start_b + lo, hi - lo, equality)
                if key in seen:
                    continue
                seen.add(key)
                record = dict(equality=equality, source_a=a["source_file"], source_b=b["source_file"],
                              class_a=by_source[a["source_file"]]["class_id"], class_b=by_source[b["source_file"]]["class_id"],
                              start_a_row_index=start_a + lo, end_a_row_index=start_a + hi - 1,
                              start_b_row_index=start_b + lo, end_b_row_index=start_b + hi - 1,
                              start_a_csv_line=start_a + lo + 2, end_a_csv_line=start_a + hi + 1,
                              start_b_csv_line=start_b + lo + 2, end_b_csv_line=start_b + hi + 1,
                              rows=hi - lo, row_offset_b_minus_a=cb - ca,
                              left_boundary="one_source_file_starts" if lo == 0 else "preceding_rows_differ",
                              right_boundary="one_source_file_ends" if hi == len(mask) else "following_rows_differ",
                              direct_byte_comparison="not_requested")
                if equality == "original_row_text" and a["source_file"] == "Ecobee_Thermostat/mirai_attacks/syn.csv":
                    verified = direct_compare(root / a["source_file"], record["start_a_row_index"],
                                              root / b["source_file"], record["start_b_row_index"], record["rows"])
                    if not verified:
                        raise ValueError("Direct original-byte verification failed")
                    record["direct_byte_comparison"] = "all_rows_equal"
                aligned.append(record)
    write_csv(output / "aligned_witness_boundaries.csv", aligned)
    # Coverage counts only; these do not release the existing protocol lock.
    coverage = []
    for mode in ("binary", "multiclass"):
        split_path = ROOT / "results/splits_v2" / f"split_plan_{mode}.csv"
        if not split_path.exists():
            continue
        splits = read_csv(split_path)
        for fold in sorted({r["fold_id"] for r in splits}):
            roles = {r["device"]: r["role"] for r in splits if r["fold_id"] == fold}
            for role in ("train", "validation_model", "validation_threshold", "test"):
                for class_id in CLASSES:
                    count = sum(r["remaining_after_excluding_cross_device"] for r in file_rows
                                if roles[r["device_id"]] == role and r["class_id"] == class_id)
                    coverage.append(dict(mode=mode, fold_id=fold, role=role, class_id=class_id,
                                         hypothetical_remaining_rows=count, present=count > 0))
    write_csv(output / "hypothetical_split_coverage.csv", coverage)
    totals = {key: sum(row[key] for row in class_rows) for key in summed_fields}
    old_duplicates = read_json(audit_dir / "duplicate_report.json")
    if group_totals["duplicate_groups"] != old_duplicates["duplicate_fingerprint_groups"]:
        raise ValueError("Duplicate groups do not reconcile with original audit")
    if group_totals["shared_groups"] != sum(g["fingerprint_groups"] for g in old_duplicates["cross_device_groups"]):
        raise ValueError("Cross-device groups do not reconcile")
    if sum(r["valid_rows"] - r["unique_values_within_file"] for r in file_rows) != sum(old_duplicates["within_file_repeated_rows"].values()):
        raise ValueError("Within-file duplicates do not reconcile")
    report = dict(version="ML1-duplicate-extent-v1", status="complete", **totals,
                  numeric_equality="all 115 canonical float64 features; +/-0 normalized; BLAKE2b-128",
                  raw_equality="SHA-256 original row text excluding CR/LF; full direct byte verification for primary Mirai SYN pairs",
                  group_counts=dict(group_totals), class_counts=class_rows, file_count=len(manifest),
                  audit_manifest_sha256=summary["manifest_sha256"], all_source_sha256_reverified=True,
                  all_shared_membership_intervals=sum(r["shared_intervals"] for r in file_rows),
                  aligned_witness_intervals=len(aligned),
                  boundaries_scope="All files: maximal shared-membership intervals. Retained witnesses: maximal fixed-offset matching sequences only, not exhaustive sequence alignments.",
                  representative_policy="One diagnostic representative per numeric value and class; original file order/row index tie-break; not a device split or cleaned dataset.",
                  exclusion_policy="Hypothetically exclude every occurrence of values present in multiple devices, uniformly across all roles; retain within-file duplicates unless separately reported as unique_remaining.",
                  caveats=["Exact fingerprints are not near-duplicate or recording-independence tests.",
                           "Keeping a representative does not preserve each device's original distribution.",
                           "Class-conflicting numeric values are retained separately by class in representative counts.",
                           "No source data or training manifests were modified; existing provenance gate remains in effect."],
                  original_rows_modified=False, test_outcomes_opened=False, benchmark_allowed=False,
                  elapsed_seconds=perf_counter() - started)
    write_json(output / "extent_summary.json", report)
    write_json(output / "progress.json", dict(stage="complete", elapsed_seconds=report["elapsed_seconds"]))
    make_report(output, report, aligned)
    print(f"Complete in {report['elapsed_seconds']:.1f}s: {totals}", flush=True)
    return report


def make_report(output, report, aligned):
    lines = ["# ขอบเขตข้อมูลซ้ำและจำนวนที่เหลือรายคลาส", "",
             "ตรวจครบทุกไฟล์ต้นทางและตรวจ SHA-256 ซ้ำตรงกับ audit เดิม ผลนี้เป็นการวิเคราะห์สมมติ ไม่ได้ลบแถวหรือเปลี่ยนชุดฝึก", "",
             f"พบแถวที่แชร์ข้ามอุปกรณ์ {report['cross_device_shared_rows']:,} / {report['valid_rows']:,} แถว ({100 * report['cross_device_shared_rows'] / report['valid_rows']:.2f}%) หากกันทุก occurrence ของค่าเหล่านี้ออก จะเหลือ {report['remaining_after_excluding_cross_device']:,} แถว และเมื่อลดค่าซ้ำในส่วนที่เหลือด้วยจะเป็น {report['unique_remaining_after_exclusion']:,} ค่าไม่ซ้ำ", "",
             "การเทียบใช้ค่าทั้ง 115 features ที่ precision float64 ก่อนแปลงเป็น float32 สำหรับโมเดล ไม่รวม metadata", "",
             "## จำนวนแถวรายคลาส", "",
             "- เก็บตัวแทน: จำนวนค่าแถวที่ไม่ซ้ำภายในแต่ละคลาสเมื่อรวมทุกอุปกรณ์ ไม่ใช่การแบ่งอุปกรณ์ที่ผ่านการตรวจรับ", 
             "- กันค่าที่แชร์ข้ามอุปกรณ์: ตัดทุก occurrence ของค่าที่มีในมากกว่าหนึ่งอุปกรณ์ออกจากทุกบทบาทในสมมติฐานนี้ ยังเก็บค่าซ้ำภายในอุปกรณ์เดียว", 
             "- เหลือไม่ซ้ำ: จำนวนค่าไม่ซ้ำรายคลาสหลังกันค่าที่แชร์ข้ามอุปกรณ์แล้ว", "",
             "| คลาส | เดิม | แถวแชร์ข้ามอุปกรณ์ | เก็บตัวแทน | กันค่าที่แชร์แล้วเหลือ | เหลือไม่ซ้ำ | อุปกรณ์ที่ยังมีข้อมูล |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in report["class_counts"]:
        lines.append(f"| {row['class_id']} | {row['valid_rows']:,} | {row['cross_device_shared_rows']:,} | {row['keep_one_per_value_per_class']:,} | {row['remaining_after_excluding_cross_device']:,} | {row['unique_remaining_after_exclusion']:,} | {row['devices_remaining']} / {row['devices_before']} |")
    lines += [f"| รวม | {report['valid_rows']:,} | {report['cross_device_shared_rows']:,} | {report['keep_one_per_value_per_class']:,} | {report['remaining_after_excluding_cross_device']:,} | {report['unique_remaining_after_exclusion']:,} | — |", "",
              "## ขอบเขตสูงสุดของตัวอย่าง Mirai SYN ที่เคยแสดง", "",
              "ขยายจนแถวก่อนหน้า/ถัดไปต่างกันหรือชนขอบไฟล์ ไม่จำกัดเพียง ±32 หรือ ±1,000 แถว ตรวจข้อความจริงทุกแถวซ้ำอีกครั้งสำหรับคู่ด้านล่าง", "",
              "| ไฟล์ A | CSV line A เริ่ม–สิ้นสุด | ไฟล์ B | CSV line B เริ่ม–สิ้นสุด | แถวต่อเนื่อง | ขอบซ้าย | ขอบขวา |",
              "| --- | ---: | --- | ---: | ---: | --- | --- |"]
    for row in aligned:
        if row["direct_byte_comparison"] == "all_rows_equal":
            lines.append(f"| {row['source_a']} | {row['start_a_csv_line']}–{row['end_a_csv_line']} | {row['source_b']} | {row['start_b_csv_line']}–{row['end_b_csv_line']} | {int(row['rows']):,} | {row['left_boundary']} | {row['right_boundary']} |")
    lines += ["", "## ขอบเขตการตรวจและข้อจำกัด", "",
              f"ทุกไฟล์มีช่วงต่อเนื่องที่แถวแต่ละแถวแชร์กับอุปกรณ์อื่นรวม {report['all_shared_membership_intervals']:,} ช่วง ตาราง shared_intervals.csv ครบทุกช่วง แต่คู่ไฟล์ที่ให้แถวตรงกันอาจเปลี่ยนภายในช่วง จึงไม่ตีความทุกช่วงว่าเป็นลำดับที่ตรงกันกับไฟล์คู่เดียว", 
              "ตาราง aligned_witness_boundaries.csv แสดงขอบเขตสูงสุดแบบ alignment คงที่ของตัวอย่างที่เก็บไว้จาก audit เดิม ไม่ใช่การ enumerate ทุก alignment ที่เป็นไปได้ โดยเฉพาะช่วงค่าคงที่หรือแถวที่ซ้ำหลายตำแหน่ง", 
              f"พบ {report['group_counts']['conflict_groups']:,} กลุ่มค่าตัวเลขที่มีมากกว่าหนึ่ง class label ต้องตรวจเป็นประเด็นแยก การเก็บตัวแทนในรายงานไม่เลือกเปลี่ยน label แต่เก็บแยกคลาส", 
              "ตาราง hypothetical_split_coverage.csv นับ coverage ที่จะเหลือใน split เดิมเท่านั้น ไม่ได้อนุมัติแผนใหม่หรือรับรองความเป็นอิสระของ recording ช่วงใกล้เคียงและ near-duplicates อาจยังมีอยู่", "",
              "## ผลต่อการทดลอง 11 คลาส", "",
              "หากกันทุกแถวที่แชร์ข้ามอุปกรณ์ออกตามสมมติฐานนี้ gafgyt_junk และ gafgyt_tcp จะเหลือข้อมูลเพียงคลาสละ 2 อุปกรณ์ จึงไม่สามารถกระจายคลาสเหล่านี้ให้ครบ train, validation_model และ validation_threshold ที่กันอุปกรณ์ออกจากกันทั้งสามบทบาทได้ ไม่ใช่ปัญหาที่แก้ได้ด้วยการสลับลำดับ validation เพียงอย่างเดียว", 
              "ต้องกำหนด protocol เวอร์ชันใหม่หรือเพิ่ม recording อิสระ หากคงข้อมูลเดิมสำหรับการพัฒนา ให้ระบุเป็น exploratory และรายงานข้อมูลทับซ้อน ห้ามตีความตัวเลขที่คำนวณได้นี้ว่าเป็นการรับรองความเป็นอิสระของข้อมูล", "",
              "## ไฟล์รายละเอียด", "",
              "- [จำนวนรายคลาส](./counts_by_class.csv)", "- [จำนวนรายอุปกรณ์และคลาส](./counts_by_device_class.csv)",
              "- [จำนวนและสรุปช่วงรายไฟล์](./counts_by_file.csv)", "- [ช่วงแถวที่แชร์ข้ามอุปกรณ์ครบทุกช่วง](./shared_intervals.csv)",
              "- [ขอบเขต alignment ของตัวอย่างเดิม](./aligned_witness_boundaries.csv)",
              "- [coverage สมมติใน split เดิม](./hypothetical_split_coverage.csv)", "",
              "row_index เริ่ม 0 ส่วน CSV line เริ่ม 1 และรวม header: CSV line = row_index + 2 ขอบเขตเริ่ม–สิ้นสุดในตารางเป็น inclusive", "",
              "row_index/*_flags.npy เก็บบิตวินิจฉัย: valid=1, แชร์ข้ามอุปกรณ์=2, ตัวแทนต่อค่าและคลาส=4, ค่ามี label หลายคลาส=8 ผลรวมบิตใช้ OR ไฟล์เหล่านี้ไม่ใช่ manifest ที่อนุญาตให้ฝึก", ""]
    (output / "DUPLICATE_EXTENT_TH.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=ROOT / "results/audit_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "results/duplicate_extent_v1")
    parser.add_argument("--chunk-rows", type=int, default=5000)
    args = parser.parse_args()
    if args.chunk_rows <= 0:
        parser.error("chunk rows must be positive")
    analyze(args.audit, args.output, args.chunk_rows)
