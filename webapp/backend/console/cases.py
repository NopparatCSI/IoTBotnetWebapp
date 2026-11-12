"""Manual case grouping with historical source intersection."""

import json
import os
import sqlite3
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import Field, StringConstraints

from .access import fail, public_user, require
from .accounts import Strict
from .notifications import enqueue, inbox_actor
from .phase1_access import can_read_case, get_case, manifest_tasks, receipt, save_receipt, source_ids, tasks_readable
from .store import audit, db, digest, dump, now, uid

router = APIRouter()
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
TaskID = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
Priority = Literal["low", "normal", "high", "urgent"]
Status = Literal["open", "in_progress", "pending_evidence", "resolved", "closed"]
TRANSITIONS = {
    "open": {"in_progress"}, "in_progress": {"pending_evidence", "resolved"},
    "pending_evidence": {"in_progress", "resolved"}, "resolved": {"closed", "in_progress"},
    "closed": {"in_progress"},
}


def case_actor(user=Depends(inbox_actor)):
    if os.environ.get("SENTINEL_PHASE1_CASES") != "1":
        fail(404, "FEATURE_UNAVAILABLE", "ยังไม่ได้เปิดใช้เคส")
    return user


class CreateCase(Strict):
    title: Title
    description: Text
    priority: Priority = "normal"
    priority_reason: Text
    task_ids: list[TaskID] = Field(min_length=1, max_length=100)
    idempotency_key: str = Field(min_length=8, max_length=128)


class ChangeCase(Strict):
    expected_revision: int = Field(ge=0)
    reason: Text
    status: Status | None = None
    title: Title | None = None
    description: Text | None = None
    priority: Priority | None = None
    resolution_summary: Text | None = None


class ChangeTasks(Strict):
    expected_revision: int = Field(ge=0)
    reason: Text
    task_ids: list[TaskID] = Field(min_length=1, max_length=100)


class ChangeAssignment(Strict):
    expected_revision: int = Field(ge=0)
    reason: Text
    assignee_id: str | None
    due_at: datetime | None = None


class CaseNote(Strict):
    expected_revision: int = Field(ge=0)
    note: Text
    idempotency_key: str = Field(min_length=8, max_length=128)


def check_revision(case, expected):
    if case["revision"] != expected:
        fail(409, "REVISION_CONFLICT", "มีผู้แก้เคสแล้ว กรุณาโหลดข้อมูลล่าสุด")


def mutable(connection, identifier, user, revision):
    require(user, "case.update")
    case = get_case(connection, identifier, user)
    check_revision(case, revision)
    if case["status"] == "closed":
        fail(409, "CASE_CLOSED", "เปิดเคสใหม่ก่อนแก้ไข")
    return case


def event(connection, case, user, kind, data, request):
    connection.execute("INSERT INTO case_events VALUES (?,?,?,?,?,?,?)",
                       (uid(), case["id"], case["revision"], kind, user["id"], dump(data), now()))
    audit(connection, user["id"], kind, case["id"], {
        "revision": case["revision"], "request_id": request.state.request_id,
    })


def touch(connection, identifier):
    connection.execute("UPDATE cases SET revision=revision+1,updated_at=? WHERE id=?", (now(), identifier))
    return dict(connection.execute("SELECT * FROM cases WHERE id=?", (identifier,)).fetchone())


def case_details(connection, case, user):
    tasks = connection.execute("""SELECT t.id,t.analysis_id,t.row_index,t.state,t.disposition
        FROM case_tasks ct JOIN tasks t ON t.id=ct.task_id WHERE ct.case_id=? AND ct.removed_at IS NULL
        ORDER BY ct.id""", (case["id"],)).fetchall()
    actions = []
    if "case.update" in user["permissions"]:
        actions.append("reopen" if case["status"] == "closed" else "update")
        if case["status"] != "closed" and "review.assign" in user["permissions"]:
            actions.extend(("assign", "manage_members"))
    return case | {"tasks": [dict(task) for task in tasks], "allowed_actions": actions}


def add_tasks(connection, identifier, task_ids, user, reason):
    if len(task_ids) != len(set(task_ids)):
        fail(422, "DUPLICATE_TASK", "เลือกคำเตือนแต่ละรายการได้ครั้งเดียว")
    if not tasks_readable(connection, task_ids, user):
        fail(404, "NOT_FOUND", "มีคำเตือนที่อยู่นอกขอบเขตสิทธิ์")
    manifest = set(manifest_tasks(connection, identifier)) | set(task_ids)
    if len(manifest) > 200:
        fail(422, "CASE_TASK_LIMIT", "เคสหนึ่งเก็บอ้างอิงคำเตือนได้สูงสุด 200 รายการ")
    members = connection.execute("""SELECT DISTINCT u.* FROM users u JOIN cases c ON c.id=?
        LEFT JOIN case_members m ON m.case_id=c.id AND m.user_id=u.id AND m.revoked_at IS NULL
        WHERE u.site=c.site AND (u.id=c.creator_id OR u.id=c.assignee_id OR m.user_id IS NOT NULL)""",
        (identifier,)).fetchall()
    for member in members:
        if not tasks_readable(connection, task_ids, public_user(member, connection)):
            fail(409, "CASE_MEMBER_SOURCE_REQUIRED", "สมาชิกต้องได้รับสิทธิ์อ่านต้นทางก่อนเพิ่มคำเตือน")
    try:
        connection.executemany("INSERT INTO active_case_tasks VALUES (?,?)", [(task, identifier) for task in task_ids])
        connection.executemany("""INSERT INTO case_tasks(case_id,task_id,added_by,added_at,reason)
            VALUES (?,?,?,?,?)""", [(identifier, task, user["id"], now(), reason) for task in task_ids])
    except sqlite3.IntegrityError:
        fail(409, "TASK_ALREADY_IN_ACTIVE_CASE", "มีคำเตือนที่อยู่ในเคสที่ยังเปิดอยู่แล้ว")


@router.post("/cases", status_code=201)
def create_case(body: CreateCase, request: Request, user=Depends(case_actor)):
    require(user, "case.create")
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        previous, fields = receipt(connection, user, "case.create", body.idempotency_key, body.model_dump(exclude={"idempotency_key"}))
        if previous:
            return case_details(connection, get_case(connection, previous, user), user)
        identifier, stamp = uid(), now()
        connection.execute("""INSERT INTO cases
            (id,site,title,description,status,priority,priority_reason,creator_id,created_at,updated_at)
            VALUES (?,?,?,?,'open',?,?,?,?,?)""",
            (identifier, user["site"], body.title, body.description, body.priority,
             body.priority_reason, user["id"], stamp, stamp))
        add_tasks(connection, identifier, body.task_ids, user, body.description)
        case = get_case(connection, identifier, user)
        event(connection, case, user, "case.created", {"task_ids": body.task_ids, "reason": body.description}, request)
        save_receipt(connection, fields, identifier)
        return case_details(connection, case, user)


@router.get("/cases")
def list_cases(request: Request, status: Status | None = None,
               limit: int = Query(30, ge=1, le=100), cursor: str | None = Query(None, max_length=256),
               user=Depends(case_actor)):
    from .saved_views import parse_cursor, signed_cursor

    definition = digest({"resource": "case_list", "status": status, "limit": limit})
    offset, clock, snapshot = parse_cursor(request, user, definition, cursor)
    with db() as connection:
        connection.execute("BEGIN")
        rows = connection.execute("""SELECT * FROM cases WHERE site=? AND (? IS NULL OR status=?)
            ORDER BY updated_at DESC,id DESC""", (user["site"], status, status))
        scoped = [dict(row) for row in rows if can_read_case(connection, row, user)]
        fingerprint = digest([(row["id"], row["revision"], row["updated_at"]) for row in scoped])
        if snapshot is not None and fingerprint != snapshot:
            fail(409, "REFRESH_REQUIRED", "รายการเคสหรือสิทธิ์เปลี่ยนแล้ว กรุณาโหลดใหม่")
        end = offset + limit
        return {
            "items": [case_details(connection, row, user) for row in scoped[offset:end]],
            "next_cursor": signed_cursor(request, user, definition, end, int(clock.timestamp()), fingerprint)
                if end < len(scoped) else None,
        }


@router.get("/cases/{identifier}")
def read_case(identifier: str, user=Depends(case_actor)):
    from .report_exports import reports_enabled, sources_exportable

    with db() as connection:
        connection.execute("BEGIN")
        case = get_case(connection, identifier, user)
        can_export = reports_enabled() and sources_exportable(connection, source_ids(connection, identifier), user)
        return case_details(connection, case, user) | {"can_export": can_export}


@router.patch("/cases/{identifier}")
def update_case(identifier: str, body: ChangeCase, request: Request, user=Depends(case_actor)):
    require(user, "case.update")
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        case = get_case(connection, identifier, user)
        check_revision(case, body.expected_revision)
        status = body.status or case["status"]
        if status != case["status"] and status not in TRANSITIONS[case["status"]]:
            fail(409, "INVALID_CASE_TRANSITION", "สถานะเคสเปลี่ยนไปขั้นนี้ไม่ได้")
        if case["status"] == "closed":
            if status != "in_progress" or any((body.title, body.description, body.priority, body.resolution_summary)):
                fail(409, "CASE_CLOSED", "เปิดเคสใหม่ก่อนแก้ไขรายละเอียด")
            try:
                connection.execute("""INSERT INTO active_case_tasks SELECT task_id,case_id FROM case_tasks
                    WHERE case_id=? AND removed_at IS NULL""", (identifier,))
            except sqlite3.IntegrityError:
                fail(409, "TASK_ALREADY_IN_ACTIVE_CASE", "เปิดใหม่ไม่ได้เพราะมีคำเตือนอยู่ในเคสอื่น")
        if status == "resolved" and case["status"] != "resolved" and not body.resolution_summary:
            fail(422, "RESOLUTION_REQUIRED", "ระบุผลสรุปก่อนแก้ไขสถานะเป็นสรุปผลแล้ว")
        if status == "closed":
            remaining = connection.execute("""SELECT 1 FROM case_tasks ct JOIN tasks t ON t.id=ct.task_id
                WHERE ct.case_id=? AND ct.removed_at IS NULL AND t.state<>'closed'""", (identifier,)).fetchone()
            if remaining:
                fail(409, "REVIEWS_INCOMPLETE", "ทบทวนและปิดคำเตือนในเคสให้ครบก่อน")
            connection.execute("DELETE FROM active_case_tasks WHERE case_id=?", (identifier,))
        summary = None if case["status"] == "closed" else body.resolution_summary or case["resolution_summary"]
        connection.execute("""UPDATE cases SET title=?,description=?,status=?,priority=?,priority_reason=?,
            resolution_summary=?,closed_at=? WHERE id=?""",
            (body.title or case["title"], body.description or case["description"], status,
             body.priority or case["priority"], body.reason if body.priority else case["priority_reason"],
             summary, now() if status == "closed" else None, identifier))
        updated = touch(connection, identifier)
        event(connection, updated, user, "case.updated", {
            "reason": body.reason, "previous_status": case["status"], "status": status,
            "previous_priority": case["priority"], "priority": updated["priority"],
            "resolution_summary": summary,
        }, request)
        if case["status"] == "closed":
            recipients = {row[0] for row in connection.execute(
                "SELECT user_id FROM case_members WHERE case_id=? AND revoked_at IS NULL", (identifier,))}
            recipients.update(value for value in (updated["creator_id"], updated["assignee_id"]) if value)
            for recipient in sorted(recipients - {user["id"]}):
                enqueue(connection, case["site"], identifier, updated["revision"], recipient,
                        "case.reopened", entity_type="case")
        return case_details(connection, updated, user)


@router.post("/cases/{identifier}/tasks")
def append_tasks(identifier: str, body: ChangeTasks, request: Request, user=Depends(case_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        mutable(connection, identifier, user, body.expected_revision)
        add_tasks(connection, identifier, body.task_ids, user, body.reason)
        updated = touch(connection, identifier)
        event(connection, updated, user, "case.tasks_added", body.model_dump(), request)
        return case_details(connection, updated, user)


class RemoveTask(Strict):
    expected_revision: int = Field(ge=0)
    reason: Text


class Membership(Strict):
    expected_revision: int = Field(ge=0)
    reason: Text
    active: bool


@router.get("/cases/{identifier}/members")
def case_members(identifier: str, user=Depends(case_actor)):
    require(user, "review.assign")
    require(user, "case.update")
    with db() as connection:
        connection.execute("BEGIN")
        case = get_case(connection, identifier, user)
        members = connection.execute("""SELECT u.id,u.username FROM case_members m
            JOIN users u ON u.id=m.user_id AND u.site=?
            WHERE m.case_id=? AND m.revoked_at IS NULL ORDER BY u.username,u.id""",
            (user["site"], identifier)).fetchall()
        candidates = connection.execute("""SELECT * FROM users WHERE site=? AND disabled=0 AND must_change=0
            AND id<>? AND id<>COALESCE(?, '') AND NOT EXISTS(SELECT 1 FROM case_members m
              WHERE m.case_id=? AND m.user_id=users.id AND m.revoked_at IS NULL) ORDER BY username,id""",
            (user["site"], case["creator_id"], case["assignee_id"], identifier))
        manifest = manifest_tasks(connection, identifier)
        return {"members": [dict(member) for member in members], "candidates": [
            {"id": candidate["id"], "username": candidate["username"]} for candidate in candidates
            if tasks_readable(connection, manifest, public_user(candidate, connection))
        ]}


@router.put("/cases/{identifier}/members/{member_id}")
def change_member(identifier: str, member_id: str, body: Membership, request: Request, user=Depends(case_actor)):
    require(user, "review.assign")
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        case = mutable(connection, identifier, user, body.expected_revision)
        if member_id in (case["creator_id"], case["assignee_id"]):
            fail(409, "CASE_MEMBER_ROLE_CONFLICT", "ผู้สร้างและผู้รับผิดชอบมีสิทธิ์ตามหน้าที่ของเคส")
        member = connection.execute("SELECT * FROM users WHERE id=? AND site=? AND disabled=0 AND must_change=0",
                                    (member_id, user["site"])).fetchone()
        if body.active:
            if not member or not tasks_readable(connection, manifest_tasks(connection, identifier), public_user(member, connection)):
                fail(422, "CASE_MEMBER_SOURCE_REQUIRED", "สมาชิกต้องมีสิทธิ์อ่านคำเตือนต้นทางทุกชิ้น")
            connection.execute("""INSERT INTO case_members VALUES (?,?,?,?,NULL)
                ON CONFLICT(case_id,user_id) DO UPDATE SET granted_by=excluded.granted_by,
                granted_at=excluded.granted_at,revoked_at=NULL""", (identifier, member_id, user["id"], now()))
        else:
            changed = connection.execute("UPDATE case_members SET revoked_at=? WHERE case_id=? AND user_id=? AND revoked_at IS NULL",
                                         (now(), identifier, member_id)).rowcount
            if not changed:
                fail(404, "NOT_FOUND", "ไม่พบสมาชิกที่ยังใช้งาน")
        updated = touch(connection, identifier)
        event(connection, updated, user, "case.member_changed", {"member_id": member_id, "active": body.active,
                                                                "reason": body.reason}, request)
        if not can_read_case(connection, updated, user):
            return {"id": identifier, "revision": updated["revision"], "access_lost": True}
        return case_details(connection, updated, user)


@router.delete("/cases/{identifier}/tasks/{task_id}")
def remove_task(identifier: str, task_id: str, body: RemoveTask, request: Request, user=Depends(case_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        mutable(connection, identifier, user, body.expected_revision)
        count = connection.execute("SELECT COUNT(*) FROM case_tasks WHERE case_id=? AND removed_at IS NULL", (identifier,)).fetchone()[0]
        if count <= 1:
            fail(409, "CASE_REQUIRES_TASK", "เคสต้องมีคำเตือนอย่างน้อยหนึ่งรายการ")
        changed = connection.execute("""UPDATE case_tasks SET removed_at=?
            WHERE case_id=? AND task_id=? AND removed_at IS NULL""", (now(), identifier, task_id)).rowcount
        if not changed:
            fail(404, "NOT_FOUND", "ไม่พบคำเตือนในเคส")
        connection.execute("DELETE FROM active_case_tasks WHERE case_id=? AND task_id=?", (identifier, task_id))
        updated = touch(connection, identifier)
        event(connection, updated, user, "case.task_removed", {"reason": body.reason, "task_id": task_id}, request)
        return case_details(connection, updated, user)


@router.post("/cases/{identifier}/notes")
def add_note(identifier: str, body: CaseNote, request: Request, user=Depends(case_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        require(user, "case.update")
        case = get_case(connection, identifier, user)
        previous, fields = receipt(connection, user, "case.note", body.idempotency_key,
                                   body.model_dump(exclude={"idempotency_key"}) | {"case_id": identifier})
        if previous:
            return case_details(connection, case, user)
        mutable(connection, identifier, user, body.expected_revision)
        updated = touch(connection, identifier)
        event(connection, updated, user, "case.note_added", {"note": body.note}, request)
        save_receipt(connection, fields, identifier)
        return case_details(connection, updated, user)


@router.put("/cases/{identifier}/assignment")
def assign_case(identifier: str, body: ChangeAssignment, request: Request, user=Depends(case_actor)):
    require(user, "review.assign")
    if body.due_at and body.due_at.utcoffset() is None:
        fail(422, "DUE_AT_INVALID", "กำหนดส่งต้องมีเขตเวลา")
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        case = mutable(connection, identifier, user, body.expected_revision)
        if body.assignee_id:
            assignee = connection.execute("""SELECT * FROM users WHERE id=? AND site=? AND disabled=0
                AND must_change=0 AND role IN ('analyst','admin')""", (body.assignee_id, user["site"])).fetchone()
            if not assignee or not tasks_readable(connection, manifest_tasks(connection, identifier), public_user(assignee, connection)):
                fail(422, "CASE_ASSIGNEE_SOURCE_REQUIRED", "ผู้รับเคสต้องมีสิทธิ์อ่านคำเตือนต้นทางทุกชิ้น")
        connection.execute("UPDATE cases SET assignee_id=?,due_at=? WHERE id=?",
                           (body.assignee_id, body.due_at.isoformat() if body.due_at else None, identifier))
        updated = touch(connection, identifier)
        event(connection, updated, user, "case.assigned", {"reason": body.reason, "assignee_id": body.assignee_id}, request)
        if body.assignee_id and body.assignee_id != case["assignee_id"]:
            enqueue(connection, case["site"], identifier, updated["revision"], body.assignee_id,
                    "case.assigned", entity_type="case")
        if not can_read_case(connection, updated, user):
            return {"id": identifier, "revision": updated["revision"], "access_lost": True}
        return case_details(connection, updated, user)


@router.get("/cases/{identifier}/events")
def case_history(identifier: str, before: int = Query(2147483647, ge=0),
                 limit: int = Query(30, ge=1, le=100), user=Depends(case_actor)):
    with db() as connection:
        connection.execute("BEGIN")
        get_case(connection, identifier, user)
        events = connection.execute("""SELECT * FROM case_events WHERE case_id=? AND revision<?
            ORDER BY revision DESC LIMIT ?""", (identifier, before, limit + 1)).fetchall()
        return {"items": [dict(row) | {"payload": json.loads(row["payload"])} for row in events[:limit]],
                "next_before": events[limit - 1]["revision"] if len(events) > limit else None}
