"""Independent offline B42 reference: per-context prefix sums and last-occurrence Fenwick.

No candidate parser, engine or deque/window implementation is imported.
"""
from bisect import bisect_right
from fractions import Fraction as Q
import math

class Fenwick:
    def __init__(self,n):self.tree=[0]*(n+1)
    def add(self,i,value):
        while i<len(self.tree):self.tree[i]+=value;i+=i&-i
    def prefix(self,n):
        answer=0
        while n:answer+=self.tree[n];n-=n&-n
        return answer
class Context:
    def __init__(self,items,source):
        self.times=[t for t,_,_ in items];self.s=[0];self.q=[0];self.f=[0];self.items=items;self.distinct=[]
        for t,index,m in items:
            n=m['ip_total_bytes'];self.s.append(self.s[-1]+n);self.q.append(self.q[-1]+n*n);self.f.append(self.f[-1]+m['is_fragment'])
        if source:
            bit=Fenwick(len(items));previous={}
            for pos,(t,index,m) in enumerate(items):
                dest=m['dst_IP']
                if dest in previous:bit.add(previous[dest]+1,-1)
                bit.add(pos+1,1);previous[dest]=pos
                values=[]
                for width in (1,10,60):
                    left=bisect_right(self.times,t-width,0,pos+1)
                    values.append(bit.prefix(pos+1)-bit.prefix(left))
                self.distinct.append(values)
    def stats(self,pos,t,width):
        right=pos+1;left=bisect_right(self.times,t-width,0,right);n=right-left
        total=self.s[right]-self.s[left];squares=self.q[right]-self.q[left]
        gap=Q(0) if n<2 else t-self.times[right-2]
        return (n,total,float(Q(total,n)),math.sqrt(float(Q(n*squares-total*total,n*n))),float(gap)),float(Q(self.f[right]-self.f[left],n))

class IndexedReference:
    def __init__(self,events):
        self.events=events;self.source_pos={};self.conv_pos={};sources={};convs={};self.first=[];first=None;previous=None;raw=set()
        for i,e in enumerate(events):
            assert e['emission_seq']==i+1 and e['raw_ordinal'] not in raw
            raw.add(e['raw_ordinal']);t=Q(e['time']);assert previous is None or t>=previous;previous=t;m=e['metadata']
            if m['parse_status']=='eligible_common_ipv4':
                if first is None:first=t
                source=m['src_IP'];conv=(m['IP_protocol'],*sorted((m['src_IP'],m['dst_IP'])))
                source_items=sources.setdefault(source,[]);conv_items=convs.setdefault(conv,[])
                self.source_pos[i]=(source,len(source_items));self.conv_pos[i]=(conv,len(conv_items));item=(t,i,m)
                source_items.append(item);conv_items.append(item)
            self.first.append(first)
        self.sources={k:Context(v,True) for k,v in sources.items()};self.conversations={k:Context(v,False) for k,v in convs.items()}
    def vector(self,i):
        e=self.events[i];m=e['metadata']
        if m['parse_status']!='eligible_common_ipv4':return None
        t=Q(e['time']);out=[m[k] for k in ('ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes')]
        source,pos=self.source_pos[i];conv,otherpos=self.conv_pos[i];a=self.sources[source];b=self.conversations[conv]
        for j,width in enumerate((1,10,60)):
            stats,fraction=a.stats(pos,t,width);other,_=b.stats(otherpos,t,width)
            out.extend((*stats,*other,a.distinct[pos][j],fraction))
        assert len(out)==42
        return [float(x) for x in out]
    def result(self,i):
        e=self.events[i];m=e['metadata'];v=self.vector(i);t=Q(e['time']);first=self.first[i]
        warmup=first is None or t-first<60
        return dict(emission_seq=e['emission_seq'],raw_ordinal=e['raw_ordinal'],time=str(t),status=m['parse_status'],reason=m['reason'],warmup=warmup,
            ml_availability='UNAVAILABLE_INPUT' if v is None else 'UNAVAILABLE_WARMUP' if warmup else 'NO_MODEL_CONNECTED',vector=v)

def brute_vector(events,i):
    """Direct context/time filtering and integer scaled deviations, no prefix tables or tree."""
    e=events[i];m=e['metadata']
    if m['parse_status']!='eligible_common_ipv4':return None
    t=Q(e['time']);history=[(Q(x['time']),x['metadata']) for x in events[:i+1] if x['metadata']['parse_status']=='eligible_common_ipv4']
    source=[x for x in history if x[1]['src_IP']==m['src_IP']]
    pair=tuple(sorted((m['src_IP'],m['dst_IP'])))
    conversation=[x for x in history if x[1]['IP_protocol']==m['IP_protocol'] and tuple(sorted((x[1]['src_IP'],x[1]['dst_IP'])))==pair]
    out=[m[k] for k in ('ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes')]
    for width in (1,10,60):
        s=[x for x in source if t-width<x[0]<=t];c=[x for x in conversation if t-width<x[0]<=t]
        for window in (s,c):
            values=[x[1]['ip_total_bytes'] for x in window];n=len(values);total=sum(values)
            deviation=sum((x*n-total)**2 for x in values);variance=Q(deviation,n*n*n)
            gap=Q(0) if n<2 else t-window[-2][0]
            out.extend((n,total,float(Q(total,n)),math.sqrt(float(variance)),float(gap)))
        out.extend((len({x[1]['dst_IP'] for x in s}),float(Q(sum(x[1]['is_fragment'] for x in s),len(s)))))
    return [float(x) for x in out]

def probes(raw_count):return set(range(1,min(64,raw_count)+1))|set(range(257,raw_count+1,257))|({raw_count} if raw_count else set())
