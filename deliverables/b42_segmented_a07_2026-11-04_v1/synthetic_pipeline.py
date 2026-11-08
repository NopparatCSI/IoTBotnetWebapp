"""Local transactional synthetic feature ledger. No capture, model, training or API."""
import json,sqlite3
from fractions import Fraction
from common_contract import *
from common42 import Engine,Event

class Crash(Exception):pass
def unavailable(event,reason):
    return dict(emission_seq=event.emission_seq,raw_ordinal=event.raw_ordinal,time=str(event.timestamp),status='unavailable',reason=reason,warmup=True,ml_availability='UNAVAILABLE_FAULT',vector=None)
class SyntheticLedger:
    def __init__(self,path,epoch,*,role=ROLE,**limits):
        need(role==ROLE,'ROLE_DENIED');need(epoch_ok(epoch),'EPOCH_ERROR')
        self.epoch=tuple(epoch);self.limits=limits
        self.db=sqlite3.connect(path);self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS records(raw INTEGER PRIMARY KEY,seq INTEGER UNIQUE,event TEXT NOT NULL,fingerprint TEXT NOT NULL,result TEXT NOT NULL,label INTEGER)')
        expected=dict(role=role,epoch=list(epoch),limits=limits,code=bindings())
        row=self.db.execute("SELECT value FROM meta WHERE key='bindings'").fetchone()
        if row:need(json.loads(row[0])==expected,'BINDING_ERROR')
        else:self.db.execute('INSERT INTO meta VALUES(?,?)',('bindings',canonical(expected).decode()));self.db.commit()
        self.rebuild()
    def rebuild(self):
        self.engine=Engine(self.epoch,**self.limits);self.terminal=None;self.last_seq=0
        for raw,seq,ev,fp,saved,label in self.db.execute('SELECT raw,seq,event,fingerprint,result,label FROM records ORDER BY seq'):
            event=Event.decode(json.loads(ev));need(event.raw_ordinal==raw and event.emission_seq==seq and event.fingerprint()==fp,'CHECKPOINT_STATE_ERROR')
            need(seq==self.last_seq+1,'CHECKPOINT_STATE_ERROR')
            if self.terminal:result=unavailable(event,'EPOCH_FAULTED')
            else:
                try:result=self.engine.process(event).serial()
                except Fault as e:self.terminal=e.code;result=unavailable(event,e.code)
            need(json.loads(saved)==result,'CHECKPOINT_STATE_ERROR')
            self.last_seq=seq
        terminal=self.db.execute("SELECT value FROM meta WHERE key='terminal'").fetchone()
        need((terminal[0] if terminal else None)==self.terminal,'CHECKPOINT_STATE_ERROR')
    def submit(self,event,*,label=None,crash=None):
        need(isinstance(event,Event) and event.epoch==self.epoch,'EPOCH_ERROR')
        need(type(event.timestamp)is Fraction and event==Event.decode(event.serial()),'EVENT_SCHEMA_ERROR','canonical immutable Event only')
        need(label is None or type(label)is int and label in (0,1),'LABEL_SCHEMA_ERROR')
        fp=event.fingerprint();old=self.db.execute('SELECT fingerprint,result,label FROM records WHERE raw=?',(event.raw_ordinal,)).fetchone()
        if old:
            need(old[0]==fp,'RECORD_CONFLICT');need(old[2]==label,'LABEL_CONFLICT');return json.loads(old[1])
        need(event.emission_seq==self.last_seq+1,'ORDINAL_GAP')
        try:
            self.db.execute('BEGIN IMMEDIATE')
            if self.terminal:result=unavailable(event,'EPOCH_FAULTED')
            else:
                try:result=self.engine.process(event).serial()
                except Fault as e:
                    self.terminal=e.code;result=unavailable(event,e.code);self.db.execute('INSERT INTO meta VALUES(?,?)',('terminal',e.code))
            if crash=='after_process_before_commit':raise Crash(crash)
            self.db.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',(event.raw_ordinal,event.emission_seq,canonical(event.serial()).decode(),fp,canonical(result).decode(),label))
            self.db.commit();self.last_seq=event.emission_seq
            if crash=='after_commit_before_ack':raise Crash(crash)
            return result
        except BaseException:
            if self.db.in_transaction:self.db.rollback()
            self.rebuild();raise
    def rows(self):return [dict(raw=raw,emission_seq=seq,result=json.loads(result),label=label) for raw,seq,result,label in self.db.execute('SELECT raw,seq,result,label FROM records ORDER BY seq')]
    def close(self):self.db.close()
