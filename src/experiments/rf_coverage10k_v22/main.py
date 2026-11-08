import argparse,gc,json
from pathlib import Path
import numpy as np,joblib
from src.common import CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from src.experiments.rf_coverage_v15.run import Hashes
from src.experiments.rf_learning_curve_v16.run import inputs
from .common import ROOT,OUT,V16,V10,FIELDS,control_reference,score_path,prepare,verify,seal,check
from .sampling import TARGETS,choose_rows,readiness

META=('classes','devices','file_id','row_index')

def save(name,rows):write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for row in rows for k in row)))
def load_rows(path):
    with np.load(path,allow_pickle=False) as a:return {k:a[k] for k in META}
def x_for(frame,features,m,inventory):
    info={r['file_id']:r for r in inventory};x=np.empty((len(frame['classes']),115),np.float32)
    for fid in np.unique(frame['file_id']):
        r=info[int(fid)];sel=frame['file_id']==fid;x[sel]=features.selected(m,r['source_file'],int(fid),frame['row_index'][sel],'train')
    return x
def old_refs(fid):
    with np.load(V16/'samples'/fid/'references.npz',allow_pickle=False) as a:
        assert np.isin(a['c2000_raw'],a['c10000_raw']).all() and np.isin(a['c2000_effective'],a['c10000_effective']).all()
        return dict(raw=a['c10000_raw'],effective=a['c10000_effective'])

def confirm_original_models(lock):
    current_path=ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json';before=sha256(current_path);current=verify_record(read_json(current_path));assert current['family']=='mask_mih' and current['parent_version']==10 and read_json(V10/'experiment_lock.json')['no_extra_sample_weights'];rows=[];trees=0
    for definition in lock['fitsets']:
        fid=definition['fit_id'];params=None
        for cap in (2000,10000):
            ref=control_reference(fid,cap);assert sha256(ref['model_path'])==ref['model_sha256'];model=joblib.load(ref['model_path']);mask=list(model['mask'].indices);rf=model['rf'];assert sorted(mask)==sorted(lock['mask_indices']) and len(mask)==30 and 78 not in mask and rf.n_features_in_==115 and rf.get_params()==ref['RF_parameters'] and rf.class_weight=='balanced_subsample'
            if params is not None:assert rf.get_params()==params
            params=rf.get_params();used78=0
            for tree in rf.estimators_:
                values=tree.tree_.value[0,0];np.testing.assert_allclose(values/values.sum(),np.repeat(1/11,11),rtol=1e-8,atol=1e-8);used78+=int(np.sum(tree.tree_.feature==78));trees+=1
            rows.append(dict(fit_id=fid,cap=cap,family='mask_mih' if cap==2000 else 'mask_n10000',model_path=ref['model_path'],model_sha256=ref['model_sha256'],masked_columns=30,active_columns=85,jitter_mean_active=True,feature78_split_nodes=used78,extra_sample_weight=False,RF_parameters=rf.get_params()));del model,rf;gc.collect()
    assert trees==6000 and before==sha256(current_path);write_json(OUT/'original_configuration_confirmation.json',dict(status='confirmed_original_configuration',current_reference='mask_mih V10 2k',development_control='mask_n10000 V16 original',models_checked=20,trees_root_mass_checked=trees,current_reference_file_sha256=before,current_reference_bytes_changed=False,rollback_file_mutation_needed=False,jitter_mean_active=True,extra_sample_weight=False,models=rows));print(json.dumps(dict(status='original_models_confirmed',models=20,active_features=85,current_reference_changed=False)),flush=True)

def prepare_samples(lock,features,hashes,m,inventory):
    marker=OUT/'all_samples_frozen.json'
    if marker.exists():
        frozen=verify_record(read_json(marker));assert frozen['preparation_sha256']==lock['sha256'] and frozen['before_held_overlap_audit']
        for rel,h in frozen['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
        return
    units={};summaries=[];all_file_rows=[];info={r['file_id']:r for r in inventory}
    for definition in lock['fitsets']:
        fid=definition['fit_id'];folder=OUT/'samples'/fid
        if folder.exists():raise FileExistsError('Partial sample unit preserved')
        folder.mkdir(parents=True);parent_path=V16/'samples'/fid/'rows_10000.npz';old=load_rows(parent_path);new={k:v.copy() for k,v in old.items()};rows=[];changed=0
        old_id=next(r for r in read_json(V16/'samples'/fid/'identities.json') if r['cap']==10000);assert identity_digest(old)==old_id['fit_identity_sha256']
        for fileid in np.unique(old['file_id']):
            r=info[int(fileid)];assert r['device_id'] in definition['fit_devices'] and r['device_id'] not in definition['excluded_devices'];sel=old['file_id']==fileid;a=features.arrays_for(m,r['source_file'],int(fileid));at=np.searchsorted(a['rows'],old['row_index'][sel]);np.testing.assert_array_equal(a['rows'][at],old['row_index'][sel]);h=hashes.file(fileid)['masked85'];meta=dict(fit_id=fid,file_id=int(fileid),source_file=r['source_file'],device=r['device_id'],class_id=r['class_id'],rows=len(at),target=r['class_id'] in TARGETS)
            if r['class_id'] in TARGETS:
                assert len(at)==min(10000,len(a['rows']));chosen,record=choose_rows(h,at,int(fileid));new['row_index'][sel]=a['rows'][chosen];added=record.pop('added_positions');removed=record.pop('removed_positions');record.update(added_raw_rows=[int(a['rows'][i]) for i in added],removed_raw_rows=[int(a['rows'][i]) for i in removed]);changed+=len(added)
            else:
                chosen=at;record=dict(pool_rows=len(h),pool_patterns=len(np.unique(h)),old_patterns=len(np.unique(h[at])),new_patterns=len(np.unique(h[at])),missing_patterns=0,added_raw_rows=[],removed_raw_rows=[],retained_original_rows=len(at),budget=len(at),non_target_unchanged=True,retained_original_slots_unchanged=True)
            assert len(chosen)==len(at);np.testing.assert_array_equal(h[at][~np.isin(at,removed)] if r['class_id'] in TARGETS else h[at],h[chosen][~np.isin(at,removed)] if r['class_id'] in TARGETS else h[chosen]);rows.append(dict(meta,**record))
        for k in ('classes','devices','file_id'):np.testing.assert_array_equal(old[k],new[k])
        non_target=~np.isin(old['classes'],[CLASSES.index(c) for c in TARGETS]);np.testing.assert_array_equal(old['row_index'][non_target],new['row_index'][non_target]);assert int(np.sum(old['row_index']!=new['row_index']))==changed
        raw,eff=hashes.frame(new);control=old_refs(fid);assert np.isin(control['effective'],eff).all();np.savez_compressed(folder/'rows.npz',**new);np.savez_compressed(folder/'references.npz',candidate_raw=np.unique(raw),candidate_effective=np.unique(eff),joint_raw=np.union1d(control['raw'],raw))
        old_x=x_for(old,features,m,inventory);assert array_sha(old_x)==old_id['raw_training_x_sha256'];del old_x;new_x=x_for(new,features,m,inventory)
        identity=dict(fit_id=fid,fit_devices=definition['fit_devices'],fit_rows=len(new['classes']),benign_rows=int(np.sum(new['classes']==0)),parent_rows_path=str(parent_path),parent_rows_sha256=sha256(parent_path),parent_fit_identity_sha256=old_id['fit_identity_sha256'],fit_identity_sha256=identity_digest(new),raw_training_x_sha256=array_sha(new_x),replaced_rows=changed,row_id_slots_changed=changed,all_other_slots_unchanged=True,labels_devices_files_order_and_counts_unchanged=True,benign_and_non_target_rows_unchanged=True,extra_sample_weight=False,jitter_mean_active=True,active_columns=85,new_model=False)
        write_json(folder/'identity.json',identity);write_json(folder/'file_rows.json',rows);seal(folder,lock);units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json');summaries.append(identity);all_file_rows.extend(rows);print(json.dumps(dict(status='sample_prepared',fit_id=fid,rows=len(new['classes']),replacements=changed)),flush=True);del old,new,new_x,raw,eff;gc.collect()
    save('sample_summary',summaries);save('file_selection',all_file_rows);frozen=dict(preparation_sha256=lock['sha256'],units=units,fitsets=10,before_held_overlap_audit=True,selector_uses_own_fit_files_only=True,held_errors_not_used=True,new_models=0);frozen['sha256']=digest(frozen);write_json(marker,frozen)

def prepare_common_and_cohorts(lock,features,hashes,m,inventory):
    if not (OUT/'all_samples_frozen.json').exists():raise RuntimeError('Freeze all samples before inspecting held overlap')
    folder=OUT/'common_references'
    if folder.exists():raise FileExistsError('Partial common references preserved')
    folder.mkdir();units={};source_counts=[];unique_queries={}
    for device,role in m['devices'].items():
        if role!='train':continue
        parts={k:[] for k in ('control_raw','control_effective','candidate_raw','candidate_effective')}
        for d in lock['fitsets']:
            if device in d['fit_devices']:continue
            control=old_refs(d['fit_id']);parts['control_raw'].append(control['raw']);parts['control_effective'].append(control['effective'])
            with np.load(OUT/'samples'/d['fit_id']/'references.npz',allow_pickle=False) as a:
                for k in ('candidate_raw','candidate_effective'):parts[k].append(a[k])
        refs={k:np.unique(np.concatenate(v)) for k,v in parts.items()};assert np.isin(refs['control_effective'],refs['candidate_effective']).all();np.savez_compressed(folder/(device+'.npz'),**refs)
    seal(folder,lock);units['common_references']=sha256(folder/'completion.json')
    for d in lock['fitsets']:
        fid=d['fit_id'];control=old_refs(fid)
        with np.load(OUT/'samples'/fid/'references.npz',allow_pickle=False) as a:candidate={k:a[k] for k in a.files}
        for device in d['excluded_devices']:
            dst=OUT/'cohorts'/fid/device
            if dst.exists():raise FileExistsError('Partial overlap cohort preserved')
            dst.mkdir(parents=True)
            with np.load(score_path(fid,device,'mask_n10000'),allow_pickle=False) as a,np.load(score_path(fid,device,'mask_mih'),allow_pickle=False) as b:
                frame={k:a[k] for k in FIELDS}
                for k in FIELDS:np.testing.assert_array_equal(frame[k],b[k])
            raw,eff=hashes.frame(frame);masks={}
            with np.load(folder/(device+'.npz'),allow_pickle=False) as common:
                for space,h in [('raw',raw),('effective',eff)]:
                    oldfit=control[space];newfit=candidate['candidate_'+space];oldcommon=common['control_'+space];newcommon=common['candidate_'+space]
                    masks['control_'+space+'_unmatched']=~np.isin(h,oldfit);masks['candidate_'+space+'_unmatched']=~np.isin(h,newfit);masks['joint_'+space+'_unmatched']=~np.isin(h,np.union1d(oldfit,newfit));masks['control_'+space+'_common']=~np.isin(h,oldcommon);masks['candidate_'+space+'_common']=~np.isin(h,newcommon);masks['joint_'+space+'_common']=~np.isin(h,np.union1d(oldcommon,newcommon))
                    if space=='effective':
                        for group in ('unmatched','common'):np.testing.assert_array_equal(masks['candidate_'+space+'_'+group],masks['joint_'+space+'_'+group]);assert np.all(~masks['joint_'+space+'_'+group]|masks['control_'+space+'_'+group])
            with np.load(V16/'cohorts'/fid/device/'masks.npz',allow_pickle=False) as old:
                for space in ('raw','effective'):
                    for group in ('unmatched','common'):np.testing.assert_array_equal(masks['control_'+space+'_'+group],old['joint_'+space+'_'+group])
                for group in ('unmatched','common'):masks['fixed_raw_'+group]=old['fixed_raw_'+group]
            np.savez_compressed(dst/'masks.npz',**masks);write_json(dst/'identity.json',dict(fit_id=fid,device=device,rows=len(raw),identity_sha256=identity_digest(frame),samples_frozen_sha256=sha256(OUT/'all_samples_frozen.json'),predictions_made=False));seal(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
            for idx,cls in enumerate(CLASSES):
                sel=frame['classes']==idx;source_counts.append(dict(fit_id=fid,device=device,class_id=cls,all_rows=int(sel.sum()),**{k:int(np.sum(sel&v)) for k,v in masks.items()}))
            if device not in unique_queries:
                unique_queries[device]=(frame['classes'],raw,eff,{k:v for k,v in masks.items() if k.endswith('_common')})
            else:
                for k,v in unique_queries[device][3].items():np.testing.assert_array_equal(v,masks[k])
        print(json.dumps(dict(status='overlap_audited',fit_id=fid)),flush=True)
    support=[]
    for device,(classes,raw,eff,masks) in unique_queries.items():
        for idx,cls in enumerate(CLASSES):
            for space,h in [('raw',raw),('effective',eff)]:
                sel=classes==idx;new=sel&masks['joint_'+space+'_common'];old=sel&masks['control_'+space+'_common'];support.append(dict(device=device,class_id=cls,space=space,all_rows=int(sel.sum()),control_rows=int(old.sum()),rows=int(new.sum()),newly_matched_rows=int(np.sum(old&~new)),unique_new_patterns=len(np.unique(h[new])),unique_control_patterns=len(np.unique(h[old]))))
    save('overlap_by_route',source_counts);save('novel_support_by_device',support);result=readiness(support);result.update(preparation_sha256=lock['sha256'],all_samples_frozen_before_held_audit=True,new_predictions=0,model_quality_not_measured=True);write_json(OUT/'readiness.json',result);record=dict(preparation_sha256=lock['sha256'],units=units,cohort_bundles=20,samples_frozen_sha256=sha256(OUT/'all_samples_frozen.json'),fit_authorized=False);record['sha256']=digest(record);write_json(OUT/'all_cohorts_frozen.json',record);print(json.dumps(dict(status='preflight_complete',readiness=result['status'],fit_authorized=False)),flush=True)

def run():
    lock=verify(deep=True)
    if (OUT/'readiness.json').exists():raise FileExistsError('Completed preparation preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='original_configuration_confirmation'));confirm_original_models(lock);inventory,m=inputs();features=Features();hashes=Hashes(features,m,inventory)
    try:
        write_json(OUT/'workflow_status.json',dict(status='running',stage='sample_preparation'));prepare_samples(lock,features,hashes,m,inventory);write_json(OUT/'workflow_status.json',dict(status='running',stage='held_overlap_audit'));prepare_common_and_cohorts(lock,features,hashes,m,inventory);assert not (OUT/'models').exists() and not (OUT/'scores').exists();write_json(OUT/'workflow_status.json',dict(status='preparation_complete_awaiting_audit',new_models=0,new_predictions=0))
    finally:features.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','readiness'));a=p.parse_args()
    if a.command=='prepare':prepare()
    elif a.command=='run':run()
    else:verify();print(json.dumps(read_json(OUT/'readiness.json'),ensure_ascii=False));raise SystemExit(0 if read_json(OUT/'readiness.json')['ready_for_novelty_validation'] else 2)
