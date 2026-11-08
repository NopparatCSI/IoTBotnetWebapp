"""Role/hash-bound full engineering prefix extraction and independent numeric audit."""
import hashlib
import json
from pathlib import Path
import struct
from contracts import checked_manifest, code_bindings, digest, need, write_json
from packet_reader import records, network_metadata
from extractor import Event, Extractor
from independent_validator import audit,reference_records,reference_network
import feature_oracle

def run(directory,manifest_sha,pair_directory,pair_sha,output,*,schema_path,schema_sha256,requested_role='ENGINEERING_ONLY'):
    manifest=checked_manifest(directory,manifest_sha,requested_role)
    structural=audit(directory,manifest_sha,pair_directory,pair_sha,trusted_code_bindings=code_bindings(),requested_role=requested_role)
    need(digest(schema_path)==schema_sha256,'HASH_MISMATCH','schema')
    output=Path(output);need(not output.exists(),'OUTPUT_EXISTS');output.mkdir(exist_ok=False)
    directory=Path(directory);capture_sha=manifest['members'][0]['expanded_sha256']
    epoch=('uci516_engineering',capture_sha,'capture_start')
    engine=Extractor(epoch,schema_path,schema_sha256)
    actual=[];packet_count=0
    with (output/'features.f64le').open('xb') as binary,(output/'feature_ledger.jsonl').open('x',encoding='utf-8') as ledger:
        for record in records(directory/'capture.bin'):
            if record['ordinal']>50000:break
            event=Event.make(record['ordinal'],record['time'],hashlib.sha256(record['data']).hexdigest(),network_metadata(record))
            result=engine.process(event);row=result.serial();actual.append(row);packet_count+=1
            if result.vector is not None:binary.write(struct.pack('<43d',*result.vector))
            ledger.write(json.dumps(row,sort_keys=True)+'\n')
    reference_inputs=[]
    for record in reference_records(directory/'capture.bin'):
        if record['ordinal']>50000:break
        reference_inputs.append(dict(ordinal=record['ordinal'],time=str(record['time']),metadata=reference_network(record)))
    schema=json.loads(Path(schema_path).read_text('utf-8'))
    exact={f['index_0based'] for f in schema['features'] if f['comparison']=='exact'}
    expected=feature_oracle.indexed(reference_inputs)
    comparisons=feature_oracle.compare(actual,expected,exact)
    probes={i for i in range(1,len(reference_inputs)+1) if i<=64 or i%257==0 or i==len(reference_inputs)}
    brute=feature_oracle.brute(reference_inputs,probes)
    brute_comparisons=feature_oracle.compare([r for r in expected if r['ordinal'] in probes],brute,exact)
    checkpoint_sha=engine.checkpoint(output/'checkpoint.json')
    restored=Extractor.restore(output/'checkpoint.json',checkpoint_sha,epoch=epoch,schema_path=schema_path,schema_sha256=schema_sha256)
    # All cached results are replayed at restore, and an exact retry must not change state or counters.
    need(restored.last_ordinal==engine.last_ordinal and restored.counts==engine.counts,'CHECKPOINT_STATE_ERROR')
    if actual:
        last_event=engine.seen[engine.last_ordinal][0]
        need(restored.process(last_event).serial()==actual[-1],'CHECKPOINT_STATE_ERROR')
    eligible=sum(r['vector'] is not None for r in actual)
    report=dict(status='FEATURE_PARITY_PASS' if eligible else 'NOT_EVALUABLE_EMPTY_ELIGIBLE_PREFIX',
        role='ENGINEERING_ONLY',profile='b_packet_context43_v1',raw_prefix_records=packet_count,eligible_feature_rows=eligible,
        scalar_comparisons_indexed=comparisons,
        brute_probe_ordinals=sorted(probes),scalar_comparisons_bruteforce=brute_comparisons,
        full_pair_records=structural['count'],counts=dict(engine.counts),feature_sha256=digest(output/'features.f64le'),
        ledger_sha256=digest(output/'feature_ledger.jsonl'),checkpoint_sha256=checkpoint_sha,
        independent_inputs='independent_validator.reference_records_and_network',
        actual_source_mode=manifest['source_mode'],training_ready=False,model_quality_measured=False)
    write_json(output/'FEATURE_AUDIT.json',report)
    return report
