"""42 common-IPv4 features with preflight limits and exact causal window sums."""
from collections import Counter,deque
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib,math
from pathlib import Path
from common_contract import *
from common_ipv4 import META

@dataclass(frozen=True)
class Event:
    emission_seq:int
    raw_ordinal:int
    timestamp:F
    packet_sha256:str
    epoch:tuple
    attributes:tuple
    @classmethod
    def make(cls,seq,raw,time,packet_sha,epoch,metadata):
        need(type(seq)is int and seq>0 and type(raw)is int and raw>0,'EVENT_SCHEMA_ERROR')
        need(not isinstance(time,(float,bool)),'EVENT_SCHEMA_ERROR','exact rational timestamp required')
        try:t=F(time)
        except (ValueError,TypeError,ZeroDivisionError):raise Fault('EVENT_SCHEMA_ERROR')
        need(t>=0 and hexsha(packet_sha) and epoch_ok(epoch),'EVENT_SCHEMA_ERROR')
        m=metadata;status=m.get('parse_status')
        need(status in ('eligible_common_ipv4','unsupported','invalid'),'EVENT_SCHEMA_ERROR')
        if status=='eligible_common_ipv4':
            need(set(m)==META and m['reason'] is None,'EVENT_SCHEMA_ERROR','no labels/ports/flags')
            ints=['IP_protocol','src_IP','dst_IP','ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes']
            need(all(type(m[k])is int for k in ints),'EVENT_SCHEMA_ERROR')
            need(m['IP_protocol'] in (6,17) and 0<=m['src_IP']<2**32 and 0<=m['dst_IP']<2**32,'EVENT_SCHEMA_ERROR')
            need(20<=m['ip_header_bytes']<=60 and m['ip_header_bytes']%4==0 and m['ip_header_bytes']<=m['ip_total_bytes']<=65535,'EVENT_SCHEMA_ERROR')
            need(m['is_udp']==int(m['IP_protocol']==17) and m['more_fragments'] in (0,1) and m['is_fragment'] in (0,1),'EVENT_SCHEMA_ERROR')
            offset=m['fragment_offset_bytes'];mf=m['more_fragments'];payload=m['ip_total_bytes']-m['ip_header_bytes']
            need(0<=offset<=65528 and offset%8==0 and m['is_fragment']==int(bool(offset or mf)),'EVENT_SCHEMA_ERROR')
            need(not m['is_fragment'] or payload>0 and (not mf or payload%8==0) and offset+payload<=65515,'EVENT_SCHEMA_ERROR')
            need(type(m['payload_truncated'])is bool and m['checksum_validated'] is False and m['transport_validated'] is False,'EVENT_SCHEMA_ERROR')
        else:need(set(m)=={'parse_status','reason'} and type(m['reason'])is str and m['reason'],'EVENT_SCHEMA_ERROR')
        return cls(seq,raw,t,packet_sha,tuple(epoch),tuple(sorted(m.items())))
    def serial(self):return dict(emission_seq=self.emission_seq,raw_ordinal=self.raw_ordinal,time=str(self.timestamp),packet_sha256=self.packet_sha256,epoch=list(self.epoch),metadata=dict(self.attributes))
    @classmethod
    def decode(cls,v):
        need(set(v)=={'emission_seq','raw_ordinal','time','packet_sha256','epoch','metadata'},'EVENT_SCHEMA_ERROR')
        return cls.make(v['emission_seq'],v['raw_ordinal'],v['time'],v['packet_sha256'],v['epoch'],v['metadata'])
    def fingerprint(self):return hashlib.sha256(canonical(self.serial())).hexdigest()

@dataclass(frozen=True)
class Result:
    emission_seq:int
    raw_ordinal:int
    time:str
    status:str
    reason:str|None
    warmup:bool
    ml_availability:str
    vector:tuple|None
    def serial(self):
        return dict(emission_seq=self.emission_seq,raw_ordinal=self.raw_ordinal,time=self.time,status=self.status,reason=self.reason,warmup=self.warmup,
            ml_availability=self.ml_availability,vector=list(self.vector) if self.vector is not None else None)

class Window:
    def __init__(self):self.events=deque();self.total=0;self.squares=0;self.fragments=0;self.destinations=Counter()
    def prune(self,lower):
        while self.events and self.events[0][0]<=lower:
            t,seq,length,dest,frag=self.events.popleft();self.total-=length;self.squares-=length*length;self.fragments-=frag;self.destinations[dest]-=1
            if self.destinations[dest]==0:del self.destinations[dest]
    def preview(self,t,width,length,destination,frag):
        expired=0;old_sum=0;old_q=0;old_frag=0;old_dest=Counter()
        for e in self.events:
            if e[0]>t-width:break
            expired+=1;old_sum+=e[2];old_q+=e[2]**2;old_dest[e[3]]+=1;old_frag+=e[4]
        n=len(self.events)-expired+1;s=self.total-old_sum+length;q=self.squares-old_q+length*length
        numerator=n*q-s*s;need(numerator>=0,'NUMERIC_ERROR')
        gap=F(0) if n==1 else t-self.events[-1][0]
        distinct=len(self.destinations)-sum(self.destinations[k]==v for k,v in old_dest.items())+int(self.destinations[destination]-old_dest[destination]==0)
        fragments=self.fragments-old_frag+frag
        return (n,s,float(F(s,n)),math.sqrt(float(F(numerator,n*n))),float(gap)),distinct,float(F(fragments,n)),(n,s,q,distinct,fragments)
    def add(self,t,seq,length,destination,frag):
        self.events.append((t,seq,length,destination,frag));self.total+=length;self.squares+=length*length;self.fragments+=frag;self.destinations[destination]+=1
    def snapshot(self):return dict(events=[(str(t),s,n,d,f) for t,s,n,d,f in self.events],total=self.total,squares=self.squares,fragments=self.fragments,destinations=sorted(self.destinations.items()))

class Engine:
    def __init__(self,epoch,*,role=ROLE,grant=None,schema_path=SCHEMA,schema_sha256=None,max_events=1000000,max_keys=100000,max_cache=50000,integer_limit=9007199254740991):
        need(epoch_ok(epoch),'EPOCH_ERROR');self.grant_binding=authorize_role(role,epoch,grant);self.role=role;self.grant=grant
        self.schema_sha=check_schema(schema_path,schema_sha256);self.schema_path=str(Path(schema_path).resolve());self.code=bindings()
        need(all(type(x)is int for x in (max_events,max_keys,max_cache,integer_limit)) and 0<max_events<=1000000 and 0<max_keys<=100000 and 0<max_cache<=50000 and 0<integer_limit<=9007199254740991,'LIMIT_CONFIG_ERROR')
        self.limits=dict(max_events=max_events,max_keys=max_keys,max_cache=max_cache,integer_limit=integer_limit)
        self.epoch=tuple(epoch);self.sources={};self.conversations={};self.active=deque();self.seen={};self.counts=Counter()
        self.last_seq=0;self.last_time=None;self.first_time=None;self.stopped=False;self.fault_reason=None
    @staticmethod
    def keys(m):return m['src_IP'],(m['IP_protocol'],min(m['src_IP'],m['dst_IP']),max(m['src_IP'],m['dst_IP']))
    def expired(self,t):
        sources=Counter();convs=Counter();number=0
        for stamp,seq,source,conversation in self.active:
            if stamp>t-60:break
            sources[source]+=1;convs[conversation]+=1;number+=1
        dead_sources={k for k,n in sources.items() if len(self.sources[k][2].events)==n}
        dead_convs={k for k,n in convs.items() if len(self.conversations[k][2].events)==n}
        return number,dead_sources,dead_convs
    def prune(self,t):
        while self.active and self.active[0][0]<=t-60:
            _,_,source,conversation=self.active.popleft()
            for table,key in ((self.sources,source),(self.conversations,conversation)):
                if key not in table:continue
                for width,w in zip((1,10,60),table[key]):w.prune(t-width)
                if not table[key][2].events:del table[key]
    def process(self,event):
        need(isinstance(event,Event),'EVENT_SCHEMA_ERROR')
        need(type(event.timestamp)is F and event==Event.decode(event.serial()),'EVENT_SCHEMA_ERROR','use canonical immutable Event')
        need(event.epoch==self.epoch,'EPOCH_ERROR')
        if self.grant is not None:self.grant.check_event(event.raw_ordinal,event.emission_seq)
        fingerprint=event.fingerprint()
        if event.raw_ordinal in self.seen:
            old,fp,result=self.seen[event.raw_ordinal];need(fp==fingerprint,'RECORD_CONFLICT');return result
        need(not self.stopped,'ENGINE_STOPPED')
        need(event.emission_seq==self.last_seq+1,'ORDINAL_GAP')
        need(self.last_time is None or event.timestamp>=self.last_time,'TIME_ERROR')
        t=event.timestamp;m=dict(event.attributes);vector=None
        try:
            need(len(self.seen)<self.limits['max_cache'],'RESOURCE_LIMIT','bounded synthetic retry-cache')
            if m['parse_status']=='eligible_common_ipv4':
                source,conversation=self.keys(m);expired,dead_source,dead_conv=self.expired(t)
                need(len(self.active)-expired+1<=self.limits['max_events'],'RESOURCE_LIMIT','active records')
                keys=len(self.sources)+len(self.conversations)-len(dead_source)-len(dead_conv)
                keys+=int(source not in self.sources or source in dead_source)+int(conversation not in self.conversations or conversation in dead_conv)
                need(keys<=self.limits['max_keys'],'RESOURCE_LIMIT','context keys')
                sw=self.sources.get(source) or [Window() for _ in range(3)];cw=self.conversations.get(conversation) or [Window() for _ in range(3)]
                base=[m[k] for k in ['ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes']]
                values=list(base);integers=list(base)
                for i,width in enumerate((1,10,60)):
                    stats,destinations,fraction,ints=sw[i].preview(t,width,m['ip_total_bytes'],m['dst_IP'],m['is_fragment'])
                    other,_,_,otherints=cw[i].preview(t,width,m['ip_total_bytes'],m['dst_IP'],m['is_fragment'])
                    values.extend((*stats,*other,destinations,fraction));integers.extend((*ints,*otherints))
                need(all(0<=n<=self.limits['integer_limit'] for n in integers),'NUMERIC_LIMIT')
                vector=tuple(float(v) for v in values);need(len(vector)==42 and all(math.isfinite(v) for v in vector),'NUMERIC_ERROR')
                # Commit only after all previews, resource checks and numeric checks succeed.
                self.prune(t)
                for windows in (sw,cw):
                    for width,w in zip((1,10,60),windows):w.prune(t-width);w.add(t,event.emission_seq,m['ip_total_bytes'],m['dst_IP'],m['is_fragment'])
                self.sources[source]=sw;self.conversations[conversation]=cw;self.active.append((t,event.emission_seq,source,conversation))
                if self.first_time is None:self.first_time=t
            warmup=self.first_time is None or t-self.first_time<60
            availability='UNAVAILABLE_INPUT' if vector is None else 'UNAVAILABLE_WARMUP' if warmup else 'NO_MODEL_CONNECTED'
            result=Result(event.emission_seq,event.raw_ordinal,str(t),m['parse_status'],m['reason'],warmup,availability,vector)
            self.seen[event.raw_ordinal]=(event,fingerprint,result);self.last_seq=event.emission_seq;self.last_time=t;self.counts[m['parse_status']]+=1
            return result
        except Fault as e:
            if e.code in ('RESOURCE_LIMIT','NUMERIC_LIMIT','NUMERIC_ERROR'):self.stopped=True;self.fault_reason=e.code
            raise
    def snapshot(self):
        return dict(epoch=list(self.epoch),limits=dict(self.limits),last_seq=self.last_seq,last_time=None if self.last_time is None else str(self.last_time),first_time=None if self.first_time is None else str(self.first_time),
            active=[(str(t),seq,s,list(c)) for t,seq,s,c in self.active],sources=[(s,[w.snapshot() for w in ws]) for s,ws in sorted(self.sources.items())],
            conversations=[(list(c),[w.snapshot() for w in ws]) for c,ws in sorted(self.conversations.items())],counts=dict(self.counts),stopped=self.stopped,fault_reason=self.fault_reason,
            seen=[dict(event=e.serial(),fingerprint=fp,result=r.serial()) for e,fp,r in self.seen.values()])
    def checkpoint(self,path):
        need(not self.stopped,'ENGINE_STOPPED');need(bindings()==self.code and sha(self.schema_path)==self.schema_sha,'HASH_MISMATCH')
        value=dict(role=self.role,grant=self.grant_binding,code=self.code,schema_sha=self.schema_sha,snapshot=self.snapshot());save(path,value);return sha(path)
    @classmethod
    def restore(cls,path,expected_sha,*,epoch,role=ROLE,grant=None,schema_path=SCHEMA,schema_sha256=None):
        grant_binding=authorize_role(role,epoch,grant);need(sha(path)==expected_sha,'HASH_MISMATCH')
        value=read(path);need(value['role']==role and value['grant']==grant_binding and value['code']==bindings(),'HASH_MISMATCH')
        need(value['schema_sha']==check_schema(schema_path,schema_sha256),'SCHEMA_BINDING_ERROR')
        saved=value['snapshot'];need(saved['epoch']==list(epoch),'EPOCH_ERROR')
        engine=cls(epoch,role=role,grant=grant,schema_path=schema_path,schema_sha256=schema_sha256,**saved['limits'])
        for row in saved['seen']:
            event=Event.decode(row['event']);need(event.fingerprint()==row['fingerprint'],'CHECKPOINT_STATE_ERROR')
            need(engine.process(event).serial()==row['result'],'CHECKPOINT_STATE_ERROR')
        need(canonical(engine.snapshot())==canonical(saved),'CHECKPOINT_STATE_ERROR')
        return engine
