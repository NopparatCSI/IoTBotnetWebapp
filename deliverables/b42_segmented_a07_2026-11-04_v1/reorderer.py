"""Bounded heap ordering. Labels never enter comparison or feature metadata."""
from dataclasses import dataclass,asdict,replace
from fractions import Fraction
import hashlib,heapq,json

def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False)
class Fault(Exception):
    def __init__(self,code):self.code=code;super().__init__(code)
@dataclass(frozen=True)
class Config:
    lateness:Fraction=Fraction(1,100)
    hold_ns:int=1000000000
    clock_tolerance:Fraction=Fraction(1)
    records:int=100000
    payload_bytes:int=67108864
    spool_bytes:int=2147483648
    caplen:int=16777216
    live:bool=False
    role:str='ENGINEERING_ONLY'
    schema_sha:str='0'*64
    policy_sha:str='0'*64
    domain:tuple=('sensor','interface','clock','capture')
    capture:str='0'*64
    scope:str='full_capture_validation'
    def check(self):
        if self.role!='ENGINEERING_ONLY':raise Fault('ROLE_DENIED')
        if self.lateness!=Fraction(1,100) or self.hold_ns!=1000000000:raise Fault('POLICY_MISMATCH')
        if any(n<=0 for n in [self.records,self.payload_bytes,self.spool_bytes,self.caplen]):raise Fault('CONFIG_ERROR')
        if len(self.schema_sha)!=64 or len(self.policy_sha)!=64 or len(self.domain)!=4 or any(v not in '0123456789abcdef' for v in self.schema_sha+self.policy_sha):raise Fault('BINDING_ERROR')
    def serial(self):
        v=asdict(self);v['lateness']=str(self.lateness);v['clock_tolerance']=str(self.clock_tolerance);v['domain']=list(self.domain);return v
@dataclass(frozen=True)
class Packet:
    raw:int
    time:Fraction
    packet_sha:str
    caplen:int
    origlen:int
    offset:int=0
    receive_ns:int|None=None
    boot:str|None=None
    metadata:tuple=()
    domain:tuple=('sensor','interface','clock','capture')
    capture:str='0'*64
    def serial(self):
        v=asdict(self);v['time']=str(self.time);v['metadata']=[list(x) for x in self.metadata];return v
    @classmethod
    def parse(cls,v):
        keys=set(cls.__dataclass_fields__)
        if set(v)!=keys:raise Fault('PACKET_SCHEMA_ERROR')
        try:return cls(**dict(v,time=Fraction(v['time']),metadata=tuple(tuple(x) for x in v['metadata']),domain=tuple(v['domain'])))
        except (ValueError,TypeError,ZeroDivisionError):raise Fault('PACKET_SCHEMA_ERROR')
    def fingerprint(self):return hashlib.sha256(canonical(self.serial()).encode()).hexdigest()

class Reorderer:
    def __init__(self,config=Config()):
        config.check();self.config=config;self.state='RUNNING';self.Q=[];self.M=None;self.C=None;self.pM=None;self.p=None;self.boot=None
        self.last_raw=0;self.seq=0;self.payload=0;self.seen={};self.receipts={};self.faults=[];self.last_key=None
        self.peak_records=0;self.peak_payload=0;self.max_lateness=Fraction(0);self.reordered=0;self.timer_flushes=0;self.rejected={};self.current_packet=None
    @property
    def W(self):return None if self.M is None else self.M-self.config.lateness
    def fail(self,code,raw=None):
        if raw is not None and self.current_packet is not None and raw not in self.seen and raw not in self.rejected:self.rejected[raw]=(self.current_packet.fingerprint(),code)
        self.state='FAULTED';self.faults.append(dict(code=code,raw=raw,status='UNSCORED_DATA_OR_SYSTEM_FAULT'));raise Fault(code)
    def clock(self,p,boot):
        if not self.config.live:
            if p is not None or boot is not None:self.fail('CLOCK_MODE_ERROR')
            return
        if not isinstance(p,int) or p<0 or not boot:self.fail('CLOCK_UNAVAILABLE')
        if self.boot is not None and boot!=self.boot:self.fail('CLOCK_EPOCH_CHANGE')
        if self.p is not None and p<self.p:self.fail('CLOCK_REVERSED')
    def pop(self,reason,all_pending=False):
        rows=[];frontier=self.W
        while self.Q and (all_pending or self.Q[0][0]<frontier):
            t,raw,packet=heapq.heappop(self.Q);self.payload-=packet.caplen;self.seq+=1
            if self.last_key is not None and (t,raw)<self.last_key:self.fail('ORDER_INVARIANT')
            self.last_key=(t,raw);self.receipts[raw]=self.seq
            rows.append(dict(emission_seq=self.seq,raw=raw,time=str(t),packet_sha=packet.packet_sha,offset=packet.offset,
                caplen=packet.caplen,origlen=packet.origlen,metadata=[list(x) for x in packet.metadata],flush_reason=reason,
                frontier=str(frontier) if frontier is not None else None,closed_through=str(self.C) if self.C is not None else None))
            self.reordered+=int(raw!=self.seq)
        return rows
    def push(self,packet):
        if not isinstance(packet,Packet):raise Fault('PACKET_SCHEMA_ERROR')
        fp=packet.fingerprint()
        self.current_packet=packet
        if packet.raw in self.rejected:
            old,code=self.rejected[packet.raw]
            if old!=fp:self.fail('RECORD_CONFLICT',packet.raw)
            raise Fault(code)
        if packet.raw in self.seen:
            if self.seen[packet.raw]!=fp:self.fail('RECORD_CONFLICT',packet.raw)
            return []
        if self.state!='RUNNING':raise Fault('EPOCH_NOT_RUNNING')
        if packet.domain!=self.config.domain or packet.capture!=self.config.capture:self.fail('DOMAIN_MISMATCH',packet.raw)
        if type(packet.raw) is not int or not isinstance(packet.time,Fraction):self.fail('PACKET_SCHEMA_ERROR',packet.raw)
        if packet.raw!=self.last_raw+1:self.fail('ORDINAL_GAP',packet.raw)
        if packet.time<0:self.fail('TIME_ERROR',packet.raw)
        if not 0<=packet.caplen<=packet.origlen or packet.caplen>self.config.caplen:self.fail('CAPLEN_ERROR',packet.raw)
        if len(packet.packet_sha)!=64 or any(x not in '0123456789abcdef' for x in packet.packet_sha):self.fail('PACKET_SHA_ERROR',packet.raw)
        if any(k in ['label','prediction','true_label'] for k,v in packet.metadata):self.fail('LABEL_LEAK',packet.raw)
        self.clock(packet.receive_ns,packet.boot)
        W=self.W
        if self.M is not None:self.max_lateness=max(self.max_lateness,self.M-packet.time)
        if (W is not None and packet.time<W) or (self.C is not None and packet.time<=self.C):self.fail('LATE_BEYOND_BOUND',packet.raw)
        if self.config.live and self.M is not None and packet.time>self.M:
            if packet.time-self.M>Fraction(packet.receive_ns-self.pM,1000000000)+self.config.clock_tolerance:self.fail('CLOCK_STEP_FORWARD',packet.raw)
        if len(self.Q)+1>self.config.records or self.payload+packet.caplen>self.config.payload_bytes:self.fail('BUFFER_LIMIT',packet.raw)
        self.seen[packet.raw]=fp;self.receipts[packet.raw]=None;self.last_raw=packet.raw
        if self.config.live:self.p=packet.receive_ns;self.boot=packet.boot
        if self.M is None or packet.time>self.M:self.M=packet.time;self.pM=packet.receive_ns
        heapq.heappush(self.Q,(packet.time,packet.raw,packet));self.payload+=packet.caplen
        self.peak_records=max(self.peak_records,len(self.Q));self.peak_payload=max(self.peak_payload,self.payload)
        return self.pop('WATERMARK')
    def tick(self,p,boot):
        if self.state!='RUNNING':raise Fault('EPOCH_NOT_RUNNING')
        if not self.config.live:raise Fault('TIMER_DISABLED_OFFLINE')
        self.clock(p,boot);self.p=p;self.boot=boot
        if self.Q and p-min(x[2].receive_ns for x in self.Q)>=self.config.hold_ns:
            self.C=self.M if self.C is None else max(self.C,self.M);self.timer_flushes+=1
            return self.pop('HOLD_TIMEOUT',True)
        return []
    def finish(self,total,labels_total,kind='EOF'):
        if self.state!='RUNNING':raise Fault('EPOCH_NOT_RUNNING')
        if kind not in ['EOF','PREFIX_END']:raise Fault('EOF_PROOF_REQUIRED')
        if total!=self.last_raw or labels_total!=total:self.fail('COUNT_MISMATCH')
        if kind=='PREFIX_END' and self.config.scope!='raw_prefix_50000_engineering':self.fail('SCOPE_MISMATCH')
        self.state='DRAINING';rows=self.pop(kind,True);self.state='CLOSED';return rows
    def disconnect(self):return []
    def summary(self):
        return dict(state=self.state,received=len(self.seen)+len(self.rejected),accepted=self.last_raw,rejected=len(self.rejected),emitted=self.seq,pending=len(self.Q),payload=self.payload,
            M=str(self.M) if self.M is not None else None,W=str(self.W) if self.W is not None else None,C=str(self.C) if self.C is not None else None,
            peak_records=self.peak_records,peak_payload=self.peak_payload,max_lateness_seconds=str(self.max_lateness),
            reordered_positions=self.reordered,timer_flushes=self.timer_flushes,faults=self.faults)
    def apply(self,event):
        kind=event['kind']
        if kind=='PACKET':return self.push(Packet.parse(event['packet']))
        if kind=='TICK':return self.tick(event['receive_ns'],event['boot'])
        if kind in ['EOF','PREFIX_END']:return self.finish(event['count'],event['labels_count'],kind)
        if kind=='DISCONNECT':return self.disconnect()
        raise Fault('TRACE_SCHEMA_ERROR')
