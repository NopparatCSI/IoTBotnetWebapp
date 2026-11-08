"""Join labels before filtering. Full EOF/count checks; no feature extraction."""
from collections import Counter
import csv
import json
from pathlib import Path
from contracts import Reject, need, checked_manifest, digest, write_json
from packet_reader import records, network_metadata

def label_rows(path, header_policy):
    need(header_policy in ('none','label'), 'HEADER_POLICY_NOT_BOUND')
    with open(path,'r',encoding='utf-8-sig',newline='') as stream:
        rows=csv.reader(stream,strict=True)
        try:
            if header_policy=='label':
                need(next(rows,None)==['label'],'LABEL_SCHEMA_ERROR','header')
            for row in rows:
                need(len(row)==1 and row[0] in ('0','1'),'LABEL_SCHEMA_ERROR')
                yield int(row[0])
        except (UnicodeError,csv.Error) as error:
            raise Reject('LABEL_SCHEMA_ERROR',str(error))

def inspect_pair(directory, manifest_sha, output, *, header_policy=None, requested_role='ENGINEERING_ONLY', max_records=2000000):
    manifest=checked_manifest(directory,manifest_sha,requested_role)
    need(header_policy in ('none','label'),'HEADER_POLICY_NOT_BOUND')
    output=Path(output)
    need(not output.exists(),'OUTPUT_EXISTS')
    output.mkdir(exist_ok=False)
    directory=Path(directory)
    labels=iter(label_rows(directory/'labels.csv',header_policy))
    count=0;counts=Counter();prefix=[]
    try:
        with (output/'ledger.jsonl').open('x',encoding='utf-8',newline='\n') as ledger:
            for record in records(directory/'capture.bin',max_records):
                value=next(labels,None)
                need(value is not None,'COUNT_MISMATCH','short labels')
                meta=network_metadata(record)
                row=dict(capture_sha256=manifest['members'][0]['expanded_sha256'],raw_packet_ordinal=record['ordinal'],
                    byte_offset=record['offset'],time_rational=str(record['time']),interface=record['interface'],linktype=record['linktype'],
                    caplen=record['caplen'],origlen=record['origlen'],label=value,**meta)
                ledger.write(json.dumps(row,sort_keys=True)+'\n')
                count+=1;counts[f"{meta['parse_status']}_label{value}"]+=1
                if count<=50000:
                    prefix.append(row)
            need(next(labels,None) is None,'COUNT_MISMATCH','long labels')
        result=dict(status='STRUCTURAL_PAIR_PASS',count=count,counts=dict(counts),header_policy=header_policy,
            acquisition_manifest_sha256=manifest_sha,ledger_sha256=digest(output/'ledger.jsonl'),
            prefix=prefix,feature_gate='NOT_RUN',training_ready=False,
            semantic_label_trust='STRUCTURAL_PLUS_PUBLISHER_ORDER_ASSERTION',
            empty_eligible_prefix=not any(r['parse_status']=='eligible' for r in prefix))
        write_json(output/'PAIR.json',result)
        return result
    except Exception as error:
        write_json(output/'FAILURE.json',dict(status='FAILED_QUARANTINE',code=getattr(error,'code',type(error).__name__),
            detail=str(error),completed_records=count,counts=dict(counts),training_ready=False))
        raise
