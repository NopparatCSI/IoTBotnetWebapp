"""Durable single-host SQLite queue. Redis/PG multi-host deployment is a later gate."""
import os
import subprocess
import threading
from datetime import datetime, timedelta, timezone
from .store import APP, DATA, db, now, uid, audit
from ..common import RF_PYTHON

stop = threading.Event()
thread = None
def tick():
    expiry = (datetime.now(timezone.utc)-timedelta(seconds=180)).isoformat()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        for r in c.execute("SELECT id,claim FROM runs WHERE status='running' AND updated_at<?", (expiry,)).fetchall():
            c.execute("UPDATE attempts SET status='interrupted',ended_at=?,error='lease expired' WHERE id=?", (now(),r['claim']))
            c.execute("UPDATE runs SET status='queued',claim=NULL,updated_at=? WHERE id=?", (now(),r['id']))
            audit(c,None,'run.recovered',r['id'])
        r = c.execute("SELECT r.* FROM runs r JOIN analyses a ON a.id=r.analysis_id WHERE r.status='queued' AND a.cancel=0 ORDER BY a.created_at, CASE WHEN r.family='RF36' THEN 0 ELSE 1 END LIMIT 1").fetchone()
        if not r: return
        token=uid()
        c.execute("UPDATE runs SET status='running',attempt=attempt+1,claim=?,updated_at=? WHERE id=? AND status='queued'", (token,now(),r['id']))
        c.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?)', (token,r['id'],r['attempt']+1,'running',now(),None,None))
        c.execute("UPDATE analyses SET status='running',updated_at=? WHERE id=?", (now(),r['analysis_id']))
    try:
        with (DATA/'logs'/(token+'.log')).open('wb') as log:
            p = subprocess.Popen([str(RF_PYTHON),'-B','-m','backend.console.worker',r['id'],token], cwd=APP, env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONUTF8':'1'}, stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try: p.wait(timeout=600)
            except subprocess.TimeoutExpired:
                p.kill(); p.wait()
                raise RuntimeError('WORKER_TIMEOUT: งานเกิน 10 นาที')
        with db() as c:
            remaining = c.execute('SELECT status,claim FROM runs WHERE id=?', (r['id'],)).fetchone()
            if remaining['claim'] == token:
                raise RuntimeError('WORKER_EXITED: ประเมินไม่ได้ กรุณาตรวจ runtime แล้วลองใหม่')
    except Exception as exc:
        with db() as c:
            c.execute("UPDATE runs SET status='failed',claim=NULL,error=?,updated_at=? WHERE id=? AND claim=?", (str(exc)[:1000],now(),r['id'],token))
            c.execute("UPDATE attempts SET status='failed',ended_at=?,error=? WHERE id=? AND status='running'", (now(),str(exc)[:1000],token))
def loop():
    while not stop.is_set():
        try: tick()
        except Exception:
            import logging
            logging.exception('Local queue tick failed')
        stop.wait(1)
def start():
    global thread
    if os.environ.get('SENTINEL_CONSOLE_NO_QUEUE') == '1': return
    if thread and thread.is_alive(): return
    stop.clear()
    thread=threading.Thread(target=loop,name='it-console-queue',daemon=True)
    thread.start()
