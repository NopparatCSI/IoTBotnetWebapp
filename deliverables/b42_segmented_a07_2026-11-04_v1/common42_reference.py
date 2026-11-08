"""Independent struct decoder plus direct rational brute-force window oracle.

No imports from candidate parser or feature engine. Synthetic cap limits oracle history.
"""
import hashlib,json,math,struct
from fractions import Fraction as Q

def parse_reference(record):
    expected={'ordinal','offset','time','caplen','origlen','data'}
    if set(record) not in (expected,expected|{'interface','linktype'}):raise ValueError('INPUT_SCHEMA_ERROR')
    if 'interface' in record and (type(record['interface'])is not int or record['interface']!=0 or type(record['linktype'])is not int or record['linktype']!=1):raise ValueError('INPUT_DOMAIN_ERROR')
    if type(record['ordinal'])is not int or record['ordinal']<=0 or type(record['offset'])is not int or record['offset']<0 or type(record['data'])is not bytes:raise ValueError('INPUT_SCHEMA_ERROR')
    raw=record['data'];n=record['caplen'];wire=record['origlen']
    def fail(s,r):return {'parse_status':s,'reason':r}
    if type(n)is not int or type(wire)is not int or n<0 or n>wire or n!=len(raw) or n>16*1024*1024:return fail('invalid','record_lengths')
    if n<14:return fail('invalid','short_ethernet')
    if struct.unpack_from('!H',raw,12)[0]!=0x800:return fail('unsupported','ethertype')
    if n<34:return fail('invalid','short_ipv4')
    v,_,total,ident,flags,ttl,proto,checksum,source,target=struct.unpack_from('!BBHHHBBHII',raw,14)
    header=(v%16)*4
    if v//16!=4 or header<20 or header>60 or n-header<14 or total<header or total+14>wire:return fail('invalid','ipv4_lengths')
    df=(flags//16384)%2;more=(flags//8192)%2;position=8*(flags%8192);fragment=int(more!=0 or position!=0)
    if flags>=32768 or df==1 and fragment==1:return fail('invalid','fragment_flags')
    if proto!=6 and proto!=17:return fail('unsupported','protocol')
    payload=total-header
    if fragment and (payload<=0 or more==1 and payload%8!=0 or position+payload>65515):return fail('invalid','fragment_shape')
    return dict(parse_status='eligible_common_ipv4',reason=None,IP_protocol=proto,src_IP=source,dst_IP=target,
        ip_total_bytes=total,ip_header_bytes=header,is_udp=int(proto==17),is_fragment=fragment,more_fragments=more,fragment_offset_bytes=position,
        payload_truncated=n<total+14,checksum_validated=False,transport_validated=False)

class BruteOracle:
    def __init__(self,epoch,maximum=50000):self.epoch=tuple(epoch);self.history=[];self.first=None;self.maximum=maximum
    def process(self,event):
        assert tuple(event['epoch'])==self.epoch and len(self.history)<self.maximum
        t=Q(event['time']);m=event['metadata'];out=None
        if m['parse_status']=='eligible_common_ipv4':
            assert not self.history or t>=Q(self.history[-1]['time'])
            current={'time':str(t),'metadata':dict(m)};records=self.history+[current]
            if self.first is None:self.first=t
            out=[m[k] for k in ['ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes']]
            for width in (1,10,60):
                source=[e for e in records if t-width<Q(e['time'])<=t and e['metadata']['src_IP']==m['src_IP']]
                pair=tuple(sorted((m['src_IP'],m['dst_IP'])))
                conversation=[e for e in records if t-width<Q(e['time'])<=t and e['metadata']['IP_protocol']==m['IP_protocol'] and tuple(sorted((e['metadata']['src_IP'],e['metadata']['dst_IP'])))==pair]
                for window in (source,conversation):
                    lengths=[e['metadata']['ip_total_bytes'] for e in window];n=len(lengths);total=sum(lengths)
                    mean=Q(total,n);variance=sum((Q(x)-mean)**2 for x in lengths)/n
                    gap=Q(0) if n<2 else t-Q(window[-2]['time'])
                    out.extend((n,total,float(mean),math.sqrt(float(variance)),float(gap)))
                out.extend((len({e['metadata']['dst_IP'] for e in source}),float(Q(sum(e['metadata']['is_fragment'] for e in source),len(source)))))
            self.history.append(current)
            assert len(out)==42
        warmup=self.first is None or t-self.first<60
        return dict(emission_seq=event['emission_seq'],raw_ordinal=event['raw_ordinal'],time=str(t),status=m['parse_status'],reason=m['reason'],
            warmup=warmup,ml_availability='UNAVAILABLE_INPUT' if out is None else 'UNAVAILABLE_WARMUP' if warmup else 'NO_MODEL_CONNECTED',
            vector=[float(x) for x in out] if out is not None else None)

def reference_event(record,seq,raw,epoch):
    return dict(emission_seq=seq,raw_ordinal=raw,time=str(Q(record['time'])),packet_sha256=hashlib.sha256(record['data']).hexdigest(),
        epoch=list(epoch),metadata=parse_reference(record))
