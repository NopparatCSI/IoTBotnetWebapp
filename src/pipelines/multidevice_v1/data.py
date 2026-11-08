"""Five-device training caches and staged access to two threshold devices."""
from pathlib import Path
import numpy as np
from src.pilot_data import PilotData,create_cache,load_cache
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record

MODEL_FILES=('rf_binary.joblib','rf_multiclass.joblib','ae_weights.pt','ae_preprocessing.joblib','ae_architecture.json','feature_schema.json','class_schema.json','training_identity.json')


def seal_models(folder,manifest_sha):
    folder=Path(folder)
    if any(not (folder/name).is_file() for name in MODEL_FILES):raise ValueError('Complete selected models required before calibration')
    record=dict(status='models_frozen',row_manifest_sha256=manifest_sha,files={name:sha256(folder/name) for name in MODEL_FILES})
    record['sha256']=digest(record)
    return record


def check_models(folder,record):
    verify_record(record)
    if set(record['files'])!=set(MODEL_FILES):raise ValueError('Incomplete model seal')
    for name,expected in record['files'].items():
        if sha256(Path(folder)/name)!=expected:raise ValueError('Frozen model changed')


class MultiDeviceData(PilotData):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if len([d for d,r in self.manifest['devices'].items() if r=='train'])!=5:raise ValueError('Five training devices required')
        self._train=None;self._vm=None;self._threshold={};self._seal=None;self._artifacts=None;self._c1_files=None

    def guard(self,source):
        if source not in self.inventory:raise PermissionError('Source is not in the audited inventory')
        path=(self.root/source).resolve()
        if not path.is_relative_to(self.root.resolve()):raise PermissionError('Source escaped dataset root')
        role=self.manifest['devices'][source.split('/')[0]]
        if role=='test':raise PermissionError('Test features are blocked in this runner')
        if role=='validation_threshold':
            if self._seal is None:raise PermissionError('Freeze all models before reading calibration devices')
            check_models(self._artifacts,self._seal)
            device=source.split('/')[0]
            if device==self.manifest['threshold_devices']['secondary']:
                if self._c1_files is None:raise PermissionError('Freeze both C1 controls before reading secondary')
                for path,expected in self._c1_files.items():
                    if sha256(path)!=expected:raise ValueError('Frozen C1 control changed')

    def train_caches(self):
        if self._train is None:self._train=super().train_caches()
        return self._train

    def validation_cache(self,role):
        if role!='validation_model':raise PermissionError('Threshold devices require explicit primary/secondary access; test is blocked')
        if self._vm is None:self._vm=super().validation_cache(role)
        return self._vm

    def unlock_primary(self,artifacts,seal):
        check_models(artifacts,seal)
        if seal['row_manifest_sha256']!=self.manifest['sha256']:raise ValueError('Models belong to different training rows')
        self._artifacts=Path(artifacts);self._seal=seal

    def unlock_secondary(self,c1_paths):
        if self._seal is None or set(c1_paths)!= {'binary','multiclass'}:raise PermissionError('Both C1 arms must be frozen')
        paths={}
        for arm,path in c1_paths.items():
            record=read_json(path)
            if set(record)!= {'C1_primary'}:raise ValueError('Expected C1-only calibration record')
            paths[str(Path(path).resolve())]=sha256(path)
        self._c1_files=paths

    def threshold_cache(self,slot):
        if slot not in ('primary','secondary'):raise PermissionError('Unknown calibration slot')
        entries=[e for e in self.manifest['entries'] if e['role']=='validation_threshold' and e['threshold_slot']==slot]
        if not entries:raise ValueError('Missing threshold device entries')
        # Fail before even allocating a cache or opening any source.
        for e in entries:self.guard(e['source_file'])
        if slot not in self._threshold:
            cache=create_cache(self.output/'cache'/f'threshold_{slot}',sum(e['count'] for e in entries));offset=0
            for entry in entries:
                source=entry['source_file']
                for indices,values in self.chunks(source):
                    offset=self.append(cache,offset,values,indices,entry,self.inventory[source]['file_id'],self.devices.index(entry['device_id']))
            if offset!=len(cache['x']):raise ValueError('Calibration row coverage changed')
            for a in cache.values():a.flush()
            self._threshold[slot]=load_cache(self.output/'cache'/f'threshold_{slot}')
        return self._threshold[slot]


def row_ranks(cache,nblocks=5):
    size=len(cache['classes']);rank=np.empty(size,dtype=np.int64);blocks=np.empty(size,dtype=np.uint8)
    for file in np.unique(cache['file_id']):
        positions=np.flatnonzero(cache['file_id']==file);order=np.argsort(cache['row_index'][positions],kind='stable');positions=positions[order]
        rank[positions]=np.arange(len(positions));blocks[positions]=np.minimum(np.arange(len(positions))*nblocks//len(positions),nblocks-1)
    return rank,blocks


def subset(bundle,mask):
    return {key:np.asarray(value)[mask] for key,value in bundle.items()}


def combine(bundles):
    keys=set(bundles[0])
    if any(set(b)!=keys for b in bundles):raise ValueError('Score bundle keys differ')
    return {key:np.concatenate([np.asarray(b[key]) for b in bundles]) for key in keys}


def blocked_split(bundle,held,gap,minimum):
    if held not in range(5) or gap<0:raise ValueError('Invalid held block/gap')
    n=len(bundle['classes']);evaluation=np.asarray(bundle['blocks'])==held;calibration=np.ones(n,dtype=bool)
    for file in np.unique(bundle['file_id']):
        group=bundle['file_id']==file;selected=group&evaluation
        if not selected.any():raise ValueError('Every source must have rows in every held block')
        lo=int(bundle['rank'][selected].min());hi=int(bundle['rank'][selected].max())+1
        calibration[group&(bundle['rank']>=max(0,lo-gap))&(bundle['rank']<hi+gap)]=False
    excluded=~calibration&~evaluation
    if np.any(calibration&evaluation) or not np.all(calibration|evaluation|excluded):raise AssertionError('Held/gap leakage')
    for device in np.unique(bundle['devices']):
        for block in range(5):
            if block==held:continue
            count=int(np.sum(calibration&(bundle['classes']==0)&(bundle['devices']==device)&(bundle['blocks']==block)))
            if count<minimum:raise ValueError('Insufficient benign calibration group after gap')
    return calibration,evaluation,dict(held_block=held,calibration_rows=int(calibration.sum()),held_rows=int(evaluation.sum()),gap_rows=int(excluded.sum()),
        calibration_identity_sha256=identity_digest(bundle,calibration),held_identity_sha256=identity_digest(bundle,evaluation))


def identity_digest(cache,mask=None):
    import hashlib
    h=hashlib.sha256()
    for key in ('file_id','row_index','classes','devices'):
        values=np.asarray(cache[key]);values=values if mask is None else values[mask]
        h.update(key.encode());h.update(np.ascontiguousarray(values).tobytes())
    return h.hexdigest()
