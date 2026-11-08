"""Local integration tests use synthetic numeric fixtures, never research rows."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
os.environ["SENTINEL_DATA_DIR"] = str(ROOT / ".localdata/test-runs" / uuid4().hex)
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient
from backend.app import app
from backend.common import DATA, HANDOFF, connect, read_json


class LocalIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.headers = {"X-Sentinel-Local": "1"}
        cls.catalog = cls.client.get("/api/catalog").json()
        cls.names = cls.catalog["features"]
        cls.bundle = cls.catalog["bundles"][0]

    def upload(self, rows, names=None):
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(names or self.names)
        writer.writerows(rows)
        response = self.client.post("/api/files?filename=synthetic-test.csv", content=buffer.getvalue().encode(), headers=self.headers)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["id"]

    def submit(self, file_id, policy="strict", key=None):
        payload = {"file_id": file_id, "bundle_id": self.bundle["bundle_id"], "invalid_policy": policy, "request_key": key or uuid4().hex}
        response = self.client.post("/api/jobs", json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 202, response.text)
        return response.json(), payload

    def wait(self, identifier):
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            job = self.client.get(f"/api/jobs/{identifier}").json()
            if job["status"] in {"completed", "partial_completed", "failed", "cancelled"}:
                return job
            time.sleep(.1)
        self.fail("Worker failed to finish: " + str(job))

    def test_01_catalog_does_not_activate_or_include_ae(self):
        self.assertIsNone(self.catalog["active_bundle_id"])
        self.assertEqual(len(self.names), 115)
        self.assertEqual(len(self.catalog["classes"]), 11)
        self.assertFalse(self.catalog["ae_enabled"])

    def test_02_real_saved_pipeline_and_full_threshold(self):
        job, _ = self.submit(self.upload([[0] * 115] * 3))
        done = self.wait(job["id"])
        self.assertEqual(done["status"], "completed", done)
        result = self.client.get(f"/api/jobs/{job['id']}/results").json()
        expected = read_json(HANDOFF / "examples/responses.synthetic.all-bundles.json")
        # Compare against the bundled reference engine's saved synthetic output.
        if isinstance(expected, list):
            reference = next(item for item in expected if item["bundle_id"] == self.bundle["bundle_id"])
        else:
            reference = read_json(HANDOFF / "examples/response.synthetic.json")
        self.assertEqual(result["items"][0]["attack_score"], reference["predictions"][0]["attack_score"])
        self.assertEqual(float(result["items"][0]["threshold"]).hex(), self.bundle["threshold_hex"])
        self.assertEqual(done["assessed_rows"], done["alert_rows"] + done["no_alert_rows"])
        self.assertEqual(done["total_rows"], done["assessed_rows"] + done["invalid_rows"] + done["unprocessed_rows"])
        self.assertNotIn("accuracy", result)

    def test_03_strict_invalid_does_not_predict_any_rows(self):
        bad = [0] * 115; bad[35] = "NaN"
        job, _ = self.submit(self.upload([[0] * 115, bad]))
        done = self.wait(job["id"])
        self.assertEqual(done["status"], "failed")
        self.assertEqual(done["assessed_rows"], 0)
        self.assertEqual(done["invalid_rows"], 1)
        self.assertEqual(done["unprocessed_rows"], 1)

    def test_04_skip_invalid_is_partial_and_not_benign(self):
        bad = [0] * 115; bad[36] = "true"
        job, _ = self.submit(self.upload([[0] * 115, bad, [0] * 115]), "skip_invalid")
        done = self.wait(job["id"])
        self.assertEqual(done["status"], "partial_completed", done)
        self.assertEqual((done["assessed_rows"], done["invalid_rows"], done["unprocessed_rows"]), (2, 1, 0))
        rows = self.client.get(f"/api/jobs/{job['id']}/results").json()["items"]
        self.assertEqual([row["row_index"] for row in rows], [1, 3])

    def test_05_duplicate_or_extra_header_rejected(self):
        names = self.names[:]; names[-1] = names[0]
        job, _ = self.submit(self.upload([[0] * 115], names))
        done = self.wait(job["id"])
        self.assertEqual(done["status"], "failed")
        self.assertIn("FEATURE_SCHEMA_MISMATCH", done["error"])

    def test_06_reordered_header_and_negative_covariance(self):
        values = [0] * 115; values[35] = -1.25
        first, _ = self.submit(self.upload([values]))
        a = self.wait(first["id"])
        second, _ = self.submit(self.upload([list(reversed(values))], list(reversed(self.names))))
        b = self.wait(second["id"])
        self.assertEqual(a["status"], "completed", a)
        self.assertEqual(b["status"], "completed", b)
        row_a = self.client.get(f"/api/jobs/{first['id']}/results").json()["items"][0]
        row_b = self.client.get(f"/api/jobs/{second['id']}/results").json()["items"][0]
        self.assertEqual(row_a["attack_score"], row_b["attack_score"])

    def test_07_all_invalid_and_float32_overflow(self):
        bad = [0] * 115; bad[30] = "1e100"
        job, _ = self.submit(self.upload([bad]), "skip_invalid")
        done = self.wait(job["id"])
        self.assertEqual(done["status"], "failed")
        self.assertEqual(done["assessed_rows"], 0)
        self.assertEqual(done["invalid_rows"], 1)

    def test_08_idempotency_and_digest_conflict(self):
        identifier = self.upload([[0] * 115])
        job, payload = self.submit(identifier)
        again = self.client.post("/api/jobs", json=payload, headers=self.headers)
        self.assertEqual(again.json()["id"], job["id"])
        payload["invalid_policy"] = "skip_invalid"
        self.assertEqual(self.client.post("/api/jobs", json=payload, headers=self.headers).status_code, 409)
        self.wait(job["id"])

    def test_09_review_revision_and_export_provenance(self):
        job = self.client.post("/api/demo", headers=self.headers).json()
        before = self.client.get(f"/api/jobs/{job['id']}/results").json()["items"][0]
        url = f"/api/predictions/{before['id']}/reviews"
        payload = {"disposition": "uncertain", "note": "Synthetic test review", "expected_revision": 0}
        self.assertEqual(self.client.post(url, json=payload, headers=self.headers).status_code, 201)
        self.assertEqual(self.client.post(url, json=payload, headers=self.headers).status_code, 409)
        after = self.client.get(f"/api/jobs/{job['id']}/results").json()["items"][0]
        self.assertEqual(before["attack_score"], after["attack_score"])
        self.assertEqual(after["review"]["revision"], 1)
        export = self.client.get(f"/api/jobs/{job['id']}/export")
        self.assertEqual(export.status_code, 200)
        self.assertIn("ui_demo", export.text)
        self.assertIn(self.bundle["model_sha256"], export.text)

    def test_10_cross_origin_and_extra_fields_rejected(self):
        self.assertEqual(self.client.post("/api/demo").status_code, 403)
        self.assertEqual(self.client.post("/api/demo", headers={**self.headers,"Origin":"https://example.invalid"}).status_code, 403)
        self.assertEqual(self.client.post("/api/jobs", json={"threshold_override": .1}, headers=self.headers).status_code, 422)

    def test_11_demo_is_labelled_and_read_get_is_stable(self):
        job = self.client.post("/api/demo", headers=self.headers).json()
        self.assertEqual(job["origin"], "ui_demo")
        url = f"/api/jobs/{job['id']}/results?limit=200"
        self.assertEqual(self.client.get(url).json(), self.client.get(url).json())
        cases = self.client.get(url).json()["items"]
        self.assertTrue(any(row["is_alert"] and row["closed_set_label"] == "benign" for row in cases))
        for row in cases:
            self.assertEqual(row["is_alert"], row["attack_score"] >= row["threshold"])
            self.assertEqual(row["closed_set_label"] == "benign", 1-row["attack_score"] >= row["attack_candidate_score"])

    def test_12_handoff_bytes_still_match_manifest(self):
        manifest = read_json(HANDOFF.parent.parent / "BLUEPRINT_MANIFEST.json")
        root = HANDOFF.parent.parent
        for relative, expected in manifest["files"].items():
            self.assertEqual(hashlib.sha256((root / relative).read_bytes()).hexdigest(), expected, relative)

    def test_13_cancel_before_validation_does_not_make_predictions(self):
        job, _ = self.submit(self.upload([[0] * 115] * 100))
        response = self.client.post(f"/api/jobs/{job['id']}/cancel", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        done = self.wait(job["id"])
        self.assertEqual(done["status"], "cancelled", done)
        self.assertEqual(done["assessed_rows"], 0)

    def test_14_multiple_chunks_and_pagination_are_persisted(self):
        job, _ = self.submit(self.upload([[0] * 115] * 501))
        done = self.wait(job["id"])
        self.assertEqual(done["status"], "completed", done)
        self.assertEqual(done["assessed_rows"], 501)
        first = self.client.get(f"/api/jobs/{job['id']}/results?limit=200").json()
        self.assertEqual(first["next_cursor"], 200)
        second = self.client.get(f"/api/jobs/{job['id']}/results?after=200&limit=200").json()
        self.assertEqual(second["items"][0]["row_index"], 201)
        with TestClient(app) as another_client:
            reread = another_client.get(f"/api/jobs/{job['id']}").json()
            self.assertEqual(reread["assessed_rows"], 501)


if __name__ == "__main__":
    unittest.main(verbosity=2)
