"""Verify duplicate witnesses against original CSV bytes and neighboring rows.

This checks input provenance, never model outcomes. Identical sequences are
evidence requiring source review, not proof of the physical capture origin.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
from pathlib import Path

import numpy as np

from .common import ROOT, read_json, write_json


def verify(audit_dir, radius=32):
    audit_dir = Path(audit_dir).resolve()
    summary = read_json(audit_dir / "audit_summary.json")
    duplicates = read_json(audit_dir / "duplicate_report.json")
    data_root = Path(summary["data_root"])
    # Keep one retained witness per file set, avoiding repeated rows from one file.
    selected, seen = [], set()
    for group in duplicates["examples"]:
        refs = {r["source_file"]: r for r in group["rows"]}
        if len({source.split("/")[0] for source in refs}) < 2:
            continue
        key = tuple(sorted(refs))
        if key not in seen:
            seen.add(key)
            selected.append(dict(fingerprint=group["fingerprint"], refs=list(refs.values())))
    wanted = defaultdict(set)
    for group in selected:
        for ref in group["refs"]:
            wanted[ref["source_file"]].update(range(max(0, ref["row_index"] - radius), ref["row_index"] + radius + 1))
    lines = {}
    for source, positions in wanted.items():
        saved = {}
        last_needed = max(positions)
        with (data_root / source).open("rb") as f:
            f.readline()
            for index, line in enumerate(f):
                if index in positions:
                    saved[index] = line.rstrip(b"\r\n")
                if index >= last_needed:
                    break
        lines[source] = saved
    witnesses = []
    for group in selected:
        refs = group["refs"]
        anchor = refs[0]
        center = lines[anchor["source_file"]][anchor["row_index"]]
        matches = []
        for ref in refs[1:]:
            other = lines[ref["source_file"]][ref["row_index"]]
            offsets = [offset for offset in range(-radius, radius + 1)
                       if anchor["row_index"] + offset in lines[anchor["source_file"]]
                       and ref["row_index"] + offset in lines[ref["source_file"]]
                       and lines[anchor["source_file"]][anchor["row_index"] + offset]
                       == lines[ref["source_file"]][ref["row_index"] + offset]]
            numeric_equal = np.array_equal(np.asarray(center.split(b","), dtype=np.float64),
                                           np.asarray(other.split(b","), dtype=np.float64))
            matches.append(dict(source_file=ref["source_file"], row_index=ref["row_index"],
                                exact_numeric_center_equal=bool(numeric_equal), exact_raw_center_equal=center == other,
                                matching_neighbor_offsets=offsets, matching_neighbor_count=len(offsets),
                                center_sha256=hashlib.sha256(other).hexdigest()))
        witnesses.append(dict(fingerprint=group["fingerprint"], anchor=anchor,
                              center_sha256=hashlib.sha256(center).hexdigest(), comparisons=matches))
    verified = sum(pair["exact_raw_center_equal"] for group in witnesses for pair in group["comparisons"])
    sequences = sum(pair["matching_neighbor_count"] >= 3 for group in witnesses for pair in group["comparisons"])
    has_overlap = bool(duplicates["cross_device_groups"])
    report = dict(version="ML1-provenance-review-v1", audit_manifest_sha256=summary["manifest_sha256"],
                  status="requires_source_and_protocol_review" if has_overlap else "no_cross_device_overlap_detected",
                  training_data_ready=not has_overlap, benchmark_allowed=False,
                  cross_device_fingerprint_groups=sum(g["fingerprint_groups"] for g in duplicates["cross_device_groups"]),
                  verified_raw_center_pairs=verified, verified_neighbor_sequence_pairs=sequences,
                  checked_neighbor_radius=radius, witnesses=witnesses,
                  interpretation="Exact shared numeric and raw sequences occur under different device folders. "
                                 "This is evidence of shared data; original capture provenance is not established.",
                  required_next_action="Resolve recording/source groups and revise protocol before real-data training or evaluation. "
                                       "Do not silently drop held-out duplicates or claim zero-adaptation device transfer.",
                  test_outcomes_opened=False, duplicate_rows_removed=False)
    write_json(audit_dir / "provenance_review.json", report)
    summary.update(provenance_status=report["status"], training_data_ready=report["training_data_ready"],
                   benchmark_allowed=False)
    write_json(audit_dir / "audit_summary.json", summary)
    print(f"Provenance: {verified} exact raw center pairs, {sequences} neighboring-sequence pairs; {report['status']}", flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=ROOT / "results" / "audit_v1")
    args = parser.parse_args()
    verify(args.audit)
