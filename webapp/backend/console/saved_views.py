"""Personal saved filters with current ACL checks on every search page."""

import hashlib
import hmac
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import Field, StringConstraints

from .access import REVIEW_READ_SCOPE, fail, review_scope_params
from .accounts import Strict
from .notifications import inbox_actor
from .phase1_access import can_read_case, receipt, save_receipt
from .store import audit, db, digest, dump, now, uid

router = APIRouter()
Resource = Literal["analyses", "reviews", "cases"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
STATES = {
    "analyses": {"queued", "running", "completed", "partial", "failed", "cancelled"},
    "reviews": {"open", "acknowledged", "in_progress", "closed"},
    "cases": {"open", "in_progress", "pending_evidence", "resolved", "closed"},
}


class Filters(Strict):
    state: list[str] = Field(default_factory=list, max_length=6)
    query: str = Field("", max_length=100)
    assignee: Literal["me", "unassigned"] | None = None
    overdue: bool = False
    date_range: Literal["last_7_days", "last_30_days", "absolute"] | None = None
    from_utc: datetime | None = None
    to_utc: datetime | None = None


class Sort(Strict):
    field: Literal["updated_at", "due_at", "id"]
    direction: Literal["asc", "desc"]


class Definition(Strict):
    schema_version: Literal[1] = 1
    resource: Resource
    filters: Filters = Field(default_factory=Filters)
    sort: list[Sort] = Field(default_factory=lambda: [Sort(field="updated_at", direction="desc")], min_length=1, max_length=3)


class ViewWrite(Definition):
    name: Name
    is_default: bool = False


class ViewCreate(ViewWrite):
    idempotency_key: str = Field(min_length=8, max_length=128)


class ViewUpdate(ViewWrite):
    expected_revision: int = Field(ge=0)


class ViewDelete(Strict):
    expected_revision: int = Field(ge=0)


class Search(Definition):
    cursor: str | None = Field(None, max_length=256)
    limit: int = Field(30, ge=1, le=100)


def check_definition(definition):
    filters = definition.filters
    fields = [item.field for item in definition.sort]
    if (set(filters.state) - STATES[definition.resource] or len(fields) != len(set(fields))
        or (definition.resource == "analyses" and (filters.assignee or filters.overdue or "due_at" in fields))):
        fail(422, "FILTER_UNSUPPORTED", "ตัวกรองหรือการเรียงลำดับใช้กับรายการนี้ไม่ได้")
    if filters.date_range == "absolute":
        if (not filters.from_utc or not filters.to_utc or filters.from_utc.utcoffset() != timedelta(0)
            or filters.to_utc.utcoffset() != timedelta(0) or filters.from_utc >= filters.to_utc):
            fail(422, "FILTER_DATE_INVALID", "ระบุช่วง UTC ที่วันเริ่มต้นอยู่ก่อนวันสิ้นสุด")
    elif filters.from_utc or filters.to_utc:
        fail(422, "FILTER_DATE_INVALID", "ใช้วันที่ตายตัวกับช่วงเวลาแบบระบุวันที่เท่านั้น")


def encode_row(row):
    data = json.loads(row["definition"])
    stale = row["schema_version"] != 1
    if not stale:
        try:
            check_definition(Definition.model_validate(data))
        except (ValueError, TypeError):
            stale = True
        except Exception as exc:
            if getattr(exc, "status_code", None) != 422:
                raise
            stale = True
    return {key: row[key] for key in ("id", "resource", "name", "revision", "schema_version")} | {
        "is_default": bool(row["is_default"]), "definition": None if stale else data, "stale": stale,
    }


def get_view(connection, identifier, user):
    row = connection.execute("SELECT * FROM saved_views WHERE id=? AND owner_id=? AND site=?",
                             (identifier, user["id"], user["site"])).fetchone()
    if not row:
        fail(404, "NOT_FOUND", "ไม่พบชุดตัวกรองของคุณ")
    return row


@router.get("/saved-views")
def list_views(resource: Resource, user=Depends(inbox_actor)):
    with db() as connection:
        rows = connection.execute("""SELECT * FROM saved_views WHERE owner_id=? AND site=? AND resource=?
            ORDER BY is_default DESC,name,id""", (user["id"], user["site"], resource))
        return {"items": [encode_row(row) for row in rows]}


@router.get("/saved-views/{identifier}")
def read_view(identifier: str, user=Depends(inbox_actor)):
    with db() as connection:
        return encode_row(get_view(connection, identifier, user))


def write_view(connection, identifier, body, user, create):
    definition = Definition(schema_version=body.schema_version, resource=body.resource, filters=body.filters, sort=body.sort)
    check_definition(definition)
    if body.is_default:
        connection.execute("""UPDATE saved_views SET is_default=0,revision=revision+1,updated_at=?
            WHERE owner_id=? AND site=? AND resource=? AND is_default=1 AND id<>?""",
            (now(), user["id"], user["site"], body.resource, identifier))
    raw = definition.model_dump_json()
    try:
        if create:
            connection.execute("""INSERT INTO saved_views
                (id,owner_id,site,resource,name,schema_version,definition,is_default,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (identifier, user["id"], user["site"], body.resource, body.name, 1, raw, int(body.is_default), now(), now()))
        else:
            connection.execute("""UPDATE saved_views SET name=?,schema_version=1,definition=?,is_default=?,
                revision=revision+1,updated_at=? WHERE id=?""", (body.name, raw, int(body.is_default), now(), identifier))
    except sqlite3.IntegrityError:
        fail(409, "VIEW_NAME_CONFLICT", "มีชุดตัวกรองชื่อนี้อยู่แล้ว")


@router.post("/saved-views", status_code=201)
def create_view(body: ViewCreate, request: Request, user=Depends(inbox_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        previous, fields = receipt(connection, user, "view.create", body.idempotency_key,
                                   body.model_dump(mode="json", exclude={"idempotency_key"}))
        if previous:
            return encode_row(get_view(connection, previous, user))
        identifier = uid()
        write_view(connection, identifier, body, user, True)
        save_receipt(connection, fields, identifier)
        audit(connection, user["id"], "view.created", identifier, {"request_id": request.state.request_id})
        return encode_row(get_view(connection, identifier, user))


def check_revision(row, expected):
    if row["revision"] != expected:
        fail(409, "REVISION_CONFLICT", "ชุดตัวกรองถูกแก้แล้ว กรุณาโหลดข้อมูลล่าสุด")


@router.patch("/saved-views/{identifier}")
def update_view(identifier: str, body: ViewUpdate, request: Request, user=Depends(inbox_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = get_view(connection, identifier, user)
        check_revision(row, body.expected_revision)
        if row["resource"] != body.resource:
            fail(422, "FILTER_RESOURCE_MISMATCH", "เปลี่ยนชนิดรายการของชุดตัวกรองเดิมไม่ได้")
        write_view(connection, identifier, body, user, False)
        updated = get_view(connection, identifier, user)
        audit(connection, user["id"], "view.updated", identifier, {"revision": updated["revision"], "request_id": request.state.request_id})
        return encode_row(updated)


@router.delete("/saved-views/{identifier}")
def delete_view(identifier: str, body: ViewDelete, request: Request, user=Depends(inbox_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = get_view(connection, identifier, user)
        check_revision(row, body.expected_revision)
        connection.execute("DELETE FROM saved_views WHERE id=?", (identifier,))
        audit(connection, user["id"], "view.deleted", identifier, {"revision": row["revision"], "request_id": request.state.request_id})
        return {"deleted": True}


def scoped_query(resource, user):
    site, actor, role = user["site"], user["id"], user["role"]
    assignee = actor if "review.update" in user["permissions"] else None
    if resource == "cases":
        return "SELECT c.*,c.assignee_id AS assignee FROM cases c WHERE c.site=?", [site]
    if resource == "reviews":
        return """SELECT t.id,d.name AS title,t.state AS status,t.assignee,t.due_at,t.updated_at FROM tasks t
            JOIN analyses a ON a.id=t.analysis_id JOIN datasets d ON d.id=a.dataset_id
            WHERE """ + REVIEW_READ_SCOPE, list(review_scope_params(user))
    return """SELECT a.id,d.name AS title,MAX(a.updated_at, COALESCE(MAX(r.updated_at),a.updated_at)) AS updated_at,
        NULL AS due_at,NULL AS assignee, CASE
          WHEN SUM(r.status='running')>0 THEN 'running' WHEN SUM(r.status='queued')>0 THEN 'queued'
          WHEN SUM(r.status='completed')=COUNT(r.id) THEN 'completed' WHEN a.cancel THEN 'cancelled'
          WHEN SUM(r.status='completed' AND r.family='RF36')>0 THEN 'partial' ELSE 'failed' END AS status
        FROM analyses a JOIN datasets d ON d.id=a.dataset_id JOIN runs r ON r.analysis_id=a.id
        WHERE a.site=? AND (a.owner=? OR ?='admin' OR EXISTS(
            SELECT 1 FROM tasks t WHERE t.analysis_id=a.id AND t.assignee=?) OR EXISTS(
            SELECT 1 FROM analysis_readers ar WHERE ar.analysis_id=a.id AND ar.user_id=?)) GROUP BY a.id""", [
                site, actor, role, assignee, actor]


def parse_cursor(request, user, definition_hash, token):
    if token is None:
        return 0, datetime.now(timezone.utc).replace(microsecond=0), None
    try:
        offset, timestamp, snapshot, signature = token.split(".")
        expected = signed_cursor(request, user, definition_hash, int(offset), int(timestamp), snapshot)
        if hmac.compare_digest(expected.encode(), token.encode()):
            return int(offset), datetime.fromtimestamp(int(timestamp), timezone.utc), snapshot
    except (ValueError, OverflowError, OSError):
        pass
    fail(409, "REFRESH_REQUIRED", "ชุดผลค้นหาเปลี่ยนแล้ว กรุณาค้นหาใหม่")


def signed_cursor(request, user, definition_hash, offset, timestamp, snapshot):
    body = f"{offset}.{timestamp}.{snapshot}"
    secret = request.cookies["sentinel_session"].encode()
    signature = hmac.new(secret, f"{user['site']}:{user['id']}:{definition_hash}:{body}".encode(), hashlib.sha256).hexdigest()
    return body + "." + signature


@router.post("/saved-view-search")
def search_views(body: Search, request: Request, user=Depends(inbox_actor)):
    check_definition(body)
    definition_hash = digest(body.model_dump(mode="json", exclude={"cursor"}))
    offset, clock, snapshot = parse_cursor(request, user, definition_hash, body.cursor)
    if body.resource == "cases":
        from .cases import case_actor
        case_actor(user)
    base, params = scoped_query(body.resource, user)
    clauses = []
    filters = body.filters
    if filters.state:
        clauses.append("status IN (" + ",".join("?" for _ in filters.state) + ")")
        params.extend(filters.state)
    if filters.query.strip():
        clauses.append("instr(lower(title),lower(?))>0")
        params.append(filters.query.strip())
    if filters.assignee == "me":
        clauses.append("assignee=?")
        params.append(user["id"])
    elif filters.assignee == "unassigned":
        clauses.append("assignee IS NULL")
    if filters.overdue:
        clauses.append("status<>'closed' AND julianday(due_at)<julianday(?)")
        params.append(clock.isoformat())
    if filters.date_range:
        lower = filters.from_utc if filters.date_range == "absolute" else clock - timedelta(days=7 if filters.date_range == "last_7_days" else 30)
        upper = filters.to_utc if filters.date_range == "absolute" else clock + timedelta(seconds=1)
        clauses.append("julianday(updated_at)>=julianday(?) AND julianday(updated_at)<julianday(?)")
        params.extend([lower.isoformat(), upper.isoformat()])
    order = [f"{'julianday(due_at)' if item.field == 'due_at' else item.field} {item.direction}" for item in body.sort]
    if all(item.field != "id" for item in body.sort):
        order.append("id ASC")
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with db() as connection:
        connection.execute("BEGIN")
        rows = connection.execute(f"SELECT * FROM ({base}) AS scoped {where} ORDER BY {','.join(order)}", params)
        items = [{key: row[key] for key in ("id", "title", "status", "updated_at", "due_at")}
                 for row in rows if body.resource != "cases" or can_read_case(connection, row, user)]
    fingerprint = digest(items)
    if snapshot is not None and fingerprint != snapshot:
        fail(409, "REFRESH_REQUIRED", "ผลค้นหาหรือสิทธิ์เปลี่ยนแล้ว กรุณาค้นหาใหม่")
    end = offset + body.limit
    return {"items": items[offset:end], "count": len(items),
            "next_cursor": signed_cursor(request, user, definition_hash, end, int(clock.timestamp()), fingerprint)
            if end < len(items) else None}
