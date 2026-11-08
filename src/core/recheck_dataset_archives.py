"""Stage a newly supplied archive dataset and compare every CSV with prior audit.

Original supplied files are read only. RAR entries stream to explicit, new CSV
paths under a separate output directory; archive member paths are never extracted.
Whole-file identity can establish whether previous full data checks still apply.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess

from .analyze_duplicate_extent import load_manifest
from .common import ROOT, digest, file_identity, write_csv, write_json
from .data_inventory import header

ATTACK_NAMES = {"gafgyt": {"combo.csv", "junk.csv", "scan.csv", "tcp.csv", "udp.csv"},
                "mirai": {"ack.csv", "scan.csv", "syn.csv", "udp.csv", "udpplain.csv"}}


def signature(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect_csv(path, stage_root, old, sha=None, size=None, row_count=None):
    identity = file_identity(path, stage_root)
    sha = sha or signature(path)
    reference = old.get(identity["source_file"])
    columns = header(path)
    return dict(**identity, bytes=path.stat().st_size if size is None else size,
                sha256=sha, row_count=row_count if row_count is not None else None,
                feature_count=len(columns), feature_names_sha256=digest(columns),
                previous_sha256=reference["sha256"] if reference else None,
                identical_to_previous=bool(reference and sha == reference["sha256"]),
                previous_row_count=reference["row_count"] if reference else None)


def stage_and_compare(source, output, previous_audit):
    source, output, previous_audit = Path(source).resolve(), Path(output).resolve(), Path(previous_audit).resolve()
    if output.exists():
        raise FileExistsError(f"Use a new recheck directory: {output}")
    old_summary, old_manifest = load_manifest(previous_audit)
    old = {r["source_file"]: r for r in old_manifest}
    devices = sorted(p for p in source.iterdir() if p.is_dir())
    if not devices or any(not (d / "benign_traffic.csv").is_file() for d in devices):
        raise ValueError("Expected device directories with benign_traffic.csv")
    if shutil.disk_usage(output.parent).free < old_summary["total_bytes"] + 1024 ** 3:
        raise RuntimeError("Insufficient disk space to stage an independent extracted copy")
    output.mkdir(parents=True)
    stage_root = output / "extracted_dataset"
    stage_root.mkdir()
    rows, sources = [], []
    for device in devices:
        dest_device = stage_root / device.name
        dest_device.mkdir()
        benign = device / "benign_traffic.csv"
        before = benign.stat()
        copied = dest_device / benign.name
        shutil.copyfile(benign, copied)
        row = inspect_csv(copied, stage_root, old)
        if signature(benign) != row["sha256"]:
            raise ValueError(f"Benign copy does not match source: {benign}")
        after = benign.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError(f"Source changed during staging: {benign}")
        rows.append(row)
        sources.append(dict(path=str(benign), sha256=row["sha256"], kind="supplied_benign_csv"))
        for archive in sorted(device.glob("*.rar")):
            family = archive.stem.removesuffix("_attacks")
            if archive.stem != family + "_attacks" or family not in ATTACK_NAMES:
                raise ValueError(f"Unexpected archive: {archive}")
            listing = subprocess.run(["tar", "-tf", str(archive)], capture_output=True, check=True, text=True)
            entries = [line.strip() for line in listing.stdout.splitlines() if line.strip()]
            if len(entries) != len(set(entries)) or set(entries) != ATTACK_NAMES[family]:
                raise ValueError(f"Unexpected/missing archive CSV entries in {archive}: {entries}")
            if any(Path(entry).name != entry or "/" in entry or "\\" in entry for entry in entries):
                raise ValueError("Archive member paths must be simple expected CSV basenames")
            before = archive.stat()
            archive_sha = signature(archive)
            sources.append(dict(path=str(archive), sha256=archive_sha, kind="supplied_rar", entries=entries))
            destination = dest_device / archive.stem
            destination.mkdir()
            for entry in entries:
                path = destination / entry
                sha, nbytes, newlines, last = hashlib.sha256(), 0, 0, b""
                error_log = output / "last_tar_stderr.log"
                with error_log.open("wb") as errors, path.open("xb") as out:
                    process = subprocess.Popen(["tar", "-xOf", str(archive), entry], stdout=subprocess.PIPE, stderr=errors)
                    try:
                        while block := process.stdout.read(1024 * 1024):
                            out.write(block)
                            sha.update(block)
                            nbytes += len(block)
                            newlines += block.count(b"\n")
                            last = block[-1:]
                    finally:
                        process.stdout.close()
                    code = process.wait()
                if code != 0 or nbytes == 0:
                    raise RuntimeError(f"Archive extraction failed ({code}): {archive}/{entry}; see {error_log}")
                row_count = max(0, newlines + int(bool(last) and last != b"\n") - 1)
                row = inspect_csv(path, stage_root, old, sha.hexdigest(), nbytes, row_count)
                if row["identical_to_previous"] and row_count != row["previous_row_count"]:
                    raise ValueError("Independent line count disagrees with identical-file prior audit")
                rows.append(row)
                write_json(output / "progress.json", dict(stage="extracting_and_comparing", csv_done=len(rows),
                                                            last_file=row["source_file"],
                                                            identical_so_far=sum(r["identical_to_previous"] for r in rows)))
                print(f"[{len(rows)}] {row['source_file']}: "
                      f"{'same SHA-256 as previous CSV' if row['identical_to_previous'] else 'changed/new CSV'}", flush=True)
            after = archive.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or signature(archive) != archive_sha:
                raise ValueError(f"Archive changed during staging: {archive}")
    missing = sorted(set(old) - {r["source_file"] for r in rows})
    extra = sorted({r["source_file"] for r in rows} - set(old))
    identical_count = sum(r["identical_to_previous"] for r in rows)
    all_identical = not missing and not extra and identical_count == len(old)
    write_csv(output / "csv_comparison.csv", rows)
    write_json(output / "supplied_source_manifest.json", sources)
    report = dict(status="byte_identical_to_previous_dataset" if all_identical else "changed_dataset_requires_full_audit",
                  supplied_data_root=str(source), extracted_inspection_root=str(stage_root),
                  previous_audit=str(previous_audit), previous_manifest_sha256=old_summary["manifest_sha256"],
                  source_files=len(sources), supplied_archives=sum(s["kind"] == "supplied_rar" for s in sources),
                  inspected_csv_files=len(rows), byte_identical_csv_files=identical_count,
                  different_or_new_csv_files=len(rows) - identical_count, missing_csv_files=missing, extra_csv_files=extra,
                  all_headers_have_115_features=all(r["feature_count"] == 115 for r in rows),
                  identical_column_names_and_order_across_files=len({r["feature_names_sha256"] for r in rows}) == 1,
                  supplied_sources_modified=False, test_outcomes_opened=False, training_performed=False,
                  prior_data_findings_applicable=all_identical,
                  evidence="Fresh extraction from supplied archives; SHA-256 computed over every extracted CSV byte and every supplied benign CSV. Previous counts/quality/duplicate analysis apply only if all CSVs are byte-identical.")
    write_json(output / "recheck_summary.json", report)
    print(f"Recheck complete: {identical_count}/{len(rows)} CSV files byte-identical to previous data", flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "DatasetsIoTBotnet/detection+of+iot+botnet+attacks+n+baiot")
    parser.add_argument("--output", type=Path, default=ROOT / "results/new_dataset_recheck_v1")
    parser.add_argument("--previous-audit", type=Path, default=ROOT / "results/audit_v1")
    args = parser.parse_args()
    stage_and_compare(args.source, args.output, args.previous_audit)
