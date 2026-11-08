"""Independent streaming audit of closed segmented ledgers; no candidate imports."""
import hashlib,json,math,os,re,sqlite3,struct,zlib
from contextlib import contextmanager
from pathlib import Path
from stream_reference import StreamingReference
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb')as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def payload(blob):
    d=zlib.decompressobj();b=d.decompress(blob,16385)
    assert len(b)<=16384 and d.eof and not d.unused_data and not d.unconsumed_tail,'AUDIT_PAYLOAD';v=json.loads(b);assert set(v)=={'event','result','context'},'AUDIT_PAYLOAD';return v
def dbopen(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
@contextmanager
def frozen(root):
    f=(Path(root)/'writer.lock').open('r+b');locked=False
    try:
        f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            locked=True
        except OSError:raise ValueError('AUDIT_ACTIVE_WRITER')
        yield
    finally:
        if locked:
            f.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_UN)
        f.close()
def audit(root,expected_binding,expected=None,*,probes=(1,2,49999,50000,50001,100000,100001),checkpoint=None):
    root=Path(root);expected=iter(expected)if expected is not None else None
    with frozen(root):
        paths=sorted(root.glob('part_*.sqlite'));assert len(paths)<=expected_binding['max_parts']and[p.name for p in paths]==[f'part_{i:05d}.sqlite'for i in range(len(paths))],'AUDIT_PART_SEQUENCE'
        limits=expected_binding['kernel_limits'];oracle=StreamingReference(expected_binding['epoch'],**{k:v for k,v in limits.items()if k!='max_cache'})
        seq=0;chain='0'*64;previous='0'*64;prior=[];scalars=0;maxerr=0.;brutes=0;anchor=None;anchor_seen=False
        if checkpoint:
            p,h=checkpoint;assert digest(p)==h,'AUDIT_CHECKPOINT_HASH';anchor=json.loads(Path(p).read_text('utf-8'));assert anchor['binding']==expected_binding,'AUDIT_BINDING'
            if anchor['last_seq']==0:assert anchor['chain']==chain and anchor['terminal']is None,'AUDIT_CHECKPOINT';anchor_seen=True
        for index,path in enumerate(paths):
            journal=Path(str(path)+'-journal');assert not journal.exists()or journal.stat().st_size==0,'AUDIT_HOT_JOURNAL'
            db=dbopen(path)
            try:
                meta=dict(db.execute('SELECT key,value FROM meta'));assert json.loads(meta['binding'])==expected_binding,'AUDIT_BINDING'
                assert int(meta['index'])==index and int(meta['previous_seq'])==seq and meta['previous_chain']==chain and meta['previous_file_sha']==previous,'AUDIT_PART_LINK'
                assert not prior or prior[-1]['sealed'],'AUDIT_PART_SEAL'
                count=0;low=None;high=None
                for raw,n,fp,blob,label,saved in db.execute('SELECT raw,seq,fingerprint,payload,label,chain FROM records ORDER BY seq'):
                    assert n==seq+1,'AUDIT_SEQUENCE';assert label is None or type(label)is int and label in (0,1),'AUDIT_LABEL'
                    for part in prior:
                        if part['low']is not None and part['low']<=raw<=part['high']:
                            other=dbopen(part['path'])
                            try:assert other.execute('SELECT 1 FROM records WHERE raw=?',(raw,)).fetchone()is None,'AUDIT_DUPLICATE_RAW'
                            finally:other.close()
                    v=payload(blob);e=v['event'];assert e['raw_ordinal']==raw and e['emission_seq']==n,'AUDIT_IDENTITY'
                    assert hashlib.sha256(canon(dict(event=e,context=v['context']))).hexdigest()==fp,'AUDIT_FINGERPRINT'
                    chain=hashlib.sha256(chain.encode('ascii')+struct.pack('>QQq',raw,n,-1 if label is None else label)+fp.encode('ascii')+hashlib.sha256(blob).digest()).hexdigest();assert saved==chain,'AUDIT_CHAIN'
                    if expected is not None:
                        want=next(expected,None);assert want is not None and want==dict(event=e,label=label,context=v['context']),'AUDIT_EXPECTED_STREAM'
                    want=oracle.process(e);actual=v['result'];assert set(actual)==set(want)and{k:x for k,x in actual.items()if k!='vector'}=={k:x for k,x in want.items()if k!='vector'},'AUDIT_STATUS'
                    a,b=actual['vector'],want['vector'];assert (a is None)==(b is None),'AUDIT_VECTOR'
                    if b is not None:
                        assert len(a)==42,'AUDIT_VECTOR'
                        for x,y in zip(a,b):
                            err=abs(x-y);maxerr=max(maxerr,err);assert math.isfinite(x)and err<=1e-10+1e-12*abs(y),'AUDIT_VALUE';scalars+=1
                        if n in probes:assert oracle.direct_vector(e)==b,'AUDIT_BRUTE';brutes+=1
                    seq=n;count+=1;low=raw if low is None else min(low,raw);high=raw if high is None else max(high,raw)
                    if anchor and n==anchor['last_seq']:assert anchor['chain']==chain and anchor['terminal']==oracle.terminal,'AUDIT_CHECKPOINT';anchor_seen=True
                assert (int(meta['rows']),json.loads(meta['min_raw']),json.loads(meta['max_raw']),int(meta['last_seq']),meta['chain'],meta['terminal'])==(count,low,high,seq,chain,oracle.terminal or ''),'AUDIT_META'
                assert count<=expected_binding['part_rows']and path.stat().st_size<=expected_binding['part_bytes'],'AUDIT_LIMIT'
                assert meta['sealed']in ('0','1'),'AUDIT_PART_SEAL';previous=digest(path);prior.append(dict(path=path,low=low,high=high,sealed=meta['sealed']=='1'))
            finally:db.close()
        assert anchor is None or anchor_seen,'AUDIT_CHECKPOINT_PREFIX_MISSING'
        if expected is not None:assert next(expected,None)is None,'AUDIT_EXPECTED_EXTRA'
        assert seq<=expected_binding['max_records']and sum(p.stat().st_size for p in root.iterdir()if p.is_file())<=expected_binding['max_total_bytes'],'AUDIT_LIMIT'
        return dict(status='STREAMING_SEGMENTED_AUDIT_PASS',rows=seq,parts=len(paths),scalars=scalars,max_absolute_error=maxerr,brute_probes=brutes,chain=chain,oracle=oracle.summary(),expected_stream_verified=expected is not None,physical_source_provenance_verified=False,checkpoint_feature_state_verified=False)
