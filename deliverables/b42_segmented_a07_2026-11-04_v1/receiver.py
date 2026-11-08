"""Bounded conditional ZIP range receiver; never downloads an entire archive as fallback."""
import binascii
import io
import re
import shutil
import stat
import struct
import urllib.error
import urllib.request
import zlib
from pathlib import Path, PurePosixPath
from contracts import Reject, need, MEMBERS, RELEASE, digest, write_json

class HTTPTransport:
    """HTTPS remote is opt-in. Tests use an injected transport or explicit loopback server."""
    def __init__(self, *, allow_real=False, loopback_url=None):
        need(allow_real or loopback_url is not None, 'REMOTE_DISABLED')
        if loopback_url is not None:
            from urllib.parse import urlsplit
            parts = urlsplit(loopback_url)
            need(parts.scheme=='http' and parts.hostname=='127.0.0.1' and parts.path=='/fixture.zip'
                 and not parts.username and not parts.password and not parts.query and not parts.fragment, 'SOURCE_REJECTED')
            self.url = loopback_url
        else:
            self.url = RELEASE
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(self, method, headers):
        request = urllib.request.Request(self.url, method=method, headers=headers)
        try:
            return self.opener.open(request, timeout=15)
        except urllib.error.HTTPError as error:
            return error  # caller checks status before reading a body, including redirects.

class Ranges:
    def __init__(self, transport, spec):
        self.transport, self.spec = transport, spec
        self.used = {'metadata':0,'member':0}
        self.requests = []
        response = transport.request('HEAD', {'Accept-Encoding':'identity'})
        try:
            headers = {k.lower():v for k,v in response.headers.items()}
            need(response.status==200, 'SOURCE_REJECTED', 'HEAD status')
            need(headers.get('content-encoding','identity').lower()=='identity', 'TRANSPORT_MISMATCH')
            etag = headers.get('etag','')
            need(re.fullmatch(r'"[^"\r\n]+"',etag) is not None, 'VALIDATOR_REQUIRED')
            size = headers.get('content-length','')
            need(size.isdigit() and int(size)>=22, 'TRANSPORT_MISMATCH', 'length')
            self.etag, self.size = etag, int(size)
        finally:
            response.close()

    def get(self, start, end, category='metadata'):
        need(0<=start<=end<self.size, 'ZIP_STRUCTURE_ERROR', 'range bounds')
        count = end-start+1
        need(self.used[category]+count <= (self.spec.metadata_max if category=='metadata' else self.spec.members_max)
             and sum(self.used.values())+count<=self.spec.total_max, 'BYTE_BUDGET_EXCEEDED')
        response = self.transport.request('GET', {'Accept-Encoding':'identity', 'If-Range':self.etag,
                                                 'Range':f'bytes={start}-{end}'})
        log = {'start':start,'end':end,'category':category,'status':response.status,'body_bytes_read':0}
        self.requests.append(log)
        try:
            need(response.status!=200, 'RANGE_UNSUPPORTED')
            need(response.status==206, 'SOURCE_REJECTED', 'range status')
            h = {k.lower():v for k,v in response.headers.items()}
            need(h.get('etag')==self.etag, 'RELEASE_CHANGED')
            need(h.get('content-range')==f'bytes {start}-{end}/{self.size}'
                 and h.get('content-encoding','identity').lower()=='identity'
                 and h.get('content-length')==str(count), 'TRANSPORT_MISMATCH')
            parts, remaining = [], count
            while remaining:
                part = response.read(min(65536,remaining))
                need(bool(part) and len(part)<=remaining, 'TRANSPORT_MISMATCH', 'short body')
                remaining -= len(part)
                self.used[category] += len(part)
                log['body_bytes_read'] += len(part)
                parts.append(part)
            return b''.join(parts)
        finally:
            response.close()

def extras(blob):
    result, p = {}, 0
    while p<len(blob):
        need(p+4<=len(blob), 'ZIP_STRUCTURE_ERROR')
        kind,size = struct.unpack_from('<HH',blob,p);p+=4
        need(p+size<=len(blob) and kind not in result, 'ZIP_STRUCTURE_ERROR')
        result[kind] = blob[p:p+size];p+=size
    return result

def zip64_values(extra, values):
    blob = extra.get(1,b'');p=0;out=[]
    for value, sentinel, width in values:
        if value==sentinel:
            need(p+width<=len(blob), 'ZIP_STRUCTURE_ERROR', 'ZIP64 extra')
            value = int.from_bytes(blob[p:p+width],'little');p+=width
        out.append(value)
    return out

def directory(ranges):
    size = ranges.size
    start = max(0,size-65557)
    tail = ranges.get(start,size-1)
    position = len(tail)
    while True:
        position = tail.rfind(b'PK\x05\x06',0,position)
        need(position>=0, 'ZIP_STRUCTURE_ERROR', 'EOCD')
        if position+22<=len(tail) and position+22+struct.unpack_from('<H',tail,position+20)[0]==len(tail):
            break
    _,disk,cd_disk,entries_disk,count,cd_size,cd_offset,comment = struct.unpack_from('<4s4H2IH',tail,position)
    need(disk==cd_disk==0 and entries_disk==count, 'ZIP_STRUCTURE_ERROR', 'multidisk')
    eocd_offset = start+position
    boundary = eocd_offset
    if count==65535 or cd_size==0xffffffff or cd_offset==0xffffffff:
        locator = ranges.get(eocd_offset-20,eocd_offset-1)
        sig,zdisk,offset,disks = struct.unpack('<4sIQI',locator)
        need(sig==b'PK\x06\x07' and zdisk==0 and disks==1, 'ZIP_STRUCTURE_ERROR')
        first = ranges.get(offset,offset+11)
        sig,length = struct.unpack('<4sQ',first)
        need(sig==b'PK\x06\x06' and 44<=length<=1024 and offset+12+length==eocd_offset-20,'ZIP_STRUCTURE_ERROR')
        body = ranges.get(offset+12,offset+11+length)
        _,_,disk,cd_disk,ed,count,cd_size,cd_offset = struct.unpack_from('<HHIIQQQQ',body)
        need(disk==cd_disk==0 and ed==count,'ZIP_STRUCTURE_ERROR')
        boundary = offset
    need(0<count<=10000 and cd_size>0 and cd_offset+cd_size==boundary, 'ZIP_STRUCTURE_ERROR')
    cd = ranges.get(cd_offset,cd_offset+cd_size-1)
    found,p = {},0
    for _ in range(count):
        need(p+46<=len(cd),'ZIP_STRUCTURE_ERROR')
        row = struct.unpack_from('<4s6H3I5H2I',cd,p)
        sig,made,needed,flags,method,tm,dt,crc,cs,us,nl,xl,cl,disk,internal,attr,offset = row
        need(sig==b'PK\x01\x02' and p+46+nl+xl+cl<=len(cd),'ZIP_STRUCTURE_ERROR')
        rawname = cd[p+46:p+46+nl]
        try:
            name = rawname.decode('utf-8' if flags&0x800 else 'cp437')
        except UnicodeError:
            raise Reject('UNSAFE_MEMBER')
        path = PurePosixPath(name)
        need(bool(name) and '\\' not in name and '\x00' not in name and ':' not in name and not path.is_absolute()
             and '..' not in path.parts and not stat.S_ISLNK(attr>>16), 'UNSAFE_MEMBER')
        need(not flags&~0x80e and method in (0,8), 'UNSAFE_MEMBER', 'flags/method')
        need(name not in found,'CATALOG_MISMATCH','duplicate member')
        ex = extras(cd[p+46+nl:p+46+nl+xl])
        us,cs,offset,disk = zip64_values(ex,[(us,0xffffffff,8),(cs,0xffffffff,8),(offset,0xffffffff,8),(disk,65535,4)])
        need(disk==0 and offset<cd_offset,'ZIP_STRUCTURE_ERROR')
        found[name] = dict(name=name,rawname=rawname,flags=flags,method=method,crc=crc,cs=cs,us=us,offset=offset)
        p += 46+nl+xl+cl
    need(p==len(cd),'ZIP_STRUCTURE_ERROR')
    return found,cd_offset

def read_member(ranges, entry, cd_offset, expected_size):
    need(entry['us']==expected_size,'CATALOG_MISMATCH','gzip size')
    offset = entry['offset']
    header = ranges.get(offset,offset+29)
    sig,version,flags,method,tm,dt,crc,cs,us,nl,xl = struct.unpack('<4s5H3I2H',header)
    need(sig==b'PK\x03\x04' and flags==entry['flags'] and method==entry['method'], 'ZIP_STRUCTURE_ERROR')
    variable = ranges.get(offset+30,offset+29+nl+xl) if nl+xl else b''
    need(variable[:nl]==entry['rawname'],'ZIP_STRUCTURE_ERROR','local name')
    local_us,local_cs = zip64_values(extras(variable[nl:]),[(us,0xffffffff,8),(cs,0xffffffff,8)])
    descriptor64 = us==0xffffffff or cs==0xffffffff
    if flags&8:
        need(crc in (0,entry['crc']) and local_us in (0,entry['us']) and local_cs in (0,entry['cs']), 'ZIP_STRUCTURE_ERROR')
    else:
        need((crc,local_us,local_cs)==(entry['crc'],entry['us'],entry['cs']),'ZIP_STRUCTURE_ERROR')
    data_start = offset+30+nl+xl
    data_end = data_start+entry['cs']
    need(entry['cs']>0 and data_end<=cd_offset,'ZIP_STRUCTURE_ERROR')
    raw = ranges.get(data_start,data_end-1,'member')
    if flags&8:
        first = ranges.get(data_end,data_end+3)
        signed = first==b'PK\x07\x08'
        length = (20 if descriptor64 else 12)+(4 if signed else 0)
        need(data_end+length<=cd_offset,'ZIP_STRUCTURE_ERROR')
        desc = ranges.get(data_end,data_end+length-1)
        parsed = struct.unpack('<IQQ' if descriptor64 else '<III',desc[4:] if signed else desc)
        need(parsed==(entry['crc'],entry['cs'],entry['us']),'ZIP_STRUCTURE_ERROR','descriptor')
    if method==8:
        decoder = zlib.decompressobj(-15)
        try:
            data = decoder.decompress(raw,expected_size+1)
        except zlib.error:
            raise Reject('ZIP_STRUCTURE_ERROR','deflate')
        need(len(data)==expected_size and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'ZIP_STRUCTURE_ERROR')
    else:
        data = raw
    need(len(data)==expected_size,'ZIP_STRUCTURE_ERROR')
    need(binascii.crc32(data)&0xffffffff==entry['crc'],'ZIP_CRC_ERROR')
    return data

def expand_gzip(data, destination, limit):
    decoder = zlib.decompressobj(31)
    written = 0
    try:
        with Path(destination).open('xb') as stream:
            for at in range(0,len(data),65536):
                part = data[at:at+65536]
                need(not decoder.eof, 'GZIP_INTEGRITY_ERROR','trailing stream')
                while part:
                    output = decoder.decompress(part,min(65536,limit-written+1))
                    need(written+len(output)<=limit,'EXPANDED_LIMIT')
                    stream.write(output);written+=len(output)
                    part = decoder.unconsumed_tail
                    need(not decoder.unused_data,'GZIP_INTEGRITY_ERROR','trailing stream')
            need(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'GZIP_INTEGRITY_ERROR','truncated gzip')
    except zlib.error as error:
        raise Reject('GZIP_INTEGRITY_ERROR',str(error))
    return written

def acquire(spec, transport, output, *, requested_role='ENGINEERING_ONLY', free_bytes=None):
    spec.check(requested_role)
    output = Path(output)
    need(not output.exists(),'OUTPUT_EXISTS')
    need(output.parent.is_dir(),'OUTPUT_PARENT_REQUIRED')
    free = shutil.disk_usage(output.parent).free if free_bytes is None else free_bytes
    need(free>=spec.disk_min,'DISK_LOW')
    output.mkdir(exist_ok=False)
    ranges = None
    try:
        ranges = Ranges(transport,spec)
        entries,cd_offset = directory(ranges)
        need(all(n in entries for n in MEMBERS),'CATALOG_MISMATCH','missing member')
        members = []
        for i,name in enumerate(MEMBERS):
            data = read_member(ranges,entries[name],cd_offset,spec.expected_gzip_sizes[i])
            gzname,expanded = ('capture.gz','capture.bin') if i==0 else ('labels.gz','labels.csv')
            with (output/gzname).open('xb') as stream:
                stream.write(data)
            size = expand_gzip(data,output/expanded,spec.expanded_max[i])
            members.append(dict(name=name,gzip_file=gzname,gzip_bytes=len(data),gzip_sha256=digest(output/gzname),
                expanded_file=expanded,expanded_bytes=size,expanded_sha256=digest(output/expanded),
                ZIP_offset=entries[name]['offset'],ZIP_CRC32=entries[name]['crc']))
        manifest = dict(status='ACQUISITION_PASS',role='ENGINEERING_ONLY',source_mode=spec.source_mode,
            source_uri=spec.uri,strong_ETag=ranges.etag,release_content_length=ranges.size,
            schema_path=str(Path(spec.schema_path).resolve()),schema_sha256=spec.schema_sha256,
            code_bindings=spec.bindings,members=members,body_bytes=ranges.used,requests=ranges.requests,
            label_trust='publisher_order_assertion_not_semantic_validation',training_ready=False)
        write_json(output/'ACQUIRED.json',manifest)
        return digest(output/'ACQUIRED.json')
    except Exception as error:
        write_json(output/'FAILURE.json',dict(status='FAILED_QUARANTINE',code=getattr(error,'code',type(error).__name__),
            detail=str(error),body_bytes=ranges.used if ranges else {},requests=ranges.requests if ranges else [],training_ready=False))
        raise
