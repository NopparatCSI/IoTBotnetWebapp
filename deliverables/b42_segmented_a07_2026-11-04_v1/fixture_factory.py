"""Synthetic bytes only. Never imports any production container/network parser."""
import binascii
import gzip
import hashlib
import io
import json
import struct
import zlib
from fractions import Fraction
from pathlib import Path

PCAP_NAME='mirai/Mirai_pcap.pcap.gz'
LABEL_NAME='mirai/Mirai_labels.csv.gz'

def packet(*,ip_length=60,protocol=17,flags=0,src=0x0a000001,dst=0x0a000002,sport=40000,dport=53,
           ip_options=b'',tcp_options=b'',fragment=0,ethertype=0x0800,truncate=None):
    ihl=20+len(ip_options)
    l4len=8 if protocol==17 else 20+len(tcp_options)
    if protocol==17:
        l4=struct.pack('!HHHH',sport,dport,ip_length-ihl,0)
    else:
        l4=struct.pack('!HHIIBBHHH',sport,dport,0,0,(l4len//4)<<4,flags,1024,0,0)+tcp_options
    header=struct.pack('!BBHHHBBHII',(4<<4)|(ihl//4),0,ip_length,1,fragment,64,protocol,0,src,dst)+ip_options
    frame=b'\0'*12+struct.pack('!H',ethertype)+header+l4+b'\0'*(ip_length-ihl-l4len)
    return frame if truncate is None else frame[:truncate]

def pcap(events,*,endian='<',scale=1000000,network=1,snap=65535):
    magic=0xa1b23c4d if scale==1000000000 else 0xa1b2c3d4
    data=bytearray(struct.pack(endian+'IHHiiII',magic,2,4,0,0,snap,network))
    for time,frame,original in events:
        ticks=Fraction(time)*scale
        assert ticks.denominator==1
        sec,sub=divmod(int(ticks),scale)
        data+=struct.pack(endian+'IIII',sec,sub,len(frame),original)+frame
    return bytes(data)

def ng_block(kind,body,endian='<'):
    size=12+len(body)
    assert size%4==0
    return struct.pack(endian+'II',kind,size)+body+struct.pack(endian+'I',size)

def pcapng(events,*,endian='<',resolution=6,offset=0,extra_idb=False,metadata=False,options_extra=b''):
    shb=ng_block(0x0a0d0d0a,struct.pack(endian+'IHHq',0x1a2b3c4d,1,0,-1),endian)
    opts=struct.pack(endian+'HH',9,1)+bytes([resolution])+b'\0'*3
    opts+=struct.pack(endian+'HHq',14,8,offset)+options_extra+struct.pack(endian+'HH',0,0)
    idb=ng_block(1,struct.pack(endian+'HHI',1,0,65535)+opts,endian)
    result=shb+idb+(idb if extra_idb else b'')
    if metadata:
        result+=ng_block(5,struct.pack(endian+'III',0,0,0),endian)
    scale=2**(resolution&127) if resolution&128 else 10**resolution
    for time,frame,original in events:
        ticks=(Fraction(time)-offset)*scale
        assert ticks.denominator==1 and ticks>=0
        ticks=int(ticks)
        body=struct.pack(endian+'IIIII',0,ticks>>32,ticks&0xffffffff,len(frame),original)
        body+=frame+b'\0'*((-len(frame))%4)
        result+=ng_block(6,body,endian)
    return result

def zip_archive(entries,*,zip64=False,descriptor=False,method=0,flags_extra=0,
                name_override=None,local_name_override=None,attr_override=0,crc_damage=False):
    local=bytearray();central=bytearray()
    for index,(name,data) in enumerate(entries):
        name=(name_override if index==0 and name_override is not None else name).encode()
        local_name=(local_name_override.encode() if index==0 and local_name_override is not None else name)
        flags=(8 if descriptor else 0)|(flags_extra if index==0 else 0)
        used_method=method if index==0 else 0
        if used_method==8:
            compress=zlib.compressobj(wbits=-15);encoded=compress.compress(data)+compress.flush()
        else:
            encoded=data
        crc=binascii.crc32(data)&0xffffffff
        if index==0 and crc_damage:
            crc^=1
        cs,us=len(encoded),len(data);position=len(local)
        lx=struct.pack('<HHQQ',1,16,us,cs) if zip64 else b''
        local+=struct.pack('<4s5H3I2H',b'PK\x03\x04',45 if zip64 else 20,flags,used_method,0,0,
            0 if descriptor else crc,0xffffffff if zip64 else (0 if descriptor else cs),
            0xffffffff if zip64 else (0 if descriptor else us),len(local_name),len(lx))+local_name+lx+encoded
        if descriptor:
            local+=struct.pack('<4sIQQ' if zip64 else '<4sIII',b'PK\x07\x08',crc,cs,us)
        cx=struct.pack('<HHQQQ',1,24,us,cs,position) if zip64 else b''
        attr=attr_override if index==0 else 0
        central+=struct.pack('<4s6H3I5H2I',b'PK\x01\x02',3<<8|45,45 if zip64 else 20,flags,used_method,0,0,
            crc,0xffffffff if zip64 else cs,0xffffffff if zip64 else us,len(name),len(cx),0,0,0,attr,
            0xffffffff if zip64 else position)+name+cx
    count=len(entries);cd_offset=len(local);cd_size=len(central)
    archive=bytes(local+central)
    if zip64:
        position=len(archive)
        archive+=struct.pack('<4sQHHIIQQQQ',b'PK\x06\x06',44,45,45,0,0,count,count,cd_size,cd_offset)
        archive+=struct.pack('<4sIQI',b'PK\x06\x07',0,position,1)
        archive+=struct.pack('<4s4H2IH',b'PK\x05\x06',0,0,65535,65535,0xffffffff,0xffffffff,0)
    else:
        archive+=struct.pack('<4s4H2IH',b'PK\x05\x06',0,0,count,count,cd_size,cd_offset,0)
    return archive

class Response:
    def __init__(self,status,headers,body,owner):
        self.status,self.headers,self.owner=status,headers,owner
        self.stream=io.BytesIO(body);self.read_calls=0;self.closed=False
    def read(self,n):
        self.read_calls+=1
        data=self.stream.read(n);self.owner.read_bytes+=len(data)
        return data
    def close(self):
        self.closed=True;self.stream.close()

class ScriptedTransport:
    def __init__(self,data,mode='valid'):
        self.data,self.mode=data,mode;self.calls=[];self.responses=[];self.read_bytes=0
    def request(self,method,headers):
        self.calls.append((method,dict(headers)))
        etag='"synthetic-release"'
        if method=='HEAD':
            h={'Content-Length':str(len(self.data)),'ETag':etag}
            if self.mode=='weak':h['ETag']='W/'+etag
            if self.mode=='missing':h.pop('ETag')
            if self.mode=='redirect':
                response=Response(302,{'Location':'https://example.invalid/'},b'redirect',self)
            else:response=Response(200,h,b'',self)
        else:
            assert headers['If-Range']==etag and headers['Accept-Encoding']=='identity'
            low,high=map(int,headers['Range'].split('=')[1].split('-'))
            body=self.data[low:high+1]
            h={'ETag':etag,'Content-Length':str(len(body)),'Content-Range':f'bytes {low}-{high}/{len(self.data)}'}
            if self.mode=='etag_change':h['ETag']='"different-release"'
            if self.mode=='bad_range':h['Content-Range']='bytes 0-0/1'
            if self.mode=='encoding':h['Content-Encoding']='gzip'
            if self.mode=='short':body=body[:-1]
            response=Response(200 if self.mode=='200' else 206,h,body,self)
        self.responses.append(response)
        return response

def materialize(folder,*,capture=None,labels=b'0\n1\n0\n',gzip_capture=None,gzip_labels=None,
                entries=None,**zip_options):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    if capture is None:
        capture=pcap([(Fraction(0),packet(),74),(Fraction(1,2),packet(ip_length=100),114),
                      (Fraction(1),packet(ip_length=80,dst=0x0a000003,dport=9),94)])
    a=gzip.compress(capture,mtime=0) if gzip_capture is None else gzip_capture
    b=gzip.compress(labels,mtime=0) if gzip_labels is None else gzip_labels
    # Unselected padding makes range tests distinguish bounded reads from bulk retrieval.
    items=entries if entries is not None else [(PCAP_NAME,a),(LABEL_NAME,b),('unselected.txt',b'P'*100000)]
    archive=zip_archive(items,**zip_options)
    for name,data in [('expected_capture.bin',capture),('expected_labels.csv',labels),('source.zip',archive)]:
        with (folder/name).open('xb') as stream:stream.write(data)
    meta={'mode':'SYNTHETIC_ONLY','expected_gzip_sizes':[len(a),len(b)],'files':{
        n:hashlib.sha256((folder/n).read_bytes()).hexdigest() for n in ('expected_capture.bin','expected_labels.csv','source.zip')}}
    (folder/'FIXTURE.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    return archive,(len(a),len(b))
