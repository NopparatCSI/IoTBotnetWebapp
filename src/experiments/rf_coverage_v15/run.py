from time import perf_counter
import argparse,gc,json
import numpy as np,joblib
from sklearn.base import clone
from src.common import CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_inner_device_v4.methods import calibration_cutoff,evaluated
from rf_pattern_v3.train import score
from rf_group_mask_v10.run import array_sha
from rf_group_mask_v10.pipeline import collision_summary
from measurements_v1.metrics import measured
from .common import ROOT,OUT,PARENT,ORIGINAL,BASE,INPUTS,JOB,key,HASH_ROOT,FAMILY,FIELDS,prepare,verify,seal,check
from .sampling import replace_redundant_rows

TARGETS=('gafgyt_tcp','gafgyt_udp')


class Hashes:
    def __init__(self,features,manifest,inventory):
        self.features=features;self.m=manifest;self.info={r['file_id']:r for r in inventory};self.cache={}
    def file(self,fid):
        fid=int(fid)
        if fid not in self.cache:
            r=self.info[fid];assert self.m['devices'][r['device_id']]=='train'
            with np.load(HASH_ROOT/f'file_{fid:03d}.npz',allow_pickle=False) as a:self.cache[fid]={n:a[n] for n in ('original115','masked85','selected')}
        return self.cache[fid]
    def frame(self,frame):
        raw=np.empty(len(frame['classes']),dtype='V16');effective=np.empty_like(raw)
        for fid in np.unique(frame['file_id']):
            sel=frame['file_id']==fid;r=self.info[int(fid)];a=self.features.arrays_for(self.m,r['source_file'],int(fid));rows=frame['row_index'][sel];at=np.searchsorted(a['rows'],rows)
            assert np.array_equal(a['rows'][at],rows)
            h=self.file(fid);raw[sel]=h['original115'][at];effective[sel]=h['masked85'][at]
        return raw,effective


def load_fit(fid,features,m,inventory):
    with np.load(OUT/'samples'/fid/'rows.npz',allow_pickle=False) as a:frame={n:a[n] for n in ('classes','devices','file_id','row_index')}
    byid={r['file_id']:r for r in inventory};x=np.empty((len(frame['classes']),115),np.float32)
    for fileid in np.unique(frame['file_id']):
        sel=frame['file_id']==fileid;r=byid[int(fileid)]
        x[sel]=features.selected(m,r['source_file'],int(fileid),frame['row_index'][sel],'train')
    frame['x']=x
    return frame


def prepare_samples(lock,outer,outer_id,features,m,inventory,hashes):
    marker=OUT/'all_samples_frozen.json'
    if marker.exists():
        frozen=verify_record(read_json(marker));assert frozen['experiment_sha256']==lock['sha256']
        for fid,h in frozen['sample_units'].items():check(OUT/'samples'/fid,lock);assert sha256(OUT/'samples'/fid/'completion.json')==h
        check(OUT/'common_references',lock);return
    assert not (OUT/'models').exists(),'All samples must freeze before any fit'
    byid={r['file_id']:r for r in inventory};di=sorted(m['devices']);units={}
    for definition in lock['fitsets']:
        fid=definition['fit_id'];dst=OUT/'samples'/fid
        if dst.exists():raise FileExistsError('Preserve incomplete sample preparation')
        dst.mkdir(parents=True);old=subset(outer,np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]))
        parent=read_json(PARENT/'models'/fid/'fit_identity.json');assert identity_digest(old)==parent['fit_identity_sha256'] and outer_id==parent['outer_identity_sha256']
        new={n:old[n].copy() for n in ('classes','devices','file_id','row_index')};file_rows=[]
        for fileid in np.unique(old['file_id']):
            r=byid[int(fileid)];assert r['device_id'] in definition['fit_devices'] and r['device_id'] not in definition['excluded_devices']
            sel=old['file_id']==fileid;oldrows=old['row_index'][sel];a=features.arrays_for(m,r['source_file'],int(fileid));at=np.searchsorted(a['rows'],oldrows);h=hashes.file(fileid)
            assert np.array_equal(a['rows'][at],oldrows) and np.array_equal(np.flatnonzero(h['selected']),at)
            meta={n:r[n] for n in ('file_id','source_file','device_id','class_id')}
            if r['class_id'] in TARGETS:
                chosen,s=replace_redundant_rows(h['masked85'],at,[44,int(fileid),15],2000)
                new['row_index'][sel]=a['rows'][chosen]
                s.update(added_raw_rows=[int(a['rows'][i]) for i in s.pop('added_positions')],removed_raw_rows=[int(a['rows'][i]) for i in s.pop('removed_positions')])
                file_rows.append(dict(meta,**s))
            else:
                file_rows.append(dict(meta,budget=len(at),retained_original_rows=len(at),missing_patterns=0,added_raw_rows=[],removed_raw_rows=[],non_target_unchanged=True))
        for n in ('classes','devices','file_id'):np.testing.assert_array_equal(new[n],old[n])
        np.savez(dst/'rows.npz',**new);fit=load_fit(fid,features,m,inventory)
        raw,eff=hashes.frame(fit);control_raw,control_eff=hashes.frame(old)
        np.savez(dst/'references.npz',control_raw=np.unique(control_raw),control_effective=np.unique(control_eff),candidate_raw=np.unique(raw),candidate_effective=np.unique(eff),joint_raw=np.union1d(control_raw,raw),joint_effective=np.union1d(control_eff,eff))
        info=dict(fit_id=fid,fit_devices=definition['fit_devices'],fit_rows=len(fit['classes']),fit_identity_sha256=identity_digest(fit),raw_training_x_sha256=array_sha(fit['x']),
            control_fit_identity_sha256=identity_digest(old),control_raw_training_x_sha256=array_sha(old['x']),outer_identity_sha256=outer_id,
            changed_rows=sum(len(r['added_raw_rows']) for r in file_rows),all_non_target_rows_unchanged=True,labels_devices_files_order_unchanged=True,
            collisions={space:collision_summary(h,fit['classes']) for space,h in [('raw',raw),('masked',eff)]})
        write_json(dst/'file_rows.json',file_rows);write_json(dst/'identity.json',info);seal(dst,lock);units[fid]=sha256(dst/'completion.json')
        print(json.dumps(dict(status='sample_frozen',fit_id=fid,rows=info['fit_rows'],changed_rows=info['changed_rows'])),flush=True)
        del fit,old,raw,eff,control_raw,control_eff;gc.collect()
    common=OUT/'common_references';common.mkdir()
    for held,role in m['devices'].items():
        if role!='train':continue
        parts={n:[] for n in ('control_raw','control_effective','candidate_raw','candidate_effective')}
        for definition in lock['fitsets']:
            if held in definition['fit_devices']:continue
            with np.load(OUT/'samples'/definition['fit_id']/'references.npz',allow_pickle=False) as a:
                for name in parts:parts[name].append(a[name])
        refs={n:np.unique(np.concatenate(v)) for n,v in parts.items()}
        refs['joint_raw']=np.union1d(refs['control_raw'],refs['candidate_raw']);refs['joint_effective']=np.union1d(refs['control_effective'],refs['candidate_effective'])
        np.savez(common/(held+'.npz'),**refs)
    seal(common,lock)
    frozen=dict(experiment_sha256=lock['sha256'],sample_units=units,common_references_sha256=sha256(common/'completion.json'),fitsets=10,all_frozen_before_first_fit=True,calibration_or_held_used_for_sampling=False)
    frozen['sha256']=digest(frozen);write_json(marker,frozen)


def fit_model(definition,fit,lock):
    fid=definition['fit_id'];dst=OUT/'models'/fid
    if (dst/'completion.json').exists():check(dst,lock);return read_json(dst/'reference.json')
    if dst.exists():raise FileExistsError('Incomplete model preserved')
    check(OUT/'samples'/fid,lock);frozen=verify_record(read_json(OUT/'all_samples_frozen.json'));assert frozen['experiment_sha256']==lock['sha256']
    selected=read_json(OUT/'samples'/fid/'identity.json');assert identity_digest(fit)==selected['fit_identity_sha256'] and array_sha(fit['x'])==selected['raw_training_x_sha256']
    parent=read_json(PARENT/'models'/fid/'multiclass_mask_mih/reference.json');old=joblib.load(parent['model_path']);params=old.named_steps['rf'].get_params();pipe=clone(old).set_params(rf__n_jobs=2);del old
    dst.mkdir(parents=True);before=array_sha(fit['x']);t=perf_counter();print(json.dumps(dict(status='fit_started',fit_id=fid,rows=len(fit['classes']))),flush=True)
    pipe.fit(fit['x'],fit['classes']);elapsed=perf_counter()-t;pipe.named_steps['rf'].n_jobs=1
    assert pipe.named_steps['rf'].get_params()==params and array_sha(fit['x'])==before
    path=dst/'model.joblib';joblib.dump(pipe,path,compress=3);restored=joblib.load(path)
    probe=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];np.testing.assert_array_equal(restored.predict_proba(probe),pipe.predict_proba(probe))
    altered=probe.copy();altered[:,lock['mask_indices']]=123456;np.testing.assert_array_equal(restored.predict_proba(probe),restored.predict_proba(altered))
    record=dict(fit_id=fid,family=FAMILY,arm='multiclass',fit_devices=definition['fit_devices'],fit_rows=len(fit['classes']),fit_identity_sha256=identity_digest(fit),raw_training_x_sha256=before,
        model_path=str(path),model_sha256=sha256(path),RF_parameters=params,fit_seconds=elapsed,sample_completion_sha256=sha256(OUT/'samples'/fid/'completion.json'),
        control_model_path=parent['model_path'],control_model_sha256=parent['model_sha256'],no_extra_sample_weights=True,all_samples_frozen_sha256=sha256(OUT/'all_samples_frozen.json'),roundtrip_and_mask_invariance_verified=True)
    write_json(dst/'reference.json',record);seal(dst,lock);print(json.dumps(dict(status='model_ready',fit_id=fid,fit_seconds=elapsed)),flush=True);del pipe,restored;gc.collect();return record


def make_masks(fid,device,frame,hashes):
    raw,eff=hashes.frame(frame)
    with np.load(OUT/'samples'/fid/'references.npz',allow_pickle=False) as fit,np.load(OUT/'common_references'/(device+'.npz'),allow_pickle=False) as common:
        masks={}
        for space,h in [('raw',raw),('effective',eff)]:
            for reference,label in [('control','fixed'),('candidate','actual'),('joint','joint')]:
                masks[label+'_'+space+'_unmatched']=~np.isin(h,fit[reference+'_'+space])
                masks[label+'_'+space+'_common']=~np.isin(h,common[reference+'_'+space])
    return masks


def predict(definition,reference,device,pipe,features,m,inventory,hashes,lock):
    fid=definition['fit_id'];dst=OUT/'scores'/fid/device
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Incomplete scores preserved')
    dst.mkdir(parents=True);frame=features.full_device(JOB,device,inventory);before=array_sha(frame['x']);values,types=score(pipe,frame['x'],'multiclass');masks=make_masks(fid,device,frame,hashes)
    assert array_sha(frame['x'])==before
    parent=PARENT/'scores'/fid/'multiclass_mask_mih'/device
    assert before==read_json(parent/'identity.json')['raw_feature_sha256']
    with np.load(parent/'scores.npz',allow_pickle=False) as a:
        for n in FIELDS:np.testing.assert_array_equal(frame[n],a[n])
        for ours,theirs in [('fixed_raw_unmatched',~a['matched']),('fixed_raw_common',a['common_unmatched']),('fixed_effective_unmatched',~a['effective_matched']),('fixed_effective_common',a['effective_common_unmatched'])]:np.testing.assert_array_equal(masks[ours],theirs)
    np.savez_compressed(dst/'scores.npz',**{n:frame[n] for n in FIELDS},scores=values,closed_set=types['closed_set'],**masks)
    write_json(dst/'identity.json',dict(fit_id=fid,device=device,original_role='train',rows=len(values),model_sha256=reference['model_sha256'],raw_feature_sha256=before,evaluation_identity_sha256=identity_digest(frame),reference_scores_sha256=sha256(parent/'scores.npz')));seal(dst,lock)
    print(json.dumps(dict(status='scores_ready',fit_id=fid,device=device,rows=len(values))),flush=True);del frame,values,types;gc.collect()


def measures(frame,values,cut,closed,unmatched,common):
    result=evaluated(frame,values,cut,~unmatched,{'closed_set':closed});result['common_unmatched']=measured(frame['classes'],values>=cut,common);return result


def source_score(fid,device,family):
    if family==FAMILY:return OUT/'scores'/fid/device/'scores.npz'
    return (PARENT if family=='mask_mih' else ORIGINAL)/'scores'/fid/('multiclass_'+family)/device/'scores.npz'


def evaluate(lock):
    from .methods import select
    prior={(r['fit_id'],r['calibration_device'],r['evaluation_device'],r['family']):r for r in read_json(PARENT/'route_metrics.json') if r['arm']=='multiclass'}
    records=[]
    for route in lock['routes']:
        fid=route['fit_id'];held=route['evaluation_device'];caldevice=route['calibration_device']
        with np.load(source_score(fid,held,FAMILY),allow_pickle=False) as masks:
            for family in ('baseline','mask_mih',FAMILY):
                with np.load(source_score(fid,held,family),allow_pickle=False) as a:
                    for n in FIELDS:np.testing.assert_array_equal(a[n],masks[n])
                    if family==FAMILY:
                        with np.load(source_score(fid,caldevice,family),allow_pickle=False) as cal:
                            normal=cal['classes']==0;cut,groups=calibration_cutoff(cal['scores'][normal],cal['blocks'][normal])
                    else:
                        old=prior[(fid,caldevice,held,family)];cut=old['threshold'];groups=old['calibration_groups']
                    frame={n:a[n] for n in FIELDS};scores=a['scores'];closed=a['closed_set']
                    mm={name:measures(frame,scores,cut,closed,masks[prefix+'_unmatched'],masks[prefix+'_common']) for name,prefix in [('fixed','fixed_raw'),('joint_raw','joint_raw'),('joint_effective','joint_effective')]}
                    if family!=FAMILY:assert mm['fixed']==old['metrics'],'Fixed-reference metrics must reproduce exactly'
                    actual_prefix='actual' if family==FAMILY else 'fixed'
                    actual={space:{'unmatched':measured(frame['classes'],scores>=cut,masks[actual_prefix+'_'+space+'_unmatched']),'common_unmatched':measured(frame['classes'],scores>=cut,masks[actual_prefix+'_'+space+'_common'])} for space in ('raw','effective')}
                    effective_fixed={g:measured(frame['classes'],scores>=cut,masks['fixed_effective_'+g]) for g in ('unmatched','common')}
                record=dict(JOB,**route,arm='multiclass',family=family,threshold=cut,calibration_groups=groups,metrics=mm['fixed'],joint_raw_metrics=mm['joint_raw'],joint_effective_metrics=mm['joint_effective'],actual_input_diagnostics=actual,fixed_effective_diagnostics=effective_fixed,
                    primary_cohort_definition='frozen V10 raw115 reference masks; not necessarily unseen for new model',score_path=str(source_score(fid,held,family)))
                records.append(record)
                dst=OUT/'routes'/held/caldevice/family
                if (dst/'completion.json').exists():
                    check(dst,lock);assert read_json(dst/'evaluation.json')==record
                else:
                    if dst.exists():raise FileExistsError('Incomplete evaluation preserved')
                    dst.mkdir(parents=True);write_json(dst/'evaluation.json',record);seal(dst,lock)
    assert len(records)==60;write_json(OUT/'route_metrics.json',records);decision=select(records);write_json(OUT/'decisions.json',decision)
    frozen=dict(experiment_sha256=lock['sha256'],route_metrics_sha256=sha256(OUT/'route_metrics.json'),decisions_sha256=sha256(OUT/'decisions.json'),new_models=10,new_scores=20,outer_test=False);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen)
    return decision


def run():
    lock=verify()
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed experiment preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='sample_preparation'))
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inventory);hashes=Hashes(features,m,inventory)
    try:
        prepare_samples(lock,outer,outer_id,features,m,inventory,hashes);del outer;gc.collect()
        write_json(OUT/'workflow_status.json',dict(status='running',stage='training_and_full_device_scores'))
        for definition in lock['fitsets']:
            fit=load_fit(definition['fit_id'],features,m,inventory);reference=fit_model(definition,fit,lock);pipe=joblib.load(reference['model_path'])
            for device in definition['excluded_devices']:predict(definition,reference,device,pipe,features,m,inventory,hashes,lock)
            del fit,pipe;gc.collect()
        write_json(OUT/'all_models_scores_frozen.json',dict(experiment_sha256=lock['sha256'],new_models=10,new_scores=20,before_new_cutoffs=True))
        decision=evaluate(lock);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',new_models=10,new_scores=20,outer_test=False));print(json.dumps(dict(status='trial_complete',preferred_research_family=decision['preferred_research_family'],selected_qualified_family=decision['selected_qualified_family'])),flush=True)
    except Exception as exc:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(exc).__name__,message=str(exc)));raise
    finally:features.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
