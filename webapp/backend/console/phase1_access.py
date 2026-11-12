"""Authorization and mutation receipts shared by Phase 1 modules."""

from .access import REVIEW_READ_SCOPE, fail, review_scope_params
from .store import digest


def source_ids(connection, case_id):
    return [row[0] for row in connection.execute("""SELECT DISTINCT t.analysis_id
        FROM case_tasks ct JOIN tasks t ON t.id=ct.task_id WHERE ct.case_id=? ORDER BY t.analysis_id""", (case_id,))]


def tasks_readable(connection, task_ids, user):
    if not task_ids:
        return True
    placeholders = ",".join("?" for _ in task_ids)
    count = connection.execute(f"""SELECT COUNT(*) FROM tasks t JOIN analyses a ON a.id=t.analysis_id
        WHERE t.id IN ({placeholders}) AND """ + REVIEW_READ_SCOPE,
        (*task_ids, *review_scope_params(user))).fetchone()[0]
    return count == len(task_ids)


def manifest_tasks(connection, case_id):
    return [row[0] for row in connection.execute("SELECT DISTINCT task_id FROM case_tasks WHERE case_id=?", (case_id,))]


def can_read_case(connection, case, user):
    if case is None or case["site"] != user["site"]:
        return False
    eligible = (user["role"] == "admin" or user["id"] in (case["creator_id"], case["assignee_id"])
                or connection.execute("""SELECT 1 FROM case_members
                    WHERE case_id=? AND user_id=? AND revoked_at IS NULL""", (case["id"], user["id"])).fetchone())
    return bool(eligible) and tasks_readable(connection, manifest_tasks(connection, case["id"]), user)


def get_case(connection, identifier, user):
    case = connection.execute("SELECT * FROM cases WHERE id=? AND site=?", (identifier, user["site"])).fetchone()
    if not can_read_case(connection, case, user):
        fail(404, "NOT_FOUND", "ไม่พบเคสในขอบเขตสิทธิ์ของคุณ")
    return dict(case)


def receipt(connection, user, operation, key, body):
    identity = (user["site"], user["id"], operation, key)
    request_hash = digest(body)
    existing = connection.execute("""SELECT request_hash,result_id FROM phase1_receipts
        WHERE site=? AND actor_id=? AND operation=? AND request_key=?""", identity).fetchone()
    if existing and existing["request_hash"] != request_hash:
        fail(409, "IDEMPOTENCY_CONFLICT", "รหัสคำขอนี้ถูกใช้กับข้อมูลอื่นแล้ว")
    return existing["result_id"] if existing else None, (*identity, request_hash)


def save_receipt(connection, fields, result_id):
    connection.execute("INSERT INTO phase1_receipts VALUES (?,?,?,?,?,?)", (*fields, result_id))
