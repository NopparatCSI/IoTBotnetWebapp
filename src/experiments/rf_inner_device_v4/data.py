from pathlib import Path
from itertools import islice
import csv,hashlib,json
import numpy as np
from src.common import CLASSES,read_json,write_json
from src.benchmark_protocol import sha256
from src.data_inventory import numeric_block
from src.overlap import fingerprints
from measurements_v1.hashes import require_role,HashIndex
from rf_pattern_v3.data import train_frame
from .common import OUT,BASE,INPUTS,JOBS,key,verify,seal,check


def guard(manifest,source):require_role(manifest,source,'train')


def build_cache():
    lock=verify();dst=OUT/'train_device_features'
    if (dst/'completion.json').exists():check(dst,lock);return
    dst.mkdir(exist_ok=True);base=read_json(BASE/'implementation_lock.json');wanted={};requests=[]
    for j in JOBS:
        m=read_json(INPUTS/key(j)/'split_manifest.json')
        for e in m['entries']:
            if e['role']=='train' and e['use']=='rf_train':guard(m,e['source_file']);wanted[e['source_file']]=True;requests.append(dict(j,source_file=e['source_file'],outer_role='train',purpose='inner held-full/calibration-benign/fit actual subset'))
    inventory={r['source_file']:r for r in base['inventory']};schema=read_json(BASE/'feature_schema.json')['feature_names'];root=Path(base['data_root']).resolve();old=HashIndex(OUT.parent/'multidevice_measurements_v1/fingerprint_index');records=[]
    try:
        for source in sorted(wanted):
            r=inventory[source];folder=dst/f"file_{r['file_id']:03d}";marker=folder/'source_identity.json'
            if marker.exists():
                record=read_json(marker)
                for n,h in record['files'].items():assert sha256(folder/n)==h,n
                records.append(record);continue
            if folder.exists():raise FileExistsError('Incomplete new feature cache preserved')
            folder.mkdir();path=(root/source).resolve()
            if not path.is_relative_to(root):raise PermissionError('Source escaped audited dataset')
            specs={'rows':(np.int64,(r['valid_rows'],)),'x':(np.float32,(r['valid_rows'],115)),'hash32':('V16',(r['valid_rows'],))};arrays={n:np.lib.format.open_memmap(folder/(n+'.npy'),mode='w+',dtype=d,shape=s) for n,(d,s) in specs.items()};offset=found=overlap=0;h=hashlib.sha256();before=path.stat()
            with path.open('rb') as stream:
                header=stream.readline();h.update(header)
                if next(csv.reader([header.decode('utf-8-sig').strip()]))!=schema:raise ValueError('Feature schema changed')
                while lines:=list(islice(stream,5000)):
                    h.update(b''.join(lines));local,x,invalid=numeric_block(lines,115);rows=offset+local;x=x.astype(np.float32);fp=fingerprints(x,'<f4');end=found+len(rows)
                    known=np.asarray(old.arrays[r['file_id']]['available'][rows])
                    if known.any():
                        if not np.array_equal(fp[known],old.selected(r['file_id'],rows[known],'hash32')):raise ValueError('Previously verified feature inputs changed')
                        overlap+=int(known.sum())
                    arrays['rows'][found:end]=rows;arrays['x'][found:end]=x;arrays['hash32'][found:end]=fp;found=end;offset+=len(lines)
            after=path.stat()
            for a in arrays.values():a.flush();a._mmap.close()
            if h.hexdigest()!=r['sha256'] or found!=r['valid_rows'] or offset!=r['row_count'] or (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Source identity/count changed')
            record=dict(file_id=r['file_id'],source_file=source,folder=str(folder),valid_rows=found,source_sha256=r['sha256'],previously_verified_rows_crosschecked=overlap,files={n+'.npy':sha256(folder/(n+'.npy')) for n in specs});write_json(marker,record);records.append(record)
            print(json.dumps(dict(status='full_training_device_source_cached',source=source,valid_rows=found)),flush=True)
    finally:old.close()
    write_json(dst/'index.json',records);write_json(dst/'authorized_requests.json',requests);seal(dst,lock)


class Features:
    def __init__(self):self.records={r['file_id']:r for r in read_json(OUT/'train_device_features/index.json')};self.arrays={}
    def arrays_for(self,manifest,source,fid):
        guard(manifest,source);r=self.records[int(fid)]
        if r['source_file']!=source:raise ValueError('Feature ID/source changed')
        if fid not in self.arrays:
            d=Path(r['folder']);self.arrays[fid]={n:np.load(d/(n+'.npy'),mmap_mode='r',allow_pickle=False) for n in ('rows','x','hash32')}
        return self.arrays[fid]
    def selected(self,manifest,source,fid,rows,role='train',frozen=False):
        if role!='train':raise PermissionError('Inner selector may only access original training devices')
        a=self.arrays_for(manifest,source,fid);at=np.searchsorted(a['rows'],rows)
        if np.any(at>=len(a['rows'])) or not np.array_equal(a['rows'][at],rows):raise PermissionError('Invalid raw-row request')
        return np.asarray(a['x'][at])
    def hashes(self,manifest,frame,inventory):
        byid={r['file_id']:r for r in inventory};h=np.empty(len(frame['classes']),dtype='V16')
        for fid in np.unique(frame['file_id']):
            mask=frame['file_id']==fid;a=self.arrays_for(manifest,byid[int(fid)]['source_file'],int(fid));at=np.searchsorted(a['rows'],frame['row_index'][mask])
            if np.any(at>=len(a['rows'])) or not np.array_equal(a['rows'][at],frame['row_index'][mask]):raise ValueError('Feature hash row identity changed')
            h[mask]=a['hash32'][at]
        return h
    def full_device(self,j,device,inventory,benign_only=False):
        m=read_json(INPUTS/key(j)/'split_manifest.json')
        if m['devices'].get(device)!='train':raise PermissionError('Inner holdouts/calibration must be original train devices')
        parts={n:[] for n in ('x','classes','devices','file_id','row_index','blocks')}
        for r in sorted(inventory,key=lambda r:r['source_file']):
            if r['device_id']!=device or (benign_only and r['class_id']!='benign'):continue
            a=self.arrays_for(m,r['source_file'],r['file_id']);n=len(a['rows']);parts['x'].append(np.asarray(a['x']));parts['classes'].append(np.full(n,CLASSES.index(r['class_id']),dtype=np.uint8));parts['devices'].append(np.full(n,sorted(m['devices']).index(device),dtype=np.uint8));parts['file_id'].append(np.full(n,r['file_id'],dtype=np.uint16));parts['row_index'].append(np.asarray(a['rows']));parts['blocks'].append(np.minimum(np.arange(n)*5//n,4).astype(np.uint8))
        return {n:np.concatenate(v) for n,v in parts.items()}
    def close(self):
        for a in self.arrays.values():
            for v in a.values():v._mmap.close()
