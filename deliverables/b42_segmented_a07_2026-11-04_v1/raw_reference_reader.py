# Independent raw container input; ordering must be independently audited downstream.
"""Independent mmap/int container reader and struct network decoder.

Does not import contracts, receiver, packet_reader or pair_check. Requires caller-pinned
manifest/report/code hashes. Uses no model or feature-history implementation.
"""
import csv
import hashlib
import json
import mmap
import platform
import struct
import sys
from fractions import Fraction
from pathlib import Path

class AuditError(Exception):
    pass

def require(condition, message):
    if not condition:
        raise AuditError(message)

def sha_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda:stream.read(262144),b''):
            h.update(data)
    return h.hexdigest()

def reference_records(path, maximum=2000000):
    require(Path(path).stat().st_size>=24,'container too short')
    with open(path,'rb') as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as data:
        size=len(data);number=0;previous=None
        def bounds(offset,length):
            require(0<=length<=16777216 and 0<=offset<=size-length,'container bounds')
        def integer(offset,width,byteorder,signed=False):
            bounds(offset,width)
            return int.from_bytes(data[offset:offset+width],byteorder,signed=signed)
        def item(position,stamp,captured,original,payload):
            nonlocal number,previous
            require(stamp>=0,'negative timestamp')
            require(0<=captured<=original,'captured length')
            number+=1;previous=stamp
            require(number<=maximum,'record limit')
            return dict(ordinal=number,offset=position,time=stamp,caplen=captured,origlen=original,data=payload)
        magic=data[:4]
        if magic in (b'\xd4\xc3\xb2\xa1',b'\x4d\x3c\xb2\xa1',b'\xa1\xb2\xc3\xd4',b'\xa1\xb2\x3c\x4d'):
            order='little' if magic[0] in (0xd4,0x4d) else 'big'
            resolution=1000000000 if magic in (b'\x4d\x3c\xb2\xa1',b'\xa1\xb2\x3c\x4d') else 1000000
            require(integer(4,2,order)==2 and integer(6,2,order)==4,'PCAP version')
            snap=integer(16,4,order)
            require(0<snap<=16777216 and integer(20,4,order)==1,'PCAP link/snap')
            pos=24
            while pos<size:
                bounds(pos,16)
                sec=integer(pos,4,order);fraction=integer(pos+4,4,order)
                captured=integer(pos+8,4,order);original=integer(pos+12,4,order)
                require(fraction<resolution and captured<=snap,'PCAP fields')
                bounds(pos+16,captured)
                yield item(pos,Fraction(sec)+Fraction(fraction,resolution),captured,original,data[pos+16:pos+16+captured])
                pos+=16+captured
        else:
            require(magic==b'\x0a\x0d\x0d\x0a','unknown magic')
            bom=data[8:12]
            require(bom in (b'\x4d\x3c\x2b\x1a',b'\x1a\x2b\x3c\x4d'),'BOM')
            order='little' if bom[0]==0x4d else 'big'
            shlen=integer(4,4,order)
            bounds(0,shlen)
            require(shlen>=28 and shlen%4==0 and integer(shlen-4,4,order)==shlen,'SHB')
            require(integer(12,2,order)==1 and integer(14,2,order)==0 and integer(16,8,order,True)==-1,'SHB version')
            # Independent options walk, not the production helper.
            def opt_walk(start,end):
                values={};p=start
                while p<end:
                    require(p+4<=end,'option header')
                    key=integer(p,2,order);length=integer(p+2,2,order);p+=4
                    if key==0:
                        require(length==0 and not any(data[p:end]),'end option')
                        return values
                    padded=(length+3)&~3
                    require(p+padded<=end,'option bounds')
                    values.setdefault(key,[]).append(data[p:p+length]);p+=padded
                return values
            opt_walk(24,shlen-4)
            pos=shlen;settings=None
            while pos<size:
                kind=integer(pos,4,order);length=integer(pos+4,4,order)
                bounds(pos,length)
                require(length>=12 and length%4==0 and integer(pos+length-4,4,order)==length,'block length')
                end=pos+length-4
                if kind==1:
                    require(settings is None and length>=20,'IDB')
                    require(integer(pos+8,2,order)==1 and integer(pos+10,2,order)==0,'IDB link')
                    snap=integer(pos+12,4,order)
                    require(0<snap<=16777216,'snaplen')
                    op=opt_walk(pos+16,end)
                    require(len(op.get(9,[]))<=1 and len(op.get(14,[]))<=1,'duplicate timestamp option')
                    res=op.get(9,[b'\x06'])[0];shift=op.get(14,[b'\0'*8])[0]
                    require(len(res)==1 and len(shift)==8,'timestamp options')
                    factor=pow(2,res[0]&127) if res[0]>=128 else pow(10,res[0])
                    settings=(snap,factor,int.from_bytes(shift,order,signed=True))
                elif kind==6:
                    require(settings is not None and length>=32,'EPB')
                    require(integer(pos+8,4,order)==0,'EPB interface')
                    ticks=integer(pos+12,4,order)*4294967296+integer(pos+16,4,order)
                    captured=integer(pos+20,4,order);original=integer(pos+24,4,order)
                    snap,factor,shift=settings
                    require(captured<=snap and pos+28+((captured+3)&~3)<=end,'EPB payload')
                    opt_walk(pos+28+((captured+3)&~3),end)
                    yield item(pos,Fraction(ticks,factor)+shift,captured,original,data[pos+28:pos+28+captured])
                elif kind in (4,5):
                    require(settings is not None,'metadata before IDB')
                    if kind==5:
                        require(length>=24 and integer(pos+8,4,order)==0,'ISB metadata')
                        opt_walk(pos+20,end)
                    else:
                        cursor=pos+8
                        while True:
                            require(cursor+4<=end,'NRB record header')
                            rk=integer(cursor,2,order);rl=integer(cursor+2,2,order);cursor+=4
                            if rk==0:
                                require(rl==0,'NRB terminator')
                                opt_walk(cursor,end)
                                break
                            cursor+=(rl+3)&~3
                            require(cursor<=end,'NRB record length')
                else:
                    raise AuditError('unsupported block')
                pos+=length
            require(settings is not None,'missing IDB')

def reference_network(record):
    b=record['data']
    def no(status,reason):
        return {'parse_status':status,'reason':reason}
    if len(b)<14:
        return no('invalid','short_ethernet')
    typ=struct.unpack_from('!H',b,12)[0]
    if typ!=2048:
        return no('unsupported','ethertype_'+hex(typ))
    if len(b)<34:
        return no('invalid','short_ipv4')
    vihl,tos,total,ident,frag,ttl,protocol,check,source,target=struct.unpack_from('!BBHHHBBH4s4s',b,14)
    ihl=(vihl%16)*4
    if vihl//16!=4 or ihl<20 or ihl>60 or len(b)<14+ihl or total<ihl or total+14>record['origlen']:
        return no('invalid','ipv4_lengths')
    if frag>=32768:
        return no('invalid','reserved_fragment_flag')
    if frag&8192 or frag&8191:
        return no('unsupported','fragment')
    if protocol!=6 and protocol!=17:
        return no('unsupported','L4_'+str(protocol))
    p=14+ihl
    if protocol==17:
        if len(b)-p<8:
            return no('invalid','short_udp')
        sport,dport,length,checksum=struct.unpack_from('!HHHH',b,p)
        if length<8 or length+ihl!=total:
            return no('invalid','udp_length')
        transport_header,flags=8,0
    else:
        if len(b)-p<20:
            return no('invalid','short_tcp')
        sport,dport,seq,ack,offset,flags,win,check,urgent=struct.unpack_from('!HHIIBBHHH',b,p)
        transport_header=(offset//16)*4
        if transport_header<20 or transport_header>60 or len(b)-p<transport_header or ihl+transport_header>total:
            return no('invalid','tcp_offset')
    return {'parse_status':'eligible','reason':None,'IP_protocol':protocol,'IP_header_bytes':ihl,'L4_header_bytes':transport_header,
        'src_IP':struct.unpack('!I',source)[0],'dst_IP':struct.unpack('!I',target)[0],
        'src_port':sport,'dst_port':dport,'ip_total_bytes':total,'l4_payload_bytes':total-ihl-transport_header,
        'is_udp':int(protocol==17),'tcp_syn':int(flags&2!=0),'tcp_ack':int(flags&16!=0),
        'tcp_fin':int(flags&1!=0),'tcp_rst':int(flags&4!=0),'payload_truncated':len(b)<total+14,'checksum_validated':False}

def audit(directory,manifest_sha,pair_directory,pair_sha,*,trusted_code_bindings,requested_role='ENGINEERING_ONLY'):
    require(requested_role=='ENGINEERING_ONLY','ROLE_DENIED')
    directory=Path(directory);pair_directory=Path(pair_directory)
    require(isinstance(manifest_sha,str) and len(manifest_sha)==64,'manifest binding required')
    require(sha_file(directory/'ACQUIRED.json')==manifest_sha,'HASH_MISMATCH manifest')
    manifest=json.loads((directory/'ACQUIRED.json').read_text('utf-8'))
    local=manifest.get('source_mode')=='LOCAL_USER_SUPPLIED_KITSUNE_KAGGLE'
    require(manifest['role']=='ENGINEERING_ONLY' and manifest['status']==('LOCAL_ADMISSION_PASS' if local else 'ACQUISITION_PASS'),'role/status')
    if local:
        require(manifest.get('acquisition_transport')=='LOCAL_EXPANDED_FILES' and manifest.get('publisher_release_bytes_verified') is False,'source claim')
        require(len(manifest['members'])==2 and [x['expanded_file'] for x in manifest['members']]==['capture.bin','labels.csv'],'local member order')
    require(manifest['code_bindings']==trusted_code_bindings,'HASH_MISMATCH code bindings')
    runtime=hashlib.sha256(json.dumps({'python':sys.version,'executable':str(Path(sys.executable).resolve()),
        'implementation':platform.python_implementation()},sort_keys=True).encode()).hexdigest()
    require(trusted_code_bindings['runtime']==runtime,'HASH_MISMATCH runtime')
    for name,expected in trusted_code_bindings.items():
        if name!='runtime':
            require(sha_file(name)==expected,'HASH_MISMATCH code')
    require(sha_file(manifest['schema_path'])==manifest['schema_sha256'],'HASH_MISMATCH schema')
    for index,member in enumerate(manifest['members']):
        pairs=[('expanded_file','expanded_sha256')] if local else [('gzip_file','gzip_sha256'),('expanded_file','expanded_sha256')]
        for key,checksum in pairs:
            path=(directory/member[key]).resolve()
            require(path.parent==directory.resolve(),'path outside bundle')
            require(sha_file(path)==member[checksum],'HASH_MISMATCH input')
        if local:
            require(path.stat().st_size==member['expanded_bytes'] and 0<member['expanded_bytes']<=(536870912,33554432)[index],'local bytes')
    require(sha_file(pair_directory/'PAIR.json')==pair_sha,'HASH_MISMATCH report')
    report=json.loads((pair_directory/'PAIR.json').read_text('utf-8'))
    require(report['status']=='STRUCTURAL_PAIR_PASS' and report['acquisition_manifest_sha256']==manifest_sha,'report binding')
    require(report['header_policy'] in ('none','label'),'header policy')
    require(sha_file(pair_directory/'ledger.jsonl')==report['ledger_sha256'],'HASH_MISMATCH ledger')
    capture_hash=manifest['members'][0]['expanded_sha256'];count=0;prefix=[];totals={}
    with open(directory/'labels.csv',encoding='utf-8-sig',newline='') as labels, open(pair_directory/'ledger.jsonl',encoding='utf-8') as ledger:
        values=csv.reader(labels,strict=True)
        if report['header_policy']=='label':
            require(next(values,None)==['label'],'header')
        for record in reference_records(directory/'capture.bin'):
            value=next(values,None)
            require(value in (['0'],['1']),'label count/schema')
            line=ledger.readline();require(bool(line),'short ledger')
            observed=json.loads(line)
            expected={'capture_sha256':capture_hash,'raw_packet_ordinal':record['ordinal'],'byte_offset':record['offset'],
                'time_rational':str(record['time']),'interface':0,'linktype':1,'caplen':record['caplen'],'origlen':record['origlen'],
                'label':int(value[0]),**reference_network(record)}
            require(observed==expected,'ledger differs from independent reader at '+str(record['ordinal']))
            count+=1
            key=f"{expected['parse_status']}_label{expected['label']}";totals[key]=totals.get(key,0)+1
            if count<=50000:
                prefix.append(expected)
        require(next(values,None) is None and ledger.readline()=='','extra labels/ledger')
    require(count==report['count'] and totals==report['counts'] and prefix==report['prefix'],'report count/prefix')
    return dict(status='INDEPENDENT_STRUCTURAL_PASS',count=count,ledger_records_checked=count,
                feature_gate='NOT_RUN',training_ready=False,semantic_label_validation=False)
