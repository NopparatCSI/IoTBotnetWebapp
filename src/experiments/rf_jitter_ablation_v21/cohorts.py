import gc,json
from pathlib import Path
import numpy as np
from src.common import CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from src.experiments.rf_learning_curve_v16.run import inputs
from .pipeline import MaskMIHPlusJitter
from .common import OUT,V16,FIELDS,JOB,verify,seal,check,score_path

class Hash84:
    def __init__(self,features,manifest,inventory):self.features=features;self.m=manifest;self.info={r['file_id']:r for r in inventory};self.cache={}
    def file(self,fid):
        fid=int(fid)
        if fid not in self.cache:
            with np.load(OUT/'hashes84'/f'file_{fid:03d}.npz',allow_pickle=False) as a:self.cache[fid]=a['hash84']
        return self.cache[fid]
    def frame(self,frame):
        result=np.empty(len(frame['classes']),dtype='V16')
        for fid in np.unique(frame['file_id']):
            r=self.info[int(fid)];assert self.m['devices'][r['device_id']]=='train';a=self.features.arrays_for(self.m,r['source_file'],int(fid));mask=frame['file_id']==fid;at=np.searchsorted(a['rows'],frame['row_index'][mask]);np.testing.assert_array_equal(a['rows'][at],frame['row_index'][mask]);result[mask]=self.file(fid)[at]
        return result

def prepare_cohorts(lock):
    marker=OUT/'all_cohorts_frozen.json'
    if marker.exists():
        frozen=verify_record(read_json(marker));assert frozen['experiment_sha256']==lock['sha256'] and frozen['all_before_first_fit']
        for rel,h in frozen['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
        return
    assert not (OUT/'models').exists();inventory,m=inputs();features=Features();masker=MaskMIHPlusJitter(tuple(lock['mask_indices']));units={};folder=OUT/'hashes84'
    if folder.exists():raise FileExistsError('Partial84 cache preserved')
    folder.mkdir()
    try:
        identities=[]
        for r in inventory:
            if m['devices'][r['device_id']]!='train':continue
            a=features.arrays_for(m,r['source_file'],r['file_id']);hashes=fingerprints(masker.transform(a['x']),'<f4');np.savez_compressed(folder/f"file_{r['file_id']:03d}.npz",hash84=hashes)
            identities.append(dict(file_id=r['file_id'],source_file=r['source_file'],device=r['device_id'],class_id=r['class_id'],rows=len(hashes),unique84=len(np.unique(hashes)),source_identity_sha256=sha256(Path(features.records[r['file_id']]['folder'])/'source_identity.json')))
            print(json.dumps(dict(status='hash84_cached',file_id=r['file_id'],rows=len(hashes))),flush=True);del hashes;gc.collect()
        assert len(identities)==45;write_json(folder/'identities.json',identities);seal(folder,lock);units['hashes84']=sha256(folder/'completion.json');hh=Hash84(features,m,inventory)
        for definition in lock['fitsets']:
            fid=definition['fit_id'];dst=OUT/'references84'/fid
            if dst.exists():raise FileExistsError('Partial84 fit reference preserved')
            dst.mkdir(parents=True)
            with np.load(V16/'samples'/fid/'rows_10000.npz',allow_pickle=False) as a:frame={k:a[k] for k in ('classes','devices','file_id','row_index')}
            ident=next(q for q in read_json(V16/'samples'/fid/'identities.json') if q['cap']==10000);assert identity_digest(frame)==ident['fit_identity_sha256'];h=hh.frame(frame);np.savez_compressed(dst/'hashes.npz',hash84=np.unique(h));write_json(dst/'identity.json',dict(fit_id=fid,fit_devices=definition['fit_devices'],fit_rows=len(h),fit_identity_sha256=ident['fit_identity_sha256'],raw_training_x_sha256=ident['raw_training_x_sha256'],parent_rows_path=str(V16/'samples'/fid/'rows_10000.npz'),parent_rows_sha256=sha256(V16/'samples'/fid/'rows_10000.npz'),unique84=len(np.unique(h))));seal(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
        common=OUT/'common84'
        if common.exists():raise FileExistsError('Partial common84 preserved')
        common.mkdir()
        for device,role in m['devices'].items():
            if role!='train':continue
            parts=[]
            for definition in lock['fitsets']:
                if device in definition['fit_devices']:continue
                with np.load(OUT/'references84'/definition['fit_id']/'hashes.npz',allow_pickle=False) as a:parts.append(a['hash84'])
            np.savez_compressed(common/(device+'.npz'),hash84=np.unique(np.concatenate(parts)))
        seal(common,lock);units['common84']=sha256(common/'completion.json');support=[]
        for definition in lock['fitsets']:
            fid=definition['fit_id']
            with np.load(OUT/'references84'/fid/'hashes.npz',allow_pickle=False) as a:fit_hash=a['hash84']
            for device in definition['excluded_devices']:
                dst=OUT/'cohorts'/fid/device
                if dst.exists():raise FileExistsError('Partial84 cohort preserved')
                dst.mkdir(parents=True)
                with np.load(score_path(fid,device,'mask_n10000'),allow_pickle=False) as a:frame={k:a[k] for k in FIELDS}
                h=hh.frame(frame)
                with np.load(OUT/'common84'/(device+'.npz'),allow_pickle=False) as a:common_hash=a['hash84']
                with np.load(V16/'cohorts'/fid/device/'masks.npz',allow_pickle=False) as a:
                    masks={k:a[k] for k in ('fixed_raw_unmatched','fixed_raw_common','joint_raw_unmatched','joint_raw_common')};masks.update(joint_effective85_unmatched=a['joint_effective_unmatched'],joint_effective85_common=a['joint_effective_common'])
                masks.update(joint_effective84_unmatched=~np.isin(h,fit_hash),joint_effective84_common=~np.isin(h,common_hash))
                for group in ('unmatched','common'):assert np.all(~masks['joint_effective84_'+group]|masks['joint_effective85_'+group]) and np.all(~masks['joint_effective84_'+group]|masks['joint_raw_'+group])
                old_ident=read_json(V16/'cohorts'/fid/device/'identity.json');assert identity_digest(frame)==old_ident['identity_sha256'];np.savez_compressed(dst/'masks.npz',**masks);write_json(dst/'identity.json',dict(old_ident,active_columns=84,mask_indices=lock['mask_indices'],novel84_is_subset_of_controls_novel85_and_raw=True));seal(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
                for idx,cls in enumerate(CLASSES):support.append(dict(fit_id=fid,device=device,class_id=cls,all_rows=int(np.sum(frame['classes']==idx)),common_raw_rows=int(np.sum((frame['classes']==idx)&masks['joint_raw_common'])),common85_rows=int(np.sum((frame['classes']==idx)&masks['joint_effective85_common'])),common84_rows=int(np.sum((frame['classes']==idx)&masks['joint_effective84_common']))))
            print(json.dumps(dict(status='cohorts84_frozen',fit_id=fid)),flush=True)
        write_json(OUT/'cohort_support_before_fit.json',support);eligibility={}
        for cls in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'):
            rows=[r for r in support if r['class_id']==cls];bydev={}
            for r in rows:
                if r['device'] in bydev:assert bydev[r['device']]==r['common84_rows']
                bydev[r['device']]=r['common84_rows']
            eligibility[cls]=dict(rows_no_rotation_repeat=sum(bydev.values()),held_devices_support20=sum(n>=20 for n in bydev.values()),device_rows=bydev)
        write_json(OUT/'novel84_support_before_fit.json',eligibility);frozen=dict(experiment_sha256=lock['sha256'],units=units,all_before_first_fit=True,hash_files=45,fit_references=10,cohort_bundles=20,subset_proof=True,sampling_changed=False,new_feature_mask_only=78);frozen['sha256']=digest(frozen);write_json(marker,frozen);print(json.dumps(dict(status='all_cohorts84_frozen',target_support=eligibility)),flush=True)
    finally:features.close()
