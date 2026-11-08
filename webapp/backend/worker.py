"""Separate pinned RF36 process; strict full-file validation precedes inference."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, HANDOFF, MAX_ROWS, connect, now, read_json

# Preserve the custom transformer's exact import namespace without importing research src.
sys.path.insert(0, str(HANDOFF))
import numpy as np
from rf36_runtime import ContractError, RF36Bundle

NUMBER = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$", re.ASCII)


class Cancelled(Exception):
    pass


def checkpoint(job_id, **values):
    with connect() as db:
        current = db.execute("SELECT status FROM jobs WHERE id=?", (job_id,)).fetchone()
        if current["status"] == "cancel_requested":
            raise Cancelled()
        values["updated_at"] = now()
        db.execute("UPDATE jobs SET " + ",".join(f"{key}=?" for key in values) + " WHERE id=?", (*values.values(), job_id))


def commit_predictions(job_id, records):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        current = db.execute("SELECT status FROM jobs WHERE id=?", (job_id,)).fetchone()
        if current["status"] == "cancel_requested":
            raise Cancelled()
        for row_index, payload in records:
            db.execute("INSERT INTO predictions VALUES (?,?,?,?)", (f"{job_id}:{row_index}", job_id, row_index, json.dumps(payload, allow_nan=False)))
        # Update from committed rows, never from browser counters or queue delivery counts.
        assessed = db.execute("SELECT COUNT(*) FROM predictions WHERE job_id=?", (job_id,)).fetchone()[0]
        alerts = db.execute("SELECT COUNT(*) FROM predictions WHERE job_id=? AND json_extract(payload,'$.is_alert')=1", (job_id,)).fetchone()[0]
        db.execute("UPDATE jobs SET assessed_rows=?,alert_rows=?,updated_at=? WHERE id=?", (assessed, alerts, now(), job_id))


def run(job_id):
    with connect() as db:
        job = dict(db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone())
        file_info = dict(db.execute("SELECT * FROM files WHERE id=?", (job["file_id"],)).fetchone())
    source = DATA / "uploads" / f"{file_info['id']}.csv"
    with source.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != file_info["sha256"]:
            raise ValueError("INPUT_CHECKSUM_MISMATCH: ไฟล์ไม่ตรงกับข้อมูลที่รับเข้า")
    schema = read_json(HANDOFF / "feature_schema.json")
    expected = schema["feature_names"]
    checkpoint(job_id, status="validating", stage="ตรวจข้อมูลทั้งไฟล์")
    stage = DATA / "staging" / f"{job_id}.jsonl"
    total = valid = invalid = 0
    pending_errors = []
    with source.open("r", encoding="utf-8-sig", newline="") as handle, stage.open("w", encoding="utf-8") as staged:
        reader = csv.reader(handle, strict=True)
        header = next(reader, None)
        if header is None or len(header) != 115 or len(set(header)) != 115 or set(header) != set(expected):
            raise ValueError("FEATURE_SCHEMA_MISMATCH: ต้องมี 115 features ตามแม่แบบ ครบและไม่ซ้ำ (ไม่รวม metadata/label)")
        order = [header.index(name) for name in expected]
        for total, cells in enumerate(reader, start=1):
            if total > MAX_ROWS:
                raise ValueError(f"ROW_LIMIT: ต้นแบบรองรับไม่เกิน {MAX_ROWS:,} แถวต่อไฟล์")
            values = []
            column, reason = None, None
            if len(cells) != 115:
                reason = "จำนวนคอลัมน์ในแถวไม่เท่ากับ 115"
            else:
                for index in order:
                    token = cells[index].strip()
                    if not NUMBER.fullmatch(token):
                        column, reason = header[index], "ต้องเป็นตัวเลข finite; ไม่รับค่าว่าง boolean NaN หรือ Infinity"
                        break
                    value = float(token)
                    with np.errstate(over="ignore", invalid="ignore"):
                        finite = math.isfinite(value) and bool(np.isfinite(np.float32(value)))
                    if not finite:
                        column, reason = header[index], "ค่าไม่ finite หลังแปลง float32 หรือเกินขนาดที่รองรับ"
                        break
                    values.append(value)
            if reason:
                invalid += 1
                pending_errors.append((job_id, total, column, reason))
            else:
                valid += 1
                staged.write(json.dumps({"index": total, "features": values}, allow_nan=False) + "\n")
            if total % 200 == 0:
                with connect() as db:
                    db.executemany("INSERT INTO invalid_rows VALUES (?,?,?,?)", pending_errors)
                pending_errors.clear()
                checkpoint(job_id, scanned_rows=total, valid_rows=valid, invalid_rows=invalid)
    with connect() as db:
        db.executemany("INSERT INTO invalid_rows VALUES (?,?,?,?)", pending_errors)
    checkpoint(job_id, total_rows=total, scanned_rows=total, valid_rows=valid, invalid_rows=invalid)
    if not valid:
        raise ValueError("NO_VALID_ROWS: ไม่มีแถวข้อมูลที่ประเมินได้")
    if invalid and job["invalid_policy"] == "strict":
        raise ValueError(f"STRICT_VALIDATION_FAILED: พบข้อมูลเสีย {invalid:,} แถว ยังไม่ได้ทำนายทั้งไฟล์")
    checkpoint(job_id, status="running", stage="กำลังโหลดชุดโมเดลที่เลือก")
    bundle = RF36Bundle(job["bundle_id"])
    snap = json.loads(job["snapshot"])
    if (bundle.info["model_sha256"] != snap["model_sha256"] or
            bundle.info["threshold_hex"] != snap["threshold_hex"] or
            bundle.registry["feature_schema_sha256"] != snap["feature_schema_sha256"] or
            bundle.info["decision_policy_id"] != snap["decision_policy_id"]):
        raise ValueError("BUNDLE_SNAPSHOT_MISMATCH: ชุดโมเดลไม่ตรงกับ snapshot ของงาน")
    checkpoint(job_id, stage="ประเมินข้อมูลด้วย RF36")
    with stage.open(encoding="utf-8") as staged:
        batch = []
        for line in staged:
            batch.append(json.loads(line))
            if len(batch) == 500:
                predict_batch(bundle, schema, job_id, batch)
                batch = []
        if batch:
            predict_batch(bundle, schema, job_id, batch)
    checkpoint(job_id, status="partial_completed" if invalid else "completed", stage="ประเมินเสร็จแล้ว")


def predict_batch(bundle, schema, job_id, batch):
    checkpoint(job_id)
    request = {"bundle_id": bundle.info["bundle_id"], "schema_version": schema["version"], "columns": schema["feature_names"],
               "rows": [{"row_id": f"row-{item['index']}", "features": item["features"]} for item in batch]}
    response = bundle.predict_request(request)
    commit_predictions(job_id, [(item["index"], payload) for item, payload in zip(batch, response["predictions"])])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("job_id")
    args = parser.parse_args()
    try:
        run(args.job_id)
    except Cancelled:
        with connect() as db:
            db.execute("UPDATE jobs SET status='cancelled',stage='ยกเลิกแล้ว',updated_at=? WHERE id=?", (now(), args.job_id))
    except Exception as error:
        traceback.print_exc()
        code = error.code if isinstance(error, ContractError) else type(error).__name__
        with connect() as db:
            db.execute("UPDATE jobs SET status='failed',stage='ประเมินไม่ได้',error=?,updated_at=? WHERE id=?", (f"{code}: {error}", now(), args.job_id))
