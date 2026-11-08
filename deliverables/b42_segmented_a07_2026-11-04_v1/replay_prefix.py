"""Bounded raw prefix selection, label-free feature replay and independent parity audit."""
import hashlib,json,math,re,struct
from collections import Counter
from fractions import Fraction
from itertools import islice
from pathlib import Path
from common_contract import canonical,need,sha,save
from admission_a04 import FEAS
from raw_packet_reader import records
from raw_reference_reader import reference_records
from common_ipv4 import parse
from common42_reference import parse_reference
from common42 import Engine,Event
from reorderer import Config,Packet,Reorderer
from independent_order import Reference
from scope_a04 import labels
from indexed_reference import IndexedReference,brute_vector,probes

def reference_labels(path):
    with Path(path).open('rb') as f:
        header=f.readline(65)
        if header.startswith(b'\xef\xbb\xbf'):header=header[3:]
        if header.rstrip(b'\r\n')!=b'"","x"':raise ValueError('LABEL_HEADER')
        index=0
        while True:
            b=f.readline(65)
            if not b:return
            if len(b)>64:raise ValueError('LABEL_LINE_LIMIT')
            if b.endswith(b'\r\n'):b=b[:-2]
            elif b.endswith(b'\n'):b=b[:-1]
            m=re.fullmatch(rb'"([1-9][0-9]*)",([01])',b)
            if m is None:raise ValueError('LABEL_SCHEMA')
            index+=1
            if int(m[1])!=index:raise ValueError('LABEL_INDEX')
            yield int(m[2])

def selected(iterator,n):
    """Never requests item n+1, including when the underlying iterator is instrumented."""
    yield from islice(iterator,n)

class Budget:
    def __init__(self,limit):self.limit=limit;self.used=0
    def write(self,f,data):
        need(self.used+len(data)<=self.limit,'OUTPUT_LIMIT');f.write(data);self.used+=len(data)

def packet_dict(r,metadata,config):
    return dict(raw=r['ordinal'],time=str(r['time']),packet_sha=hashlib.sha256(r['data']).hexdigest(),caplen=r['caplen'],origlen=r['origlen'],
        offset=r['offset'],receive_ns=None,boot=None,metadata=[list(x) for x in sorted(metadata.items())],domain=list(config.domain),capture=config.capture)

def prefix(capture,label_file,out,grant,*,full_count,output_limit=1073741824,progress=None,reader=records):
    grant.validate(FEAS,grant.epoch);n=min(grant.prefix_limit,full_count);need(n>0,'EMPTY_CAPTURE')
    out=Path(out);out.mkdir(exist_ok=False)
    # Reuse the frozen orderer's explicit PREFIX_END scope; do not claim physical EOF at raw n.
    config=Config(domain=grant.epoch[:4],capture=grant.capture_sha,schema_sha=grant.schema_sha,policy_sha=grant.clock_sha,scope='raw_prefix_50000_engineering')
    order=Reorderer(config);engine=Engine(grant.epoch,role=FEAS,grant=grant);budget=Budget(output_limit)
    joined={};rows=[];feature_count=0;availability=Counter();label_counts=Counter();statuses=Counter()
    binary=out/'features.f64le';ledger=out/'feature_ledger.jsonl';raw_reader=reader(capture,max_records=16000000);lab=labels(label_file,'indexed_x_1based_v1')
    with binary.open('xb') as vectors,ledger.open('xb') as journal:
        def emit(batch):
            nonlocal feature_count
            for row in batch:
                seq=row['emission_seq'];raw=row['raw'];metadata=dict(row['metadata'])
                ev=Event.make(seq,raw,row['time'],row['packet_sha'],grant.epoch,metadata);result=engine.process(ev).serial()
                feature_row=None
                if result['vector'] is not None:
                    feature_row=feature_count;budget.write(vectors,struct.pack('<42d',*result['vector']));feature_count+=1
                item=dict(order=row,label=joined[raw],feature_row=feature_row,result={k:v for k,v in result.items() if k!='vector'})
                budget.write(journal,canonical(item)+b'\n');rows.append(row)
                availability[result['ml_availability']]+=1;statuses[result['status']]+=1
        try:
            for r in selected(raw_reader,n):
                value=next(lab,None);need(value is not None,'SHORT_LABELS');joined[r['ordinal']]=value;label_counts[str(value)]+=1
                emit(order.push(Packet.parse(packet_dict(r,parse(r),config))))
                if progress and r['ordinal']%10000==0:progress('candidate',r['ordinal'])
            need(len(joined)==n,'PREFIX_COUNT');emit(order.finish(n,n,'PREFIX_END'))
        finally:
            raw_reader.close();lab.close()
    need(len(rows)==n and order.summary()['pending']==0,'PREFIX_COUNT')
    # Reference reads raw n only and parses headers independently; labels join exclusively by raw ordinal.
    reference=Reference(config.serial());expected=[];ref_labels={};rr=reference_records(capture,maximum=16000000);rl=reference_labels(label_file)
    try:
        for r in selected(rr,n):
            v=next(rl,None);need(v is not None,'REFERENCE_SHORT_LABELS');ref_labels[r['ordinal']]=v
            # Separate packet assembly from candidate helper.
            packet={'raw':r['ordinal'],'time':str(r['time']),'packet_sha':hashlib.sha256(r['data']).hexdigest(),'caplen':r['caplen'],'origlen':r['origlen'],
                'offset':r['offset'],'receive_ns':None,'boot':None,'metadata':sorted([k,v] for k,v in parse_reference(r).items()),'domain':list(grant.epoch[:4]),'capture':grant.capture_sha}
            expected.extend(reference.apply({'kind':'PACKET','packet':packet}))
            if progress and r['ordinal']%10000==0:progress('reference',r['ordinal'])
        expected.extend(reference.apply({'kind':'PREFIX_END','count':n,'labels_count':n}))
    finally:rr.close();rl.close()
    need(expected==rows and joined==ref_labels,'INDEPENDENT_ORDER_OR_LABEL_MISMATCH')
    events=[dict(emission_seq=r['emission_seq'],raw_ordinal=r['raw'],time=r['time'],packet_sha256=r['packet_sha'],epoch=list(grant.epoch),metadata=dict(r['metadata'])) for r in expected]
    oracle=IndexedReference(events);scalar=0;brute_cases=0;brute_scalar=0;max_error=0.;probe=probes(n)
    with binary.open('rb') as f,ledger.open('rb') as journal:
        for i,e in enumerate(events):
            item=json.loads(journal.readline());want=oracle.result(i);vector=want.pop('vector')
            need(item['order']==expected[i] and item['label']==ref_labels[e['raw_ordinal']] and item['result']==want,'INDEPENDENT_LEDGER_MISMATCH')
            if vector is None:need(item['feature_row'] is None,'INDEPENDENT_VECTOR_MISMATCH')
            else:
                need(item['feature_row']==scalar//42,'FEATURE_ROW_MAPPING');raw=f.read(336);need(len(raw)==336,'FEATURE_BINARY_SHORT')
                actual=struct.unpack('<42d',raw)
                for x,y in zip(actual,vector):
                    error=abs(x-y);max_error=max(max_error,error);need(math.isfinite(x) and error<=1e-10+1e-12*abs(y),'INDEPENDENT_VECTOR_MISMATCH');scalar+=1
            if e['raw_ordinal'] in probe:
                brute=brute_vector(events,i);brute_cases+=1
                need((brute is None)==(vector is None),'BRUTE_VECTOR_MISMATCH')
                if brute is not None:
                    for x,y in zip(vector,brute):need(abs(x-y)<=1e-10+1e-12*abs(y),'BRUTE_VECTOR_MISMATCH');brute_scalar+=1
            if progress and (i+1)%10000==0:progress('parity',i+1)
        need(f.read(1)==b'' and journal.read(1)==b'','OUTPUT_EXTRA_ROWS')
    # Bound checkpoint bytes before writing, then verify exact restored state and idempotent first/last retry.
    snapshot_digest=hashlib.sha256(canonical(engine.snapshot())).hexdigest();checkpoint=out/'checkpoint.json'
    checkpoint_value=dict(role=engine.role,grant=engine.grant_binding,code=engine.code,schema_sha=engine.schema_sha,snapshot=engine.snapshot())
    with checkpoint.open('xb') as f:budget.write(f,canonical(checkpoint_value)+b'\n')
    checkpoint_sha=sha(checkpoint);del checkpoint_value;del engine
    restored=Engine.restore(checkpoint,checkpoint_sha,epoch=grant.epoch,role=FEAS,grant=grant)
    need(hashlib.sha256(canonical(restored.snapshot())).hexdigest()==snapshot_digest,'CHECKPOINT_PARITY')
    for e in (events[0],events[-1]):
        old=restored.seen[e['raw_ordinal']][2].serial();need(restored.process(Event.decode(e)).serial()==old,'RETRY_PARITY')
    need(hashlib.sha256(canonical(restored.snapshot())).hexdigest()==snapshot_digest,'RETRY_MUTATED_STATE')
    result=dict(status='REAL_PREFIX_PARITY_PASS',role=FEAS,raw_selected=n,selection='raw ordinals 1..min(50000,full_count) before ordering',
        raw_n_plus_1_requested=False,feature_vectors=feature_count,scalar_comparisons=scalar,max_absolute_error=max_error,brute_probe_raws=sorted(probe),brute_probe_cases=brute_cases,
        brute_scalar_comparisons=brute_scalar,prefix_labels=dict(label_counts),scope_counts=dict(statuses),availability=dict(availability),ordering=order.summary(),
        checkpoint_restore_retry='PASS',label_isolation='labels excluded from packet metadata, Event and Engine; raw join independently matched',
        files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in (binary,ledger,checkpoint)},output_bytes=budget.used,model_connected=False,
        training_ready=False,blind_CONFIRM_eligible=False,attack_feature_validation=bool(label_counts['1']))
    save(out/'receipt.json',result);return result
