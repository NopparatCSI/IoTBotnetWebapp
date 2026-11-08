from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APP_ROOT.parent
HANDOFF = PROJECT_ROOT / "deliverables/webapp_development_blueprint_2026-10-29_v1/model_handoff/rf36_webapp_handoff_2026-10-29_v1"
DATA = Path(os.environ.get("SENTINEL_DATA_DIR", str(APP_ROOT / ".localdata"))).resolve()
if not DATA.is_relative_to(APP_ROOT.resolve()):
    raise RuntimeError("Local prototype data must remain inside webapp/")
RF_PYTHON = Path(os.environ.get("SENTINEL_RF_PYTHON", str(Path.home() / "miniconda3/envs/nongpla/python.exe")))
MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 50_000


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@contextmanager
def connect():
    db = sqlite3.connect(DATA / "sentinel.sqlite", timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=30000")
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize():
    for directory in (DATA, DATA / "uploads", DATA / "staging", DATA / "logs"):
        directory.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS files (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT NOT NULL,
          bytes INTEGER NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS jobs (
          id TEXT PRIMARY KEY, file_id TEXT, filename TEXT NOT NULL,
          bundle_id TEXT NOT NULL, snapshot TEXT NOT NULL, status TEXT NOT NULL,
          stage TEXT NOT NULL, origin TEXT NOT NULL, invalid_policy TEXT NOT NULL,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL, total_rows INTEGER,
          scanned_rows INTEGER NOT NULL DEFAULT 0, valid_rows INTEGER NOT NULL DEFAULT 0,
          invalid_rows INTEGER NOT NULL DEFAULT 0, assessed_rows INTEGER NOT NULL DEFAULT 0,
          alert_rows INTEGER NOT NULL DEFAULT 0, error TEXT, pid INTEGER,
          request_key TEXT UNIQUE, request_digest TEXT
        );
        CREATE TABLE IF NOT EXISTS predictions (
          id TEXT PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id),
          row_index INTEGER NOT NULL, payload TEXT NOT NULL,
          UNIQUE(job_id,row_index)
        );
        CREATE TABLE IF NOT EXISTS invalid_rows (
          job_id TEXT NOT NULL REFERENCES jobs(id), row_index INTEGER NOT NULL,
          column_name TEXT, reason TEXT NOT NULL, PRIMARY KEY(job_id,row_index)
        );
        CREATE TABLE IF NOT EXISTS reviews (
          id INTEGER PRIMARY KEY AUTOINCREMENT, prediction_id TEXT NOT NULL REFERENCES predictions(id),
          disposition TEXT NOT NULL, note TEXT NOT NULL, revision INTEGER NOT NULL,
          created_at TEXT NOT NULL, UNIQUE(prediction_id,revision)
        );
        CREATE INDEX IF NOT EXISTS predictions_job_idx ON predictions(job_id,row_index);
        CREATE INDEX IF NOT EXISTS reviews_prediction_idx ON reviews(prediction_id,revision);
        """)


def job_dict(row):
    if row is None:
        return None
    value = dict(row)
    value.pop("pid", None)
    value.pop("request_key", None)
    value.pop("request_digest", None)
    value["snapshot"] = json.loads(value["snapshot"])
    value["no_alert_rows"] = value["assessed_rows"] - value["alert_rows"]
    total = value["total_rows"]
    value["unprocessed_rows"] = None if total is None else max(0, total - value["assessed_rows"] - value["invalid_rows"])
    with connect() as db:
        value["reviewed_rows"] = db.execute("SELECT COUNT(DISTINCT r.prediction_id) FROM reviews r JOIN predictions p ON p.id=r.prediction_id WHERE p.job_id=?", (value["id"],)).fetchone()[0]
    return value
