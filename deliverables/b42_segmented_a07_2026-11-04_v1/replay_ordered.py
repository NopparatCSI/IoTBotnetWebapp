"""Gated offline engineering replay. Immutable files are durable replay input."""
import argparse,csv,gc,hashlib,itertools,json,shutil,struct,time
from dataclasses import replace
from fractions import Fraction
from collections import Counter
from work_common import *
from admission import admit,strict_labels,take_prefix
from reorderer import Config,Packet,Reorderer
from independent_order import Reference
from raw_packet_reader import records,network_metadata
from raw_reference_reader import reference_records,reference_network
from extractor import Extractor,Event
from contracts import code_bindings
import feature_oracle

FIELDS=['emission_seq','raw','time','offset','caplen','origlen','packet_sha','parse_status','reason','label','flush_reason','frontier','closed_through']
def packet_of(r,c,metadata):
    return Packet(r['ordinal'],r['time'],hashlib.sha256(r['data']).hexdigest(),r['caplen'],r['origlen'],r['offset'],
        None,None,tuple(sorted(metadata.items())),c.domain,c.capture)
def ref_packet(r,c,metadata):
    return dict(raw=r['ordinal'],time=str(r['time']),packet_sha=hashlib.sha256(r['data']).hexdigest(),caplen=r['caplen'],origlen=r['origlen'],
        offset=r['offset'],receive_ns=None,boot=None,metadata=[list(v) for v in sorted(metadata.items())],domain=list(c.domain),capture=c.capture)
def encoded(row,labels):
    meta=dict(row['metadata']);return {k:str(v) if v is not None else '' for k,v in dict(
        **{k:row[k] for k in FIELDS if k not in ['parse_status','reason','label']},parse_status=meta['parse_status'],reason=meta['reason'],label=labels[row['raw']-1]).items()}
def ordered_full(capture,labels,c,out):
    engine=Reorderer(c);count=0;status=Counter()
    with (out/'ordered.csv').open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader()
        for r in records(capture):
            count+=1;m=network_metadata(r);small={k:m[k] for k in ['parse_status','reason']};status[m['parse_status']]+=1
            for row in engine.push(packet_of(r,c,small)):writer.writerow(encoded(row,labels))
            if count%200000==0:print(json.dumps(dict(phase='CANDIDATE_ORDER',raw=count,pending=len(engine.Q))),flush=True)
        for row in engine.finish(count,len(labels)):writer.writerow(encoded(row,labels))
    summary=engine.summary();del engine;gc.collect()
    save(out/'ORDER_SUMMARY.json',dict(**summary,parse_counts=dict(status),role='ENGINEERING_ONLY',mode='OFFLINE_FILE',clock_step_guard='NOT_EVALUABLE',live_latency_measured=False))
    return count
def audit_full(capture,labelpath,c,out):
    # Independent CSV reader, independent packet/network reader, independent list-sort reference.
    with labelpath.open(encoding='utf-8-sig',newline='') as f:
        values=[]
        for line in csv.reader(f,strict=True):
            if line not in (['0'],['1']):raise ValueError('independent label schema')
            values.append(int(line[0]))
    labels=bytes(values);del values;ref=Reference(c.serial());count=checked=0;seen_raw=bytearray(len(labels))
    with (out/'ordered.csv').open(encoding='utf-8',newline='') as stream:
        observed=csv.DictReader(stream);assert observed.fieldnames==FIELDS
        def compare(rows):
            nonlocal checked
            for row in rows:
                got=next(observed,None);expected=encoded(row,labels)
                assert got==expected,('independent ordered row mismatch',checked+1,got,expected)
                raw=int(got['raw']);assert not seen_raw[raw-1];seen_raw[raw-1]=1;checked+=1
        for r in reference_records(capture):
            count+=1;m=reference_network(r);small={k:m[k] for k in ['parse_status','reason']}
            compare(ref.apply(dict(kind='PACKET',packet=ref_packet(r,c,small))))
            if count%200000==0:print(json.dumps(dict(phase='INDEPENDENT_ORDER_AUDIT',raw=count)),flush=True)
        compare(ref.apply(dict(kind='EOF',count=count,labels_count=len(labels))));assert next(observed,None) is None
    assert count==checked==len(labels) and all(seen_raw)
    result=dict(status='INDEPENDENT_FULL_ORDER_PASS',raw_packets=count,ordered_records=checked,labels=len(labels),
        raw_to_emission_bijection=True,all_metadata_and_label_rows_checked=True,max_lateness_seconds=str(ref.lateness),peak_pending=ref.peak,
        independent_algorithms='mmap/int container + struct network decoder + immutable list sorting',role='ENGINEERING_ONLY')
    save(out/'INDEPENDENT_ORDER_AUDIT.json',result);del ref;gc.collect();return result
def prefix_features(capture,labels,c,out):
    c=replace(c,scope='raw_prefix_50000_engineering');candidate=Reorderer(c);actual_order=[];raw_count=0
    source=records(capture)
    try:
        for r in take_prefix(source):raw_count+=1;actual_order.extend(candidate.push(packet_of(r,c,network_metadata(r))))
    finally:source.close()
    actual_order.extend(candidate.finish(raw_count,raw_count,'PREFIX_END'))
    ref=Reference(c.serial());expected_order=[];source=reference_records(capture)
    try:
        for r in itertools.islice(source,50000):expected_order.extend(ref.apply(dict(kind='PACKET',packet=ref_packet(r,c,reference_network(r)))))
    finally:source.close()
    expected_order.extend(ref.apply(dict(kind='PREFIX_END',count=raw_count,labels_count=raw_count)))
    assert actual_order==expected_order
    folder=out/'features';folder.mkdir();epoch=('b_packet_context43_ordered_v1',c.capture,c.scope)
    engine=Extractor(epoch,SCHEMA,sha(SCHEMA));actual=[]
    with (folder/'features.f64le').open('xb') as binary,(folder/'feature_ledger.jsonl').open('x',encoding='utf-8') as ledger:
        for row in actual_order:
            result=engine.process(Event.make(row['emission_seq'],row['time'],row['packet_sha'],dict(row['metadata']))).serial();actual.append(result)
            if result['vector'] is not None:binary.write(struct.pack('<43d',*result['vector']))
            ledger.write(json.dumps(dict(**result,raw_packet_ordinal=row['raw'],label_ref_raw=row['raw'],label=int(labels[row['raw']-1])),sort_keys=True)+'\n')
    expected_inputs=[dict(ordinal=r['emission_seq'],time=r['time'],metadata=dict(r['metadata'])) for r in expected_order]
    exact={r['index_0based'] for r in read(SCHEMA)['features'] if r['comparison']=='exact'}
    expected=feature_oracle.indexed(expected_inputs);n=feature_oracle.compare(actual,expected,exact)
    probes={i for i in range(1,raw_count+1) if i<=64 or i%257==0 or i==raw_count}
    brute=feature_oracle.brute(expected_inputs,probes);b=feature_oracle.compare([r for r in expected if r['ordinal'] in probes],brute,exact)
    checkpoint_sha=engine.checkpoint(folder/'checkpoint.json')
    restored=Extractor.restore(folder/'checkpoint.json',checkpoint_sha,epoch=epoch,schema_path=SCHEMA,schema_sha256=sha(SCHEMA))
    assert restored.last_ordinal==engine.last_ordinal and restored.counts==engine.counts
    event=engine.seen[engine.last_ordinal][0];assert restored.process(event).serial()==actual[-1]
    result=dict(status='FEATURE_PARITY_PASS',profile='b_packet_context43_ordered_v1',raw_prefix_records=raw_count,
        eligible_rows=sum(x['vector'] is not None for x in actual),parse_counts=dict(engine.counts),scalar_comparisons_indexed=n,
        scalar_comparisons_brute_probes=b,brute_probe_count=len(probes),checkpoint_restore_and_retry_pass=True,
        prefix_selected_before_reorder=True,lookahead_beyond_prefix=False,prefix_labels=dict(Counter(int(v) for v in labels[:raw_count])),
        feature_sha256=sha(folder/'features.f64le'),ledger_sha256=sha(folder/'feature_ledger.jsonl'),checkpoint_sha256=checkpoint_sha,
        role='ENGINEERING_ONLY',training_ready=False,model_quality_measured=False)
    save(folder/'FEATURE_AUDIT.json',result);print(json.dumps(dict(phase='FEATURE_PARITY_PASS',**result)),flush=True);return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--attempt',required=True);parser.add_argument('--test-attempt',required=True);args=parser.parse_args()
    assert all(x.startswith('attempt_') and all(c not in x for c in '/\\:') for x in [args.attempt,args.test_attempt])
    receipt_path=HERE/'test_evidence'/args.test_attempt/'receipt.json';test=read(receipt_path)
    assert test['returncode']==0 and test['planned_order_cases_run']==42 and test['tests_run']==104 and test['skipped']==0
    for p,h in test['source_bindings'].items():assert sha(HERE/p)==h,p
    out=HERE/'real_replay'/args.attempt;out.mkdir(parents=True,exist_ok=False)
    sources=read(SOFTWARE/'LOCAL_SOURCE_DISCOVERY.json')['sources'];policy=read(HERE/'POLICY_BINDINGS.json')
    save(out/'EXECUTION_LOCK.json',dict(test_receipt_sha256=sha(receipt_path),code_runtime=code_bindings(),runner_sha256=sha(__file__),policy=policy,
        role='ENGINEERING_ONLY',mode='OFFLINE_FILE',durable_input_backend='SHA-pinned immutable input files; no live transport ACK in file replay',
        guard_status='receive-clock/online-latency NOT_EVALUABLE',new_models=0,new_predictions=0))
    manifest=dict(role='ENGINEERING_ONLY',policy_sha=policy['policy_sha256'],schema_sha=policy['schema_sha256'],sources=sources,
        origin='user-declared Kaggle; no publisher-byte-identity claim');save(out/'INPUT_MANIFEST.json',manifest)
    phase='ADMISSION';ok=False;error=None;started=time.monotonic()
    try:
        assert shutil.disk_usage(HERE).free>=2*1024**3
        expected_paths=[ROOT/'DatasetsIoTBotnet/Kitsune Network Attack Dataset/Mirai Botnet'/n for n in ['Mirai_pcap.pcap','mirai_labels.csv']]
        admit(out/'INPUT_MANIFEST.json',sha(out/'INPUT_MANIFEST.json'),role='ENGINEERING_ONLY',expected_paths=expected_paths,
            expected_policy=policy['policy_sha256'],expected_schema=policy['schema_sha256'])
        bundle=out/'quarantine';bundle.mkdir()
        for p,name,rec in zip(expected_paths,['capture.bin','labels.csv'],sources):
            with p.open('rb') as src,(bundle/name).open('xb') as dst:shutil.copyfileobj(src,dst,1048576)
            assert sha(bundle/name)==rec['sha256']
        capture=bundle/'capture.bin';lp=bundle/'labels.csv';labels=bytes(itertools.islice(strict_labels(lp),2000001));assert len(labels)<=2000000
        phase='FULL_PREFLIGHT';count=sum(1 for _ in records(capture));assert count==len(labels)
        save(out/'PREFLIGHT.json',dict(status='COUNTS_MATCH',packets=count,labels=len(labels),source_SHA_verified=True))
        c=Config(schema_sha=policy['schema_sha256'],policy_sha=policy['policy_sha256'],capture=sources[0]['sha256'],domain=('mirai','interface0','capture_clock','local_offline'))
        phase='CANDIDATE_FULL_ORDER';assert ordered_full(capture,labels,c,out)==count
        phase='INDEPENDENT_FULL_ORDER';audit_full(capture,lp,c,out)
        phase='PREFIX_43_ORACLE';prefix_features(capture,labels,c,out);ok=True
    except Exception as ex:
        error=dict(code=getattr(ex,'code',type(ex).__name__),detail=str(ex));print(json.dumps(dict(phase=phase,status='STOPPED',**error)),flush=True)
    finally:
        after=[dict(path=r['path'],sha256=sha(r['path']),unchanged=sha(r['path'])==r['sha256']) for r in sources]
        assert all(r['unchanged'] for r in after)
        save(out/'ATTEMPT_RECEIPT.json',dict(status='ORDERED_PAIR_AND_FEATURE_PASS' if ok else 'STOPPED_RETAINED',phase=phase,error=error,
            elapsed_seconds=time.monotonic()-started,source_after=after,role='ENGINEERING_ONLY',old_strict_attempt_unchanged=True,
            publisher_byte_identity='UNVERIFIED',training_ready=False,online_performance='NOT_MEASURED',new_models=0,new_predictions=0,new_CAL=0))
    return 0 if ok else 2
if __name__=='__main__':raise SystemExit(main())
