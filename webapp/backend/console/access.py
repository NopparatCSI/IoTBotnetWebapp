"""Local account policy shared by API routes and the session gate."""
import hashlib
import time

from fastapi import Depends, HTTPException, Request

from .store import db

IDLE_SECONDS = 30 * 60
ABSOLUTE_SECONDS = 8 * 3600
ROLE_PERMISSIONS = {
    'viewer': set(),
    'analyst': {'analysis.create', 'review.update', 'report.export', 'case.create', 'case.update'},
    'ml_maintainer': {'comparison.run', 'model.detail.read'},
    'admin': {'analysis.create', 'review.update', 'review.assign', 'report.export',
              'comparison.run', 'model.detail.read', 'model.primary.change',
              'user.manage', 'audit.read', 'system.read', 'case.create', 'case.update'},
}
DELEGATABLE = {'review.assign', 'comparison.run'}

# a = analyses, t = tasks. A review assignment grants access only to that task.
REVIEW_READ_SCOPE = """a.site=? AND (
    a.owner=? OR ?='admin' OR t.assignee=? OR EXISTS(
        SELECT 1 FROM analysis_readers ar WHERE ar.analysis_id=a.id AND ar.user_id=?
    )
)"""


def review_scope_params(user):
    assignee = user['id'] if 'review.update' in user['permissions'] else None
    return (user['site'], user['id'], user['role'], assignee, user['id'])


def fail(status, code, message, fields=None):
    raise HTTPException(status, dict(code=code, message=message, field_errors=fields or [], retryable=status in {429, 503}))


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def public_user(row, c):
    permissions = set(ROLE_PERMISSIONS.get(row['role'], ()))
    if row['role'] == 'analyst':
        permissions.update(r['permission'] for r in c.execute(
            'SELECT permission FROM account_permissions WHERE user_id=?', (row['id'],)) if r['permission'] in DELEGATABLE)
    if row['must_change']:
        permissions.clear()
    return {k: row[k] for k in ('id', 'username', 'role', 'site')} | {
        'permissions': sorted(permissions), 'must_change_password': bool(row['must_change']),
    }


def session_user(request):
    token = request.cookies.get('sentinel_session')
    if not token:
        return None
    stamp = time.time()
    with db() as c:
        row = c.execute('''SELECT u.*,s.last_seen FROM sessions s JOIN users u ON u.id=s.user_id
            WHERE s.token=? AND s.expires>? AND s.last_seen>? AND u.disabled=0
            AND (u.must_change=0 OR u.temporary_expires>?)''',
                        (token_hash(token), stamp, stamp - IDLE_SECONDS, stamp)).fetchone()
        if row is None:
            return None
        if request.headers.get('x-sentinel-passive') != '1' and stamp - row['last_seen'] >= 30:
            c.execute('UPDATE sessions SET last_seen=? WHERE token=?', (stamp, token_hash(token)))
        return public_user(row, c)


def actor(request: Request):
    user = request.state.user if hasattr(request.state, 'user') else session_user(request)
    if not user:
        fail(401, 'AUTH_REQUIRED', 'กรุณาเข้าสู่ระบบเพื่อเข้าถึงข้อมูลส่วนตัว')
    return user


def require(user, permission):
    if permission not in user['permissions']:
        fail(403, 'ROLE_FORBIDDEN', 'บัญชีนี้ไม่มีสิทธิ์ทำรายการ')


def permit(permission):
    def dependency(user=Depends(actor)):
        require(user, permission)
        return user
    return dependency
