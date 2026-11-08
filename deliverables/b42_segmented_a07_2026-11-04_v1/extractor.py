"""43 causal packet features. No labels, model, scaler, or training dependency."""
from collections import Counter, deque
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from contracts import Reject, need, digest, code_bindings, write_json

ELIGIBLE_KEYS = frozenset(('parse_status','reason','IP_protocol','IP_header_bytes','L4_header_bytes',
    'src_IP','dst_IP','src_port','dst_port','ip_total_bytes','l4_payload_bytes','is_udp',
    'tcp_syn','tcp_ack','tcp_fin','tcp_rst','payload_truncated','checksum_validated'))

@dataclass(frozen=True)
class Event:
    ordinal: int
    timestamp: Fraction
    raw_sha256: str
    attributes: tuple

    @classmethod
    def make(cls,ordinal,timestamp,raw_sha256,metadata):
        need(set(metadata).issubset(ELIGIBLE_KEYS),'EVENT_SCHEMA_ERROR','labels/identity outside feature inputs')
        need(metadata.get('parse_status') in ('eligible','unsupported','invalid'),'EVENT_SCHEMA_ERROR')
        if metadata['parse_status']=='eligible':
            need(set(metadata)==ELIGIBLE_KEYS,'EVENT_SCHEMA_ERROR','eligible fields')
        else:
            need(set(metadata)=={'parse_status','reason'},'EVENT_SCHEMA_ERROR')
        return cls(ordinal,Fraction(timestamp),raw_sha256,tuple(sorted(metadata.items())))

    def serial(self):
        return dict(ordinal=self.ordinal,time=str(self.timestamp),raw_sha256=self.raw_sha256,metadata=dict(self.attributes))

    def fingerprint(self):
        return hashlib.sha256(json.dumps(self.serial(),sort_keys=True,separators=(',',':')).encode()).hexdigest()

@dataclass(frozen=True)
class Result:
    ordinal: int
    timestamp: str
    status: str
    reason: str | None
    warmup: bool
    vector: tuple | None

    def serial(self):
        return dict(ordinal=self.ordinal,time=self.timestamp,status=self.status,reason=self.reason,warmup=self.warmup,
                    vector=list(self.vector) if self.vector is not None else None)

class Window:
    def __init__(self):
        self.events=deque();self.total=0;self.squares=0
        self.destinations=Counter();self.ports=Counter()

    def prune(self,lower):
        while self.events and self.events[0][0]<=lower:
            t,length,destination,port=self.events.popleft()
            self.total-=length;self.squares-=length*length
            self.destinations[destination]-=1;self.ports[port]-=1
            if self.destinations[destination]==0:del self.destinations[destination]
            if self.ports[port]==0:del self.ports[port]

    def preview(self,t,length,destination,port):
        n=len(self.events)+1;s=self.total+length;q=self.squares+length*length
        variance=Fraction(n*q-s*s,n*n)
        need(variance>=0,'NUMERIC_ERROR')
        gap=Fraction(0) if not self.events else t-self.events[-1][0]
        return (n,s,float(Fraction(s,n)),math.sqrt(float(variance)),float(gap)),(
            len(self.destinations)+int(destination not in self.destinations),
            len(self.ports)+int(port not in self.ports))

    def add(self,t,length,destination,port):
        self.events.append((t,length,destination,port));self.total+=length;self.squares+=length*length
        self.destinations[destination]+=1;self.ports[port]+=1

class Extractor:
    def __init__(self,epoch,schema_path,schema_sha256,*,role='ENGINEERING_ONLY',max_events=1000000,
                 max_keys=100000,max_cached_records=50000,integer_limit=9007199254740991):
        need(role=='ENGINEERING_ONLY','ROLE_DENIED')
        need(digest(schema_path)==schema_sha256,'HASH_MISMATCH','schema')
        need(isinstance(epoch,(list,tuple)) and len(epoch)==3 and all(isinstance(x,str) and x for x in epoch),'EPOCH_ERROR')
        need(len(epoch[1])==64 and all(c in '0123456789abcdef' for c in epoch[1]),'EPOCH_ERROR','capture SHA')
        need(0<max_events<=1000000 and 0<max_keys<=100000 and 0<max_cached_records<=50000
             and 0<integer_limit<=9007199254740991,'LIMIT_CONFIG_ERROR')
        self.epoch=tuple(epoch);self.schema_path=str(Path(schema_path).resolve());self.schema_sha=schema_sha256
        self.bindings=code_bindings()
        self.limits=dict(max_events=max_events,max_keys=max_keys,max_cached_records=max_cached_records,integer_limit=integer_limit)
        self.sources={};self.conversations={};self.active=deque();self.seen={}
        self.last_time=None;self.first_time=None;self.last_ordinal=0;self.counts=Counter();self.stopped=False

    @staticmethod
    def keys(meta):
        source=meta['src_IP'];a=(source,meta['src_port']);b=(meta['dst_IP'],meta['dst_port'])
        return source,(meta['IP_protocol'],min(a,b),max(a,b))

    def _prune(self,t):
        while self.active and self.active[0][0]<=t-60:
            _,_,source,conversation=self.active.popleft()
            for table,key in ((self.sources,source),(self.conversations,conversation)):
                if key not in table:continue
                for width,window in zip((1,10,60),table[key]):window.prune(t-width)
                if not table[key][-1].events:del table[key]

    def process(self,event):
        need(not self.stopped,'ENGINE_STOPPED')
        need(isinstance(event,Event),'EVENT_SCHEMA_ERROR')
        fingerprint=event.fingerprint()
        if event.ordinal in self.seen:
            old_event,old_fingerprint,result=self.seen[event.ordinal]
            need(old_fingerprint==fingerprint,'RECORD_CONFLICT')
            return result
        need(event.ordinal==self.last_ordinal+1,'ORDINAL_GAP')
        need(event.timestamp>=0 and (self.last_time is None or event.timestamp>=self.last_time),'TIME_ERROR')
        need(len(event.raw_sha256)==64 and all(x in '0123456789abcdef' for x in event.raw_sha256),'EVENT_SCHEMA_ERROR')
        t=event.timestamp;meta=dict(event.attributes)
        try:
            need(len(self.seen)<self.limits['max_cached_records'],'RESOURCE_LIMIT','engineering retry-cache cap')
            self._prune(t)
            vector=None
            if meta['parse_status']=='eligible':
                source,conversation=self.keys(meta)
                source_windows=self.sources.get(source) or [Window() for _ in range(3)]
                conversation_windows=self.conversations.get(conversation) or [Window() for _ in range(3)]
                need(len(self.active)+1<=self.limits['max_events'],'RESOURCE_LIMIT','active events')
                new_keys=len(self.sources)+len(self.conversations)+(source not in self.sources)+(conversation not in self.conversations)
                need(new_keys<=self.limits['max_keys'],'RESOURCE_LIMIT','context keys')
                base=[meta[k] for k in ('ip_total_bytes','l4_payload_bytes','is_udp','tcp_syn','tcp_ack','tcp_fin','tcp_rst')]
                integers=list(base);values=list(base)
                for i,width in enumerate((1,10,60)):
                    source_windows[i].prune(t-width);conversation_windows[i].prune(t-width)
                    stats,fanout=source_windows[i].preview(t,meta['ip_total_bytes'],meta['dst_IP'],(meta['IP_protocol'],meta['dst_port']))
                    other,_=conversation_windows[i].preview(t,meta['ip_total_bytes'],meta['dst_IP'],(meta['IP_protocol'],meta['dst_port']))
                    integers.extend((stats[0],stats[1],other[0],other[1],*fanout))
                    values.extend((*stats,*other,*fanout))
                need(all(isinstance(n,int) and 0<=n<=self.limits['integer_limit'] for n in integers),'NUMERIC_LIMIT')
                vector=tuple(float(n) for n in values)
                need(len(vector)==43 and all(math.isfinite(n) for n in vector),'NUMERIC_ERROR')
                self.sources[source]=source_windows;self.conversations[conversation]=conversation_windows
                for window in source_windows+conversation_windows:
                    window.add(t,meta['ip_total_bytes'],meta['dst_IP'],(meta['IP_protocol'],meta['dst_port']))
                self.active.append((t,event.ordinal,source,conversation))
            if self.first_time is None:self.first_time=t
            result=Result(event.ordinal,str(t),meta['parse_status'],meta['reason'],t-self.first_time<60,vector)
            self.seen[event.ordinal]=(event,fingerprint,result)
            self.last_ordinal=event.ordinal;self.last_time=t;self.counts[result.status]+=1
            return result
        except Reject as error:
            if error.code in ('RESOURCE_LIMIT','NUMERIC_LIMIT','NUMERIC_ERROR'):self.stopped=True
            raise

    def checkpoint(self,path):
        need(not self.stopped,'ENGINE_STOPPED')
        need(self.bindings==code_bindings() and digest(self.schema_path)==self.schema_sha,'HASH_MISMATCH','runtime/schema/code')
        document=dict(role='ENGINEERING_ONLY',epoch=list(self.epoch),schema_path=self.schema_path,schema_sha256=self.schema_sha,
            code_bindings=self.bindings,limits=self.limits,last_ordinal=self.last_ordinal,
            last_time=str(self.last_time) if self.last_time is not None else None,
            first_time=str(self.first_time) if self.first_time is not None else None,
            active_ordinals=[x[1] for x in self.active],counts=dict(self.counts),
            seen=[dict(event=e.serial(),input_fingerprint=f,result=r.serial()) for e,f,r in self.seen.values()])
        write_json(path,document)
        return digest(path)

    @classmethod
    def restore(cls,path,expected_sha,*,epoch,schema_path,schema_sha256,role='ENGINEERING_ONLY'):
        need(role=='ENGINEERING_ONLY','ROLE_DENIED')
        need(isinstance(expected_sha,str) and len(expected_sha)==64 and digest(path)==expected_sha,'HASH_MISMATCH','checkpoint')
        document=json.loads(Path(path).read_text('utf-8'))
        need(document['role']==role and document['epoch']==list(epoch),'EPOCH_ERROR')
        need(document['code_bindings']==code_bindings() and document['schema_sha256']==schema_sha256
             and str(Path(schema_path).resolve())==document['schema_path'],'HASH_MISMATCH','checkpoint bindings')
        engine=cls(epoch,schema_path,schema_sha256,role=role,**document['limits'])
        # Replay canonical, label-free records to verify saved results and rebuild exact integer/window state.
        for row in document['seen']:
            data=row['event'];event=Event.make(data['ordinal'],Fraction(data['time']),data['raw_sha256'],data['metadata'])
            need(event.fingerprint()==row['input_fingerprint'],'CHECKPOINT_STATE_ERROR')
            result=engine.process(event)
            need(result.serial()==row['result'],'CHECKPOINT_STATE_ERROR','cached result')
        need(engine.last_ordinal==document['last_ordinal'] and
             (str(engine.last_time) if engine.last_time is not None else None)==document['last_time'] and
             (str(engine.first_time) if engine.first_time is not None else None)==document['first_time'] and
             [x[1] for x in engine.active]==document['active_ordinals'] and dict(engine.counts)==document['counts'],
             'CHECKPOINT_STATE_ERROR')
        return engine
