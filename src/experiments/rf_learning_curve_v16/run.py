import argparse,gc,json,subprocess,sys
import numpy as np
from src.common import CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_inner_device_v4.methods import calibration_cutoff
from rf_group_mask_v10.run import array_sha
from src.experiments.rf_coverage_v15.run import Hashes,measures
from measurements_v1.metrics import measured
from .common import ROOT,OUT,PARENT,BASE,INPUTS,JOB,key,FIELDS,FAMILIES,CAPS,prepare,verify,seal,check,score_path
from .sampling import nested_samples

def inputs():
    return read_json(BASE/'implementation_lock.json')['inventory'],read_json(INPUTS/key(JOB)/'split_manifest.json')

def load_fit(fid,cap,features,m,inventory):
    with np.load(OUT/'samples'/fid/f'rows_{cap}.npz',allow_pickle=False) as a:frame={n:a[n] for n in ('classes','devices','file_id','row_index')}
    info={r['file_id']:r for r in inventory};x=np.empty((len(frame['classes']),115),np.float32)
    for fileid in np.unique(frame['file_id']):
        r=info[int(fileid)];s=frame['file_id']==fileid;x[s]=features.selected(m,r['source_file'],int(fileid),frame['row_index'][s],'train')
    frame['x']=x;return frame

def prepare_samples(lock):
    marker=OUT/'all_samples_frozen.json'
    if marker.exists():
        frozen=verify_record(read_json(marker));assert frozen['experiment_sha256']==lock['sha256']
        for rel,h in frozen['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
        return
    assert not (OUT/'models').exists()
    inv,m=inputs();info={r['file_id']:r for r in inv};features=Features();outer,outer_id=train_frame(JOB,features,inv);hashes=Hashes(features,m,inv);di=sorted(m['devices']);units={}
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];folder=OUT/'samples'/fid
            if folder.exists():raise FileExistsError('Incomplete sample preparation preserved')
            folder.mkdir(parents=True);old=subset(outer,np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]))
            parent=read_json(PARENT/'models'/fid/'fit_identity.json');assert identity_digest(old)==parent['fit_identity_sha256'] and outer_id==parent['outer_identity_sha256']
            frames={cap:{n:[] for n in ('classes','devices','file_id','row_index')} for cap in CAPS};files=[]
            for fileid in dict.fromkeys(map(int,old['file_id'])):
                r=info[fileid];assert r['device_id'] in definition['fit_devices'] and r['device_id'] not in definition['excluded_devices']
                sel=old['file_id']==fileid;oldrows=old['row_index'][sel];a=features.arrays_for(m,r['source_file'],fileid);at=np.searchsorted(a['rows'],oldrows);assert np.array_equal(a['rows'][at],oldrows)
                choices={cap:at.copy() for cap in CAPS} if r['class_id']=='benign' else nested_samples(len(a['rows']),at,[44,fileid,16])
                for cap,pos in choices.items():
                    for n in ('classes','devices','file_id'):frames[cap][n].append(np.full(len(pos),old[n][sel][0],dtype=old[n].dtype))
                    frames[cap]['row_index'].append(a['rows'][pos].copy())
                    files.append(dict(cap=cap,file_id=fileid,source_file=r['source_file'],device_id=r['device_id'],class_id=r['class_id'],pool_rows=len(a['rows']),old_rows=len(at),selected_rows=len(pos),added_rows=len(pos)-len(at),benign_unchanged=r['class_id']=='benign',raw_patterns=len(np.unique(hashes.file(fileid)['original115'][pos])),effective_patterns=len(np.unique(hashes.file(fileid)['masked85'][pos]))))
            refs={};identities=[]
            for cap,parts in frames.items():
                frame={n:np.concatenate(v) for n,v in parts.items()};np.savez(folder/f'rows_{cap}.npz',**frame)
                fit=load_fit(fid,cap,features,m,inv)
                if cap==2000:
                    for n in ('classes','devices','file_id','row_index','x'):np.testing.assert_array_equal(fit[n],old[n])
                raw,eff=hashes.frame(fit);refs[f'c{cap}_raw']=np.unique(raw);refs[f'c{cap}_effective']=np.unique(eff)
                identities.append(dict(cap=cap,fit_id=fid,fit_rows=len(fit['classes']),fit_identity_sha256=identity_digest(fit),raw_training_x_sha256=array_sha(fit['x']),class_counts={c:int(np.sum(fit['classes']==i)) for i,c in enumerate(CLASSES)},fit_devices=definition['fit_devices']))
                del fit,raw,eff
            for space in ('raw','effective'):
                assert np.isin(refs[f'c2000_{space}'],refs[f'c5000_{space}']).all() and np.isin(refs[f'c5000_{space}'],refs[f'c10000_{space}']).all()
                refs['joint_'+space]=refs[f'c10000_{space}']
            np.savez(folder/'references.npz',**refs);write_json(folder/'identities.json',identities);write_json(folder/'file_rows.json',files);seal(folder,lock);units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json')
            print(json.dumps(dict(status='samples_frozen',fit_id=fid,rows={r['cap']:r['fit_rows'] for r in identities})),flush=True);del old,frames,refs;gc.collect()
        del outer;gc.collect();common=OUT/'common_references';common.mkdir()
        for device,role in m['devices'].items():
            if role!='train':continue
            parts={f'c{cap}_{space}':[] for cap in CAPS for space in ('raw','effective')}
            for definition in lock['fitsets']:
                if device in definition['fit_devices']:continue
                with np.load(OUT/'samples'/definition['fit_id']/'references.npz',allow_pickle=False) as a:
                    for name in parts:parts[name].append(a[name])
            refs={name:np.unique(np.concatenate(v)) for name,v in parts.items()};refs.update({'joint_'+space:refs[f'c10000_{space}'] for space in ('raw','effective')});np.savez(common/(device+'.npz'),**refs)
        seal(common,lock);units['common_references']=sha256(common/'completion.json')
        for definition in lock['fitsets']:
            fid=definition['fit_id']
            for device in definition['excluded_devices']:
                folder=OUT/'cohorts'/fid/device;folder.mkdir(parents=True);frame=features.full_device(JOB,device,inv);raw,eff=hashes.frame(frame);masks={}
                with np.load(OUT/'samples'/fid/'references.npz',allow_pickle=False) as fit,np.load(common/(device+'.npz'),allow_pickle=False) as full:
                    for space,h in [('raw',raw),('effective',eff)]:
                        for name in [*(f'c{cap}' for cap in CAPS),'joint']:
                            masks[f'{name}_{space}_unmatched']=~np.isin(h,fit[f'{name}_{space}']);masks[f'{name}_{space}_common']=~np.isin(h,full[f'{name}_{space}'])
                        for group in ('unmatched','common'):masks[f'fixed_{space}_{group}']=masks[f'c2000_{space}_{group}']
                with np.load(score_path(fid,device,'mask_mih'),allow_pickle=False) as a:
                    for n in FIELDS:np.testing.assert_array_equal(frame[n],a[n])
                    for name,v in [('fixed_raw_unmatched',~a['matched']),('fixed_raw_common',a['common_unmatched']),('fixed_effective_unmatched',~a['effective_matched']),('fixed_effective_common',a['effective_common_unmatched'])]:np.testing.assert_array_equal(masks[name],v)
                np.savez_compressed(folder/'masks.npz',**masks);write_json(folder/'identity.json',dict(identity_sha256=identity_digest(frame),raw_feature_sha256=array_sha(frame['x']),rows=len(frame['classes']),device=device,fit_id=fid));seal(folder,lock);units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json');del frame,raw,eff;gc.collect()
            print(json.dumps(dict(status='cohorts_frozen',fit_id=fid)),flush=True)
    finally:features.close()
    frozen=dict(experiment_sha256=lock['sha256'],units=units,all_before_first_fit=True,sampling_uses_only_own_fit_source=True,original_roles='train_only',fitsets=10,cohort_bundles=20);frozen['sha256']=digest(frozen);write_json(marker,frozen)

def evaluate(lock):
    from .methods import select
    prior={(r['fit_id'],r['calibration_device'],r['evaluation_device'],r['family']):r for r in read_json(PARENT/'route_metrics.json') if r['arm']=='multiclass'};records=[]
    for route in lock['routes']:
        fid=route['fit_id'];held=route['evaluation_device'];caldevice=route['calibration_device']
        with np.load(OUT/'cohorts'/fid/held/'masks.npz',allow_pickle=False) as masks:
            for family in ('baseline',*FAMILIES.values()):
                cap=next((k for k,v in FAMILIES.items() if v==family),2000)
                with np.load(score_path(fid,held,family),allow_pickle=False) as a:
                    if cap>2000:
                        with np.load(score_path(fid,caldevice,family),allow_pickle=False) as cal:
                            normal=cal['classes']==0;cut,groups=calibration_cutoff(cal['scores'][normal],cal['blocks'][normal])
                    else:old=prior[(fid,caldevice,held,family)];cut=old['threshold'];groups=old['calibration_groups']
                    frame={n:a[n] for n in FIELDS};values=a['scores'];closed=a['closed_set']
                    mm={name:measures(frame,values,cut,closed,masks[prefix+'_unmatched'],masks[prefix+'_common']) for name,prefix in [('fixed','fixed_raw'),('joint_raw','joint_raw'),('joint_effective','joint_effective')]}
                    if cap==2000:assert mm['fixed']==old['metrics']
                    actual={space:{group:measured(a['classes'],values>=cut,masks[f'c{cap}_{space}_{group}']) for group in ('unmatched','common')} for space in ('raw','effective')}
                record=dict(JOB,**route,arm='multiclass',family=family,cap=cap,threshold=cut,calibration_groups=groups,metrics=mm['fixed'],joint_raw_metrics=mm['joint_raw'],joint_effective_metrics=mm['joint_effective'],actual_input_diagnostics=actual,score_path=str(score_path(fid,held,family)))
                records.append(record)
    assert len(records)==80;write_json(OUT/'route_metrics.json',records);decision=select(records);write_json(OUT/'decisions.json',decision)
    frozen=dict(experiment_sha256=lock['sha256'],route_metrics_sha256=sha256(OUT/'route_metrics.json'),decisions_sha256=sha256(OUT/'decisions.json'),models=20,new_scores=40,outer_test=False);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen);return decision

def worker(*args):subprocess.run([sys.executable,'-m','src.experiments.rf_learning_curve_v16.worker',*map(str,args)],cwd=ROOT,check=True)

def run():
    lock=verify(deep=True)
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed trial preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='sample_preparation'));prepare_samples(lock)
    write_json(OUT/'workflow_status.json',dict(status='running',stage='training_and_scoring'))
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id']
            for cap in CAPS:
                if cap>2000:worker('fit',fid,cap)
                for device in definition['excluded_devices']:worker('score',fid,cap,device)
        write_json(OUT/'all_models_scores_frozen.json',dict(experiment_sha256=lock['sha256'],new_models=20,new_scores=40,control_benchmarks=20,before_new_cutoffs=True))
        decision=evaluate(lock);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',stage='awaiting_audit'));print(json.dumps(dict(status='trial_complete',preferred=decision['preferred_research_family'],qualified=decision['selected_qualified_family'])),flush=True)
    except Exception as exc:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(exc).__name__,message=str(exc)));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','samples'));args=p.parse_args()
    if args.command=='prepare':prepare()
    elif args.command=='samples':prepare_samples(verify(deep=True))
    else:run()
