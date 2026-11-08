"""SQLite transactional engineering session; ACK only after trace/outbox commit."""
from pathlib import Path
import hashlib,json,sqlite3
from reorderer import Reorderer,Packet,Config,Fault,canonical
class Crash(Exception):pass
class Session:
    def __init__(self,path,config=Config()):
        self.path=Path(path);self.cfg=config;self.db=sqlite3.connect(self.path)
        self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE IF NOT EXISTS trace(n INTEGER PRIMARY KEY,event TEXT NOT NULL);CREATE TABLE IF NOT EXISTS outbox(seq INTEGER PRIMARY KEY,row TEXT NOT NULL);CREATE TABLE IF NOT EXISTS receipt(raw INTEGER PRIMARY KEY,fp TEXT,value TEXT);CREATE TABLE IF NOT EXISTS features(seq INTEGER PRIMARY KEY,value TEXT NOT NULL);')
        binding=canonical(config.serial());old=self.db.execute("SELECT v FROM meta WHERE k='config'").fetchone()
        if old and old[0]!=binding:self.db.close();raise Fault('CHECKPOINT_BINDING_ERROR')
        self.db.execute("INSERT OR IGNORE INTO meta VALUES('config',?)",(binding,));self.db.commit();self.rebuild()
    def rebuild(self):
        self.engine=Reorderer(self.cfg);rows=[]
        terminal=self.db.execute("SELECT v FROM meta WHERE k='terminal_fault'").fetchone()
        fault_cursor=json.loads(terminal[0])['trace_cursor'] if terminal else None
        for cursor,value in self.db.execute('SELECT n,event FROM trace ORDER BY n'):
            if fault_cursor is not None and cursor>fault_cursor:continue
            e=json.loads(value)
            if self.engine.state=='FAULTED':continue
            try:rows.extend(self.engine.apply(e))
            except Fault:pass
        actual=[json.loads(x[0]) for x in self.db.execute('SELECT row FROM outbox ORDER BY seq')]
        if rows!=actual:raise Fault('OUTBOX_RECOVERY_MISMATCH')
        if self.db.execute("SELECT 1 FROM meta WHERE k='terminal_fault'").fetchone():self.engine.state='FAULTED'
    def submit(self,event,crash_at=None):
        raw=event.get('packet',{}).get('raw');fp=None
        if raw is not None:
            fp=Packet.parse(event['packet']).fingerprint();old=self.db.execute('SELECT fp,value FROM receipt WHERE raw=?',(raw,)).fetchone()
            if old and old[0]==fp:return json.loads(old[1])
        encoded=canonical(event);bytes_used=self.db.execute('SELECT COALESCE(SUM(LENGTH(CAST(event AS BLOB))),0) FROM trace').fetchone()[0]
        if bytes_used+len(encoded.encode())>self.cfg.spool_bytes:
            cursor=self.db.execute('SELECT COALESCE(MAX(n),0) FROM trace').fetchone()[0]
            existing=self.db.execute("SELECT 1 FROM meta WHERE k='terminal_fault'").fetchone()
            if not existing:self.db.execute("INSERT INTO meta VALUES('terminal_fault',?)",(canonical(dict(code='SPOOL_LIMIT',raw=raw,no_capture_ack=True,trace_cursor=cursor)),))
            self.db.commit()
            self.engine.state='FAULTED';raise Fault('SPOOL_LIMIT')
        try:
            self.db.execute('BEGIN IMMEDIATE')
            if crash_at=='before_WAL':raise Crash('before_WAL')
            self.db.execute('INSERT INTO trace(event) VALUES(?)',(encoded,))
            if self.engine.state=='FAULTED':rows=[];code='SPOOLED_FAULTED'
            else:
                try:rows=self.engine.apply(event);code=None
                except Fault as error:rows=[];code=error.code
            if crash_at=='before_outbox':raise Crash('before_outbox')
            for row in rows:self.db.execute('INSERT INTO outbox VALUES(?,?)',(row['emission_seq'],canonical(row)))
            receipt=dict(status='ACCEPTED' if code is None else 'UNSCORED_DATA_OR_SYSTEM_FAULT',raw=raw,code=code,durable=True)
            if raw is not None:self.db.execute('INSERT OR IGNORE INTO receipt VALUES(?,?,?)',(raw,fp,canonical(receipt)))
            if crash_at=='before_commit':raise Crash('before_commit')
            self.db.commit()
            if crash_at=='after_commit_before_ACK':raise Crash('after_commit_before_ACK')
            return receipt
        except Exception:
            self.db.rollback();self.rebuild();raise
    def outputs(self):return [json.loads(x[0]) for x in self.db.execute('SELECT row FROM outbox ORDER BY seq')]
    def checkpoint(self,path):
        document=dict(config=self.cfg.serial(),trace=[json.loads(v[0]) for v in self.db.execute('SELECT event FROM trace ORDER BY n')],
            outbox=self.outputs(),summary=self.engine.summary())
        with Path(path).open('x',encoding='utf-8') as f:json.dump(document,f,sort_keys=True)
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    @classmethod
    def restore(cls,path,checkpoint,expected_sha,config):
        if hashlib.sha256(Path(checkpoint).read_bytes()).hexdigest()!=expected_sha:raise Fault('CHECKPOINT_SHA_ERROR')
        d=json.loads(Path(checkpoint).read_text());
        if d['config']!=config.serial():raise Fault('CHECKPOINT_BINDING_ERROR')
        session=cls(path,config)
        for e in d['trace']:session.submit(e)
        if session.outputs()!=d['outbox'] or session.engine.summary()!=d['summary']:raise Fault('CHECKPOINT_STATE_ERROR')
        return session
    def close(self):self.db.close()

class FeatureConsumer:
    def __init__(self,session,schema,schema_sha):
        from extractor import Extractor,Event
        self.session=session;self.schema=schema;self.schema_sha=schema_sha;self.rebuild()
    def rebuild(self):
        from extractor import Extractor,Event
        self.engine=Extractor(('ordered_engineering',self.session.cfg.capture,self.session.cfg.scope),self.schema,self.schema_sha)
        committed=dict(self.session.db.execute('SELECT seq,value FROM features'))
        for row in self.session.outputs():
            seq=row['emission_seq']
            if seq not in committed:break
            result=self.engine.process(Event.make(seq,row['time'],row['packet_sha'],dict(row['metadata']))).serial()
            if canonical(result)!=committed[seq]:raise Fault('FEATURE_RECOVERY_MISMATCH')
    def consume(self,crash_at=None):
        from extractor import Event
        db=self.session.db
        for row in self.session.outputs():
            seq=row['emission_seq']
            if db.execute('SELECT 1 FROM features WHERE seq=?',(seq,)).fetchone():continue
            try:
                result=self.engine.process(Event.make(seq,row['time'],row['packet_sha'],dict(row['metadata']))).serial()
                if crash_at=='after_feature_process':raise Crash(crash_at)
                db.execute('INSERT INTO features VALUES(?,?)',(seq,canonical(result)))
                if crash_at=='before_feature_commit':raise Crash(crash_at)
                db.commit()
                if crash_at=='after_feature_commit_before_ACK':raise Crash(crash_at)
            except Exception:db.rollback();self.rebuild();raise
        return [json.loads(v[0]) for v in db.execute('SELECT value FROM features ORDER BY seq')]
