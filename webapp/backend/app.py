"""Loopback-only functional preview. Not the production auth/queue deployment."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import subprocess
import sys
import threading
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, StreamingResponse
from urllib.parse import quote
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.concurrency import run_in_threadpool

from .common import APP_ROOT, DATA, HANDOFF, MAX_BYTES, MAX_ROWS, RF_PYTHON, connect, initialize, job_dict, now, read_json

initialize()
app = FastAPI(title="IoT Sentinel · Local prototype", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
UI_DEMO_ID = "demo-interface-v2"


@app.exception_handler(HTTPException)
async def versioned_http_error(request, exc):
    if not request.url.path.startswith('/api/v1/'):
        return await http_exception_handler(request, exc)
    detail = exc.detail if isinstance(exc.detail, dict) else dict(code='REQUEST_FAILED', message=str(exc.detail), retryable=False, field_errors=[])
    return JSONResponse({**detail, 'request_id': getattr(request.state, 'request_id', uuid4().hex)}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def versioned_validation_error(request, exc):
    if not request.url.path.startswith('/api/v1/'):
        return await request_validation_exception_handler(request, exc)
    return JSONResponse(dict(code='REQUEST_INVALID',message='ข้อมูลคำขอไม่ตรงสัญญา API',retryable=False,request_id=getattr(request.state,'request_id',uuid4().hex),field_errors=[dict(field='.'.join(str(p) for p in e['loc']),message=e['msg']) for e in exc.errors()]),status_code=422)


def supervise(job_id, process):
    """Reap owned children and make unexpected process exits visible."""
    process.wait()
    with connect() as db:
        job = db.execute("SELECT status FROM jobs WHERE id=?", (job_id,)).fetchone()
        if job and job["status"] not in {"completed", "partial_completed", "failed", "cancelled"}:
            cancelled = job["status"] == "cancel_requested"
            db.execute("UPDATE jobs SET status=?,stage=?,error=?,updated_at=? WHERE id=?",
                       ("cancelled" if cancelled else "failed", "ยกเลิกแล้ว" if cancelled else "ประเมินไม่ได้",
                        None if cancelled else "WORKER_EXITED: worker หยุดก่อนจบงาน กรุณาตรวจงานแล้วอัปโหลดใหม่", now(), job_id))


@app.middleware("http")
async def local_only(request: Request, call_next):
    request.state.request_id = uuid4().hex
    path = request.url.path
    if (path == '/api' or path.startswith('/api/')) and not path.startswith('/api/v1/'):
        return policy_error(request, 410, 'LEGACY_RETIRED', 'API รุ่นเดิมปิดให้บริการแล้ว')
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if request.headers.get("x-sentinel-local") != "1":
            if request.url.path.startswith('/api/v1/'):
                return JSONResponse(dict(code='LOCAL_HEADER_REQUIRED',message='คำสั่งนี้อนุญาตจากหน้าเว็บ local เท่านั้น',request_id=request.state.request_id,retryable=False,field_errors=[]),status_code=403)
            return JSONResponse({"message": "คำสั่งนี้อนุญาตจากหน้าเว็บ local เท่านั้น"}, status_code=403)
        origin = request.headers.get("origin")
        local_port = os.environ.get('SENTINEL_PORT','8766')
        if origin and origin not in {f"http://127.0.0.1:{local_port}", f"http://localhost:{local_port}", "http://127.0.0.1:5176", "http://localhost:5176"}:
            if request.url.path.startswith('/api/v1/'):
                return JSONResponse(dict(code='ORIGIN_FORBIDDEN',message='ไม่อนุญาตคำขอจากเว็บไซต์อื่น',request_id=request.state.request_id,retryable=False,field_errors=[]),status_code=403)
            return JSONResponse({"message": "ไม่อนุญาตคำขอจากเว็บไซต์อื่น"}, status_code=403)
    try:
        public_auth = {('POST', '/api/v1/auth/login'), ('POST', '/api/v1/auth/setup')}
        if path.startswith('/api/v1/') and (request.method, path) not in public_auth:
            request.state.user = await run_in_threadpool(session_user, request)
            if not request.state.user:
                return policy_error(request, 401, 'AUTH_REQUIRED', 'กรุณาเข้าสู่ระบบเพื่อเข้าถึงข้อมูลส่วนตัว')
            account_only = {'/api/v1/auth/me', '/api/v1/auth/password', '/api/v1/auth/logout',
                            '/api/v1/auth/logout-all', '/api/v1/auth/sessions'}
            if request.state.user['must_change_password'] and path not in account_only:
                return policy_error(request, 403, 'PASSWORD_CHANGE_REQUIRED', 'กรุณาเปลี่ยนรหัสผ่านชั่วคราวก่อนเริ่มงาน')
        response = await call_next(request)
    except Exception:
        if not request.url.path.startswith('/api/v1/'):
            raise
        import logging
        logging.exception('IT console request failed: %s', request.state.request_id)
        response = JSONResponse(dict(code='SERVICE_UNAVAILABLE',message='ระบบไม่พร้อม ประเมินไม่ได้ กรุณาลองใหม่หรือตรวจสถานะระบบ',request_id=request.state.request_id,retryable=True,field_errors=[]),status_code=503)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api") else "no-cache"
    return response


def policy_error(request, status, code, message):
    return JSONResponse(dict(code=code, message=message, request_id=request.state.request_id,
                             retryable=False, field_errors=[]), status_code=status,
                        headers={'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})


def registry():
    return read_json(HANDOFF / "bundle_registry.json")


def get_job(job_id):
    with connect() as db:
        row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "ไม่พบงานนี้")
    return job_dict(row)


def bundle_info(bundle_id):
    info = next((item for item in registry()["bundles"] if item["bundle_id"] == bundle_id), None)
    if info is None:
        raise HTTPException(422, "กรุณาเลือกหนึ่ง RF36 bundle ที่มีอยู่")
    return info


def snapshot(info):
    reg = registry()
    return {"bundle_id": info["bundle_id"], "model_sha256": info["model_sha256"], "decision_policy_id": info["decision_policy_id"],
            "threshold": info["threshold"], "threshold_hex": info["threshold_hex"], "feature_schema_sha256": reg["feature_schema_sha256"],
            "class_schema_sha256": reg["class_schema_sha256"], "runtime": reg["tested_runtime"], "ae_enabled": False, "qualified_for_production": False}


@app.get("/api/catalog")
def catalog():
    reg = registry()
    schema = read_json(HANDOFF / "feature_schema.json")
    return {"bundles": reg["bundles"], "active_bundle_id": reg["active_bundle_id"], "schema_version": schema["version"],
            "features": schema["feature_names"], "classes": read_json(HANDOFF / "class_schema.json")["class_names"],
            "runtime": reg["tested_runtime"], "max_bytes": MAX_BYTES, "max_rows": MAX_ROWS, "prototype": True, "ae_enabled": False}


@app.get("/api/health")
def health():
    with connect() as db:
        running = db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','validating','running','cancel_requested')").fetchone()[0]
    return {"status": "local_ready", "api": "ready", "database": "ready", "storage": "ready", "rf_runtime_exists": RF_PYTHON.is_file(),
            "active_bundle_id": registry()["active_bundle_id"], "running_jobs": running, "live_enabled": False, "ae_enabled": False,
            "server_time": now(), "scope": "local_prototype", "auth_enabled": False, "queue": "separate_local_process"}


@app.get("/api/template")
def template(synthetic: bool = False):
    names = read_json(HANDOFF / "feature_schema.json")["feature_names"]
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(names)
    if synthetic:
        writer.writerows([[0] * 115 for _ in range(12)])
    return StreamingResponse(iter([buffer.getvalue()]), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="rf36-{"synthetic-zero-inputs" if synthetic else "115-feature-template"}.csv"'})


@app.post("/api/files", status_code=201)
async def upload(request: Request, filename: str = Query(max_length=180)):
    if not filename.lower().endswith(".csv"):
        raise HTTPException(415, "ต้นแบบนี้รองรับเฉพาะไฟล์ .csv")
    identifier = uuid4().hex
    path = DATA / "uploads" / f"{identifier}.csv"
    size, digest = 0, hashlib.sha256()
    try:
        with path.open("xb") as handle:
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, "ไฟล์ใหญ่เกิน 20 MB")
                digest.update(chunk)
                handle.write(chunk)
            handle.flush()
            os.fsync(handle.fileno())
        if size == 0:
            raise HTTPException(422, "ไฟล์ว่าง ไม่มีข้อมูลให้ตรวจ")
        with connect() as db:
            db.execute("INSERT INTO files (id,name,sha256,bytes,created_at) VALUES (?,?,?,?,?)", (identifier, Path(filename).name, digest.hexdigest(), size, now()))
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return {"id": identifier, "name": Path(filename).name, "bytes": size, "sha256": digest.hexdigest()}


class JobInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    file_id: str = Field(min_length=1, max_length=64)
    bundle_id: str
    invalid_policy: Literal["strict", "skip_invalid"] = "strict"
    request_key: str = Field(min_length=8, max_length=128)


@app.post("/api/jobs", status_code=202)
def create_job(body: JobInput):
    info = bundle_info(body.bundle_id)
    if not RF_PYTHON.is_file():
        raise HTTPException(503, "ยังไม่พบ runtime ของ RF36 — ประเมินไม่ได้")
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        file_row = db.execute("SELECT * FROM files WHERE id=?", (body.file_id,)).fetchone()
        if file_row is None:
            raise HTTPException(404, "ไม่พบไฟล์ที่อัปโหลด")
        digest = hashlib.sha256(json.dumps([file_row["sha256"], body.bundle_id, body.invalid_policy]).encode()).hexdigest()
        previous = db.execute("SELECT * FROM jobs WHERE request_key=?", (body.request_key,)).fetchone()
        if previous:
            if previous["request_digest"] != digest:
                raise HTTPException(409, "คำขอเดิมมีข้อมูลไม่ตรงกัน")
            return job_dict(previous)
        active = db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','validating','running','cancel_requested')").fetchone()[0]
        if active >= 2:
            raise HTTPException(429, "ต้นแบบรองรับพร้อมกัน 2 งาน กรุณารองานเดิมเสร็จ")
        identifier = uuid4().hex
        stamp = now()
        db.execute("INSERT INTO jobs (id,file_id,filename,bundle_id,snapshot,status,stage,origin,invalid_policy,created_at,updated_at,request_key,request_digest) VALUES (?,?,?,?,?,'queued','รอ worker','uploaded_csv',?,?,?,?,?)",
                   (identifier, body.file_id, file_row["name"], body.bundle_id, json.dumps(snapshot(info)), body.invalid_policy, stamp, stamp, body.request_key, digest))
    log_path = DATA / "logs" / f"{identifier}.log"
    try:
        with log_path.open("wb") as log:
            process = subprocess.Popen([str(RF_PYTHON), "-B", str(APP_ROOT / "backend/worker.py"), identifier], cwd=str(HANDOFF), stdout=log, stderr=log,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
        with connect() as db:
            db.execute("UPDATE jobs SET pid=? WHERE id=?", (process.pid, identifier))
        threading.Thread(target=supervise, args=(identifier, process), daemon=True).start()
    except OSError:
        with connect() as db:
            db.execute("UPDATE jobs SET status='failed',stage='ประเมินไม่ได้',error='WORKER_START_FAILED',updated_at=? WHERE id=?", (now(), identifier))
        raise HTTPException(503, "เริ่ม worker ไม่สำเร็จ ประเมินไม่ได้")
    return get_job(identifier)


@app.get("/api/jobs")
def list_jobs():
    with connect() as db:
        rows = db.execute("SELECT * FROM jobs WHERE origin!='ui_demo' OR id=? ORDER BY created_at DESC LIMIT 50", (UI_DEMO_ID,)).fetchall()
    return {"jobs": [job_dict(row) for row in rows]}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    return get_job(job_id)


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
    get_job(job_id)
    with connect() as db:
        db.execute("UPDATE jobs SET status='cancel_requested',updated_at=? WHERE id=? AND status IN ('queued','validating','running')", (now(), job_id))
    return get_job(job_id)


@app.get("/api/jobs/{job_id}/results")
def results(job_id: str, after: int = Query(0, ge=0), limit: int = Query(15, ge=1, le=200), filter: Literal["all", "alert", "no_alert", "reviewed"] = "all"):
    get_job(job_id)
    condition = {"all": "", "alert": " AND json_extract(p.payload,'$.is_alert')=1", "no_alert": " AND json_extract(p.payload,'$.is_alert')=0", "reviewed": " AND EXISTS (SELECT 1 FROM reviews r WHERE r.prediction_id=p.id)"}[filter]
    with connect() as db:
        rows = db.execute("SELECT p.* FROM predictions p WHERE p.job_id=? AND p.row_index>?" + condition + " ORDER BY p.row_index LIMIT ?", (job_id, after, limit + 1)).fetchall()
        count = db.execute("SELECT COUNT(*) FROM predictions p WHERE p.job_id=?" + condition, (job_id,)).fetchone()[0]
        output = []
        for row in rows[:limit]:
            review = db.execute("SELECT disposition,note,revision,created_at FROM reviews WHERE prediction_id=? ORDER BY revision DESC LIMIT 1", (row["id"],)).fetchone()
            output.append({**json.loads(row["payload"]), "id": row["id"], "row_index": row["row_index"], "review": dict(review) if review else None})
    return {"items": output, "total": count, "next_cursor": output[-1]["row_index"] if len(rows) > limit else None}


@app.get("/api/jobs/{job_id}/invalid")
def invalid(job_id: str):
    get_job(job_id)
    with connect() as db:
        return {"items": [dict(row) for row in db.execute("SELECT row_index,column_name,reason FROM invalid_rows WHERE job_id=? ORDER BY row_index LIMIT 200", (job_id,))]}


@app.get("/api/jobs/{job_id}/chart")
def chart(job_id: str):
    get_job(job_id)
    with connect() as db:
        count = db.execute("SELECT COUNT(*) FROM predictions WHERE job_id=?", (job_id,)).fetchone()[0]
        stride = max(1, math.ceil(count / 160))
        rows = db.execute("SELECT row_index,payload FROM predictions WHERE job_id=? AND (row_index-1)%?=0 ORDER BY row_index LIMIT 160", (job_id, stride)).fetchall()
        groups = db.execute("SELECT json_extract(payload,'$.attack_candidate_label') label, COUNT(*) count FROM predictions WHERE job_id=? AND json_extract(payload,'$.is_alert')=1 GROUP BY label ORDER BY count DESC", (job_id,)).fetchall()
    return {"points": [{"row_index": row["row_index"], "score": json.loads(row["payload"])["attack_score"]} for row in rows], "sampled": stride > 1, "groups": [dict(row) for row in groups]}


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    disposition: Literal["confirmed_attack", "false_positive", "uncertain"]
    note: str = Field(default="", max_length=2000)
    expected_revision: int = Field(default=0, ge=0)


@app.post("/api/predictions/{prediction_id}/reviews", status_code=201)
def review(prediction_id: str, body: ReviewInput):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT id FROM predictions WHERE id=?", (prediction_id,)).fetchone() is None:
            raise HTTPException(404, "ไม่พบผลตรวจ")
        current = db.execute("SELECT COALESCE(MAX(revision),0) FROM reviews WHERE prediction_id=?", (prediction_id,)).fetchone()[0]
        if current != body.expected_revision:
            raise HTTPException(409, "ผลทบทวนเปลี่ยนไปแล้ว กรุณาเปิดรายการใหม่")
        stamp = now()
        db.execute("INSERT INTO reviews (prediction_id,disposition,note,revision,created_at) VALUES (?,?,?,?,?)", (prediction_id, body.disposition, body.note, current + 1, stamp))
    return {"disposition": body.disposition, "note": body.note, "revision": current + 1, "created_at": stamp}


@app.get("/api/predictions/{prediction_id}/reviews")
def review_history(prediction_id: str):
    with connect() as db:
        return {"items": [dict(row) for row in db.execute("SELECT disposition,note,revision,created_at FROM reviews WHERE prediction_id=? ORDER BY revision DESC", (prediction_id,))]}


@app.get("/api/jobs/{job_id}/export")
def export(job_id: str):
    job = get_job(job_id)
    if job["status"] not in {"completed", "partial_completed", "cancelled", "failed"}:
        raise HTTPException(409, "รอให้งานสิ้นสุดก่อนส่งออก เพื่อให้จำนวนผลคงที่")
    def lines():
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(["row_index", "assessment_status", "attack_score", "threshold", "is_alert", "closed_set_label", "attack_candidate_label", "gated_label", "bundle_id", "model_sha256", "input_origin", "job_status"])
        yield buffer.getvalue(); buffer.seek(0); buffer.truncate(0)
        with connect() as db:
            for row in db.execute("SELECT row_index,payload FROM predictions WHERE job_id=? ORDER BY row_index", (job_id,)):
                p = json.loads(row["payload"])
                writer.writerow([row["row_index"], "assessed", repr(p["attack_score"]), repr(p["threshold"]), p["is_alert"], p["closed_set_label"], p["attack_candidate_label"], p["gated_label"], job["bundle_id"], job["snapshot"]["model_sha256"], job["origin"], job["status"]])
                yield buffer.getvalue(); buffer.seek(0); buffer.truncate(0)
    return StreamingResponse(lines(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="sentinel-{job_id[:12]}.csv"'})


@app.post("/api/demo")
def demo():
    """Illustrative UI fixture: deliberately not represented as model inference."""
    identifier = UI_DEMO_ID
    with connect() as db:
        if db.execute("SELECT id FROM jobs WHERE id=?", (identifier,)).fetchone():
            return get_job(identifier)
        info = bundle_info("rf36-inner_00-cal4-v1")
        stamp = now()
        db.execute("INSERT INTO jobs (id,filename,bundle_id,snapshot,status,stage,origin,invalid_policy,created_at,updated_at,total_rows,scanned_rows,valid_rows,assessed_rows,alert_rows) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (identifier, "ตัวอย่างหน้าจอ · ไม่ใช่ผลโมเดล", info["bundle_id"], json.dumps(snapshot(info)), "completed", "ตัวอย่างเพื่อดูโครงสร้างหน้าจอ", "ui_demo", "strict", stamp, stamp, 96, 96, 96, 96, 0))
        alert_count = 0
        names = read_json(HANDOFF / "class_schema.json")["class_names"]
        for index in range(1, 97):
            alert = 24 <= index <= 31 or 61 <= index <= 70
            score = round((0.68 + math.sin(index * 1.2) * 0.12) if alert else (0.13 + abs(math.sin(index * .27)) * .22), 5)
            candidate = 4 if index < 48 else 8
            candidate_score = .28 if index == 26 else (score * .85 if alert else score * .3)
            second_score = (score - candidate_score) / 9
            alert_count += int(alert)
            payload = {"row_id": f"row-{index}", "assessment_status": "assessed", "attack_score": score, "threshold": info["threshold"], "is_alert": alert,
                       "closed_set_class_id": 0 if not alert or index == 26 else candidate, "closed_set_label": "benign" if not alert or index == 26 else names[candidate],
                       "attack_candidate_class_id": candidate, "attack_candidate_label": names[candidate], "attack_candidate_score": candidate_score,
                       "attack_class_margin": candidate_score-second_score, "gated_class_id": candidate if alert else 0, "gated_label": names[candidate] if alert else "benign", "illustrative": True}
            db.execute("INSERT INTO predictions VALUES (?,?,?,?)", (f"{identifier}:{index}", identifier, index, json.dumps(payload)))
        db.execute("UPDATE jobs SET alert_rows=? WHERE id=?", (alert_count, identifier))
    return get_job(identifier)


from .console.api import router as console_router
from .console.dashboard import router as dashboard_router
from .console.access import session_user
from .console.queue import start as start_console_queue, stop as stop_console_queue
from .console import cases, notifications, report_exports, saved_views
app.include_router(console_router)
app.include_router(dashboard_router)
for phase1_router in (cases.router, report_exports.router, saved_views.router):
    app.include_router(phase1_router, prefix="/api/v1")

@app.on_event('startup')
def console_startup():
    notifications.start()
    if notifications.enabled():
        report_exports.start()
    start_console_queue()

@app.on_event('shutdown')
def console_shutdown():
    stop_console_queue.set()
    notifications.stop()
    report_exports.stop()

preview_build = os.environ.get("SENTINEL_CONSOLE_PREVIEW_BUILD")
dist = (APP_ROOT / preview_build).resolve() if preview_build else APP_ROOT / "frontend/dist"
if preview_build and not dist.is_relative_to(APP_ROOT / ".localdata"):
    raise RuntimeError("The preview build must be inside webapp/.localdata/")
if dist.is_dir():
    @app.get('/login', include_in_schema=False)
    def login_entry():
        return FileResponse(dist / 'index.html', headers={'Cache-Control': 'no-store'})

    @app.get('/app', include_in_schema=False)
    @app.get('/app/{client_path:path}', include_in_schema=False)
    def frontend_entry(request: Request):
        if not session_user(request):
            return RedirectResponse('/login?next=' + quote(request.url.path, safe=''), status_code=303,
                                    headers={'Cache-Control': 'no-store'})
        return FileResponse(dist / 'index.html', headers={'Cache-Control': 'no-store'})

    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
