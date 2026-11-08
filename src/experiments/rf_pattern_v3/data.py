from pathlib import Path
from collections import defaultdict
from itertools import islice
import csv,hashlib,json,gc
import numpy as np
from src.common import CLASSES,read_json,write_json
from src.benchmark_protocol import sha256
from src.data_inventory import numeric_block
from src.overlap import fingerprints
from multidevice_v1.data import identity_digest
from measurements_v1.run import load_frame
from measurements_v1.hashes import HashIndex,require_role
from .common import OUT,BASE,INPUTS,JOBS,key,verify,seal,check,models_frozen


def guard(manifest,source,role,frozen=False):
    require_role(manifest,source,role)
    if role not in ('train','validation_model','validation_threshold'):raise PermissionError('Feature role blocked')
    if role=='validation_threshold' and not frozen:raise PermissionError('Freeze all models before calibration feature access')


def requests(stage,inventory):
    wanted=defaultdict(list);logs=[];frozen=stage=='threshold'
    for j in JOBS:
        m=read_json(INPUTS/key(j)/'split_manifest.json')
        if stage=='train_vm':
            with np.load(BASE/'rows'/j['fold_id']/f"seed_{j['seed']}"/'row_manifest.npz',allow_pickle=False) as rows:
                for e in m['entries']:
                    if e['role']=='train' and e['use']=='rf_train':
                        guard(m,e['source_file'],'train');r=rows[e['rows_key']]
                        if len(r)!=e['count']:raise ValueError('Training row count changed')
                        wanted[e['source_file']].append(r.copy());logs.append(dict(j,role='train',source_file=e['source_file'],rows=len(r)))
        roles=['validation_model'] if stage=='train_vm' else ['threshold_primary','threshold_secondary'];byid={r['file_id']:r for r in inventory}
        for role in roles:
            f=load_frame(INPUTS/key(j),role,m,inventory,('classes','devices','file_id','row_index'))
            for fid in np.unique(f['file_id']):
                source=byid[int(fid)]['source_file'];guard(m,source,'validation_model' if stage=='train_vm' else 'validation_threshold',frozen)
                r=f['row_index'][f['file_id']==fid];wanted[source].append(r);logs.append(dict(j,role=role,source_file=source,rows=len(r)))
    return {s:np.unique(np.concatenate(parts)) for s,parts in wanted.items()},logs


def build_cache(stage):
    lock=verify()
    if stage not in ('train_vm','threshold'):raise ValueError('Unknown cache stage')
    if stage=='threshold':models_frozen(lock)
    folder=OUT/'features'/stage
    if (folder/'completion.json').exists():check(folder,lock);return
    folder.mkdir(parents=True,exist_ok=True);base=read_json(BASE/'implementation_lock.json');inventory=base['inventory'];wanted,logs=requests(stage,inventory);by_source={r['source_file']:r for r in inventory};features=read_json(BASE/'feature_schema.json')['feature_names'];root=Path(base['data_root']).resolve();index=HashIndex(ROOT_MEASURED/'fingerprint_index');records=[]
    try:
        for source,target in sorted(wanted.items()):
            r=by_source[source];dst=folder/f"file_{r['file_id']:03d}";p=(root/source).resolve()
            if not p.is_relative_to(root) or target[0]<0 or target[-1]>=r['row_count']:raise PermissionError('Source/row escaped audited inventory')
            marker=dst/'file_identity.json'
            if marker.exists():
                saved=read_json(marker)
                for name,h in saved['files'].items():
                    if sha256(dst/name)!=h:raise ValueError('Cached feature file changed')
                if not np.array_equal(np.load(dst/'rows.npy',mmap_mode='r'),target):raise ValueError('Cached request changed')
                records.append(saved);continue
            if dst.exists():raise FileExistsError('Incomplete source cache retained')
            dst.mkdir();np.save(dst/'rows.npy',target);x=np.lib.format.open_memmap(dst/'x.npy',mode='w+',dtype=np.float32,shape=(len(target),115));offset=found=0;h=hashlib.sha256();before=p.stat()
            with p.open('rb') as stream:
                head=stream.readline();h.update(head)
                if next(csv.reader([head.decode('utf-8-sig').strip()]))!=features:raise ValueError('Feature schema changed')
                while lines:=list(islice(stream,5000)):
                    h.update(b''.join(lines));lo,hi=np.searchsorted(target,[offset,offset+len(lines)])
                    if hi>lo:
                        selected=[lines[int(i-offset)] for i in target[lo:hi]];local,v,invalid=numeric_block(selected,115)
                        if invalid or len(local)!=hi-lo:raise ValueError('Selected feature rows became invalid')
                        v=v.astype(np.float32)
                        if not np.array_equal(fingerprints(v,'<f4'),index.selected(r['file_id'],target[lo:hi],'hash32')):raise ValueError('Float32 features differ from frozen inputs')
                        x[lo:hi]=v;found+=hi-lo
                    offset+=len(lines)
            after=p.stat();x.flush();del x
            if h.hexdigest()!=r['sha256'] or found!=len(target) or offset!=r['row_count'] or (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Feature source identity changed')
            saved=dict(file_id=r['file_id'],source_file=source,folder=str(dst),rows=len(target),source_sha256=r['sha256'],files={n:sha256(dst/n) for n in ('rows.npy','x.npy')});write_json(marker,saved);records.append(saved)
            print(json.dumps(dict(status='feature_source_verified',stage=stage,source=source,rows=len(target))),flush=True)
    finally:index.close()
    write_json(folder/'index.json',records);write_json(folder/'authorized_requests.json',logs);seal(folder,lock)


ROOT_MEASURED=OUT.parent/'multidevice_measurements_v1'


class Features:
    def __init__(self,stage):
        self.stage=stage;self.records={r['file_id']:r for r in read_json(OUT/'features'/stage/'index.json')};self.arrays={}
    def selected(self,manifest,source,fid,rows,role,frozen=False):
        guard(manifest,source,role,frozen)
        if role=='validation_threshold' and self.stage!='threshold':raise PermissionError('Calibration must use the sealed threshold stage')
        r=self.records[int(fid)]
        if r['source_file']!=source:raise ValueError('Feature inventory changed')
        if fid not in self.arrays:
            d=Path(r['folder']);self.arrays[fid]=(np.load(d/'rows.npy',mmap_mode='r',allow_pickle=False),np.load(d/'x.npy',mmap_mode='r',allow_pickle=False))
        ids,x=self.arrays[fid];at=np.searchsorted(ids,rows)
        if np.any(at>=len(ids)) or not np.array_equal(ids[at],rows):raise PermissionError('Unrequested feature rows')
        return np.asarray(x[at])
    def close(self):
        for ids,x in self.arrays.values():ids._mmap.close();x._mmap.close()


def train_frame(j,features,inventory):
    folder=INPUTS/key(j);m=read_json(folder/'split_manifest.json');devices=sorted(m['devices']);by_source={r['source_file']:r for r in inventory};parts={k:[] for k in ('x','classes','devices','file_id','row_index')}
    with np.load(BASE/'rows'/j['fold_id']/f"seed_{j['seed']}"/'row_manifest.npz',allow_pickle=False) as rows:
        for e in sorted((e for e in m['entries'] if e['role']=='train' and e['use']=='rf_train'),key=lambda e:e['source_file']):
            r=rows[e['rows_key']];fid=by_source[e['source_file']]['file_id'];n=len(r);parts['x'].append(features.selected(m,e['source_file'],fid,r,'train'));parts['classes'].append(np.full(n,CLASSES.index(e['class_id']),dtype=np.uint8));parts['devices'].append(np.full(n,devices.index(e['device_id']),dtype=np.uint8));parts['file_id'].append(np.full(n,fid,dtype=np.uint16));parts['row_index'].append(r)
    result={k:np.concatenate(v) for k,v in parts.items()};old=read_json(folder/'artifacts/training_identity.json');identity=identity_digest(result)
    if identity!=old['RF_binary'] or identity!=old['RF_multiclass']:raise ValueError('Actual training row identity differs from baseline')
    return result,identity


def evaluation_x(j,frame,features,inventory,role,frozen=False):
    m=read_json(INPUTS/key(j)/'split_manifest.json');byid={r['file_id']:r for r in inventory};result=np.empty((len(frame['classes']),115),dtype=np.float32)
    # Validate every requested source role before reading the first cached feature array.
    for fid in np.unique(frame['file_id']):guard(m,byid[int(fid)]['source_file'],role,frozen)
    for fid in np.unique(frame['file_id']):
        mask=frame['file_id']==fid;result[mask]=features.selected(m,byid[int(fid)]['source_file'],int(fid),frame['row_index'][mask],role,frozen)
    return result
