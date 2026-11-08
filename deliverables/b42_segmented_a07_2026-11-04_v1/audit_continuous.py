"""Independent ledger decoding, identity/hash chain and feature-value audit.

No candidate ledger, parser or kernel imports. Offline reference uses at most
200001 events per audit; it is not an unbounded online service.
"""
import hashlib,json,math,sqlite3,struct,zlib
from pathlib import Path
from indexed_reference import IndexedReference,brute_vector

def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def decode(b):
    d=zlib.decompressobj();raw=d.decompress(b,16385)
    assert len(raw)<=16384 and d.eof and not d.unused_data and not d.unconsumed_tail,'AUDIT_PAYLOAD'
    return json.loads(raw)
def audit(path,expected=None,expected_labels=None,*,max_rows=200001,progress=None):
    db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    try:
        meta=dict(db.execute('SELECT key,value FROM meta'));rows=[];events=[];chain='0'*64;raws=set()
        for raw,seq,fp,blob,label,saved in db.execute('SELECT raw,seq,fingerprint,payload,label,chain FROM records ORDER BY seq'):
            assert len(rows)<max_rows and seq==len(rows)+1 and raw not in raws,'AUDIT_IDENTITY'
            raws.add(raw);v=decode(blob);assert set(v)=={'event','result','context'},'AUDIT_PAYLOAD'
            e=v['event'];assert e['raw_ordinal']==raw and e['emission_seq']==seq,'AUDIT_IDENTITY'
            assert label is None or type(label)is int and label in (0,1),'AUDIT_LABEL'
            assert hashlib.sha256(canonical(dict(event=e,context=v['context']))).hexdigest()==fp,'AUDIT_FINGERPRINT'
            chain=hashlib.sha256(chain.encode('ascii')+struct.pack('>QQq',raw,seq,-1 if label is None else label)+fp.encode('ascii')+hashlib.sha256(blob).digest()).hexdigest()
            assert chain==saved,'AUDIT_CHAIN'
            if expected is not None:assert e==expected[seq-1],'AUDIT_RAW_EVENT'
            if expected_labels is not None:assert label==expected_labels[raw],'AUDIT_RAW_LABEL'
            rows.append(v);events.append(e)
        assert int(meta['last_seq'])==len(rows) and meta['chain']==chain and meta['terminal']=='','AUDIT_META'
        if expected is not None:assert len(expected)==len(rows),'AUDIT_COUNT'
        oracle=IndexedReference(events);scalar=0;maximum=0.;brute=0;attack=0
        indices=set(range(min(16,len(rows))))|{i for i in (49998,49999,50000,99999,100000,len(rows)-1) if 0<=i<len(rows)}|set(range(2002,len(rows),2003))
        for i,v in enumerate(rows):
            want=oracle.result(i);actual=v['result'];assert {k:x for k,x in want.items() if k!='vector'}=={k:x for k,x in actual.items() if k!='vector'},'AUDIT_STATUS'
            a=actual['vector'];b=want['vector'];assert (a is None)==(b is None),'AUDIT_VECTOR'
            if a is not None:
                assert len(a)==42,'AUDIT_VECTOR'
                for x,y in zip(a,b):
                    err=abs(x-y);maximum=max(maximum,err);assert math.isfinite(x) and err<=1e-10+1e-12*abs(y),'AUDIT_VALUE';scalar+=1
            if i in indices:
                direct=brute_vector(events,i);assert direct==b,'AUDIT_BRUTE';brute+=1
            if expected_labels is not None and expected_labels[events[i]['raw_ordinal']]==1 and a is not None:attack+=1
            if progress and (i+1)%25000==0:progress('independent_values',i+1)
        return dict(status='INDEPENDENT_LEDGER_VALUES_PASS',rows=len(rows),scalars=scalar,max_absolute_error=maximum,brute_probes=brute,attack_vectors=attack,chain=chain)
    finally:db.close()
