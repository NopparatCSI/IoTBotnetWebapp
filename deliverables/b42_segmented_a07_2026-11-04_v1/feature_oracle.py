"""Independent batch/reference arithmetic. No production extractor/parser imports.

The indexed oracle uses immutable context arrays, exact prefix sums and offline
last-occurrence range counts. A separate direct brute-force implementation checks
all synthetic records and preregistered real probes.
"""
from bisect import bisect_right
from fractions import Fraction
import math

def source_key(m):return m['src_IP']

def pair_key(m):
    return (m['IP_protocol'],frozenset(((m['src_IP'],m['src_port']),(m['dst_IP'],m['dst_port']))))

def base(m):
    return [float(m[n]) for n in ('ip_total_bytes','l4_payload_bytes','is_udp','tcp_syn','tcp_ack','tcp_fin','tcp_rst')]

def prepared(events):
    rows=[];previous=None
    for index,event in enumerate(events,1):
        t=Fraction(event['time'])
        if event['ordinal']!=index or t<0 or previous is not None and t<previous:
            raise ValueError('oracle input order/time')
        rows.append((index,t,event['metadata']));previous=t
    return rows

def brute(events,only_ordinals=None):
    rows=prepared(events);history=[];output=[]
    first=rows[0][1] if rows else None
    for ordinal,t,meta in rows:
        if meta['parse_status']=='eligible':history.append((ordinal,t,meta))
        if only_ordinals is not None and ordinal not in only_ordinals:continue
        vector=None
        if meta['parse_status']=='eligible':
            vector=base(meta)
            for width in (1,10,60):
                src=[r for r in history if t-width<r[1]<=t and source_key(r[2])==source_key(meta)]
                conv=[r for r in history if t-width<r[1]<=t and pair_key(r[2])==pair_key(meta)]
                for group in (src,conv):
                    values=[r[2]['ip_total_bytes'] for r in group]
                    mean=Fraction(sum(values),len(values))
                    variance=sum((Fraction(v)-mean)**2 for v in values)/len(values)
                    gap=Fraction(0) if len(group)==1 else t-group[-2][1]
                    vector.extend((float(len(values)),float(sum(values)),float(mean),math.sqrt(float(variance)),float(gap)))
                vector.extend((float(len({r[2]['dst_IP'] for r in src})),
                               float(len({(r[2]['IP_protocol'],r[2]['dst_port']) for r in src}))))
        output.append(dict(ordinal=ordinal,time=str(t),status=meta['parse_status'],reason=meta['reason'],
                           warmup=t-first<60,vector=vector))
    return output

class RangeCounts:
    def __init__(self,n):self.tree=[0]*(n+1);self.last={}
    def add(self,index,delta):
        p=index+1
        while p<len(self.tree):self.tree[p]+=delta;p+=p&-p
    def prefix(self,end):
        total=0;p=end
        while p:total+=self.tree[p];p-=p&-p
        return total
    def observe(self,value,index):
        if value in self.last:self.add(self.last[value],-1)
        self.add(index,1);self.last[value]=index
    def count(self,low,high):return self.prefix(high+1)-self.prefix(low)

def indexed(events):
    rows=prepared(events);groups={};positions={}
    for ordinal,t,m in rows:
        if m['parse_status']!='eligible':continue
        for tag,key in (('S',source_key(m)),('C',pair_key(m))):
            records=groups.setdefault((tag,key),[])
            positions[(tag,ordinal)]=len(records)
            records.append((ordinal,t,m))
    arrays={}
    for key,records in groups.items():
        times=[r[1] for r in records];sums=[0];squares=[0];fanout=[]
        unique_ips=RangeCounts(len(records));unique_ports=RangeCounts(len(records))
        for r,(_,t,m) in enumerate(records):
            length=m['ip_total_bytes'];sums.append(sums[-1]+length);squares.append(squares[-1]+length*length)
            if key[0]=='S':
                unique_ips.observe(m['dst_IP'],r);unique_ports.observe((m['IP_protocol'],m['dst_port']),r)
                counts=[]
                for width in (1,10,60):
                    low=bisect_right(times,t-width,0,r+1)
                    counts.append((unique_ips.count(low,r),unique_ports.count(low,r)))
                fanout.append(counts)
        arrays[key]=(times,sums,squares,fanout)
    first=rows[0][1] if rows else None;output=[]
    for ordinal,t,m in rows:
        vector=None
        if m['parse_status']=='eligible':
            vector=base(m)
            for wi,width in enumerate((1,10,60)):
                for tag,key in (('S',source_key(m)),('C',pair_key(m))):
                    times,sums,squares,_=arrays[(tag,key)];high=positions[(tag,ordinal)]
                    low=bisect_right(times,t-width,0,high+1);n=high-low+1
                    s=sums[high+1]-sums[low];q=squares[high+1]-squares[low]
                    mean=Fraction(s,n);variance=Fraction(q,n)-mean*mean
                    gap=Fraction(0) if high==low else t-times[high-1]
                    vector.extend((float(n),float(s),float(mean),math.sqrt(float(variance)),float(gap)))
                fanout=arrays[('S',source_key(m))][3][positions[('S',ordinal)]][wi]
                vector.extend(map(float,fanout))
        output.append(dict(ordinal=ordinal,time=str(t),status=m['parse_status'],reason=m['reason'],
                           warmup=t-first<60,vector=vector))
    return output

def compare(actual,expected,exact_indices):
    if len(actual)!=len(expected):raise AssertionError('oracle record count')
    comparisons=0
    for a,e in zip(actual,expected):
        for name in ('ordinal','time','status','reason','warmup'):
            if a[name]!=e[name]:raise AssertionError(('metadata',name,a['ordinal']))
        if e['vector'] is None:
            if a['vector'] is not None:raise AssertionError('unsupported has vector')
            continue
        if a['vector'] is None or len(a['vector'])!=43 or len(e['vector'])!=43:raise AssertionError('shape')
        for index,(x,y) in enumerate(zip(a['vector'],e['vector'])):
            if not isinstance(x,float) or not math.isfinite(x):raise AssertionError(('dtype/finite',index))
            if index in exact_indices:
                if x!=y:raise AssertionError(('exact',a['ordinal'],index,x,y))
            elif abs(x-y)>1e-10+1e-12*abs(y):
                raise AssertionError(('tolerance',a['ordinal'],index,x,y))
            comparisons+=1
    return comparisons
