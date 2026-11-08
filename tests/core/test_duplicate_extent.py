import hashlib
import unittest

import numpy as np

from src.analyze_duplicate_extent import group_bucket, maximal_run, runs
from src.data_inventory import HASH_DTYPE


class DuplicateExtentTests(unittest.TestCase):
    def test_membership_runs_include_singletons_and_edges(self):
        mask = np.array([True, True, False, True, False, True, True])
        self.assertEqual([(int(a), int(b)) for a, b in runs(mask)], [(0, 2), (3, 4), (5, 7)])
        self.assertEqual(list(runs(np.array([], dtype=bool))), [])

    def test_maximal_anchor_interval_does_not_bridge_a_mismatch(self):
        mask = np.array([False, True, True, True, False, True])
        self.assertEqual(maximal_run(mask, 2), (1, 4))
        self.assertEqual(maximal_run(mask, 5), (5, 6))
        self.assertEqual(maximal_run(np.array([True, True]), 0), (0, 2))
        with self.assertRaises(ValueError):
            maximal_run(mask, 0)

    def test_grouped_results_match_independent_set_reference(self):
        rng = np.random.default_rng(7)
        file_device = np.array([0, 0, 1, 2, 3], dtype=np.uint8)
        file_class = np.array([0, 1, 0, 1, 2], dtype=np.uint8)
        identity = [(int(rng.integers(8)), int(rng.integers(5)), row) for row in range(150)]
        rows = np.empty(len(identity), dtype=HASH_DTYPE)
        for i, (value, file_id, row) in enumerate(identity):
            rows[i] = (hashlib.blake2b(str(value).encode(), digest_size=16).digest(), file_id, row)
        result = group_bucket(rows, file_device, file_class)
        grouped = {}
        for record in rows:
            grouped.setdefault(bytes(record["hash"]), []).append((int(record["file"]), int(record["row"])))
        representatives = set()
        for group in grouped.values():
            for class_id in {file_class[file_id] for file_id, _ in group}:
                representatives.add(min((file_id, row) for file_id, row in group if file_class[file_id] == class_id))
        for i, record in enumerate(rows):
            file_id, row = int(record["file"]), int(record["row"])
            group = grouped[bytes(record["hash"])]
            self.assertEqual(bool(result["shared"][i]), len({file_device[f] for f, _ in group}) > 1)
            self.assertEqual(bool(result["conflict"][i]), len({file_class[f] for f, _ in group}) > 1)
            self.assertEqual(bool(result["representative"][i]), (file_id, row) in representatives)
        for file_id in range(5):
            unique = len({bytes(r["hash"]) for r in rows if r["file"] == file_id})
            self.assertEqual(result["unique_per_file"][file_id], unique)

    def test_same_device_duplicates_are_not_cross_device_shared(self):
        rows = np.array([(b"x" * 16, 0, 0), (b"x" * 16, 1, 0), (b"y" * 16, 0, 1)], dtype=HASH_DTYPE)
        result = group_bucket(rows, np.array([0, 0]), np.array([1, 1]))
        self.assertFalse(result["shared"].any())
        self.assertEqual(result["representative"].sum(), 2)


if __name__ == "__main__":
    unittest.main()
