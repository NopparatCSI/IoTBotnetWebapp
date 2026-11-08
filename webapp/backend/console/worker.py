"""One immutable model run per pinned runtime process; fenced chunk commits."""
import hashlib
import json
import sys
from .store import APP, DATA, REGISTRY, REGISTRY_SHA, db, dump, now, uid, audit
from .inference import loader

def execute(run_id, token):
    with db() as c:
        run = c.execute('SELECT * FROM runs WHERE id=? AND claim=?', (run_id, token)).fetchone()
        if not run: return
        job = c.execute('SELECT a.*,d.rows,d.canonical_sha256 FROM analyses a JOIN datasets d ON d.id=a.dataset_id WHERE a.id=?', (run['analysis_id'],)).fetchone()
    snap = json.loads(run['snapshot'])
    if snap['registry_sha256'] != REGISTRY_SHA or snap['worker_sha256'] != hashlib.sha256((APP / 'backend/console/worker.py').read_bytes()).hexdigest() or snap['inference_sha256'] != hashlib.sha256((APP / 'backend/console/inference.py').read_bytes()).hexdigest():
        raise RuntimeError('SERVING_RELEASE_CHANGED: cannot resume against different code')
    raw = (DATA / 'datasets' / (job['dataset_id'] + '.json')).read_bytes()
    if hashlib.sha256(raw).hexdigest() != job['canonical_sha256']:
        raise RuntimeError('DATASET_INTEGRITY_ERROR')
    rows = json.loads(raw)
    predict = loader(REGISTRY, snap, DATA / 'sessions' / (run_id+'.sqlite'), run_id)
    for offset in range(0, len(rows), 100):
        with db() as c:
            current = c.execute('SELECT r.*,a.cancel FROM runs r JOIN analyses a ON a.id=r.analysis_id WHERE r.id=?', (run_id,)).fetchone()
            if current['claim'] != token: return
            if current['cancel']:
                c.execute("UPDATE runs SET status='cancelled',claim=NULL,updated_at=? WHERE id=? AND claim=?", (now(),run_id,token))
                c.execute("UPDATE attempts SET status='cancelled',ended_at=? WHERE id=?", (now(),token))
                return
            c.execute('UPDATE runs SET updated_at=? WHERE id=? AND claim=?', (now(),run_id,token))
            count = c.execute('SELECT COUNT(*) FROM predictions WHERE run_id=? AND row_index BETWEEN ? AND ?', (run_id,offset+1,min(offset+100,len(rows)))).fetchone()[0]
        if count == len(rows[offset:offset+100]): continue
        result = predict(rows[offset:offset+100], offset)
        if len(result) != len(rows[offset:offset+100]) or [r['row_id'] for r in result] != [str(i) for i in range(offset+1, offset+len(result)+1)]:
            raise RuntimeError('ROW_IDENTITY_MISMATCH')
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            current = c.execute('SELECT claim FROM runs WHERE id=?', (run_id,)).fetchone()
            if current['claim'] != token: return
            for index, p in enumerate(result, offset+1):
                if p['is_alert'] != (p['attack_score'] >= snap['threshold']) or p['threshold'].hex() != snap['threshold_hex']:
                    raise RuntimeError('DECISION_CONTRACT_MISMATCH')
                p.update(bundle_id=snap['id'], model_sha256=snap['model_sha256'])
                c.execute('INSERT OR IGNORE INTO predictions VALUES(?,?,?)', (run_id,index,dump(p)))
                if snap['id'] == job['primary_bundle'] and p['is_alert']:
                    c.execute("INSERT OR IGNORE INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES(?,?,?,'open',?)", (uid(),job['id'],index,now()))
            c.execute('UPDATE runs SET completed_rows=(SELECT COUNT(*) FROM predictions WHERE run_id=?),updated_at=? WHERE id=? AND claim=?', (run_id,now(),run_id,token))
    with db() as c:
        changed=c.execute("UPDATE runs SET status='completed',claim=NULL,error=NULL,updated_at=? WHERE id=? AND claim=?", (now(),run_id,token)).rowcount
        if not changed: return
        c.execute("UPDATE attempts SET status='completed',ended_at=? WHERE id=?", (now(),token))
        audit(c,job['owner'],'run.completed',run_id,{'attempt':run['attempt']})

if __name__ == '__main__':
    run_id, token = sys.argv[1:3]
    try:
        execute(run_id, token)
    except Exception as exc:
        message = type(exc).__name__ + ': ' + str(exc)[:1000]
        with db() as c:
            c.execute("UPDATE runs SET status='failed',claim=NULL,error=?,updated_at=? WHERE id=? AND claim=?", (message,now(),run_id,token))
            c.execute("UPDATE attempts SET status='failed',ended_at=?,error=? WHERE id=?", (now(),message,token))
        print(message, file=sys.stderr)
        sys.exit(1)
