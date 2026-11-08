"""Independent immutable-list ordering reference. No candidate imports or heap use."""
from fractions import Fraction
import hashlib,json
class ReferenceFault(Exception):
    def __init__(self,code):self.code=code;super().__init__(code)
class Reference:
    def __init__(self,config):
        self.cfg=config;self.pending=[];self.maximum=None;self.closed=None;self.last_receive=None;self.max_receive=None;self.boot=None
        self.cursor=0;self.sequence=0;self.seen={};self.state='RUNNING';self.peak=0;self.lateness=Fraction(0)
    def bad(self,code):self.state='FAULTED';raise ReferenceFault(code)
    def emit(self,reason,flush=False):
        frontier=self.maximum-Fraction(self.cfg['lateness'])
        selected=sorted([x for x in self.pending if flush or Fraction(x['time'])<frontier],key=lambda x:(Fraction(x['time']),x['raw']))
        chosen={x['raw'] for x in selected};self.pending=[x for x in self.pending if x['raw'] not in chosen];result=[]
        for row in selected:
            self.sequence+=1
            result.append(dict(emission_seq=self.sequence,raw=row['raw'],time=str(Fraction(row['time'])),packet_sha=row['packet_sha'],
                offset=row['offset'],caplen=row['caplen'],origlen=row['origlen'],metadata=row['metadata'],flush_reason=reason,
                frontier=str(frontier),closed_through=str(self.closed) if self.closed is not None else None))
        return result
    def apply(self,event):
        kind=event['kind'];live=self.cfg['live']
        if kind=='DISCONNECT':return []
        if kind=='PACKET':
            x=event['packet'];raw=x['raw'];fingerprint=json.dumps(x,sort_keys=True,separators=(',',':'))
            if raw in self.seen:
                if self.seen[raw]!=fingerprint:self.bad('RECORD_CONFLICT')
                return []
            if self.state!='RUNNING':raise ReferenceFault('EPOCH_NOT_RUNNING')
            if list(x['domain'])!=self.cfg['domain'] or x['capture']!=self.cfg['capture']:self.bad('DOMAIN_MISMATCH')
            if raw!=self.cursor+1:self.bad('ORDINAL_GAP')
            t=Fraction(x['time'])
            if t<0:self.bad('TIME_ERROR')
            if x['caplen']<0 or x['caplen']>x['origlen'] or x['caplen']>self.cfg['caplen']:self.bad('CAPLEN_ERROR')
            if any(k in ['label','prediction','true_label'] for k,v in x['metadata']):self.bad('LABEL_LEAK')
            receive=x['receive_ns'];boot=x['boot']
            if live:
                if not isinstance(receive,int) or receive<0 or not boot:self.bad('CLOCK_UNAVAILABLE')
                if self.boot is not None and self.boot!=boot:self.bad('CLOCK_EPOCH_CHANGE')
                if self.last_receive is not None and receive<self.last_receive:self.bad('CLOCK_REVERSED')
            elif receive is not None or boot is not None:self.bad('CLOCK_MODE_ERROR')
            if self.maximum is not None:
                self.lateness=max(self.lateness,self.maximum-t)
                if t<self.maximum-Fraction(self.cfg['lateness']):self.bad('LATE_BEYOND_BOUND')
                if live and t>self.maximum and t-self.maximum>Fraction(receive-self.max_receive,1000000000)+Fraction(self.cfg['clock_tolerance']):self.bad('CLOCK_STEP_FORWARD')
            if self.closed is not None and t<=self.closed:self.bad('LATE_BEYOND_BOUND')
            if len(self.pending)>=self.cfg['records'] or sum(v['caplen'] for v in self.pending)+x['caplen']>self.cfg['payload_bytes']:self.bad('BUFFER_LIMIT')
            self.seen[raw]=fingerprint;self.cursor=raw
            if live:self.last_receive=receive;self.boot=boot
            if self.maximum is None or t>self.maximum:self.maximum=t;self.max_receive=receive
            self.pending=self.pending+[dict(x)];self.peak=max(self.peak,len(self.pending));return self.emit('WATERMARK')
        if self.state!='RUNNING':raise ReferenceFault('EPOCH_NOT_RUNNING')
        if kind=='TICK':
            if not live:raise ReferenceFault('TIMER_DISABLED_OFFLINE')
            p=event['receive_ns'];b=event['boot']
            if self.boot is not None and b!=self.boot:self.bad('CLOCK_EPOCH_CHANGE')
            if self.last_receive is not None and p<self.last_receive:self.bad('CLOCK_REVERSED')
            self.last_receive=p;self.boot=b
            if self.pending and p-min(x['receive_ns'] for x in self.pending)>=self.cfg['hold_ns']:
                self.closed=self.maximum if self.closed is None else max(self.closed,self.maximum);return self.emit('HOLD_TIMEOUT',True)
            return []
        if kind in ['EOF','PREFIX_END']:
            if event['count']!=self.cursor or event['labels_count']!=self.cursor:self.bad('COUNT_MISMATCH')
            if kind=='PREFIX_END' and self.cfg['scope']!='raw_prefix_50000_engineering':self.bad('SCOPE_MISMATCH')
            out=[] if self.maximum is None else self.emit(kind,True);self.state='CLOSED';return out
        raise ReferenceFault('TRACE_SCHEMA_ERROR')

def check_trace(events,config,actual):
    ref=Reference(config);expected=[]
    for e in events:expected.extend(ref.apply(e))
    if expected!=actual:raise AssertionError('Independent ordering differs')
    return dict(status='INDEPENDENT_ORDER_PASS',records=len(actual))
