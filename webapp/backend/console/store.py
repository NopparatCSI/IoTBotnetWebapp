from __future__ import annotations
import hashlib
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

APP = Path(__file__).resolve().parents[2]
ROOT = APP.parent
DATA = Path(os.environ.get('SENTINEL_CONSOLE_DATA', str(APP / '.localdata/it-console'))).resolve()
if not DATA.is_relative_to(APP):
    raise RuntimeError('IT console data must remain inside webapp/')
MANIFEST = APP / 'releases/it-console-v1/serving-registry.json'
REGISTRY = json.loads(MANIFEST.read_text('utf-8'))
REGISTRY_SHA = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
FEATURES = REGISTRY['schema']['feature_names']
CLASSES = REGISTRY['classes']
TERMINAL = {'completed', 'partial', 'failed', 'cancelled'}
def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return uuid4().hex
def dump(v): return json.dumps(v, ensure_ascii=False, separators=(',', ':'), sort_keys=True, allow_nan=False)
def digest(v): return hashlib.sha256(dump(v).encode()).hexdigest()
@contextmanager
def db():
    c = sqlite3.connect(DATA / 'console.sqlite', timeout=30)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('PRAGMA busy_timeout=30000')
    try:
        with c:
            yield c
    finally:
        c.close()
def initialize():
    for p in [DATA, DATA / 'datasets', DATA / 'logs', DATA / 'sessions']:
        p.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL, site TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS datasets(id TEXT PRIMARY KEY, owner TEXT REFERENCES users(id), site TEXT NOT NULL, name TEXT NOT NULL, sha256 TEXT NOT NULL, canonical_sha256 TEXT NOT NULL, source TEXT NOT NULL, rows INTEGER NOT NULL, bytes INTEGER NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS analyses(id TEXT PRIMARY KEY, dataset_id TEXT REFERENCES datasets(id), owner TEXT REFERENCES users(id), site TEXT NOT NULL, mode TEXT NOT NULL, status TEXT NOT NULL, primary_bundle TEXT NOT NULL, idempotency_key TEXT NOT NULL, request_sha TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, cancel INTEGER NOT NULL DEFAULT 0, UNIQUE(owner,idempotency_key));
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, analysis_id TEXT REFERENCES analyses(id), family TEXT NOT NULL, snapshot TEXT NOT NULL, status TEXT NOT NULL, attempt INTEGER NOT NULL DEFAULT 0, claim TEXT, error TEXT, completed_rows INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL, UNIQUE(analysis_id,family));
        CREATE TABLE IF NOT EXISTS attempts(id TEXT PRIMARY KEY, run_id TEXT REFERENCES runs(id), number INTEGER NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, ended_at TEXT, error TEXT);
        CREATE TABLE IF NOT EXISTS predictions(run_id TEXT REFERENCES runs(id), row_index INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(run_id,row_index));
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, analysis_id TEXT REFERENCES analyses(id), row_index INTEGER NOT NULL, state TEXT NOT NULL, disposition TEXT, assignee TEXT REFERENCES users(id), note TEXT NOT NULL DEFAULT '', revision INTEGER NOT NULL DEFAULT 0, due_at TEXT, updated_at TEXT NOT NULL, UNIQUE(analysis_id,row_index));
        CREATE TABLE IF NOT EXISTS task_events(id TEXT PRIMARY KEY, task_id TEXT REFERENCES tasks(id), revision INTEGER NOT NULL, actor TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(task_id,revision));
        CREATE TABLE IF NOT EXISTS analysis_readers(analysis_id TEXT REFERENCES analyses(id), user_id TEXT REFERENCES users(id), granted_by TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(analysis_id,user_id));
        CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY, actor TEXT, action TEXT NOT NULL, entity TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS account_permissions(user_id TEXT REFERENCES users(id), permission TEXT NOT NULL, PRIMARY KEY(user_id,permission));
        CREATE TABLE IF NOT EXISTS analysis_exporters(analysis_id TEXT REFERENCES analyses(id), user_id TEXT REFERENCES users(id), granted_by TEXT REFERENCES users(id), created_at TEXT NOT NULL, expires_at TEXT NOT NULL, reason TEXT NOT NULL, PRIMARY KEY(analysis_id,user_id));
        CREATE TABLE IF NOT EXISTS dataset_comparators(dataset_id TEXT REFERENCES datasets(id), user_id TEXT REFERENCES users(id), granted_by TEXT REFERENCES users(id), expires_at TEXT NOT NULL, reason TEXT NOT NULL, PRIMARY KEY(dataset_id,user_id));
        CREATE INDEX IF NOT EXISTS runs_status ON runs(status);
        CREATE INDEX IF NOT EXISTS analyses_owner ON analyses(owner,site,created_at);
        ''')
        c.execute('BEGIN IMMEDIATE')
        columns = {
            'users': [('must_change', 'INTEGER NOT NULL DEFAULT 0'), ('revision', 'INTEGER NOT NULL DEFAULT 0'), ('temporary_expires', 'REAL')],
            'sessions': [('created_at', 'REAL'), ('last_seen', 'REAL')],
            'audit': [('site', 'TEXT')],
            'analyses': [('profile_revision', 'INTEGER')],
        }
        for table, additions in columns.items():
            existing = {row['name'] for row in c.execute(f'PRAGMA table_info({table})')}
            for name, definition in additions:
                if name not in existing:
                    c.execute(f'ALTER TABLE {table} ADD COLUMN {name} {definition}')
                    if table == 'sessions' and name == 'last_seen':
                        c.execute('UPDATE sessions SET created_at=expires-28800,last_seen=? WHERE last_seen IS NULL', (time.time(),))
                    if table == 'audit' and name == 'site':
                        c.execute('UPDATE audit SET site=(SELECT site FROM users WHERE users.id=audit.actor) WHERE actor IS NOT NULL')
def audit(c, actor, action, entity, payload=None):
    c.execute('INSERT INTO audit(id,actor,action,entity,payload,created_at,site) VALUES(?,?,?,?,?,?,(SELECT site FROM users WHERE id=?))', (uid(), actor, action, entity, dump(payload or {}), now(), actor))
def bundle(identifier):
    return next((b.copy() for b in REGISTRY['bundles'] if b['id'] == identifier), None)
def snapshot(b):
    return dict(**b, registry_sha256=REGISTRY_SHA, schema_version=REGISTRY['schema']['version'], feature_schema_sha256=digest(REGISTRY['schema']), runtime=REGISTRY['runtime'], xgboost=REGISTRY['xgboost'], worker_sha256=hashlib.sha256((APP / 'backend/console/worker.py').read_bytes()).hexdigest(), inference_sha256=hashlib.sha256((APP / 'backend/console/inference.py').read_bytes()).hexdigest(), production_ready=False, ae_enabled=False)
initialize()
