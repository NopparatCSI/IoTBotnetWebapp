"""Read observable IPv4 common headers. No transport parsing, guessing or reassembly."""
from common_contract import need
KEYS=frozenset(('ordinal','offset','time','caplen','origlen','data'))
META=frozenset(('parse_status','reason','IP_protocol','src_IP','dst_IP','ip_total_bytes','ip_header_bytes','is_udp','is_fragment','more_fragments','fragment_offset_bytes','payload_truncated','checksum_validated','transport_validated'))
def parse(record):
    need(set(record) in (KEYS,KEYS|{'interface','linktype'}),'INPUT_SCHEMA_ERROR','no labels or external identity in feature record')
    if 'interface' in record:need(type(record['interface'])is int and record['interface']==0 and type(record['linktype'])is int and record['linktype']==1,'INPUT_DOMAIN_ERROR')
    need(type(record['ordinal'])is int and record['ordinal']>0 and type(record['offset'])is int and record['offset']>=0,'INPUT_SCHEMA_ERROR')
    b=record['data']
    need(type(b)is bytes,'INPUT_SCHEMA_ERROR')
    def no(status,reason):return dict(parse_status=status,reason=reason)
    cap,original=record['caplen'],record['origlen']
    if type(cap)is not int or type(original)is not int or cap<0 or original<cap or len(b)!=cap or cap>16777216:return no('invalid','record_lengths')
    if len(b)<14:return no('invalid','short_ethernet')
    if int.from_bytes(b[12:14],'big')!=2048:return no('unsupported','ethertype')
    if len(b)<34:return no('invalid','short_ipv4')
    version=b[14]>>4;ihl=(b[14]&15)*4;total=int.from_bytes(b[16:18],'big')
    if version!=4 or not 20<=ihl<=60 or cap<14+ihl or total<ihl or total>original-14:return no('invalid','ipv4_lengths')
    frag=int.from_bytes(b[20:22],'big');offset=(frag&8191)*8;mf=int(bool(frag&8192));fragmented=int(mf==1 or offset>0)
    if frag&32768 or (frag&16384 and fragmented):return no('invalid','fragment_flags')
    protocol=b[23]
    if protocol not in (6,17):return no('unsupported','protocol')
    length=total-ihl
    if fragmented and (length==0 or (mf and length%8) or offset+length>65515):return no('invalid','fragment_shape')
    return dict(parse_status='eligible_common_ipv4',reason=None,IP_protocol=protocol,
        src_IP=int.from_bytes(b[26:30],'big'),dst_IP=int.from_bytes(b[30:34],'big'),ip_total_bytes=total,ip_header_bytes=ihl,
        is_udp=int(protocol==17),is_fragment=fragmented,more_fragments=mf,fragment_offset_bytes=offset,
        payload_truncated=cap<14+total,checksum_validated=False,transport_validated=False)
