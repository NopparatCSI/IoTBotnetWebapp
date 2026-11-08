"""Ordered B42 events with disk receipts and bounded in-memory feature state.

Checkpoint is a prefix/feature-state hash anchor. Recovery replays the compressed
ledger, keeping the original kernel math unchanged. It is deliberately O(N), not
an online recovery-latency or unlimited-retention promise.
"""
import hashlib,json,sqlite3,struct,zlib
from itertools import islice
from fractions import Fraction
from pathlib import Path
from common_contract import ROLE,Fault,need,canonical,read,save,sha,bindings,authorize_role
from common42 import Engine,Event
MAX_PAYLOAD=16384
class Crash(Exception):pass
def pack(value):
    b=canonical(value);need(len(b)<=MAX_PAYLOAD,'PAYLOAD_LIMIT');return zlib.compress(b,6)
def unpack(blob):
    try:
        d=zlib.decompressobj();b=d.decompress(blob,MAX_PAYLOAD+1)
        need(len(b)<=MAX_PAYLOAD and d.eof and not d.unused_data and not d.unconsumed_tail,'LEDGER_PAYLOAD_ERROR')
        return json.loads(b)
    except (zlib.error,ValueError,UnicodeDecodeError):raise Fault('LEDGER_PAYLOAD_ERROR')
def fingerprint(event,context):return hashlib.sha256(canonical(dict(event=event.serial(),context=context))).hexdigest()
def chain_hash(previous,raw,seq,fp,blob,label):
    return hashlib.sha256(previous.encode('ascii')+struct.pack('>QQq',raw,seq,-1 if label is None else label)+fp.encode('ascii')+hashlib.sha256(blob).digest()).hexdigest()
def fault_result(e,reason):return dict(emission_seq=e.emission_seq,raw_ordinal=e.raw_ordinal,time=str(e.timestamp),status='unavailable',reason=reason,warmup=True,ml_availability='UNAVAILABLE_FAULT',vector=None)

class ContinuousLedger:
    def __init__(self,path,epoch,*,role=ROLE,grant=None,max_records=16000000,max_storage_bytes=805306368,batch_limit=512,checkpoint=None,**kernel_limits):
        self.grant_binding=authorize_role(role,epoch,grant)
        need(type(max_records)is int and 0<max_records<=16000000 and type(max_storage_bytes)is int and 65536<=max_storage_bytes<=805306368,'LIMIT_CONFIG_ERROR')
        need(type(batch_limit)is int and 0<batch_limit<=512 and 'max_cache' not in kernel_limits,'LIMIT_CONFIG_ERROR')
        self.path=Path(path);self.epoch=tuple(epoch);self.role=role;self.grant=grant;self.max_records=max_records;self.max_storage=max_storage_bytes;self.batch_limit=batch_limit
        self.kernel_limits=dict(kernel_limits,max_cache=1);self.anchor=checkpoint;self.peak_kernel_receipts=0
        self.binding=dict(version='continuous_b42_v1',epoch=list(epoch),role=role,grant=self.grant_binding,code=bindings(),max_records=max_records,max_storage_bytes=max_storage_bytes,batch_limit=batch_limit,kernel_limits=self.kernel_limits)
        self.db=sqlite3.connect(self.path,timeout=1.0)
        try:
            self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL');self.db.execute('PRAGMA wal_autocheckpoint=1000')
            self.db.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            self.db.execute('CREATE TABLE IF NOT EXISTS records(raw INTEGER PRIMARY KEY,seq INTEGER UNIQUE NOT NULL,fingerprint TEXT NOT NULL,payload BLOB NOT NULL,label INTEGER,chain TEXT NOT NULL)')
            old=self.db.execute("SELECT value FROM meta WHERE key='binding'").fetchone()
            if old:need(json.loads(old[0])==self.binding,'BINDING_ERROR')
            else:
                for k,v in [('binding',canonical(self.binding).decode()),('last_seq','0'),('chain','0'*64),('terminal','')]:self.db.execute('INSERT INTO meta VALUES(?,?)',(k,v))
                self.db.commit()
            page=self.db.execute('PRAGMA page_size').fetchone()[0];self.db.execute('PRAGMA max_page_count='+str(max_storage_bytes//page))
            self.recover()
        except BaseException:self.db.close();raise
    def state_hash(self):
        need(not self.kernel.seen,'MEMORY_RECEIPT_INVARIANT');return hashlib.sha256(canonical(self.kernel.snapshot())).hexdigest()
    def _process(self,e):
        if self.terminal:return fault_result(e,'EPOCH_FAULTED')
        try:return self.kernel.process(e).serial()
        except Fault as f:
            if f.code not in ('RESOURCE_LIMIT','NUMERIC_LIMIT','NUMERIC_ERROR'):raise
            self.terminal=f.code;return fault_result(e,f.code)
        finally:
            self.peak_kernel_receipts=max(self.peak_kernel_receipts,len(self.kernel.seen));self.kernel.seen.clear()
    def _anchor_check(self,value):
        need(value['last_seq']==self.last_seq and value['chain']==self.chain and value['state_sha256']==self.state_hash() and value['terminal']==self.terminal,'CHECKPOINT_STATE_ERROR')
    def recover(self):
        self.kernel=Engine(self.epoch,role=self.role,grant=self.grant,**self.kernel_limits);self.last_seq=0;self.last_time=None;self.chain='0'*64;self.terminal=None
        anchor=None;anchor_checked=False
        if self.anchor:
            p,h=self.anchor;need(sha(p)==h,'HASH_MISMATCH');anchor=read(p);need(anchor['binding']==self.binding,'BINDING_ERROR')
            if anchor['last_seq']==0:self._anchor_check(anchor);anchor_checked=True
        for raw,seq,fp,blob,label,saved_chain in self.db.execute('SELECT raw,seq,fingerprint,payload,label,chain FROM records ORDER BY seq'):
            need(seq==self.last_seq+1,'LEDGER_SEQUENCE_ERROR');v=unpack(blob);need(set(v)=={'event','result','context'},'LEDGER_PAYLOAD_ERROR');e=Event.decode(v['event'])
            need(e.raw_ordinal==raw and e.emission_seq==seq and e.epoch==self.epoch and fingerprint(e,v['context'])==fp,'LEDGER_IDENTITY_ERROR')
            need(self.last_time is None or e.timestamp>=self.last_time,'TIME_ERROR');need(label is None or type(label)is int and label in (0,1),'LABEL_SCHEMA_ERROR')
            expected=chain_hash(self.chain,raw,seq,fp,blob,label);need(expected==saved_chain,'LEDGER_CHAIN_ERROR')
            need(self._process(e)==v['result'],'LEDGER_RESULT_ERROR');self.last_seq=seq;self.last_time=e.timestamp;self.chain=expected
            if anchor and seq==anchor['last_seq']:self._anchor_check(anchor);anchor_checked=True
        need(anchor is None or anchor_checked,'CHECKPOINT_PREFIX_MISSING')
        meta=dict(self.db.execute('SELECT key,value FROM meta'));need(int(meta['last_seq'])==self.last_seq and meta['chain']==self.chain and meta['terminal']==(self.terminal or ''),'LEDGER_META_ERROR')
    def submit(self,event,*,label=None,context=None,crash=None):return self.submit_many([(event,label,context)],crash=crash)[0]
    def submit_many(self,items,*,crash=None):
        items=list(islice(iter(items),self.batch_limit+1));need(0<len(items)<=self.batch_limit,'BATCH_LIMIT')
        for e,label,context in items:
            need(isinstance(e,Event) and type(e.timestamp)is Fraction and e==Event.decode(e.serial()),'EVENT_SCHEMA_ERROR')
            need(e.epoch==self.epoch,'EPOCH_ERROR');need(label is None or type(label)is int and label in (0,1),'LABEL_SCHEMA_ERROR')
            need(context is None or type(context)is dict,'CONTEXT_SCHEMA_ERROR');need(len(canonical(dict(event=e.serial(),context=context)))<=MAX_PAYLOAD-2048,'PAYLOAD_LIMIT')
            if self.grant is not None:self.grant.check_event(e.raw_ordinal,e.emission_seq)
        results=[]
        try:
            self.db.execute('BEGIN IMMEDIATE')
            need(int(self.db.execute("SELECT value FROM meta WHERE key='last_seq'").fetchone()[0])==self.last_seq,'STALE_WRITER')
            for e,label,context in items:
                fp=fingerprint(e,context);old=self.db.execute('SELECT fingerprint,payload,label FROM records WHERE raw=?',(e.raw_ordinal,)).fetchone()
                if old:
                    need(old[0]==fp,'RECORD_CONFLICT');need(old[2]==label,'LABEL_CONFLICT');results.append(unpack(old[1])['result']);continue
                need(e.emission_seq==self.last_seq+1,'ORDINAL_GAP');need(e.emission_seq<=self.max_records,'RECORD_LIMIT')
                need(self.last_time is None or e.timestamp>=self.last_time,'TIME_ERROR')
                result=self._process(e);blob=pack(dict(event=e.serial(),result=result,context=context));ch=chain_hash(self.chain,e.raw_ordinal,e.emission_seq,fp,blob,label)
                self.db.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',(e.raw_ordinal,e.emission_seq,fp,blob,label,ch));self.last_seq=e.emission_seq;self.last_time=e.timestamp;self.chain=ch;results.append(result)
            for k,v in [('last_seq',str(self.last_seq)),('chain',self.chain),('terminal',self.terminal or '')]:self.db.execute('UPDATE meta SET value=? WHERE key=?',(v,k))
            if crash=='after_process_before_commit':raise Crash(crash)
            self.db.commit()
            if crash=='after_commit_before_ack':raise Crash(crash)
            return results
        except BaseException as error:
            if self.db.in_transaction:self.db.rollback()
            self.recover()
            if isinstance(error,sqlite3.Error) and getattr(error,'sqlite_errorcode',None)==sqlite3.SQLITE_FULL:raise Fault('STORAGE_LIMIT') from error
            raise
    def checkpoint(self,path,*,byte_limit=1048576):
        need(bindings()==self.binding['code'],'HASH_MISMATCH')
        need(int(self.db.execute("SELECT value FROM meta WHERE key='last_seq'").fetchone()[0])==self.last_seq,'STALE_WRITER')
        v=dict(binding=self.binding,last_seq=self.last_seq,chain=self.chain,terminal=self.terminal,state_sha256=self.state_hash(),
            first_admitted_time=None if self.kernel.first_time is None else str(self.kernel.first_time),checkpoint_kind='PREFIX_HASH_ANCHOR_RECOVERY_REPLAYS_LEDGER')
        b=canonical(v)+b'\n';need(len(b)<=byte_limit,'OUTPUT_LIMIT');save(path,v);h=sha(path);self.anchor=(str(path),h);return h
    def iter_rows(self):
        for raw,seq,blob,label in self.db.execute('SELECT raw,seq,payload,label FROM records ORDER BY seq'):
            v=unpack(blob);yield dict(raw=raw,emission_seq=seq,label=label,**v)
    def summary(self):return dict(committed_rows=self.last_seq,terminal=self.terminal,in_memory_receipts=len(self.kernel.seen),peak_kernel_receipts=self.peak_kernel_receipts,
        active_events=len(self.kernel.active),context_keys=len(self.kernel.sources)+len(self.kernel.conversations),ledger_rows=self.db.execute('SELECT COUNT(*) FROM records').fetchone()[0],
        sqlite_page_bytes=self.db.execute('PRAGMA page_count').fetchone()[0]*self.db.execute('PRAGMA page_size').fetchone()[0],state_sha256=self.state_hash(),chain=self.chain,model_connected=False)
    def close(self):self.db.close()
