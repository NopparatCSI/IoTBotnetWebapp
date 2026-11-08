"""Bounded intake/structural feasibility only. No features, model or training access."""
import csv,hashlib,json
from collections import Counter
from fractions import Fraction
from pathlib import Path
from raw_packet_reader import records
from common_ipv4 import parse as common_parse
def network_metadata(record):
    m=common_parse(record)
    return dict(m,parse_status="eligible") if m["parse_status"]=="eligible_common_ipv4" else m
from contracts import Reject

ROLE='DEVELOPMENT_FEASIBILITY_ONLY'
class Stop(Exception):pass
def require(ok,code):
    if not ok:raise Stop(code)
def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode('ascii')
def admit(path,pinned_sha,expected_sources,*,role=ROLE):
    require(role==ROLE,'ROLE_DENIED')
    require(digest(path)==pinned_sha,'MANIFEST_SHA')
    m=json.loads(Path(path).read_text('utf-8'))
    require(m['role']==ROLE and m['training_ready'] is False and m['blind_CONFIRM_eligible'] is False,'ROLE_DENIED')
    require(m['sources']==expected_sources,'SOURCE_WHITELIST')
    lim=m['limits'];total=0;paths=set()
    for s in m['sources']:
        require(s['role']==ROLE and len(s['files'])==2,'ROLE_DENIED')
        for i,item in enumerate(s['files']):
            p=Path(item['path']).resolve();require(str(p) not in paths,'DUPLICATE_SOURCE');paths.add(str(p))
            require(0<item['bytes']<=lim['capture_bytes_per_source' if i==0 else 'label_bytes_per_source'],'SOURCE_LIMIT')
            require(p.stat().st_size==item['bytes'] and digest(p)==item['sha256'],'SOURCE_SHA');total+=item['bytes']
    require(total<=lim['total_source_bytes'],'TOTAL_SOURCE_LIMIT')
    return m

def labels(path,profile='plain01_v1'):
    require(profile in ('plain01_v1','indexed_x_1based_v1'),'LABEL_PROFILE')
    with Path(path).open('rb') as f:
        first=True;ordinal=0;header_pending=profile=='indexed_x_1based_v1'
        while True:
            b=f.readline(65)
            if not b:return
            require(len(b)<=64,'LABEL_LINE_LIMIT')
            if first and b.startswith(b'\xef\xbb\xbf'):b=b[3:]
            first=False
            if b.endswith(b'\r\n'):b=b[:-2]
            elif b.endswith(b'\n'):b=b[:-1]
            if header_pending:
                require(b==b'"","x"','LABEL_HEADER');header_pending=False;continue
            if profile=='plain01_v1':
                require(b in (b'0',b'1'),'LABEL_SCHEMA');yield int(b)
            else:
                try:row=next(csv.reader([b.decode('utf-8')],strict=True))
                except (UnicodeDecodeError,csv.Error,StopIteration):raise Stop('LABEL_SCHEMA')
                require(len(row)==2 and row[1] in ('0','1'),'LABEL_SCHEMA')
                ordinal+=1;require(row[0]==str(ordinal),'LABEL_INDEX')
                require(b==b'"'+str(ordinal).encode('ascii')+b'",'+row[1].encode('ascii'),'LABEL_SCHEMA')
                yield int(row[1])

def scan(capture,label_file,segment_path,*,maximum=16000000,output_limit=8589934592,progress=None,label_profile='plain01_v1'):
    counts=Counter();reason_counts=Counter();fragments=Counter();h=hashlib.sha256();segment_hash=hashlib.sha256()
    n=0;last=None;max_seen=None;first_time=None;low=None;backsteps=0;max_lateness=Fraction(0);first_attack=None
    segment=None;segment_count=0;spans={0:Fraction(0),1:Fraction(0)};written=0;fault_raw=None
    def close_segment(f):
        nonlocal written,segment_count
        if segment is None:return
        item=dict(segment);item['time_min']=str(item['time_min']);item['time_max']=str(item['time_max'])
        span=segment['time_max']-segment['time_min'];item['observed_span_seconds']=str(span)
        payload=canonical(item);require(written+len(payload)<=output_limit,'OUTPUT_LIMIT')
        f.write(payload);segment_hash.update(payload);written+=len(payload);segment_count+=1;spans[item['label']]+=span
    status='STRUCTURAL_SCOPE_PASS';error=None
    with Path(segment_path).open('xb') as f:
        values=labels(label_file,label_profile)
        try:
            for record in records(capture,max_records=maximum):
                fault_raw=record['ordinal'];value=next(values,None);require(value is not None,'SHORT_LABELS')
                stamp=record['time'];lag=Fraction(0) if max_seen is None else max_seen-stamp
                require(lag<=Fraction(1,100),'CLOCK_POLICY_LATE')
                meta=network_metadata(record)
                if meta.get('is_fragment')==1:fragments['eligible_fragment_label'+str(value)]+=1
                row=[record['ordinal'],record['offset'],str(stamp),record['caplen'],record['origlen'],hashlib.sha256(record['data']).hexdigest(),value,meta]
                h.update(canonical(row));n+=1
                if first_time is None:first_time=stamp
                if low is None or stamp<low:low=stamp
                if last is not None and stamp<last:backsteps+=1
                max_lateness=max(max_lateness,lag);max_seen=stamp if max_seen is None else max(max_seen,stamp);last=stamp
                if value==1 and first_attack is None:first_attack=n
                key=meta['parse_status'];counts[f'{key}_label{value}']+=1;reason_counts[f"{key}|{meta['reason'] or ''}|{value}"]+=1
                if segment is None or segment['label']!=value:
                    close_segment(f)
                    segment=dict(label=value,start_raw=n,end_raw=n,first_time=str(stamp),last_time=str(stamp),time_min=stamp,time_max=stamp,eligible=0,unsupported=0,invalid=0)
                segment['end_raw']=n;segment['last_time']=str(stamp);segment['time_min']=min(segment['time_min'],stamp);segment['time_max']=max(segment['time_max'],stamp);segment[key]+=1
                if progress and n%200000==0:progress(n)
            require(n>0,'EMPTY_CAPTURE');require(next(values,None) is None,'EXTRA_LABELS');fault_raw=None
            close_segment(f)
        except (Stop,Reject) as e:
            status='STOPPED_RETAINED';error=e.args[0] if isinstance(e,Stop) else ('FILE_UNSUPPORTED_OR_QUARANTINE' if e.code in ('FILE_UNSUPPORTED','FILE_QUARANTINE') else e.code)
        except (ValueError,OverflowError) as e:
            status='STOPPED_RETAINED';error='CONTAINER_ERROR'
        finally:
            values.close()
    return dict(status=status,error=error,fault_raw=fault_raw,processed_prefix_records=n,full_count=n if status=='STRUCTURAL_SCOPE_PASS' else None,
        all_row_digest=h.hexdigest(),segment_digest=segment_hash.hexdigest(),closed_segment_count=segment_count,segment_bytes=written,
        counts=dict(sorted(counts.items())),reasons=dict(sorted(reason_counts.items())),eligible_fragments_by_label=dict(sorted(fragments.items())),first_time=None if first_time is None else str(first_time),last_time=None if last is None else str(last),
        time_min=None if low is None else str(low),time_max=None if max_seen is None else str(max_seen),adjacent_reversals=backsteps,max_running_lateness_seconds=str(max_lateness),
        first_label1_raw=first_attack,observed_closed_segment_spans_seconds={str(k):str(v) for k,v in spans.items()},
        spans_are_not_verified_normal_uptime=True,segments_are_not_independent_episodes=True,feature_values_computed=0,training_ready=False)
