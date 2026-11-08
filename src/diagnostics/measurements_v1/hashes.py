"""Hash only actual train/validation row requests; source files are never modified."""
from pathlib import Path
from collections import defaultdict
from itertools import islice
import csv,hashlib
import numpy as np
from src.common import read_json,write_json
from src.benchmark_protocol import sha256
from src.data_inventory import numeric_block
from src.overlap import fingerprints


def require_role(manifest,source,role):
    entries=[e for e in manifest['entries'] if e['source_file']==source]
    if not entries or role=='test' or any(e['role']!=role for e in entries):raise PermissionError('Hash request is not in the authorized train/validation role')


def request_rows(wanted,manifest,source,role,rows):
    require_role(manifest,source,role);rows=np.asarray(rows)
    if rows.dtype.kind not in 'iu' or rows.ndim!=1 or (len(rows) and (rows.min()<0 or rows.max()>=len(wanted[source]))):raise ValueError('Invalid requested raw-row identities')
    wanted[source][rows]=True


def create_index(data_root,inventory,features,wanted,destination):
    root=Path(data_root).resolve();destination=Path(destination)
    if destination.exists():raise FileExistsError('Preserve previous fingerprint index')
    destination.mkdir(parents=True);records=[]
    for item in inventory:
        source=item['source_file'];required=wanted[source];path=(root/source).resolve()
        if not path.is_relative_to(root):raise PermissionError('Hash source escaped dataset root')
        if len(required)!=item['row_count']:raise ValueError('Requested source size differs')
        if not required.any():continue
        folder=destination/f"file_{item['file_id']:03d}";folder.mkdir()
        arrays={key:np.lib.format.open_memmap(folder/(key+'.npy'),mode='w+',dtype='V16',shape=(item['row_count'],)) for key in ('hash64','hash32')}
        before=path.stat();h=hashlib.sha256();offset=0;found=0
        with path.open('rb') as stream:
            header=stream.readline();h.update(header)
            if next(csv.reader([header.decode('utf-8-sig').strip()]))!=features:raise ValueError('Fingerprint source schema changed')
            while lines:=list(islice(stream,5000)):
                h.update(b''.join(lines));local=np.flatnonzero(required[offset:offset+len(lines)])
                if len(local):
                    positions,values,invalid=numeric_block([lines[int(i)] for i in local],115)
                    if invalid or not np.array_equal(positions,np.arange(len(local))):raise ValueError('Authorized row is no longer valid')
                    for key,dtype in [('hash64','<f8'),('hash32','<f4')]:arrays[key][offset+local]=fingerprints(values,dtype)
                    found+=len(local)
                offset+=len(lines)
        after=path.stat()
        if h.hexdigest()!=item['sha256'] or offset!=item['row_count'] or found!=int(required.sum()) or (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Fingerprint source checksum/count changed')
        for a in arrays.values():a.flush();a._mmap.close()
        np.save(folder/'available.npy',required,allow_pickle=False)
        record=dict(source_file=source,file_id=item['file_id'],raw_rows=offset,requested_rows=found,source_sha256=h.hexdigest(),folder=str(folder.resolve()),
            files={p.name:sha256(p) for p in folder.iterdir()});records.append(record)
        write_json(destination/'progress.json',dict(completed_sources=len(records),last=record))
        print(f'Fingerprint source verified: {source} ({found} rows)',flush=True)
    write_json(destination/'index_manifest.json',dict(status='complete',records=records,features_parsed_only_for_authorized_rows=True,test_role_requested=False))
    return records


class HashIndex:
    def __init__(self,destination):
        self.by_file={r['file_id']:r for r in read_json(Path(destination)/'index_manifest.json')['records']};self.arrays={}
        for file_id,r in self.by_file.items():
            folder=Path(r['folder'])
            for name,h in r['files'].items():
                if sha256(folder/name)!=h:raise ValueError('Fingerprint index file changed')
            self.arrays[file_id]={k:np.load(folder/(k+'.npy'),mmap_mode='r',allow_pickle=False) for k in ('hash64','hash32','available')}

    def selected(self,file_id,rows,precision):
        values=self.arrays[file_id];rows=np.asarray(rows)
        if rows.dtype.kind not in 'iu' or rows.ndim!=1 or (len(rows) and (rows.min()<0 or rows.max()>=len(values['available']))) or not np.all(values['available'][rows]):raise PermissionError('Fingerprint lookup requested an unapproved row')
        return np.asarray(values[precision][rows])

    def query(self,frame,precision):
        result=np.empty(len(frame['classes']),dtype='V16')
        for file_id in np.unique(frame['file_id']):
            mask=frame['file_id']==file_id;result[mask]=self.selected(int(file_id),frame['row_index'][mask],precision)
        return result

    def close(self):
        for values in self.arrays.values():
            for a in values.values():a._mmap.close()
