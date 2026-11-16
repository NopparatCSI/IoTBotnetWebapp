"""Short-lived dashboard reads over a single SQLite transaction."""

import os
import time
from dataclasses import dataclass
from datetime import date, datetime, time as midnight, timedelta, timezone
from threading import Lock
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response

from .access import REVIEW_READ_SCOPE, actor, fail, review_scope_params, token_hash
from .accounts import Strict
from .api import ANALYSIS_READ_SCOPE, ANALYSIS_STATUS_SQL, can_export, owned, result_snapshot, summarize
from .notifications import enabled as notifications_enabled
from .phase1_access import can_read_case
from .store import db, dump

router = APIRouter(prefix="/api/v1/dashboard")
TTL_SECONDS = 300
MAX_FILE_ROWS = 1000
MAX_IT_ITEMS = 10000
MAX_BYTES = 4 * 1024 * 1024
THAI_TIME = timezone(timedelta(hours=7), "Asia/Bangkok")


class DashboardRequest(Strict):
    view: Literal["it", "analysis"]
    analysis_id: str | None = None
    date_from: date | None = None
    date_to: date | None = None


@dataclass(frozen=True)
class DashboardSnapshot:
    owner: tuple[str, str, str]
    expires: float
    payload: str
    analyses: tuple[str, ...]
    tasks: tuple[str, ...]
    cases: tuple[str, ...]


_snapshots: dict[str, DashboardSnapshot] = {}
_lock = Lock()


def identity(request, user):
    return user["site"], user["id"], token_hash(request.cookies.get("sentinel_session", ""))


def cases_enabled():
    return notifications_enabled() and os.environ.get("SENTINEL_PHASE1_CASES") == "1"


def bounded_items(connection, sql, args):
    items = connection.execute(sql + " LIMIT ?", (*args, MAX_IT_ITEMS + 1)).fetchall()
    if len(items) > MAX_IT_ITEMS:
        fail(422, "DASHBOARD_SCOPE_TOO_LARGE", "ขอบเขตแดชบอร์ดเกินขนาดที่รองรับ จึงยังแสดงยอดรวมไม่ได้")
    return [dict(item) for item in items]


def it_data(connection, user, body, stamp):
    local_day = stamp.astimezone(THAI_TIME).date()
    first = body.date_from or local_day - timedelta(days=6)
    last = body.date_to or local_day
    if last < first or (last - first).days >= 31 or last == date.max or first.year < 1970:
        fail(422, "DASHBOARD_DATE_RANGE", "เลือกช่วงวันที่ได้สูงสุด 31 วัน")
    start = datetime.combine(first, midnight.min, THAI_TIME).astimezone(timezone.utc)
    end = datetime.combine(last + timedelta(days=1), midnight.min, THAI_TIME).astimezone(timezone.utc)
    scope = review_scope_params(user)
    analyses = bounded_items(connection, f"""SELECT a.id,d.name,a.created_at,{ANALYSIS_STATUS_SQL} AS status
        FROM analyses a JOIN datasets d ON d.id=a.dataset_id WHERE {ANALYSIS_READ_SCOPE}
        AND a.created_at>=? AND a.created_at<? ORDER BY a.created_at DESC,a.id DESC""",
                             (*scope, start.isoformat(), end.isoformat()))
    tasks = bounded_items(connection, f"""SELECT t.id,t.analysis_id,t.row_index,t.state,t.due_at,d.name,
        t.assignee=? AS mine,COALESCE(julianday(t.due_at)<julianday(?),0) AS overdue
        FROM tasks t JOIN analyses a ON a.id=t.analysis_id JOIN datasets d ON d.id=a.dataset_id
        WHERE {REVIEW_READ_SCOPE} AND t.state<>'closed'
        ORDER BY t.updated_at DESC,t.id DESC""", (user["id"], stamp.isoformat(), *scope))
    cases = None
    if cases_enabled():
        candidates = connection.execute("""SELECT c.* FROM cases c WHERE c.site=? AND
            (?='admin' OR c.creator_id=? OR c.assignee_id=? OR EXISTS(SELECT 1 FROM case_members m
            WHERE m.case_id=c.id AND m.user_id=? AND m.revoked_at IS NULL))
            ORDER BY c.updated_at DESC,c.id DESC""", (user["site"], user["role"], user["id"], user["id"], user["id"]))
        cases = []
        for case in candidates:
            if can_read_case(connection, case, user):
                cases.append({key: case[key] for key in ("id", "title", "status")})
                if len(cases) > MAX_IT_ITEMS:
                    fail(422, "DASHBOARD_SCOPE_TOO_LARGE", "จำนวนเคสเกินขนาดที่แดชบอร์ดรองรับ")
    return dict(analyses=analyses, tasks=tasks, cases=cases,
                date_from=first.isoformat(), date_to=last.isoformat(), timezone="Asia/Bangkok")


def analysis_data(connection, user, identifier):
    job = summarize(connection, owned(connection, "analyses", identifier, user), persist=False)
    row_count = job["dataset"]["rows"]
    if row_count > MAX_FILE_ROWS:
        fail(422, "DASHBOARD_SCOPE_TOO_LARGE", "ไฟล์นี้เกินขนาดที่แดชบอร์ดรองรับ จึงยังแสดงยอดรวมไม่ได้")
    rows = result_snapshot(connection, job, 0, row_count, user=user)["items"]
    return dict(analysis=job | {"can_export": can_export(connection, job, user)}, rows=rows)


def json_response(payload):
    return Response(content=payload, media_type="application/json", headers={"Cache-Control": "no-store"})


@router.post("/snapshots", status_code=201)
def create_snapshot(body: DashboardRequest, request: Request, user=Depends(actor)):
    if (body.view == "it" and body.analysis_id is not None) or (
        body.view == "analysis" and (not body.analysis_id or body.date_from or body.date_to)
    ):
        fail(422, "DASHBOARD_FILTER_INVALID", "เงื่อนไขไม่ตรงกับมุมมองแดชบอร์ด")
    identifier = uuid4().hex
    stamp = datetime.now(timezone.utc)
    with db() as connection:
        connection.execute("BEGIN")
        if body.view == "it":
            data = it_data(connection, user, body, stamp)
            analyses = tuple(item["id"] for item in data["analyses"])
            tasks = tuple(item["id"] for item in data["tasks"])
            cases = tuple(item["id"] for item in (data["cases"] or []))
        else:
            data = analysis_data(connection, user, body.analysis_id)
            analyses = (body.analysis_id,)
            tasks = tuple(row["task"]["id"] for row in data["rows"] if row["task"])
            cases = ()
    payload = dump(dict(schema_version=1, id=identifier, view=body.view, as_of=stamp.isoformat(),
                        expires_at=(stamp + timedelta(seconds=TTL_SECONDS)).isoformat(), **data))
    if len(payload.encode("utf-8")) > MAX_BYTES:
        fail(422, "DASHBOARD_SCOPE_TOO_LARGE", "ข้อมูลแดชบอร์ดมีขนาดเกินที่รองรับ")
    owner = identity(request, user)
    with _lock:
        current = time.monotonic()
        for key in [key for key, snap in _snapshots.items() if snap.expires <= current]:
            del _snapshots[key]
        if len(_snapshots) >= 64 or sum(snap.owner == owner for snap in _snapshots.values()) >= 8:
            oldest = next((key for key, snap in _snapshots.items() if snap.owner == owner), None)
            if oldest is None:
                fail(429, "DASHBOARD_CAPACITY", "แดชบอร์ดกำลังถูกใช้งานเต็ม กรุณาลองใหม่ภายหลัง")
            del _snapshots[oldest]
        _snapshots[identifier] = DashboardSnapshot(owner, current + TTL_SECONDS, payload, analyses, tasks, cases)
    response = json_response(payload)
    response.status_code = 201
    return response


def all_readable(connection, ids, sql, user):
    for start in range(0, len(ids), 400):
        chunk = ids[start:start + 400]
        marks = ",".join("?" for _ in chunk)
        count = connection.execute(sql.format(marks=marks), (*review_scope_params(user), *chunk)).fetchone()[0]
        if count != len(chunk):
            return False
    return True


@router.get("/snapshots/{identifier}")
def read_snapshot(identifier: str, request: Request, validate_only: Annotated[bool, Query()] = False,
                  user=Depends(actor)):
    with _lock:
        snapshot = _snapshots.get(identifier)
    if snapshot and snapshot.owner != identity(request, user):
        fail(404, "NOT_FOUND", "ไม่พบรายการนี้ในขอบเขตสิทธิ์ของคุณ")
    if not snapshot or snapshot.expires <= time.monotonic():
        fail(409, "DASHBOARD_STALE", "ข้อมูลชุดนี้หมดอายุ กรุณารีเฟรชแดชบอร์ด")
    with db() as connection:
        connection.execute("BEGIN")
        analyses_ok = all_readable(connection, snapshot.analyses,
            "SELECT COUNT(*) FROM analyses a WHERE " + ANALYSIS_READ_SCOPE + " AND a.id IN ({marks})", user)
        tasks_ok = all_readable(connection, snapshot.tasks,
            "SELECT COUNT(*) FROM tasks t JOIN analyses a ON a.id=t.analysis_id WHERE "
            + REVIEW_READ_SCOPE + " AND t.id IN ({marks})", user)
        cases_ok = not snapshot.cases or (cases_enabled() and all(can_read_case(connection,
            connection.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone(), user)
            for case_id in snapshot.cases))
    if not (analyses_ok and tasks_ok and cases_ok):
        with _lock:
            _snapshots.pop(identifier, None)
        fail(409, "DASHBOARD_ACCESS_CHANGED", "สิทธิ์เข้าถึงข้อมูลเปลี่ยนแล้ว กรุณารีเฟรชแดชบอร์ด")
    return json_response('{"valid":true}' if validate_only else snapshot.payload)
