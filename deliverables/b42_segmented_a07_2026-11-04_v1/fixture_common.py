"""Synthetic byte construction only; does not call either header parser."""
import hashlib,struct
from fractions import Fraction
EPOCH=('synthetic_sensor','interface0','synthetic_clock','capture_epoch0','0'*64)
def frame(*,total=60,header=20,proto=17,src=0x0a000001,dst=0x0a000002,offset=0,mf=0,df=0,reserved=0,
          cap=None,body=None,ethertype=0x0800,ident=1):
    assert 20<=header<=60 and header%4==0 and offset%8==0
    flags=(reserved<<15)|(df<<14)|(mf<<13)|(offset//8)
    ip=struct.pack('!BBHHHBBHII',0x40|header//4,0,total,ident,flags,64,proto,0,src,dst)+b'\0'*(header-20)
    tail=b'\0'*max(0,total-header) if body is None else body
    b=b'\x11'*6+b'\x22'*6+struct.pack('!H',ethertype)+ip+tail
    return b if cap is None else b[:cap]
def record(raw=1,time=0,*,data=None,origlen=None,**kw):
    data=frame(**kw) if data is None else data
    return dict(ordinal=raw,offset=raw*100,time=Fraction(time),caplen=len(data),origlen=len(data) if origlen is None else origlen,data=data)
def event(record,seq=None,raw=None,epoch=EPOCH):
    from common_ipv4 import parse
    from common42 import Event
    return Event.make(seq or record['ordinal'],raw or record['ordinal'],record['time'],hashlib.sha256(record['data']).hexdigest(),epoch,parse(record))
