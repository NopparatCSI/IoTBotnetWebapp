import csv
from contextlib import contextmanager
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from src.common import CLASSES, digest, read_json, validate_splits, write_csv, write_json
from src.data_inventory import audit, iter_numeric, numeric_block
from src.check_provenance import verify
from src.prepare_splits import multiclass_split, prepare


@contextmanager
def workspace_temp():
    base = Path(__file__).resolve().parents[1] / "results" / "test_tmp"
    base.mkdir(parents=True, exist_ok=True)
    temp = tempfile.TemporaryDirectory(dir=base)
    resolved = Path(temp.name).resolve()
    if not resolved.is_relative_to(base.resolve()):
        raise RuntimeError("Temporary cleanup must stay inside the test workspace")
    try:
        yield temp.name
    finally:
        temp.cleanup()


class DataProtocolTests(unittest.TestCase):
    def test_numeric_quarantine_preserves_raw_indices(self):
        lines = [b"-1,0\n", b"NaN,1\n", b"1,inf\n", b"oops,1\n", b"1,2,3\n",
                 b"1e100,2\n", b",2\n", b"3,4\n", b'"1",2\n']
        indices, values, bad = numeric_block(lines, 2)
        self.assertEqual(indices.tolist(), [0, 7])
        np.testing.assert_array_equal(values, [[-1, 0], [3, 4]])
        self.assertEqual(len(bad), 7)
        self.assertEqual(bad[5], "float32_overflow")

    def test_streaming_audit_and_duplicate_provenance(self):
        with workspace_temp() as temp:
            root = Path(temp) / "data"
            columns = [f"f{i}" for i in range(115)]
            for device in ("A", "B"):
                path = root / device / "benign_traffic.csv"
                path.parent.mkdir(parents=True)
                with path.open("w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(columns)
                    writer.writerow([0] * 115)
                    writer.writerow([0] * 115)
                    writer.writerow([1 if device == "A" else 2] * 115)
                    writer.writerow(["bad"] + [0] * 114)
            out = Path(temp) / "audit"
            summary = audit(root, out, chunk_rows=2, buckets=4)
            self.assertEqual(summary["total_rows"], 8)
            self.assertEqual(summary["invalid_rows"], 2)
            report = read_json(out / "duplicate_report.json")
            self.assertEqual(report["duplicate_fingerprint_groups"], 1)
            self.assertEqual(report["cross_device_groups"][0]["fingerprint_groups"], 1)
            self.assertEqual(report["within_file_repeated_rows"]["A/benign_traffic.csv"], 1)
            provenance = verify(out, radius=1)
            self.assertFalse(provenance["training_data_ready"])
            self.assertGreater(provenance["verified_raw_center_pairs"], 0)
            rows = list(iter_numeric(root / "A" / "benign_traffic.csv", columns, 2))
            self.assertEqual([i for chunk, _, _ in rows for i in chunk], [0, 1, 2])
            self.assertEqual(list(rows[-1][2]), [3])
            with self.assertRaises(ValueError):
                list(iter_numeric(root / "A" / "benign_traffic.csv", columns[::-1]))

    def test_identical_files_block_sampling(self):
        with workspace_temp() as temp:
            root = Path(temp) / "data"
            for device in ("A", "B"):
                p = root / device / "benign_traffic.csv"
                p.parent.mkdir(parents=True)
                p.write_text(",".join(f"f{i}" for i in range(115)) + "\n" + ",".join(["0"] * 115) + "\n")
            out = Path(temp) / "audit"
            summary = audit(root, out, 2, 4)
            self.assertEqual(summary["status"], "blocked_identical_files_review_provenance")
            with self.assertRaises(ValueError):
                prepare(out, Path(temp) / "splits")

    def test_device_overlap_rejected(self):
        devices = list("ABCDEFGHI")
        rows = multiclass_split([dict(device_id=d, class_id=c, valid_rows=10)
                                 for d in devices for c in CLASSES], devices)
        validate_splits(rows, devices)
        rows[0]["device"] = rows[1]["device"]
        with self.assertRaises(ValueError):
            validate_splits(rows, devices)

    def test_realistic_row_manifests_gap_balance_and_determinism(self):
        # Small synthetic provenance; the actual test source is never opened.
        with workspace_temp() as temp:
            root = Path(temp)
            audit_dir = root / "audit"
            audit_dir.mkdir()
            devices = list("ABCDEFGHI")
            config = dict(split=dict(manifest="split.csv"), ae_early_stopping_split=dict(
                boundary_fraction=.8, excluded_rows_before_boundary=1000,
                minimum_fit_rows_after_gap=1000, minimum_stop_rows=500),
                pilot_sampling_caps=dict(ae_fit_benign_per_device=25, ae_stop_benign_per_device=10,
                                        rf_train_benign_per_device=30, rf_train_attack_per_file=5))
            write_json(root / "experiment_plan.json", config)
            manifest = []
            for device in devices:
                for c in CLASSES:
                    invalid_path = audit_dir / f"{device}_{c}.npy"
                    invalid = np.array([0, 7000, 8000], dtype=np.int64) if c == "benign" else np.array([], dtype=np.int64)
                    np.save(invalid_path, invalid)
                    n = 10000 if c == "benign" else 10
                    manifest.append(dict(file_id=len(manifest), label=int(c != "benign"), bytes=100, mtime_ns=1,
                                         row_count=n, valid_rows=n - len(invalid), invalid_rows=len(invalid), schema_valid=True,
                                         source_file=f"{device}/{c}.csv", device_id=device, class_id=c,
                                         sha256=f"sha-{device}-{c}", invalid_indices_path=str(invalid_path)))
            splits = multiclass_split(manifest, devices)
            write_csv(root / "split.csv", splits)
            write_csv(audit_dir / "data_manifest.csv", manifest)
            write_json(audit_dir / "audit_summary.json", dict(status="complete", manifest_sha256=digest(manifest),
                                                              schema_sha256="schema"))
            write_json(audit_dir / "duplicate_report.json", dict(cross_device_groups=[]))
            with patch("src.prepare_splits.ROOT", root):
                prepare(audit_dir, root / "one", [42], ["binary", "multiclass"])
                prepare(audit_dir, root / "two", [42], ["binary", "multiclass"])
            one = root / "one" / "binary" / "fold_01" / "seed_42"
            two = root / "two" / "binary" / "fold_01" / "seed_42"
            record = read_json(one / "split_manifest.json")
            self.assertEqual(record, read_json(two / "split_manifest.json"))
            with np.load(one / "row_manifest.npz") as arrays:
                for entry in record["entries"]:
                    if entry["role"] != "train":
                        self.assertTrue(entry["all_valid_rows"])
                        self.assertNotIn("rows_key", entry)
                    if entry["use"] == "ae_fit":
                        selected = arrays[entry["rows_key"]]
                        self.assertTrue(np.all(selected < 7000))
                        self.assertEqual(len(selected), 25)
                        self.assertNotIn(0, selected)
                    if entry["use"] == "ae_stop":
                        self.assertTrue(np.all(arrays[entry["rows_key"]] > 8000))
                    if entry["use"] == "ae_gap":
                        np.testing.assert_array_equal(arrays[entry["rows_key"]], np.arange(7000, 8000))
            self.assertTrue(record["training_data_ready"])
            # Changing held-out evaluation row counts cannot change sampled train identities.
            for row in manifest:
                if row["device_id"] == "A":
                    row["row_count"] += 1
                    row["valid_rows"] += 1
            write_csv(audit_dir / "data_manifest.csv", manifest)
            write_json(audit_dir / "audit_summary.json", dict(status="complete", manifest_sha256=digest(manifest),
                                                              schema_sha256="schema"))
            with patch("src.prepare_splits.ROOT", root):
                prepare(audit_dir, root / "changed_test", [42], ["binary"])
            other = root / "changed_test" / "binary" / "fold_01" / "seed_42" / "row_manifest.npz"
            with np.load(one / "row_manifest.npz") as left, np.load(other) as right:
                for key in left.files:
                    np.testing.assert_array_equal(left[key], right[key])


if __name__ == "__main__":
    unittest.main()
