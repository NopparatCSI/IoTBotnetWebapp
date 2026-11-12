"""Provision, manage and revoke local accounts without exposing secrets in audit."""
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from .access import ABSOLUTE_SECONDS, DELEGATABLE, actor, fail, permit, public_user, token_hash
from .store import audit, db, dump, now, uid

router = APIRouter()
manage = permit('user.manage')
Role = Literal['viewer', 'analyst', 'admin', 'ml_maintainer']
TEMPORARY_SECONDS = 24 * 3600


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Credentials(Strict):
    username: str = Field(min_length=3, max_length=80, pattern=r'^[A-Za-z0-9_.@-]+$')
    password: str = Field(min_length=10, max_length=128)


class UserCreate(Credentials):
    role: Role = 'analyst'
    site: str = Field(default='local-site', min_length=1, max_length=80, pattern=r'^[A-Za-z0-9_.-]+$')


class AccountChange(Strict):
    expected_revision: int = Field(ge=0)
    role: Role
    disabled: bool
    permissions: list[Literal['review.assign', 'comparison.run']] = Field(default_factory=list, max_length=2)


class Reset(Strict):
    temporary_password: str = Field(min_length=10, max_length=128)


class PasswordChange(Strict):
    current_password: str = Field(min_length=10, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1, dklen=32)
    return salt + ':' + key.hex()


def verify_password(password, stored):
    return hmac.compare_digest(password_hash(password, stored.split(':')[0]), stored)


def clear_cookie(response):
    response.delete_cookie('sentinel_session', path='/', httponly=True, samesite='strict',
                           secure=os.environ.get('SENTINEL_SECURE_COOKIE') == '1')


@router.post('/auth/setup')
def setup(body: Credentials, request: Request):
    secret = os.environ.get('SENTINEL_BOOTSTRAP_TOKEN', '')
    supplied = request.headers.get('x-sentinel-bootstrap', '')
    if len(secret) < 32 or not hmac.compare_digest(secret.encode(), supplied.encode()):
        fail(404, 'NOT_FOUND', 'ไม่พบรายการ')
    return provision_first_admin(body)


def provision_first_admin(body):
    hashed = password_hash(body.password)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            fail(409, 'SETUP_COMPLETE', 'ตั้งค่าบัญชีแรกแล้ว กรุณาเข้าสู่ระบบ')
        identifier = uid()
        c.execute('INSERT INTO users(id,username,password,role,site,created_at) VALUES(?,?,?,?,?,?)',
                  (identifier, body.username, hashed, 'admin', 'local-site', now()))
        audit(c, identifier, 'account.bootstrap', identifier)
    return {'created': True}


@router.post('/auth/login')
def login(body: Credentials, response: Response):
    stamp = time.time()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        key = 'login-rate:' + body.username.lower()
        old = c.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        rate = json.loads(old['value']) if old else {'start': stamp, 'count': 0}
        if stamp - rate['start'] >= 60:
            rate = {'start': stamp, 'count': 0}
        if rate['count'] >= 8:
            fail(429, 'LOGIN_RATE_LIMIT', 'ลองเข้าสู่ระบบใหม่หลังจาก 1 นาที')
        rate['count'] += 1
        c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)', (key, dump(rate)))
        row = c.execute('SELECT * FROM users WHERE username=? AND disabled=0', (body.username,)).fetchone()
    if row is None:
        password_hash(body.password, '00' * 16)
    valid = row is not None and verify_password(body.password, row['password'])
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        fresh = c.execute('SELECT * FROM users WHERE id=? AND disabled=0', (row['id'],)).fetchone() if valid else None
        temporary_valid = fresh is not None and (not fresh['must_change'] or (fresh['temporary_expires'] or 0) > stamp)
        if temporary_valid and fresh['password'] == row['password'] and fresh['revision'] == row['revision']:
            token = secrets.token_urlsafe(40)
            c.execute('INSERT INTO sessions(token,user_id,expires,created_at,last_seen) VALUES(?,?,?,?,?)',
                      (token_hash(token), fresh['id'], stamp + ABSOLUTE_SECONDS, stamp, stamp))
            audit(c, fresh['id'], 'auth.login', fresh['id'])
            user = public_user(fresh, c)
        else:
            audit(c, None, 'auth.failed', 'local-login')
            token = None
    if token is None:
        fail(401, 'LOGIN_INVALID', 'ชื่อบัญชีหรือรหัสผ่านไม่ถูกต้อง หรือบัญชีถูกระงับ')
    response.set_cookie('sentinel_session', token, httponly=True, samesite='strict',
                        secure=os.environ.get('SENTINEL_SECURE_COOKIE') == '1', max_age=ABSOLUTE_SECONDS, path='/')
    return user


@router.get('/auth/me')
def me(user=Depends(actor)):
    return user


@router.post('/auth/logout')
def logout(request: Request, response: Response, user=Depends(actor)):
    with db() as c:
        c.execute('DELETE FROM sessions WHERE token=?', (token_hash(request.cookies['sentinel_session']),))
        audit(c, user['id'], 'auth.logout', user['id'])
    clear_cookie(response)
    return {'ok': True}


@router.post('/auth/logout-all')
def logout_all(response: Response, user=Depends(actor)):
    with db() as c:
        c.execute('UPDATE users SET revision=revision+1 WHERE id=?', (user['id'],))
        c.execute('DELETE FROM sessions WHERE user_id=?', (user['id'],))
        audit(c, user['id'], 'auth.logout_all', user['id'])
    clear_cookie(response)
    return {'ok': True}


@router.get('/auth/sessions')
def sessions(request: Request, user=Depends(actor)):
    current = token_hash(request.cookies['sentinel_session'])
    from .access import IDLE_SECONDS
    stamp = time.time()
    with db() as c:
        rows = c.execute('SELECT * FROM sessions WHERE user_id=? AND expires>? AND last_seen>? ORDER BY last_seen DESC',
                         (user['id'], stamp, stamp-IDLE_SECONDS))
        return {'items': [{'created_at': r['created_at'], 'last_seen': r['last_seen'],
                           'expires': r['expires'], 'current': r['token'] == current} for r in rows]}


@router.post('/auth/password')
def change_password(body: PasswordChange, response: Response, user=Depends(actor)):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT password FROM users WHERE id=? AND disabled=0', (user['id'],)).fetchone()
        if row is None or not verify_password(body.current_password, row['password']):
            fail(403, 'PASSWORD_INVALID', 'รหัสผ่านปัจจุบันไม่ถูกต้อง')
        if body.new_password == body.current_password:
            fail(422, 'PASSWORD_REUSED', 'กรุณาใช้รหัสผ่านใหม่')
        c.execute('UPDATE users SET password=?,must_change=0,temporary_expires=NULL,revision=revision+1 WHERE id=?',
                  (password_hash(body.new_password), user['id']))
        c.execute('DELETE FROM sessions WHERE user_id=?', (user['id'],))
        audit(c, user['id'], 'account.password_changed', user['id'])
    clear_cookie(response)
    return {'ok': True}


def account(c, identifier, user):
    row = c.execute('SELECT * FROM users WHERE id=? AND site=?', (identifier, user['site'])).fetchone()
    if row is None:
        fail(404, 'NOT_FOUND', 'ไม่พบรายการในขอบเขตสิทธิ์ของคุณ')
    return row


@router.get('/users')
def users(user=Depends(manage)):
    with db() as c:
        rows = c.execute('SELECT * FROM users WHERE site=? ORDER BY username', (user['site'],))
        return {'items': [public_user(r, c) | {'disabled': bool(r['disabled']), 'revision': r['revision']} for r in rows]}


@router.get('/review-assignees')
def assignees(user=Depends(permit('review.assign'))):
    with db() as c:
        rows = c.execute("SELECT id,username FROM users WHERE site=? AND disabled=0 AND must_change=0 AND role IN ('analyst','admin') ORDER BY username", (user['site'],))
        return {'items': [dict(r) for r in rows]}


@router.post('/users', status_code=201)
def create_user(body: UserCreate, user=Depends(manage)):
    if body.site != user['site']:
        fail(403, 'SITE_FORBIDDEN', 'จัดการได้เฉพาะ site ของบัญชีผู้ดูแล')
    identifier = uid()
    hashed = password_hash(body.password)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM users WHERE username=?', (body.username,)).fetchone():
            fail(409, 'USERNAME_EXISTS', 'มีชื่อบัญชีนี้แล้ว')
        c.execute('INSERT INTO users(id,username,password,role,site,created_at,must_change,temporary_expires) VALUES(?,?,?,?,?,?,1,?)',
                  (identifier, body.username, hashed, body.role, body.site, now(), time.time()+TEMPORARY_SECONDS))
        audit(c, user['id'], 'account.created', identifier, {'role': body.role})
    return {'id': identifier}


@router.patch('/users/{identifier}')
def update_account(identifier: str, body: AccountChange, user=Depends(manage)):
    if body.permissions and body.role != 'analyst':
        fail(422, 'PERMISSION_INVALID', 'สิทธิ์เพิ่มเติมชุดนี้ใช้กับ analyst เท่านั้น')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row = account(c, identifier, user)
        if row['revision'] != body.expected_revision:
            fail(409, 'REVISION_CONFLICT', 'บัญชีมีการเปลี่ยนแปลง กรุณาโหลดข้อมูลใหม่')
        if row['role'] == 'admin' and not row['disabled'] and (body.disabled or body.role != 'admin'):
            if not c.execute("SELECT 1 FROM users WHERE site=? AND role='admin' AND disabled=0 AND must_change=0 AND id<>?", (user['site'], identifier)).fetchone():
                fail(409, 'LAST_ADMIN', 'ต้องมีผู้ดูแลที่ใช้งานได้อย่างน้อยหนึ่งบัญชีใน site')
        permissions = sorted(set(body.permissions) & DELEGATABLE)
        c.execute('UPDATE users SET role=?,disabled=?,revision=revision+1 WHERE id=?', (body.role, int(body.disabled), identifier))
        c.execute('DELETE FROM account_permissions WHERE user_id=?', (identifier,))
        c.executemany('INSERT INTO account_permissions VALUES(?,?)', [(identifier, p) for p in permissions])
        c.execute('DELETE FROM sessions WHERE user_id=?', (identifier,))
        audit(c, user['id'], 'account.updated', identifier, {'role': body.role, 'disabled': body.disabled, 'permissions': permissions})
    return {'ok': True}


@router.post('/users/{identifier}/revoke-sessions')
def revoke_sessions(identifier: str, user=Depends(manage)):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        account(c, identifier, user)
        c.execute('UPDATE users SET revision=revision+1 WHERE id=?', (identifier,))
        c.execute('DELETE FROM sessions WHERE user_id=?', (identifier,))
        audit(c, user['id'], 'account.sessions_revoked', identifier)
    return {'ok': True}


@router.post('/users/{identifier}/reset-password')
def reset_password(identifier: str, body: Reset, user=Depends(manage)):
    if identifier == user['id']:
        fail(409,'USE_ACCOUNT_PASSWORD','เปลี่ยนรหัสผ่านของตนเองผ่านหน้าบัญชี')
    hashed = password_hash(body.temporary_password)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row = account(c, identifier, user)
        if verify_password(body.temporary_password,row['password']):
            fail(422,'PASSWORD_REUSED','กรุณาใช้รหัสผ่านชั่วคราวใหม่')
        c.execute('UPDATE users SET password=?,must_change=1,temporary_expires=?,revision=revision+1 WHERE id=?',
                  (hashed, time.time()+TEMPORARY_SECONDS, identifier))
        c.execute('DELETE FROM sessions WHERE user_id=?', (identifier,))
        audit(c, user['id'], 'account.password_reset', identifier)
    return {'ok': True}
