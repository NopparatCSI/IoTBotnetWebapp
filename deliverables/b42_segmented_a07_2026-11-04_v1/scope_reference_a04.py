"""Independent intake and streaming audit; does not import qualification module."""
import hashlib,json,re
from fractions import Fraction as Q
from pathlib import Path
from raw_reference_reader import reference_records,AuditError
from common42_reference import parse_reference
def reference_network(record):
    m=parse_reference(record)
    return dict(m,parse_status="eligible") if m["parse_status"]=="eligible_common_ipv4" else m

class RefStop(Exception):pass
def check(ok,why):
    if not ok:raise RefStop(why)
def hashfile(p):
    d=hashlib.sha256()
    with Path(p).open('rb') as f:
        while True:
            block=f.read(262144)
            if not block:break
            d.update(block)
    return d.hexdigest()
def admission(path,expected_hash,expected_sources,role='DEVELOPMENT_FEASIBILITY_ONLY'):
    check(role=='DEVELOPMENT_FEASIBILITY_ONLY','ROLE_DENIED')
    check(hashfile(path)==expected_hash,'MANIFEST_SHA')
    x=json.loads(Path(path).read_bytes())
    check(x['role']==role and x['training_ready'] is False and x['blind_CONFIRM_eligible'] is False,'ROLE_DENIED')
    check(x['sources']==expected_sources,'SOURCE_WHITELIST')
    bound=x['limits'];accumulated=0;visited=set()
    for entry in x['sources']:
        check(entry['role']==role and len(entry['files'])==2,'ROLE_DENIED')
        for index,source in enumerate(entry['files']):
            location=Path(source['path']).resolve();check(location not in visited,'DUPLICATE_SOURCE');visited.add(location)
            ceiling=bound['capture_bytes_per_source'] if index==0 else bound['label_bytes_per_source']
            check(0<source['bytes']<=ceiling,'SOURCE_LIMIT')
            check(location.stat().st_size==source['bytes'] and hashfile(location)==source['sha256'],'SOURCE_SHA')
            accumulated+=source['bytes']
    check(accumulated<=bound['total_source_bytes'],'TOTAL_SOURCE_LIMIT')
    return x

def check_source(capture,labels,output,maximum=16000000,output_limit=8589934592,progress=None,label_profile='plain01_v1'):
    tally={};reasons={};fragment_tally={};record_digest=hashlib.sha256();segments_digest=hashlib.sha256()
    processed=0;before=None;highest=None;lowest=None;initial=None;backward=0;largest=Q(0);attack_start=None
    active=None;completed=0;output_bytes=0;durations=[Q(0),Q(0)];badraw=None;status='STRUCTURAL_SCOPE_PASS';error=None
    def jsonbytes(v):return (json.dumps(v,ensure_ascii=True,separators=(',',':'),sort_keys=True)+'\n').encode('ascii')
    with open(labels,'rb') as lab,open(output,'xb') as journal:
        row_index=0;data_index=0;header_pending=label_profile=='indexed_x_1based_v1'
        def token():
            nonlocal row_index,data_index,header_pending
            check(label_profile in ('plain01_v1','indexed_x_1based_v1'),'LABEL_PROFILE')
            text=lab.readline(65)
            if text==b'':return None
            check(len(text)<=64,'LABEL_LINE_LIMIT')
            if row_index==0 and text[:3]==b'\xef\xbb\xbf':text=text[3:]
            row_index+=1
            if text[-2:]==b'\r\n':text=text[:-2]
            elif text[-1:]==b'\n':text=text[:-1]
            if header_pending:
                check(text==bytes([34,34,44,34,120,34]),'LABEL_HEADER');header_pending=False;return token()
            if label_profile=='plain01_v1':
                check(text==b'0' or text==b'1','LABEL_SCHEMA');return 0 if text==b'0' else 1
            match=re.fullmatch(rb'"([^"\r\n]*)",([01])',text)
            check(match is not None,'LABEL_SCHEMA');data_index+=1
            check(match[1]==str(data_index).encode('ascii'),'LABEL_INDEX')
            return int(match[2])
        def commit():
            nonlocal completed,output_bytes
            if active is None:return
            a=active.copy();span=a['time_max']-a['time_min'];a['observed_span_seconds']=str(span)
            a['time_min']=str(a['time_min']);a['time_max']=str(a['time_max'])
            line=jsonbytes(a);check(output_bytes+len(line)<=output_limit,'OUTPUT_LIMIT')
            journal.write(line);segments_digest.update(line);completed+=1;output_bytes+=len(line);durations[a['label']]+=span
        try:
            for p in reference_records(capture,maximum=maximum):
                badraw=p['ordinal'];label=token();check(label is not None,'SHORT_LABELS')
                t=p['time'];late=Q(0) if highest is None else highest-t
                check(late<=Q(1,100),'CLOCK_POLICY_LATE')
                network=reference_network(p)
                if network.get('is_fragment',0)!=0:
                    fragment_key='eligible_fragment_label'+str(label);fragment_tally[fragment_key]=fragment_tally.get(fragment_key,0)+1
                record_digest.update(jsonbytes([p['ordinal'],p['offset'],str(t),p['caplen'],p['origlen'],hashlib.sha256(p['data']).hexdigest(),label,network]))
                processed+=1
                if initial is None:initial=t
                lowest=t if lowest is None else min(lowest,t)
                if before is not None and t<before:backward+=1
                largest=max(largest,late);highest=t if highest is None else max(highest,t);before=t
                if label and attack_start is None:attack_start=processed
                name=network['parse_status'];k=name+'_label'+str(label);tally[k]=tally.get(k,0)+1
                key='|'.join([name,network['reason'] or '',str(label)]);reasons[key]=reasons.get(key,0)+1
                if active is None or active['label']!=label:
                    commit();active={'label':label,'start_raw':processed,'end_raw':processed,'first_time':str(t),'last_time':str(t),'time_min':t,'time_max':t,'eligible':0,'unsupported':0,'invalid':0}
                active['end_raw']=processed;active['last_time']=str(t);active['time_min']=min(active['time_min'],t);active['time_max']=max(active['time_max'],t);active[name]+=1
                if progress and processed%200000==0:progress(processed)
            check(processed>0,'EMPTY_CAPTURE');check(token() is None,'EXTRA_LABELS');badraw=None;commit()
        except RefStop as e:status='STOPPED_RETAINED';error=str(e)
        except AuditError as e:
            status='STOPPED_RETAINED';error='RECORD_LIMIT' if str(e)=='record limit' else 'FILE_UNSUPPORTED_OR_QUARANTINE'
        except (ValueError,OverflowError):status='STOPPED_RETAINED';error='CONTAINER_ERROR'
    return dict(status=status,error=error,fault_raw=badraw,processed_prefix_records=processed,full_count=processed if status=='STRUCTURAL_SCOPE_PASS' else None,
        all_row_digest=record_digest.hexdigest(),segment_digest=segments_digest.hexdigest(),closed_segment_count=completed,segment_bytes=output_bytes,
        counts=dict(sorted(tally.items())),reasons=dict(sorted(reasons.items())),eligible_fragments_by_label=dict(sorted(fragment_tally.items())),first_time=None if initial is None else str(initial),last_time=None if before is None else str(before),
        time_min=None if lowest is None else str(lowest),time_max=None if highest is None else str(highest),adjacent_reversals=backward,max_running_lateness_seconds=str(largest),
        first_label1_raw=attack_start,observed_closed_segment_spans_seconds={str(i):str(durations[i]) for i in (0,1)},
        spans_are_not_verified_normal_uptime=True,segments_are_not_independent_episodes=True,feature_values_computed=0,training_ready=False)
