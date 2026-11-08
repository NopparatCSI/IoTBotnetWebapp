"""SYNTHETIC-ONLY segmented durable ordered-event sink; no multi-DB transaction.

A batch commits in one part. Sealed parts are never opened for writing again.
Recovery is a streaming full-prefix rebuild, O(N); latest tail truncation needs
an external checkpoint/cursor. This is not a live packet ingress or power-loss SLA.
"""
import json,os,re,sqlite3,uuid
from fractions import Fraction
from itertools import islice
from pathlib import Path
from common_contract import ROLE,Fault,need,canonical,read,save,sha,bindings,epoch_ok,check_schema
from common42 import Engine,Event
from continuous42 import ContinuousLedger,Crash,pack,unpack,fingerprint,chain_hash,MAX_PAYLOAD
from ledger_lock import Lock,Busy

def hit(point,wanted):
    if point==wanted:raise Crash(point)
def ro(path):return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)

class SegmentedLedger(ContinuousLedger):
    def __init__(self,path,epoch,*,role=ROLE,grant=None,part_rows=100000,part_bytes=805306368,max_parts=128,max_total_bytes=1073741824,max_records=16000000,batch_limit=512,checkpoint=None,**kernel_limits):
        need(role==ROLE and grant is None,'ROLE_DENIED');need(epoch_ok(epoch),'EPOCH_ERROR');check_schema()
        need(type(part_rows)is int and 1<=part_rows<=1000000 and type(batch_limit)is int and 1<=batch_limit<=min(512,part_rows),'LIMIT_CONFIG_ERROR')
        need(type(part_bytes)is int and 65536<=part_bytes<=805306368 and type(max_parts)is int and 1<=max_parts<=128,'LIMIT_CONFIG_ERROR')
        need(type(max_total_bytes)is int and 262144<=max_total_bytes<=1073741824 and type(max_records)is int and 1<=max_records<=16000000 and 'max_cache'not in kernel_limits,'LIMIT_CONFIG_ERROR')
        Engine(epoch,**dict(kernel_limits,max_cache=1)) # validate limits before creating any file
        self.path=Path(path);self.epoch=tuple(epoch);self.role=role;self.grant=None;self.grant_binding=None
        self.part_rows=part_rows;self.part_bytes=part_bytes;self.max_parts=max_parts;self.max_total=max_total_bytes;self.max_records=max_records;self.batch_limit=batch_limit
        self.kernel_limits=dict(kernel_limits,max_cache=1);self.anchor=checkpoint;self.peak_kernel_receipts=0;self.db=None;self.closed=False;self.lock=None
        self.binding=dict(version='segmented_a07_synthetic_v1',epoch=list(epoch),role=role,code=bindings(),part_rows=part_rows,part_bytes=part_bytes,max_parts=max_parts,max_total_bytes=max_total_bytes,max_records=max_records,batch_limit=batch_limit,kernel_limits=self.kernel_limits)
        self.path.mkdir(exist_ok=True)
        try:
            try:self.lock=Lock(self.path/'writer.lock')
            except Busy as e:raise Fault('SINGLE_WRITER')from e
            self.recover()
        except BaseException:self.close();raise
    def used(self):return sum(p.stat().st_size for p in self.path.iterdir()if p.is_file())
    def _paths(self):
        paths=sorted(self.path.glob('part_*.sqlite'));need(len(paths)<=self.max_parts,'PART_LIMIT')
        need([p.name for p in paths]==[f'part_{i:05d}.sqlite'for i in range(len(paths))],'PART_SEQUENCE_ERROR');return paths
    def _open_active(self):
        if self.parts and not self.parts[-1]['sealed']:
            self.db=sqlite3.connect(self.parts[-1]['path']);self.db.execute('PRAGMA journal_mode=DELETE');self.db.execute('PRAGMA synchronous=FULL');self.db.execute('PRAGMA cache_size=-512')
            page=self.db.execute('PRAGMA page_size').fetchone()[0];self.db.execute('PRAGMA max_page_count='+str(self.part_bytes//page))
    def _lookup_old(self,raw,*,verify=True):
        for p in reversed(self.parts):
            if not p['rows']or not p['min_raw']<=raw<=p['max_raw']or self.db is not None and p is self.parts[-1]:continue
            if verify and p['sealed']:need(sha(p['path'])==p['file_sha'],'PART_HASH_ERROR')
            db=ro(p['path'])
            try:r=db.execute('SELECT fingerprint,payload,label FROM records WHERE raw=?',(raw,)).fetchone()
            finally:db.close()
            if r:return r
        return None
    def _lookup(self,raw):
        if self.db is not None:
            r=self.db.execute('SELECT fingerprint,payload,label FROM records WHERE raw=?',(raw,)).fetchone()
            if r:return r
        return self._lookup_old(raw)
    def recover(self):
        if self.db is not None:self.db.close();self.db=None
        self.kernel=Engine(self.epoch,**self.kernel_limits);self.last_seq=0;self.last_time=None;self.chain='0'*64;self.terminal=None;self.parts=[]
        anchor=None;checked=False
        if self.anchor:
            p,h=self.anchor;need(sha(p)==h,'HASH_MISMATCH');anchor=read(p);need(anchor['binding']==self.binding,'BINDING_ERROR')
            if anchor['last_seq']==0:self._anchor_check(anchor);checked=True
        paths=self._paths()
        # A killed writer may have spilled uncommitted pages. Resolve a hot
        # rollback journal before any immutable read; older sealed parts stay RO.
        if paths:
            check=sqlite3.connect(paths[-1])
            try:check.execute('SELECT COUNT(*) FROM meta').fetchone()
            finally:check.close()
        previous_sha='0'*64
        for index,path in enumerate(paths):
            db=ro(path)
            try:
                meta=dict(db.execute('SELECT key,value FROM meta'));need(json.loads(meta['binding'])==self.binding,'BINDING_ERROR')
                need(int(meta['index'])==index and int(meta['previous_seq'])==self.last_seq and meta['previous_chain']==self.chain and meta['previous_file_sha']==previous_sha,'PART_LINK_ERROR')
                need(not self.parts or self.parts[-1]['sealed'],'PART_SEAL_ERROR')
                count=0;lo=None;hi=None
                for raw,seq,fp,blob,label,ch in db.execute('SELECT raw,seq,fingerprint,payload,label,chain FROM records ORDER BY seq'):
                    need(seq==self.last_seq+1,'LEDGER_SEQUENCE_ERROR');need(self._lookup_old(raw,verify=False)is None,'DUPLICATE_RAW')
                    value=unpack(blob);need(set(value)=={'event','result','context'},'LEDGER_PAYLOAD_ERROR');e=Event.decode(value['event'])
                    need(e.raw_ordinal==raw and e.emission_seq==seq and e.epoch==self.epoch and fingerprint(e,value['context'])==fp,'LEDGER_IDENTITY_ERROR')
                    need(label is None or type(label)is int and label in (0,1),'LABEL_SCHEMA_ERROR');need(self.last_time is None or e.timestamp>=self.last_time,'TIME_ERROR')
                    want=chain_hash(self.chain,raw,seq,fp,blob,label);need(want==ch,'LEDGER_CHAIN_ERROR');need(self._process(e)==value['result'],'LEDGER_RESULT_ERROR')
                    self.last_seq=seq;self.last_time=e.timestamp;self.chain=ch;count+=1;lo=raw if lo is None else min(lo,raw);hi=raw if hi is None else max(hi,raw)
                    if anchor and seq==anchor['last_seq']:self._anchor_check(anchor);checked=True
                need(count<=self.part_rows and path.stat().st_size<=self.part_bytes,'PART_LIMIT')
                need((int(meta['rows']),json.loads(meta['min_raw']),json.loads(meta['max_raw']),int(meta['last_seq']),meta['chain'],meta['terminal'])==(count,lo,hi,self.last_seq,self.chain,self.terminal or ''),'LEDGER_META_ERROR')
                need(meta['sealed']in ('0','1'),'PART_SEAL_ERROR');previous_sha=sha(path)
                self.parts.append(dict(path=path,rows=count,min_raw=lo,max_raw=hi,sealed=meta['sealed']=='1',file_sha=previous_sha))
            finally:db.close()
        need(anchor is None or checked,'CHECKPOINT_PREFIX_MISSING');need(self.used()<=self.max_total,'STORAGE_LIMIT');self._open_active()
    def _new_part(self,crash):
        need(self.db is None and (not self.parts or self.parts[-1]['sealed']),'PART_SEAL_ERROR');need(len(self.parts)<self.max_parts,'PART_LIMIT')
        need(self.used()+65536<=self.max_total,'STORAGE_LIMIT');index=len(self.parts);tmp=self.path/f'.building_{index:05d}_{uuid.uuid4().hex}.sqlite';target=self.path/f'part_{index:05d}.sqlite'
        db=sqlite3.connect(tmp)
        try:
            db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA synchronous=FULL')
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);CREATE TABLE records(raw INTEGER PRIMARY KEY,seq INTEGER UNIQUE NOT NULL,fingerprint TEXT NOT NULL,payload BLOB NOT NULL,label INTEGER,chain TEXT NOT NULL);')
            m=dict(binding=canonical(self.binding).decode(),index=str(index),previous_seq=str(self.last_seq),previous_chain=self.chain,previous_file_sha=self.parts[-1]['file_sha']if self.parts else '0'*64,
                rows='0',min_raw='null',max_raw='null',last_seq=str(self.last_seq),chain=self.chain,terminal=self.terminal or '',sealed='0')
            db.executemany('INSERT INTO meta VALUES(?,?)',m.items());hit('before_part_header_commit',crash);db.commit();hit('after_part_header_before_publish',crash)
        finally:db.close()
        need(not target.exists(),'PART_ALREADY_EXISTS');os.rename(tmp,target);hit('after_publish_before_first_commit',crash)
        self.parts.append(dict(path=target,rows=0,min_raw=None,max_raw=None,sealed=False,file_sha=sha(target)));self._open_active()
    def _seal(self,crash):
        need(self.db is not None,'PART_SEAL_ERROR');self.db.execute("UPDATE meta SET value='1' WHERE key='sealed'");self.db.commit();self.db.close();self.db=None
        self.parts[-1]['sealed']=True;self.parts[-1]['file_sha']=sha(self.parts[-1]['path']);hit('after_seal_before_new_part',crash)
    def _reserve(self,new_count):
        # Conservative room for a full rollback journal plus bounded new pages.
        active=self.parts[-1]['path'].stat().st_size if self.db is not None else 0
        need(self.used()+active+new_count*(MAX_PAYLOAD+8192)+65536<=self.max_total,'STORAGE_LIMIT')
    def _transaction(self,items,crash):
        result=[];p=self.parts[-1];count=p['rows'];lo=p['min_raw'];hi=p['max_raw'];self.db.execute('BEGIN IMMEDIATE')
        for e,label,context in items:
            fp=fingerprint(e,context);old=self._lookup(e.raw_ordinal)
            if old:
                need(old[0]==fp,'RECORD_CONFLICT');need(old[2]==label,'LABEL_CONFLICT');result.append(unpack(old[1])['result']);continue
            need(e.emission_seq==self.last_seq+1,'ORDINAL_GAP');need(e.emission_seq<=self.max_records,'RECORD_LIMIT');need(self.last_time is None or e.timestamp>=self.last_time,'TIME_ERROR')
            value=self._process(e);blob=pack(dict(event=e.serial(),result=value,context=context));ch=chain_hash(self.chain,e.raw_ordinal,e.emission_seq,fp,blob,label)
            self.db.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',(e.raw_ordinal,e.emission_seq,fp,blob,label,ch));self.last_seq=e.emission_seq;self.last_time=e.timestamp;self.chain=ch;count+=1
            lo=e.raw_ordinal if lo is None else min(lo,e.raw_ordinal);hi=e.raw_ordinal if hi is None else max(hi,e.raw_ordinal);result.append(value)
        m=dict(rows=str(count),min_raw=json.dumps(lo),max_raw=json.dumps(hi),last_seq=str(self.last_seq),chain=self.chain,terminal=self.terminal or '')
        self.db.executemany('UPDATE meta SET value=? WHERE key=?',[(v,k)for k,v in m.items()]);need(self.used()<=self.max_total,'STORAGE_LIMIT');hit('after_process_before_commit',crash);self.db.commit()
        p.update(rows=count,min_raw=lo,max_raw=hi);hit('after_commit_before_ack',crash);return result
    def submit_many(self,items,*,crash=None):
        need(not self.closed,'LEDGER_CLOSED');items=list(islice(iter(items),self.batch_limit+1));need(0<len(items)<=self.batch_limit,'BATCH_LIMIT')
        for e,label,context in items:
            need(isinstance(e,Event)and type(e.timestamp)is Fraction and e==Event.decode(e.serial()),'EVENT_SCHEMA_ERROR');need(e.epoch==self.epoch,'EPOCH_ERROR')
            need(label is None or type(label)is int and label in (0,1),'LABEL_SCHEMA_ERROR');need(context is None or type(context)is dict,'CONTEXT_SCHEMA_ERROR')
            need(len(canonical(dict(event=e.serial(),context=context)))<=MAX_PAYLOAD-2048,'PAYLOAD_LIMIT')
        try:
            new={e.raw_ordinal for e,_,_ in items if self._lookup(e.raw_ordinal)is None}
            if not new:
                result=[]
                for e,l,c in items:
                    old=self._lookup(e.raw_ordinal);need(old[0]==fingerprint(e,c),'RECORD_CONFLICT');need(old[2]==l,'LABEL_CONFLICT');result.append(unpack(old[1])['result'])
                return result
            if self.db is not None and self.parts[-1]['rows']+len(new)>self.part_rows:self._seal(crash)
            if self.db is None:self._new_part(crash)
            self._reserve(len(new))
            try:return self._transaction(items,crash)
            except sqlite3.Error as error:
                if getattr(error,'sqlite_errorcode',None)!=sqlite3.SQLITE_FULL:raise
                if self.db.in_transaction:self.db.rollback()
                self.recover();need(self.parts[-1]['rows']>0,'STORAGE_LIMIT');self._seal(crash);self._new_part(crash);self._reserve(len(new));return self._transaction(items,crash)
        except BaseException as error:
            if self.db is not None and self.db.in_transaction:self.db.rollback()
            self.recover()
            if isinstance(error,sqlite3.Error)and getattr(error,'sqlite_errorcode',None)==sqlite3.SQLITE_FULL:raise Fault('STORAGE_LIMIT')from error
            raise
    def checkpoint(self,path,*,byte_limit=1048576):
        need(not self.closed and bindings()==self.binding['code'],'HASH_MISMATCH')
        v=dict(binding=self.binding,last_seq=self.last_seq,chain=self.chain,terminal=self.terminal,state_sha256=self.state_hash(),checkpoint_kind='SEGMENTED_PREFIX_ANCHOR_FULL_REPLAY_RECOVERY')
        need(len(canonical(v))+1<=byte_limit,'OUTPUT_LIMIT');need(self.used()+len(canonical(v))+1<=self.max_total,'STORAGE_LIMIT');save(path,v);h=sha(path);self.anchor=(str(path),h);return h
    def iter_rows(self):
        """Stream the complete committed prefix; caller must not mutate while iterating."""
        need(not self.closed and(self.db is None or not self.db.in_transaction),'LEDGER_BUSY');end=self.last_seq
        for part in tuple(self.parts):
            active=self.db is not None and part is self.parts[-1];db=self.db if active else ro(part['path'])
            try:
                for raw,seq,blob,label in db.execute('SELECT raw,seq,payload,label FROM records WHERE seq<=? ORDER BY seq',(end,)):
                    value=unpack(blob);yield dict(raw=raw,emission_seq=seq,label=label,**value)
            finally:
                if not active:db.close()
    def summary(self):return dict(committed_rows=self.last_seq,chain=self.chain,terminal=self.terminal,parts=len(self.parts),sealed_parts=sum(p['sealed']for p in self.parts),part_rows=[p['rows']for p in self.parts],
        used_bytes=self.used(),in_memory_receipts=len(self.kernel.seen),peak_kernel_receipts=self.peak_kernel_receipts,active_events=len(self.kernel.active),context_keys=len(self.kernel.sources)+len(self.kernel.conversations),state_sha256=self.state_hash(),model_connected=False)
    def close(self):
        if self.db is not None:
            if self.db.in_transaction:self.db.rollback()
            self.db.close();self.db=None
        if self.lock is not None:self.lock.close();self.lock=None
        self.closed=True
