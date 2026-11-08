import copy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from src.experiments.rf_benign_density_coverage_v42.selector import Pool, select
from src.experiments.rf_benign_density_coverage_v42.audit import audit_selection as audit_p1
from src.experiments.rf_benign_density_coverage_v42_p2.audit import audit_selection, audit_diagnostics
from src.experiments.rf_benign_density_coverage_v42.contracts import diagnostics
from src.experiments.rf_benign_density_coverage_v42_p2.loader import BoundReader, sha, fingerprints


class LoaderTests(unittest.TestCase):
    def setUp(self):
        workspace = Path(__file__).resolve().parents[3] / "tools/_runtime/rf42_p2_synthetic"
        workspace.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=workspace)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        x = np.arange(8 * 115, dtype=np.float32).reshape(8, 115)
        self.x = x
        masked = x.copy(); masked[:, :30] = 0
        np.save(self.root / "rows.npy", np.arange(8))
        np.save(self.root / "x.npy", x)
        roles = np.array([0, 1, 0, 2, 0, 1, 0, 2], np.uint8)
        np.savez(self.root / "groups.npz", role=roles, hashes=fingerprints(masked))
        np.savez(self.root / "assignment.npz", row_index=np.arange(8), group_id=np.arange(8), role=roles, block=np.full(8, 255))
        entries = {}
        for name, kind, keys in [("rows.npy", "metadata_npy", []), ("x.npy", "FIT_row_scoped_feature_cache", []),
                                ("groups.npz", "metadata_npz", ["role", "hashes"]),
                                ("assignment.npz", "metadata_npz", ["row_index", "group_id", "role", "block"])]:
            entries[name] = dict(sha256=sha(self.root / name), kind=kind, allowed_keys=keys)
        self.manifest = dict(entries=entries, groups_path="groups.npz", original_train_devices=["source"],
            device_codes=["source", "held"], inventory=[dict(file_id=0, device_id="source", class_index=0,
                assignment_path="assignment.npz", feature_path="x.npy", cache_rows_path="rows.npy")])
        self.frame = dict(classes=np.zeros(4, np.uint8), devices=np.zeros(4, np.uint8),
                          file_id=np.zeros(4, np.uint16), row_index=np.array([0, 2, 4, 6]),
                          group_id=np.array([0, 2, 4, 6]), blocks=np.full(4, 255))

    def test_01_hash_before_mapping(self):
        reader = BoundReader(self.root, self.manifest)
        self.manifest["entries"]["groups.npz"]["sha256"] = "0" * 64
        with patch("numpy.load", side_effect=AssertionError("must not map before SHA")):
            with self.assertRaises(ValueError): reader.fit_features(self.frame)

    def test_02_only_FIT_rows(self):
        reader = BoundReader(self.root, self.manifest)
        np.testing.assert_array_equal(reader.fit_features(self.frame), self.x[[0, 2, 4, 6]])
        events = reader.finish()
        self.assertEqual(events["CAL_feature_rows"], 0)
        self.assertEqual(events["EVAL_feature_rows"], 0)
        self.assertEqual([e["rows"] for e in events["events"] if e["action"] == "FIT_feature_rows_read"], [4])

    def test_03_roles_rejected_before_feature_access(self):
        for role in ("CAL", "EVAL"):
            with patch("numpy.load", side_effect=AssertionError("role must be checked first")):
                with self.assertRaises(PermissionError): BoundReader(self.root, self.manifest).fit_features(self.frame, role=role)

    def test_04_global_and_assignment_roles(self):
        for row, group in ((1, 1), (3, 3), (1, 0)):
            frame = copy.deepcopy(self.frame); frame["row_index"][0] = row; frame["group_id"][0] = group
            with self.assertRaises(PermissionError): BoundReader(self.root, self.manifest).fit_features(frame)

    def test_05_source_and_class_identity(self):
        for key, value in (("devices", 1), ("classes", 2), ("file_id", 99)):
            frame = copy.deepcopy(self.frame); frame[key][0] = value
            with self.assertRaises(PermissionError): BoundReader(self.root, self.manifest).fit_features(frame)

    def test_06_raw_identity(self):
        frame = copy.deepcopy(self.frame); frame["row_index"][0] = 100
        with self.assertRaises(PermissionError): BoundReader(self.root, self.manifest).fit_features(frame)
        frame = {k: np.repeat(v[:1], 2) for k, v in self.frame.items()}
        with self.assertRaises(ValueError): BoundReader(self.root, self.manifest).fit_features(frame)

    def test_07_group_fingerprints(self):
        changed = self.x.copy(); changed[0, 50] += 17
        np.save(self.root / "x.npy", changed)
        self.manifest["entries"]["x.npy"]["sha256"] = sha(self.root / "x.npy")
        with self.assertRaises(ValueError): BoundReader(self.root, self.manifest).fit_features(self.frame)

    def test_08_allowlist_and_metadata_keys(self):
        reader = BoundReader(self.root, self.manifest)
        with self.assertRaises(PermissionError): reader.checked("not-listed.npz")
        with self.assertRaises(PermissionError): reader.metadata("groups.npz", ["labels"])
        self.manifest["entries"]["../escape"] = dict(sha256="0" * 64)
        with self.assertRaises(PermissionError): reader.checked("../escape")

    def test_09_cache_mutation(self):
        reader = BoundReader(self.root, self.manifest); reader.checked("x.npy")
        with (self.root / "x.npy").open("ab") as stream: stream.write(b"changed")
        with self.assertRaises(ValueError): reader.fit_features(self.frame)

    def test_10_matrix_schema(self):
        np.save(self.root / "x.npy", self.x.astype(np.float64))
        self.manifest["entries"]["x.npy"]["sha256"] = sha(self.root / "x.npy")
        with self.assertRaises(ValueError): BoundReader(self.root, self.manifest).fit_features(self.frame)

    def test_11_independent_auditors_agree(self):
        for seed in range(4):
            rng = np.random.default_rng(seed)
            groups = np.repeat(np.arange(12), 4)
            x = np.zeros((48, 115), np.float32); x[:, 30:] = rng.normal(size=(12, 85))[groups]
            p = Pool(x, groups, np.arange(48), np.zeros(48, int), np.zeros(48, int), np.zeros(48, int), np.zeros(48, int), 0)
            for q in (10, 25, 40):
                result = select(p, q)
                self.assertEqual(audit_p1(p, q, result)["status"], "passed")
                self.assertEqual(audit_selection(p, q, result)["status"], "passed")
                z=np.asarray(result["geometry"]); population=np.bincount(groups)
                selected=np.asarray(result["selected_group_counts"])
                measured=diagnostics(z,population,selected)
                self.assertEqual(audit_diagnostics(z,population,selected,measured)["status"],"passed")

    def test_12_mutation_detection(self):
        x = np.zeros((40, 115), np.float32); x[:, 30:] = np.repeat(np.arange(10), 4)[:, None]
        p = Pool(x, np.repeat(np.arange(10), 4), np.arange(40), np.zeros(40, int), np.zeros(40, int), np.zeros(40, int), np.zeros(40, int), 0)
        result = select(p, 25)
        for key in ("farthest_group_ids", "owner", "cell_mass", "selected_group_counts", "selected_rows"):
            changed = copy.deepcopy(result); changed[key][0] += 100
            with self.assertRaises((ValueError, KeyError)): audit_selection(p, 25, changed)


if __name__ == "__main__": unittest.main()
