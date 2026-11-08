# Raw input to mandatory event-time ordering gate; not the old strict pair validator.
"""Streaming container/packet metadata reader. No feature statistics or labels here."""
from fractions import Fraction
import struct
from contracts import need, Reject

BLOCK_MAX = 16*1024*1024

def exact(stream,size):
    need(0<=size<=BLOCK_MAX,'FILE_QUARANTINE','allocation bound')
    data = stream.read(size)
    need(len(data)==size,'FILE_QUARANTINE','truncated container')
    return data

def options(blob,endian):
    result,p = {},0
    while p<len(blob):
        need(p+4<=len(blob),'FILE_QUARANTINE')
        code,size = struct.unpack_from(endian+'HH',blob,p);p+=4
        if code==0:
            need(size==0 and not any(blob[p:]),'FILE_QUARANTINE')
            return result
        padded = (size+3)//4*4
        need(p+padded<=len(blob),'FILE_QUARANTINE')
        result.setdefault(code,[]).append(blob[p:p+size]);p+=padded
    return result

def records(path,max_records=2000000):
    ordinal,last = 0,None
    def emit(offset,time,caplen,origlen,payload):
        nonlocal ordinal,last
        need(time>=0,'TIME_ERROR')
        need(caplen<=origlen and caplen==len(payload),'FILE_QUARANTINE')
        ordinal+=1
        need(ordinal<=max_records,'RECORD_LIMIT')
        last=time
        return dict(ordinal=ordinal,offset=offset,time=time,caplen=caplen,origlen=origlen,
                    interface=0,linktype=1,data=payload)
    with open(path,'rb') as stream:
        magic = exact(stream,4)
        classic = {b'\xd4\xc3\xb2\xa1':('<',1000000), b'\xa1\xb2\xc3\xd4':('>',1000000),
                   b'\x4d\x3c\xb2\xa1':('<',1000000000),b'\xa1\xb2\x3c\x4d':('>',1000000000)}
        if magic in classic:
            endian,scale = classic[magic]
            major,minor,tzone,sigfigs,snap,network = struct.unpack(endian+'HHiiII',exact(stream,20))
            need((major,minor)==(2,4) and 0<snap<=BLOCK_MAX,'FILE_QUARANTINE')
            need(network==1,'FILE_UNSUPPORTED','linktype/flags')
            while True:
                offset = stream.tell()
                first = stream.read(1)
                if not first:
                    return
                sec,sub,caplen,origlen = struct.unpack(endian+'IIII',first+exact(stream,15))
                need(sub<scale and caplen<=snap,'FILE_QUARANTINE')
                yield emit(offset,Fraction(sec)+Fraction(sub,scale),caplen,origlen,exact(stream,caplen))
        elif magic==b'\x0a\x0d\x0d\x0a':
            rest = exact(stream,8)
            bom = rest[4:8]
            need(bom in (b'\x4d\x3c\x2b\x1a',b'\x1a\x2b\x3c\x4d'),'FILE_QUARANTINE')
            endian = '<' if bom[0]==0x4d else '>'
            length = struct.unpack(endian+'I',rest[:4])[0]
            need(28<=length<=BLOCK_MAX and length%4==0,'FILE_QUARANTINE')
            body = exact(stream,length-12)
            need(struct.unpack_from(endian+'I',body,len(body)-4)[0]==length,'FILE_QUARANTINE')
            major,minor,sectionlen = struct.unpack_from(endian+'HHq',body)
            need((major,minor)==(1,0) and sectionlen==-1,'FILE_UNSUPPORTED','section')
            options(body[12:-4],endian)
            interface=None
            while True:
                offset = stream.tell()
                first = stream.read(1)
                if not first:
                    need(interface is not None,'FILE_QUARANTINE','missing IDB')
                    return
                kind,length = struct.unpack(endian+'II',first+exact(stream,7))
                need(12<=length<=BLOCK_MAX and length%4==0,'FILE_QUARANTINE')
                block = exact(stream,length-8)
                need(struct.unpack_from(endian+'I',block,len(block)-4)[0]==length,'FILE_QUARANTINE')
                body = block[:-4]
                if kind==1:
                    need(interface is None,'FILE_UNSUPPORTED','multiple IDB')
                    need(len(body)>=8,'FILE_QUARANTINE')
                    link,reserved,snap = struct.unpack_from(endian+'HHI',body)
                    need(link==1,'FILE_UNSUPPORTED','linktype')
                    need(reserved==0 and 0<snap<=BLOCK_MAX,'FILE_QUARANTINE')
                    opts = options(body[8:],endian)
                    need(all(len(opts.get(code,[]))<=1 for code in (9,14)), 'TIME_ERROR','duplicate timestamp option')
                    resolution = opts.get(9,[b'\x06'])[0]
                    shift = opts.get(14,[b'\0'*8])[0]
                    need(len(resolution)==1 and len(shift)==8,'TIME_ERROR')
                    r = resolution[0]
                    scale = 2**(r&127) if r&128 else 10**r
                    interface=(snap,scale,struct.unpack(endian+'q',shift)[0])
                elif kind==6:
                    need(interface is not None and len(body)>=20,'FILE_QUARANTINE')
                    ident,high,low,caplen,origlen = struct.unpack_from(endian+'IIIII',body)
                    snap,scale,shift = interface
                    need(ident==0,'FILE_UNSUPPORTED','interface id')
                    padded=(caplen+3)//4*4
                    need(caplen<=snap and len(body)>=20+padded,'FILE_QUARANTINE')
                    options(body[20+padded:],endian)
                    yield emit(offset,Fraction((high<<32)|low,scale)+shift,caplen,origlen,body[20:20+caplen])
                elif kind in (4,5):
                    need(interface is not None,'FILE_QUARANTINE')
                    if kind==5:
                        need(len(body)>=12 and struct.unpack_from(endian+'I',body)[0]==0,'FILE_QUARANTINE','ISB')
                        options(body[12:],endian)
                    else:
                        p=0
                        while True:
                            need(p+4<=len(body),'FILE_QUARANTINE','NRB records')
                            record_kind,record_size=struct.unpack_from(endian+'HH',body,p);p+=4
                            if record_kind==0:
                                need(record_size==0,'FILE_QUARANTINE','NRB terminator')
                                options(body[p:],endian)
                                break
                            padded=(record_size+3)//4*4
                            need(p+padded<=len(body),'FILE_QUARANTINE','NRB bounds')
                            p+=padded
                else:
                    raise Reject('FILE_UNSUPPORTED','packet/section/unknown block')
        else:
            raise Reject('FILE_UNSUPPORTED','magic')

def network_metadata(record):
    data=record['data']
    def unavailable(status,reason):
        return dict(parse_status=status,reason=reason)
    if len(data)<14:
        return unavailable('invalid','short_ethernet')
    ethertype=int.from_bytes(data[12:14],'big')
    if ethertype!=0x0800:
        return unavailable('unsupported','ethertype_'+hex(ethertype))
    if len(data)<34:
        return unavailable('invalid','short_ipv4')
    version,ihl=data[14]>>4,(data[14]&15)*4
    total=int.from_bytes(data[16:18],'big')
    if version!=4 or not 20<=ihl<=60 or len(data)<14+ihl or total<ihl or total>record['origlen']-14:
        return unavailable('invalid','ipv4_lengths')
    fragment=int.from_bytes(data[20:22],'big')
    if fragment&0x8000:
        return unavailable('invalid','reserved_fragment_flag')
    if fragment&0x3fff:
        return unavailable('unsupported','fragment')
    proto=data[23]
    if proto not in (6,17):
        return unavailable('unsupported','L4_'+str(proto))
    start=14+ihl
    if proto==17:
        if len(data)<start+8:
            return unavailable('invalid','short_udp')
        udp_length=int.from_bytes(data[start+4:start+6],'big')
        if udp_length!=total-ihl or udp_length<8:
            return unavailable('invalid','udp_length')
        l4len=8;flags=0
    else:
        if len(data)<start+20:
            return unavailable('invalid','short_tcp')
        l4len=(data[start+12]>>4)*4
        if not 20<=l4len<=60 or len(data)<start+l4len or total<ihl+l4len:
            return unavailable('invalid','tcp_offset')
        flags=data[start+13]
    return dict(parse_status='eligible',reason=None,IP_protocol=proto,IP_header_bytes=ihl,L4_header_bytes=l4len,
        src_IP=int.from_bytes(data[26:30],'big'),dst_IP=int.from_bytes(data[30:34],'big'),
        src_port=int.from_bytes(data[start:start+2],'big'),dst_port=int.from_bytes(data[start+2:start+4],'big'),
        ip_total_bytes=total,l4_payload_bytes=total-ihl-l4len,is_udp=int(proto==17),
        tcp_syn=int(bool(flags&2)),tcp_ack=int(bool(flags&16)),tcp_fin=int(bool(flags&1)),tcp_rst=int(bool(flags&4)),
        payload_truncated=record['caplen']<14+total,checksum_validated=False)
