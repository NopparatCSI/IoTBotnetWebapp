"""Durable report snapshot and export jobs. The existing JSON API remains separate."""

import hashlib
import json
import logging
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import Field

from .access import fail, public_user
from .accounts import Strict
from .api import export_analysis, result_snapshot, summarize
from .cases import case_actor, check_revision
from .notifications import inbox_actor
from .phase1_access import get_case, receipt, save_receipt, source_ids
from .report_render import render_csv, render_pdf, template_metadata
from .store import DATA, TERMINAL, audit, db, dump, now, uid

router = APIRouter()
ARTIFACTS = DATA / "phase1-reports"
FORMATS = {"pdf": "application/pdf", "csv": "text/csv; charset=utf-8"}
_stop = threading.Event()
_thread = None


def reports_enabled():
    return os.environ.get("SENTINEL_PHASE1_REPORTS") == "1"


def report_actor(user=Depends(inbox_actor)):
    if not reports_enabled():
        fail(404, "FEATURE_UNAVAILABLE", "ยังไม่ได้เปิดใช้รายงาน PDF และ CSV")
    return user


class SnapshotRequest(Strict):
    source_kind: Literal["analysis", "case"]
    source_id: str
    expected_revision: int | None = Field(None, ge=0)
    idempotency_key: str = Field(min_length=8, max_length=128)


class ExportRequest(Strict):
    snapshot_id: str
    format: Literal["pdf", "csv"]
    layout_version: Literal[1] = 1
    idempotency_key: str = Field(min_length=8, max_length=128)


def assert_source_access(connection, snapshot, user):
    if snapshot["source_kind"] == "case":
        case_actor(user)
        get_case(connection, snapshot["source_id"], user)
    for source in connection.execute("SELECT analysis_id FROM report_sources WHERE snapshot_id=?", (snapshot["id"],)):
        export_analysis(connection, source[0], user)


def get_snapshot(connection, identifier, user):
    row = connection.execute("""SELECT *, CASE source_kind
        WHEN 'case' THEN json_extract(payload,'$.case.title')
        ELSE json_extract(payload,'$.analyses[0].dataset.name') END AS source_title
        FROM report_snapshots WHERE id=? AND site=? AND owner=?""",
                             (identifier, user["site"], user["id"])).fetchone()
    if not row:
        fail(404, "NOT_FOUND", "ไม่พบภาพรวมรายงานในสิทธิ์ของคุณ")
    assert_source_access(connection, row, user)
    return row


def frozen_case(connection, case):
    events = connection.execute("SELECT * FROM case_events WHERE case_id=? ORDER BY revision", (case["id"],))
    assignee = connection.execute("SELECT username FROM users WHERE id=?", (case["assignee_id"],)).fetchone()
    return case | {"events": [dict(row) | {"payload": json.loads(row["payload"])} for row in events],
                   "assignee_name": assignee[0] if assignee else None}


def freeze_case_csv_rows(connection, case_id):
    return [list(row) for row in connection.execute("""SELECT DISTINCT t.analysis_id,t.row_index
        FROM case_tasks ct JOIN tasks t ON t.id=ct.task_id
        WHERE ct.case_id=? AND ct.removed_at IS NULL ORDER BY t.analysis_id,t.row_index""", (case_id,))]


def outdated_csv_scope(snapshot, output_format):
    return (output_format == "csv" and snapshot["source_kind"] == "case"
            and snapshot["case_csv_scope_version"] == 0)


def check_csv_scope(snapshot, output_format):
    if outdated_csv_scope(snapshot, output_format):
        fail(409, "CSV_SCOPE_OUTDATED", "CSV เคสนี้สร้างด้วยขอบเขตเดิม กรุณาสร้างรายงานใหม่จากหน้าเคส")


def terminal_source(connection, identifier):
    return connection.execute("""SELECT 1 FROM runs WHERE analysis_id=? GROUP BY analysis_id
        HAVING SUM(status NOT IN ('completed','failed','cancelled'))=0""", (identifier,)).fetchone() is not None


def sources_exportable(connection, sources, user):
    try:
        for source in sources:
            export_analysis(connection, source, user)
    except HTTPException as error:
        if error.status_code not in {403, 404}:
            raise
        return False
    return bool(sources) and all(terminal_source(connection, source) for source in sources)


@router.get("/report-sources")
def report_sources(source_kind: Literal["analysis", "case"], user=Depends(report_actor),
                   source_id: Annotated[str | None, Query(max_length=64)] = None):
    with db() as connection:
        connection.execute("BEGIN")
        if source_kind == "case":
            case_actor(user)
            candidates = connection.execute("""SELECT id,title,revision FROM cases WHERE site=?
                AND (? IS NULL OR id=?) ORDER BY updated_at DESC,id DESC""", (user["site"], source_id, source_id))
        else:
            candidates = connection.execute("""SELECT a.id,d.name AS title,NULL AS revision FROM analyses a
                JOIN datasets d ON d.id=a.dataset_id WHERE a.site=? AND (? IS NULL OR a.id=?)
                ORDER BY a.updated_at DESC,a.id DESC""", (user["site"], source_id, source_id))
        items = []
        for row in candidates:
            try:
                if source_kind == "case":
                    get_case(connection, row["id"], user)
                    sources = source_ids(connection, row["id"])
                else:
                    sources = [row["id"]]
                if sources_exportable(connection, sources, user):
                    items.append(dict(row))
            except HTTPException as error:
                if error.status_code not in {403, 404}:
                    raise
            if len(items) == 100:
                break
    return {"items": items}


@router.post("/report-snapshots", status_code=201)
def create_snapshot(body: SnapshotRequest, request: Request, user=Depends(report_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        previous, fields = receipt(connection, user, "report.snapshot", body.idempotency_key,
                                   body.model_dump(exclude={"idempotency_key"}))
        if previous:
            row = get_snapshot(connection, previous, user)
            return {"snapshot_id": previous, "sha256": row["sha256"]}
        case = None
        case_csv_rows = None
        if body.source_kind == "case":
            case_actor(user)
            case = get_case(connection, body.source_id, user)
            check_revision(case, body.expected_revision)
            identifiers = source_ids(connection, case["id"])
            case_csv_rows = freeze_case_csv_rows(connection, case["id"])
        else:
            identifiers = [body.source_id]
        analyses = []
        for source in identifiers:
            job = summarize(connection, export_analysis(connection, source, user))
            if job["status"] not in TERMINAL:
                fail(409, "REPORT_NOT_FINAL", "รอให้งานวิเคราะห์ต้นทางสิ้นสุดก่อน")
            rows = result_snapshot(connection, job, 0, job["dataset"]["rows"])["items"]
            reviews = connection.execute("SELECT * FROM tasks WHERE analysis_id=? ORDER BY row_index", (source,))
            job["rows"] = rows
            job["reviews"] = [dict(review) for review in reviews]
            analyses.append(job)
        identifier, stamp = uid(), now()
        revision = case["revision"] if case else None
        payload = dump({
            "version": 1, "created_at": stamp, "source_kind": body.source_kind, "source_id": body.source_id,
            "source_revision": revision, "analyses": analyses, "case": frozen_case(connection, case) if case else None,
            **({"case_csv_rows": case_csv_rows} if case else {}),
            "template": template_metadata(),
        })
        checksum = hashlib.sha256(payload.encode()).hexdigest()
        connection.execute("""INSERT INTO report_snapshots
            (id,site,owner,source_kind,source_id,source_revision,payload,sha256,created_at,case_csv_scope_version)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
                           (identifier, user["site"], user["id"], body.source_kind, body.source_id,
                            revision, payload, checksum, stamp, int(case is not None)))
        connection.executemany("INSERT INTO report_sources VALUES (?,?)", [(identifier, source) for source in identifiers])
        save_receipt(connection, fields, identifier)
        audit(connection, user["id"], "report.snapshot_created", identifier, {"request_id": request.state.request_id})
        return {"snapshot_id": identifier, "sha256": checksum}


def export_item(row, snapshot):
    expired = row["expires_at"] <= now()
    outdated = not expired and outdated_csv_scope(snapshot, row["format"])
    status = "expired" if expired else "superseded" if outdated else row["status"]
    return {key: row[key] for key in ("id", "snapshot_id", "format", "layout_version", "attempt",
                                    "created_at", "expires_at")} | {
        "status": status, "error": "CSV_SCOPE_OUTDATED" if outdated else row["error"],
        "source_kind": snapshot["source_kind"], "source_title": snapshot["source_title"],
    }


def owned_export(connection, identifier, user):
    row = connection.execute("SELECT * FROM report_exports WHERE id=?", (identifier,)).fetchone()
    if not row:
        fail(404, "NOT_FOUND", "ไม่พบงานสร้างรายงาน")
    return row, get_snapshot(connection, row["snapshot_id"], user)


@router.post("/report-exports", status_code=202)
def create_export(body: ExportRequest, request: Request, user=Depends(report_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        snapshot = get_snapshot(connection, body.snapshot_id, user)
        check_csv_scope(snapshot, body.format)
        previous, fields = receipt(connection, user, "report.export", body.idempotency_key,
                                   body.model_dump(exclude={"idempotency_key"}))
        if previous:
            return export_item(*owned_export(connection, previous, user))
        identifier = uid()
        expires = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
        connection.execute("""INSERT INTO report_exports(id,snapshot_id,format,layout_version,status,created_at,expires_at)
            VALUES (?,?,?,?,'queued',?,?)""", (identifier, body.snapshot_id, body.format, body.layout_version, now(), expires))
        save_receipt(connection, fields, identifier)
        audit(connection, user["id"], "report.export_queued", identifier, {"request_id": request.state.request_id})
        return export_item(*owned_export(connection, identifier, user))


@router.get("/report-exports")
def list_exports(user=Depends(report_actor)):
    with db() as connection:
        connection.execute("BEGIN")
        rows = connection.execute("""SELECT e.* FROM report_exports e JOIN report_snapshots s ON s.id=e.snapshot_id
            WHERE s.owner=? AND s.site=? ORDER BY e.created_at DESC,e.id DESC""", (user["id"], user["site"]))
        items = []
        for row in rows:
            try:
                snapshot = get_snapshot(connection, row["snapshot_id"], user)
            except HTTPException:
                continue
            items.append(export_item(row, snapshot))
            if len(items) == 100:
                break
        return {"items": items}


@router.get("/report-exports/{identifier}")
def read_export(identifier: str, user=Depends(report_actor)):
    with db() as connection:
        connection.execute("BEGIN")
        return export_item(*owned_export(connection, identifier, user))


@router.post("/report-exports/{identifier}/retry")
def retry_export(identifier: str, request: Request, user=Depends(report_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row, snapshot = owned_export(connection, identifier, user)
        if row["expires_at"] <= now():
            fail(410, "REPORT_EXPIRED", "รายงานหมดอายุ")
        check_csv_scope(snapshot, row["format"])
        if row["status"] not in {"failed", "cancelled"}:
            fail(409, "RETRY_NOT_ALLOWED", "ลองใหม่ได้เมื่อสร้างรายงานล้มเหลวหรือถูกยกเลิก")
        connection.execute("UPDATE report_exports SET status='queued',error=NULL WHERE id=?", (identifier,))
        audit(connection, user["id"], "report.export_retried", identifier, {"request_id": request.state.request_id})
        return export_item(*owned_export(connection, identifier, user))


@router.post("/report-exports/{identifier}/cancel")
def cancel_export(identifier: str, request: Request, user=Depends(report_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row, _ = owned_export(connection, identifier, user)
        if row["status"] not in {"queued", "generating"}:
            fail(409, "ALREADY_TERMINAL", "งานสร้างรายงานสิ้นสุดแล้ว")
        connection.execute("UPDATE report_exports SET status='cancelled',claim=NULL,lease_until=NULL WHERE id=?", (identifier,))
        if row["claim"]:
            connection.execute("UPDATE report_export_attempts SET status='cancelled',finished_at=? WHERE claim=?",
                               (now(), row["claim"]))
        audit(connection, user["id"], "report.export_cancelled", identifier, {"request_id": request.state.request_id})
        return export_item(*owned_export(connection, identifier, user))


@router.get("/report-exports/{identifier}/download")
def download(identifier: str, request: Request, user=Depends(report_actor)):
    missing = False
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row, snapshot = owned_export(connection, identifier, user)
        if row["expires_at"] <= now():
            fail(410, "REPORT_EXPIRED", "รายงานหมดอายุ")
        check_csv_scope(snapshot, row["format"])
        if row["status"] != "ready":
            fail(409, "REPORT_NOT_READY", "รายงานยังไม่พร้อมดาวน์โหลด")
        artifact = connection.execute("SELECT * FROM private_artifacts WHERE export_id=?", (identifier,)).fetchone()
        try:
            data = (ARTIFACTS / artifact["storage_key"]).read_bytes() if artifact else b""
            missing = not artifact or len(data) != artifact["size"] or hashlib.sha256(data).hexdigest() != artifact["sha256"]
        except OSError:
            missing = True
        if missing:
            connection.execute("UPDATE report_exports SET status='failed',error='ARTIFACT_INVALID' WHERE id=?", (identifier,))
            audit(connection, user["id"], "report.artifact_invalid", identifier, {"request_id": request.state.request_id})
        else:
            audit(connection, user["id"], "report.export_downloaded", identifier, {"request_id": request.state.request_id})
    if missing:
        fail(503, "ARTIFACT_INVALID", "ไฟล์ไม่สมบูรณ์ กรุณาสั่งสร้างอีกครั้ง")
    return Response(data, media_type=artifact["media_type"], headers={
        "Content-Disposition": f'attachment; filename="sentinel-{identifier}.{row["format"]}"',
        "X-Artifact-SHA256": artifact["sha256"],
    })


def claim_job():
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        stamp = time.time()
        row = connection.execute("""SELECT * FROM report_exports WHERE expires_at>? AND
            (status='queued' OR (status='generating' AND lease_until<=?))
            ORDER BY created_at,id LIMIT 1""", (now(), stamp)).fetchone()
        if not row:
            return None
        if row["claim"]:
            connection.execute("""UPDATE report_export_attempts SET status='failed',error='LEASE_EXPIRED',finished_at=?
                WHERE claim=?""", (now(), row["claim"]))
        token = uid()
        connection.execute("""UPDATE report_exports SET status='generating',attempt=attempt+1,
            claim=?,lease_until=?,error=NULL WHERE id=?""", (token, stamp + 300, row["id"]))
        connection.execute("INSERT INTO report_export_attempts VALUES (?,?,?,'generating',?,NULL,NULL)",
                           (token, row["id"], row["attempt"] + 1, now()))
        return dict(row) | {"claim": token}


def worker_source(connection, snapshot_id):
    row = connection.execute("""SELECT u.* FROM report_snapshots s JOIN users u ON u.id=s.owner AND u.site=s.site
        WHERE s.id=? AND u.disabled=0 AND u.must_change=0""", (snapshot_id,)).fetchone()
    if not row:
        fail(404, "NOT_FOUND", "บัญชีต้นทางไม่พร้อม")
    return get_snapshot(connection, snapshot_id, public_user(row, connection))


def render_once():
    job = claim_job()
    if not job:
        return False
    identifier, token = job["id"], job["claim"]
    storage_key = f"{identifier}-{token}.{job['format']}"
    final = ARTIFACTS / storage_key
    temporary = final.with_suffix(".tmp")
    try:
        with db() as connection:
            connection.execute("BEGIN")
            snapshot = worker_source(connection, job["snapshot_id"])
            check_csv_scope(snapshot, job["format"])
        if hashlib.sha256(snapshot["payload"].encode()).hexdigest() != snapshot["sha256"]:
            raise ValueError("Snapshot hash mismatch")
        payload = json.loads(snapshot["payload"])
        if job["format"] == "pdf" and payload.get("template") != template_metadata():
            raise ValueError("Report template or font changed")
        render = render_pdf if job["format"] == "pdf" else render_csv
        data = render(payload, snapshot["sha256"])
        if not data:
            raise ValueError("Empty artifact")
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        with temporary.open("xb") as target:
            target.write(data)
            target.flush()
            os.fsync(target.fileno())
        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute("""SELECT 1 FROM report_exports WHERE id=? AND claim=?
                AND status='generating' AND lease_until>? AND expires_at>?""",
                (identifier, token, time.time(), now())).fetchone()
            if current:
                worker_source(connection, job["snapshot_id"])
                temporary.replace(final)
                connection.execute("""INSERT INTO private_artifacts VALUES (?,?,?,?,?,?)
                    ON CONFLICT(export_id) DO UPDATE SET storage_key=excluded.storage_key,sha256=excluded.sha256,
                    size=excluded.size,media_type=excluded.media_type,created_at=excluded.created_at""",
                    (identifier, storage_key, hashlib.sha256(data).hexdigest(), len(data), FORMATS[job["format"]], now()))
                connection.execute("UPDATE report_exports SET status='ready',claim=NULL,lease_until=NULL WHERE id=?", (identifier,))
                connection.execute("UPDATE report_export_attempts SET status='ready',finished_at=? WHERE claim=?", (now(), token))
    except Exception as exc:
        code = "RENDER_FAILED"
        if isinstance(exc, HTTPException):
            code = "SOURCE_UNAVAILABLE"
            if isinstance(exc.detail, dict) and exc.detail.get("code") == "CSV_SCOPE_OUTDATED":
                code = "CSV_SCOPE_OUTDATED"
        with db() as connection:
            changed = connection.execute("""UPDATE report_exports SET status='failed',claim=NULL,lease_until=NULL,error=?
                WHERE id=? AND claim=?""", (code, identifier, token)).rowcount
            if changed:
                connection.execute("UPDATE report_export_attempts SET status='failed',finished_at=?,error=? WHERE claim=?",
                                   (now(), code, token))
    finally:
        temporary.unlink(missing_ok=True)
    return True


def _run():
    while not _stop.is_set():
        try:
            render_once()
        except Exception as exc:
            logging.error("Report worker storage error (%s)", type(exc).__name__)
        _stop.wait(2)


def start():
    global _thread
    if not reports_enabled() or (_thread and _thread.is_alive()):
        return
    _stop.clear()
    _thread = threading.Thread(target=_run, daemon=True, name="sentinel-report-exports")
    _thread.start()


def stop():
    _stop.set()
    if _thread:
        _thread.join(timeout=3)
