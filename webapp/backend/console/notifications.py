"""Phase 1 preview. Assignment notifications from durable review mutations."""

import hashlib
import hmac
import logging
import os
import threading
import time
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import Field

from .access import actor, fail, require
from .accounts import Strict
from .phase1_schema import migrate
from .store import audit, db, digest, dump, now, uid

router = APIRouter()
MAX_ATTEMPTS = 5
LEASE_SECONDS = 20
_stop = threading.Event()
_thread = None

# Task detail access via assignment requires the current assignment, site, and
# review.update. Also reject notifications superseded by later assignments.
SOURCE = """
    JOIN users u ON u.site=e.site
    LEFT JOIN tasks t ON e.entity_type='review' AND t.id=e.entity_id
    LEFT JOIN analyses a ON a.id=CASE WHEN e.entity_type='analysis' THEN e.entity_id ELSE t.analysis_id END AND a.site=e.site
    LEFT JOIN cases c ON e.entity_type='case' AND c.id=e.entity_id AND c.site=e.site
    LEFT JOIN review_reminder_targets target ON target.task_id=t.id
"""
VISIBLE = """
    u.id=? AND u.site=? AND u.disabled=0 AND u.must_change=0
    AND ((e.entity_type='analysis' AND e.event_type='analysis.terminal' AND a.owner=u.id)
      OR (e.entity_type='case' AND (
          (e.event_type='case.assigned' AND c.assignee_id=u.id AND u.role IN ('analyst','admin'))
          OR (e.event_type='case.reopened' AND (c.assignee_id=u.id OR c.creator_id=u.id OR EXISTS (
              SELECT 1 FROM case_members m WHERE m.case_id=c.id AND m.user_id=u.id AND m.revoked_at IS NULL
          ))))
          AND NOT EXISTS (
              SELECT 1 FROM case_tasks ct JOIN tasks source_task ON source_task.id=ct.task_id
              JOIN analyses source ON source.id=source_task.analysis_id
              WHERE ct.case_id=c.id AND (source.site<>u.site OR (
                  u.role<>'admin' AND source.owner<>u.id
                  AND (source_task.assignee IS NOT u.id OR u.role NOT IN ('analyst','admin'))
                  AND NOT EXISTS (SELECT 1 FROM analysis_readers ar WHERE ar.analysis_id=source.id AND ar.user_id=u.id)
              ))
          ) AND NOT EXISTS (
              SELECT 1 FROM case_events ce WHERE ce.case_id=c.id AND ce.revision>e.entity_revision
              AND e.event_type='case.assigned' AND ce.event_type='case.assigned'
              AND json_extract(ce.payload,'$.assignee_id') IS NOT u.id
          ))
      OR (e.entity_type='review' AND a.id IS NOT NULL AND t.assignee=u.id AND u.role IN ('analyst','admin') AND (
    (e.event_type='review.assigned' AND NOT EXISTS (
        SELECT 1 FROM domain_events newer
        WHERE newer.event_type=e.event_type AND newer.site=e.site
        AND newer.entity_id=e.entity_id AND newer.entity_revision>e.entity_revision
    )
    AND NOT EXISTS (
        SELECT 1 FROM task_events history WHERE history.task_id=t.id
        AND history.revision>e.entity_revision
        AND json_extract(history.payload,'$.assignee') IS NOT t.assignee
    ))
    OR (e.event_type IN ('review.due_soon','review.overdue')
        AND e.entity_revision=target.revision AND t.state<>'closed')
    )))
"""
INBOX = """
    FROM notifications n JOIN domain_events e ON e.id=n.event_id
""" + SOURCE + """
    WHERE n.recipient_id=u.id AND n.site=e.site AND
""" + VISIBLE


def enabled():
    return os.environ.get("SENTINEL_PHASE1_NOTIFICATIONS") == "1"


def enqueue(connection, site, task, revision, assignee, event_type, *, entity_type="review", generation=None, payload=None):
    key = f"{event_type}:{site}:{task}:{revision if generation is None else generation}"
    connection.execute("""INSERT INTO domain_events
        (id,site,event_key,event_type,entity_type,entity_id,entity_revision,occurred_at,payload_version,payload_json)
        VALUES (?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(event_key) DO NOTHING""",
        (uid(), site, key, event_type, entity_type, task, revision, now(), 1, dump(payload or {})))
    if assignee:
        connection.execute("""INSERT INTO notification_outbox
            (event_id, recipient_id, status, next_attempt_at)
            SELECT id, ?, 'pending', ? FROM domain_events WHERE event_key=?
            ON CONFLICT(event_id,recipient_id) DO NOTHING""", (assignee, time.time(), key))


def review_schedule_changed(connection, site, task, revision, assignee, assignment_changed):
    active = enabled()
    if not active and not connection.execute(
        "SELECT 1 FROM sqlite_master WHERE name='review_reminder_targets'"
    ).fetchone():
        return
    connection.execute("""INSERT INTO review_reminder_targets VALUES (?,?)
        ON CONFLICT(task_id) DO UPDATE SET revision=excluded.revision""", (task, revision))
    if active and assignment_changed:
        enqueue(connection, site, task, revision, assignee, "review.assigned")


def project_reminders(clock=None):
    clock = clock or datetime.now(timezone.utc)
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        # A restart after the deadline emits overdue only. A note-only revision
        # leaves the schedule revision alone, so it cannot enqueue duplicates.
        rows = connection.execute("""WITH due AS (
            SELECT t.id,t.assignee,a.site,target.revision,
              CASE WHEN julianday(t.due_at)<=julianday(?) THEN 'review.overdue'
                   ELSE 'review.due_soon' END AS event_type
            FROM review_reminder_targets target JOIN tasks t ON t.id=target.task_id
            JOIN analyses a ON a.id=t.analysis_id JOIN users u ON u.id=t.assignee AND u.site=a.site
            WHERE t.state<>'closed' AND u.disabled=0 AND u.must_change=0 AND u.role IN ('analyst','admin')
              AND julianday(t.due_at)<=julianday(?) + (30.0/1440)
        )
        SELECT due.* FROM due WHERE NOT EXISTS (
            SELECT 1 FROM domain_events e WHERE e.event_type=due.event_type AND e.site=due.site
              AND e.entity_id=due.id AND e.entity_revision=due.revision
        ) ORDER BY id LIMIT 50""", (clock.isoformat(), clock.isoformat())).fetchall()
        for row in rows:
            enqueue(connection, row["site"], row["id"], row["revision"], row["assignee"], row["event_type"])
    return len(rows)


def project_terminal_analyses():
    """Read terminal run milestones from SQLite, including runs finished while offline."""
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        rows = connection.execute("""WITH generations AS (
            SELECT a.id,a.site,a.owner,a.cancel,
              (SELECT group_concat(part,'|') FROM (
                  SELECT id || ':' || attempt || ':' || status || ':' || updated_at AS part
                  FROM runs WHERE analysis_id=a.id ORDER BY id)) AS generation,
              MAX(CASE WHEN r.family='RF36' THEN r.status END) AS primary_state,
              SUM(r.status='completed') AS completed, COUNT(*) AS run_count
            FROM analyses a JOIN runs r ON r.analysis_id=a.id
            JOIN users u ON u.id=a.owner AND u.site=a.site
            WHERE u.disabled=0 AND u.must_change=0
            GROUP BY a.id HAVING SUM(r.status NOT IN ('completed','failed','cancelled'))=0
                AND MAX(julianday(r.updated_at)) >= (SELECT julianday(lower_bound)
                    FROM event_projection_cursors WHERE projector_key='analysis.terminal')
        )
        SELECT g.* FROM generations g WHERE NOT EXISTS (
            SELECT 1 FROM domain_events e
            WHERE e.event_key='analysis.terminal:'||g.site||':'||g.id||':'||g.generation
        ) ORDER BY g.id LIMIT 50""").fetchall()
        for row in rows:
            status = ("completed" if row["completed"] == row["run_count"] else
                      "cancelled" if row["cancel"] else
                      "partial" if row["primary_state"] == "completed" else "failed")
            enqueue(connection, row["site"], row["id"], 0, row["owner"], "analysis.terminal",
                    entity_type="analysis", generation=row["generation"], payload={"status": status})
    return len(rows)


def claim_delivery(stamp):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("""UPDATE notification_delivery_attempts
            SET status='lease_expired',completed_at=?,error_code='LEASE_EXPIRED'
            WHERE status='claimed' AND claim IN (
                SELECT claim FROM notification_outbox WHERE status='claimed' AND lease_until<=?
            )""", (now(), stamp))
        connection.execute("""UPDATE notification_outbox SET status='dead', claim=NULL,
            lease_until=NULL, last_error='LEASE_EXHAUSTED', completed_at=?
            WHERE status='claimed' AND lease_until<=? AND attempts>=?""",
            (now(), stamp, MAX_ATTEMPTS))
        row = connection.execute("""SELECT event_id,recipient_id,attempts FROM notification_outbox
            WHERE (status='pending' AND next_attempt_at<=?)
               OR (status='claimed' AND lease_until<=?)
            ORDER BY next_attempt_at,event_id,recipient_id LIMIT 1""", (stamp, stamp)).fetchone()
        if row is None:
            return None
        claim = uid()
        key = (row["event_id"], row["recipient_id"])
        connection.execute("""UPDATE notification_outbox SET status='claimed', attempts=attempts+1,
            claim=?,lease_until=? WHERE event_id=? AND recipient_id=?""",
            (claim, stamp + LEASE_SECONDS, *key))
        connection.execute("""INSERT INTO notification_delivery_attempts
            (claim,event_id,recipient_id,status,started_at) VALUES (?,?,?,'claimed',?)""",
            (claim, *key, now()))
        return (*key, claim, row["attempts"] + 1)


def publish(connection, event_id, recipient):
    site = connection.execute("SELECT site FROM domain_events WHERE id=?", (event_id,)).fetchone()["site"]
    eligible = connection.execute(
        "SELECT 1 FROM domain_events e " + SOURCE + " WHERE e.id=? AND " + VISIBLE,
        (event_id, recipient, site),
    ).fetchone()
    muted = connection.execute("""SELECT 1 FROM notification_preferences p JOIN domain_events e
        ON p.site=e.site AND p.event_type=e.event_type WHERE e.id=? AND p.user_id=? AND p.enabled=0""",
        (event_id, recipient)).fetchone()
    if not eligible or muted:
        return "suppressed"
    connection.execute("""INSERT INTO notifications(id,site,recipient_id,event_id,created_at)
        VALUES (?,?,?,?,?) ON CONFLICT(recipient_id,event_id) DO NOTHING""",
        (uid(), site, recipient, event_id, now()))
    return "delivered"


def dispatch_once():
    work = claim_delivery(time.time())
    if work is None:
        return False
    event_id, recipient, claim, attempts = work
    try:
        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute("""SELECT 1 FROM notification_outbox
                WHERE event_id=? AND recipient_id=? AND claim=? AND lease_until>?""",
                (event_id, recipient, claim, time.time())).fetchone()
            if current:
                status = publish(connection, event_id, recipient)
                connection.execute("""UPDATE notification_outbox SET status=?,claim=NULL,
                    lease_until=NULL,last_error=NULL,completed_at=?
                    WHERE event_id=? AND recipient_id=? AND claim=?""",
                    (status, now(), event_id, recipient, claim))
                connection.execute("""UPDATE notification_delivery_attempts SET status=?,completed_at=?
                    WHERE claim=?""", (status, now(), claim))
    except Exception:
        # Do not retain arbitrary exception text, which could contain private data.
        dead = attempts >= MAX_ATTEMPTS
        with db() as connection:
            updated = connection.execute("""UPDATE notification_outbox SET status=?,claim=NULL,
                lease_until=NULL,last_error='DELIVERY_FAILED',completed_at=?,next_attempt_at=?
                WHERE event_id=? AND recipient_id=? AND claim=?""",
                ("dead" if dead else "pending", now() if dead else None,
                 time.time() + min(2 ** attempts, 60), event_id, recipient, claim)).rowcount
            if updated:
                connection.execute("""UPDATE notification_delivery_attempts SET
                    status='failed',completed_at=?,error_code='DELIVERY_FAILED' WHERE claim=?""",
                    (now(), claim))
    return True


def _run():
    while not _stop.is_set():
        try:
            project_reminders()
            project_terminal_analyses()
            for _ in range(16):
                if _stop.is_set() or not dispatch_once():
                    break
        except Exception as exc:
            logging.error("Notification dispatcher storage error (%s)", type(exc).__name__)
        _stop.wait(2)


def start():
    global _thread
    if not enabled():
        return
    migrate()
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_run, daemon=True, name="sentinel-notifications")
    _thread.start()


def stop():
    _stop.set()
    if _thread:
        _thread.join(timeout=3)


def inbox_actor(user=Depends(actor)):
    if not enabled():
        fail(404, "FEATURE_UNAVAILABLE", "ศูนย์แจ้งเตือนยังไม่ได้เปิดใช้งาน")
    return user


def cursor_token(request, user, kind, marker):
    message = f"{user['id']}:{user['site']}:{kind}:{marker}".encode()
    key = request.cookies["sentinel_session"].encode()
    return f"{marker}.{hmac.new(key, message, hashlib.sha256).hexdigest()}"


def decode_cursor(connection, request, user, kind, token):
    marker, _, signature = token.partition(".")
    if marker.isascii() and len(signature) == 64 and hmac.compare_digest(
        token.encode(), cursor_token(request, user, kind, marker).encode()
    ):
        if marker == "empty":
            return 0
        row = connection.execute("SELECT seq FROM notifications WHERE id=? AND recipient_id=? AND site=?",
                                 (marker, user["id"], user["site"])).fetchone()
        if row:
            return row["seq"]
    fail(422, "INVALID_CURSOR", "ตัวชี้รายการไม่ถูกต้อง กรุณาโหลดรายการอีกครั้ง")


class NoticeItem(Strict):
    id: str
    event_type: Literal["review.assigned", "review.due_soon", "review.overdue", "analysis.terminal", "case.assigned", "case.reopened"]
    review_id: str | None
    analysis_id: str | None
    case_id: str | None
    status: Literal["completed", "partial", "failed", "cancelled"] | None
    occurred_at: str
    read_at: str | None


class InboxPage(Strict):
    items: list[NoticeItem]
    unread_count: int
    next_cursor: str | None
    read_cursor: str


@router.get("/notifications", response_model=InboxPage)
def list_inbox(request: Request, state: Literal["unread", "all"] = "unread",
               event_type: Literal["review.assigned", "review.due_soon", "review.overdue", "analysis.terminal", "case.assigned", "case.reopened"] | None = None,
               cursor: str | None = Query(None, max_length=100),
               limit: int = Query(20, ge=1, le=50), user=Depends(inbox_actor)):
    identity = (user["id"], user["site"])
    cursor_kind = state + ":" + (event_type or "*")
    with db() as connection:
        connection.execute("BEGIN")
        before = decode_cursor(connection, request, user, cursor_kind, cursor) if cursor else None
        unread = connection.execute("SELECT COUNT(*) " + INBOX + " AND n.read_at IS NULL", identity).fetchone()[0]
        where = " AND n.read_at IS NULL" if state == "unread" else ""
        parameters = identity
        if event_type:
            where += " AND e.event_type=?"
            parameters += (event_type,)
        if before is not None:
            where += " AND n.seq<?"
            parameters += (before,)
        rows = connection.execute("""SELECT n.seq,n.id,n.read_at,e.event_type,e.occurred_at,
            CASE WHEN e.entity_type='review' THEN e.entity_id END AS review_id,
            CASE WHEN e.entity_type='analysis' THEN e.entity_id END AS analysis_id,
            CASE WHEN e.entity_type='case' THEN e.entity_id END AS case_id,
            json_extract(e.payload_json,'$.status') AS status
            """ + INBOX + where + " ORDER BY n.seq DESC LIMIT ?", (*parameters, limit + 1)).fetchall()
    page = rows[:limit]
    return {
        "items": [{key: row[key] for key in NoticeItem.model_fields} for row in page],
        "unread_count": unread,
        "next_cursor": cursor_token(request, user, cursor_kind, page[-1]["id"]) if len(rows) > limit else None,
        "read_cursor": cursor_token(request, user, "read", page[0]["id"] if page and not event_type else "empty"),
    }


class MarkRead(Strict):
    read: Literal[True]


class ReadThrough(Strict):
    cursor: str = Field(max_length=100)
    idempotency_key: str = Field(min_length=8, max_length=128)


class ReadResult(Strict):
    changed: int


PreferenceType = Literal["review.due_soon", "review.overdue", "case.reopened"]


class Preference(Strict):
    event_type: PreferenceType
    enabled: bool


@router.get("/notification-preferences", response_model=list[Preference])
def preferences(user=Depends(inbox_actor)):
    with db() as connection:
        current = dict(connection.execute("SELECT event_type,enabled FROM notification_preferences WHERE site=? AND user_id=?",
                                          (user["site"], user["id"])).fetchall())
    return [{"event_type": event, "enabled": bool(current.get(event, 1))} for event in PreferenceType.__args__]


@router.patch("/notification-preferences", response_model=Preference)
def update_preference(body: Preference, request: Request, user=Depends(inbox_actor)):
    with db() as connection:
        connection.execute("""INSERT INTO notification_preferences VALUES (?,?,?,?)
            ON CONFLICT(site,user_id,event_type) DO UPDATE SET enabled=excluded.enabled""",
            (user["site"], user["id"], body.event_type, int(body.enabled)))
        audit(connection, user["id"], "notification.preference_updated", user["id"],
              {"event_type": body.event_type, "enabled": body.enabled, "request_id": request.state.request_id})
    return body


@router.patch("/notifications/{identifier}", response_model=ReadResult)
def mark_read(identifier: str, body: MarkRead, request: Request, user=Depends(inbox_actor)):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT n.seq " + INBOX + " AND n.id=?",
                                 (user["id"], user["site"], identifier)).fetchone()
        if not row:
            fail(404, "NOT_FOUND", "รายการนี้ไม่พร้อมให้เข้าถึง")
        changed = connection.execute("UPDATE notifications SET read_at=? WHERE seq=? AND read_at IS NULL",
                                     (now(), row["seq"])).rowcount
        if changed:
            audit(connection, user["id"], "notification.read", identifier, {"request_id": request.state.request_id})
    return {"changed": changed}


@router.post("/notifications/read-through", response_model=ReadResult)
def mark_through(body: ReadThrough, request: Request, user=Depends(inbox_actor)):
    identity = (user["site"], user["id"], body.idempotency_key)
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        through = decode_cursor(connection, request, user, "read", body.cursor)
        request_sha = digest({"through": through})
        existing = connection.execute("""SELECT request_sha,changed FROM notification_read_receipts
            WHERE site=? AND actor_id=? AND request_key=?""", identity).fetchone()
        if existing:
            if existing["request_sha"] != request_sha:
                fail(409, "IDEMPOTENCY_CONFLICT", "รหัสคำขอนี้ถูกใช้กับข้อมูลอื่นแล้ว")
            return {"changed": existing["changed"]}
        changed = connection.execute("""UPDATE notifications SET read_at=?
            WHERE seq IN (SELECT n.seq """ + INBOX + " AND n.seq<=? AND n.read_at IS NULL)",
            (now(), user["id"], user["site"], through)).rowcount
        connection.execute("INSERT INTO notification_read_receipts VALUES (?,?,?,?,?)",
                           (*identity, request_sha, changed))
        if changed:
            audit(connection, user["id"], "notification.read_through", user["id"],
                  {"changed": changed, "request_id": request.state.request_id})
    return {"changed": changed}


class FailedDelivery(Strict):
    event_id: str
    event_type: str
    attempts: int
    last_error: str
    completed_at: str


@router.get("/notification-deliveries", response_model=list[FailedDelivery])
def failed_deliveries(user=Depends(inbox_actor)):
    require(user, "system.read")
    with db() as connection:
        rows = connection.execute("""SELECT o.event_id,e.event_type,o.attempts,o.last_error,o.completed_at
            FROM notification_outbox o JOIN domain_events e ON e.id=o.event_id
            WHERE e.site=? AND o.status='dead' ORDER BY o.completed_at DESC,o.event_id LIMIT 50""",
            (user["site"],)).fetchall()
    return [dict(row) for row in rows]


@router.post("/notification-deliveries/{event_id}/retry", response_model=ReadResult)
def retry_delivery(event_id: str, request: Request, user=Depends(inbox_actor)):
    require(user, "system.read")
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        event = connection.execute("SELECT 1 FROM domain_events WHERE id=? AND site=?",
                                   (event_id, user["site"])).fetchone()
        if not event:
            fail(404, "NOT_FOUND", "ไม่พบรายการส่งแจ้งเตือน")
        changed = connection.execute("""UPDATE notification_outbox SET status='pending', attempts=0,
            next_attempt_at=?, completed_at=NULL WHERE event_id=? AND status='dead'""",
            (time.time(), event_id)).rowcount
        if changed:
            audit(connection, user["id"], "notification.delivery_requeued", event_id,
                  {"changed": changed, "request_id": request.state.request_id})
    return {"changed": changed}
