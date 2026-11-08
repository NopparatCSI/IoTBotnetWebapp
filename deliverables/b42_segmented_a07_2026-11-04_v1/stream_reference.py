"""Independent causal oracle using compacted prefix arrays and bisect.

Retains eligible events in (t-60,t], never the complete run. No candidate
engine/parser/ledger imports. Statistics use exact rational raw moments;
distinct destinations use last occurrences, not candidate window Counters.
"""
from collections import deque
from bisect import bisect_right
from fractions import Fraction as Q
import math
class Limit(Exception):pass
class Context:
    def __init__(self,source):self.times=[];self.seqs=[];self.s=[0];self.q=[0];self.f=[0];self.head=0;self.last={}if source else None
    def add(self,t,seq,m):
        self.times.append(t);self.seqs.append(seq);v=m['ip_total_bytes'];self.s.append(self.s[-1]+v);self.q.append(self.q[-1]+v*v);self.f.append(self.f[-1]+m['is_fragment'])
        if self.last is not None:self.last[m['dst_IP']]=(t,seq)
    def drop(self,seq,dest):
        assert self.seqs[self.head]==seq,'ORACLE_EXPIRY';self.head+=1
        if self.last is not None and self.last.get(dest,(None,None))[1]==seq:del self.last[dest]
        if self.head and 2*self.head>=len(self.times):
            h=self.head;self.times=self.times[h:];self.seqs=self.seqs[h:]
            for key in ('s','q','f'):
                values=getattr(self,key);base=values[h];setattr(self,key,[v-base for v in values[h:]])
            self.head=0
    def stats(self,t,width):
        lo=bisect_right(self.times,t-width,lo=self.head);end=len(self.times);n=end-lo;total=self.s[end]-self.s[lo];q=self.q[end]-self.q[lo];f=self.f[end]-self.f[lo]
        assert n>0
        variance=Q(q,n)-Q(total,n)**2;assert variance>=0
        gap=Q(0)if n==1 else t-self.times[-2]
        distinct=sum(stamp>t-width for stamp,_ in self.last.values())if self.last is not None else 0
        return (n,total,float(Q(total,n)),math.sqrt(float(variance)),float(gap)),float(Q(f,n)),(n,total,q,distinct,f),distinct

class StreamingReference:
    def __init__(self,epoch,*,max_events=1000000,max_keys=100000,integer_limit=9007199254740991):
        self.epoch=tuple(epoch);self.max_events=max_events;self.max_keys=max_keys;self.integer_limit=integer_limit;self.history=deque();self.sources={};self.pairs={};self.first=None;self.time=None;self.seq=0;self.terminal=None;self.peak_events=0;self.peak_allocated=0;self.peak_keys=0
    @staticmethod
    def pair(m):return (m['IP_protocol'],*sorted((m['src_IP'],m['dst_IP'])))
    def expire(self,t):
        while self.history and self.history[0][0]<=t-60:
            _,seq,m=self.history.popleft()
            for table,key in ((self.sources,m['src_IP']),(self.pairs,self.pair(m))):
                ctx=table[key];ctx.drop(seq,m['dst_IP'])
                if not ctx.times:del table[key]
    def process(self,e):
        assert set(e)=={'emission_seq','raw_ordinal','time','packet_sha256','epoch','metadata'}and tuple(e['epoch'])==self.epoch,'ORACLE_EVENT'
        assert type(e['emission_seq'])is int and e['emission_seq']==self.seq+1 and type(e['raw_ordinal'])is int and e['raw_ordinal']>0,'ORACLE_SEQUENCE'
        assert not isinstance(e['time'],(bool,float)),'ORACLE_TIME';t=Q(e['time']);assert t>=0 and(self.time is None or t>=self.time),'ORACLE_TIME'
        self.seq+=1;self.time=t;m=dict(e['metadata']);vector=None
        if self.terminal:return self.fault(e,'EPOCH_FAULTED')
        self.expire(t)
        if m['parse_status']=='eligible_common_ipv4':
            source=m['src_IP'];pair=self.pair(m);keys=len(self.sources)+len(self.pairs)+int(source not in self.sources)+int(pair not in self.pairs)
            if len(self.history)+1>self.max_events or keys>self.max_keys:self.terminal='RESOURCE_LIMIT';return self.fault(e,self.terminal)
            a=self.sources.setdefault(source,Context(True));b=self.pairs.setdefault(pair,Context(False));a.add(t,self.seq,m);b.add(t,self.seq,m);self.history.append((t,self.seq,m))
            vector=[m[k]for k in ('ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes')];integers=list(vector)
            for width in (1,10,60):
                x,f,ints,d=a.stats(t,width);y,_,others,_=b.stats(t,width);vector.extend((*x,*y,d,f));integers.extend((*ints,*others))
            if any(v<0 or v>self.integer_limit for v in integers):self.terminal='NUMERIC_LIMIT';return self.fault(e,self.terminal)
            vector=[float(v)for v in vector]
            if self.first is None:self.first=t
        else:assert m['parse_status']in ('unsupported','invalid'),'ORACLE_STATUS'
        self.observe();warm=self.first is None or t-self.first<60
        return dict(emission_seq=e['emission_seq'],raw_ordinal=e['raw_ordinal'],time=str(t),status=m['parse_status'],reason=m['reason'],warmup=warm,
            ml_availability='UNAVAILABLE_INPUT'if vector is None else 'UNAVAILABLE_WARMUP'if warm else 'NO_MODEL_CONNECTED',vector=vector)
    @staticmethod
    def fault(e,code):return dict(emission_seq=e['emission_seq'],raw_ordinal=e['raw_ordinal'],time=str(Q(e['time'])),status='unavailable',reason=code,warmup=True,ml_availability='UNAVAILABLE_FAULT',vector=None)
    def observe(self):
        allocated=sum(len(c.times)for table in (self.sources,self.pairs)for c in table.values());keys=len(self.sources)+len(self.pairs)
        assert allocated<=4*len(self.history),'ORACLE_STORAGE_BOUND'
        self.peak_events=max(self.peak_events,len(self.history));self.peak_allocated=max(self.peak_allocated,allocated);self.peak_keys=max(self.peak_keys,keys)
    def summary(self):
        self.observe();return dict(retained_events=len(self.history),allocated_context_events=sum(len(c.times)for table in (self.sources,self.pairs)for c in table.values()),context_keys=len(self.sources)+len(self.pairs),peak_retained_events=self.peak_events,peak_allocated_context_events=self.peak_allocated,peak_context_keys=self.peak_keys,terminal=self.terminal,complete_run_history_retained=False)
    def direct_vector(self,e):
        m=e['metadata'];t=Q(e['time'])
        if m['parse_status']!='eligible_common_ipv4':return None
        out=[m[k]for k in ('ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes')]
        for width in (1,10,60):
            windows=[]
            for same in (lambda v:v['src_IP']==m['src_IP'],lambda v:self.pair(v)==self.pair(m)):
                rows=[(time,v)for time,_,v in self.history if t-width<time<=t and same(v)];windows.append(rows);n=len(rows);lengths=[v['ip_total_bytes']for _,v in rows];total=sum(lengths)
                variance=Q(sum((x*n-total)**2 for x in lengths),n*n*n);gap=Q(0)if n==1 else t-rows[-2][0]
                out.extend((n,total,float(Q(total,n)),math.sqrt(float(variance)),float(gap)))
            source=windows[0];out.extend((len({v['dst_IP']for _,v in source}),float(Q(sum(v['is_fragment']for _,v in source),len(source)))))
        return [float(v)for v in out]
