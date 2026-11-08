import gc,json
import numpy as np
from src.common import CLASSES,read_json,write_json
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.pipeline import MaskMIH
from src.experiments.rf_coverage_v15.run import Hashes
from src.experiments.rf_learning_curve_v16.run import inputs
from .common import ROOT,OUT,V16,V10,V21,FIELDS,verify,verify_manifest,dataset_unchanged,check,control_reference,score_path
from .main import META,load_rows,x_for,old_refs,array_sha
from .sampling import TARGETS,choose_rows,readiness

def audit():
    lock=verify(deep=True);samples=verify_record(read_json(OUT/'all_samples_frozen.json'));cohorts=verify_record(read_json(OUT/'all_cohorts_frozen.json'));assert samples['before_held_overlap_audit'] and samples['preparation_sha256']==cohorts['preparation_sha256']==lock['sha256'] and cohorts['samples_frozen_sha256']==sha256(OUT/'all_samples_frozen.json')
    for stage in (samples,cohorts):
        for rel,h in stage['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    restore=read_json(OUT/'original_configuration_confirmation.json');assert restore['models_checked']==20 and restore['trees_root_mass_checked']==6000 and restore['current_reference_file_sha256']==sha256(ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json') and not restore['current_reference_bytes_changed'] and restore['jitter_mean_active'] and not restore['extra_sample_weight']
    for r in restore['models']:
        ref=control_reference(r['fit_id'],r['cap']);assert sha256(r['model_path'])==r['model_sha256']==ref['model_sha256'] and r['masked_columns']==30 and r['active_columns']==85 and r['jitter_mean_active']
    inventory,m=inputs();info={r['file_id']:r for r in inventory};features=Features();hashes=Hashes(features,m,inventory);masker=MaskMIH(tuple(lock['mask_indices']));nf=nt=nc=ns=nh=nr=0;expected_refs={};total_replacements=0;summary=read_json(OUT/'sample_summary.json');files=read_json(OUT/'file_selection.json');overlap=read_json(OUT/'overlap_by_route.json');support=read_json(OUT/'novel_support_by_device.json')
    try:
        for r in inventory:
            if m['devices'][r['device_id']]!='train' or r['class_id'] not in TARGETS:continue
            a=features.arrays_for(m,r['source_file'],r['file_id']);h=hashes.file(r['file_id']);raw=fingerprints(a['x'],'<f4');eff=fingerprints(masker.transform(a['x']),'<f4');np.testing.assert_array_equal(raw,h['original115']);np.testing.assert_array_equal(eff,h['masked85']);nh+=len(raw);nf+=1;del raw,eff;gc.collect()
        for d in lock['fitsets']:
            fid=d['fit_id'];folder=OUT/'samples'/fid;old=load_rows(V16/'samples'/fid/'rows_10000.npz');new=load_rows(folder/'rows.npz');ident=read_json(folder/'identity.json');assert identity_digest(new)==ident['fit_identity_sha256'] and identity_digest(old)==ident['parent_fit_identity_sha256'] and sha256(ident['parent_rows_path'])==ident['parent_rows_sha256']
            for k in ('classes','devices','file_id'):np.testing.assert_array_equal(old[k],new[k])
            replacements=0
            for fileid in np.unique(old['file_id']):
                r=info[int(fileid)];assert r['device_id'] in d['fit_devices'] and r['device_id'] not in d['excluded_devices'];sel=old['file_id']==fileid;a=features.arrays_for(m,r['source_file'],int(fileid));before=np.searchsorted(a['rows'],old['row_index'][sel]);after=np.searchsorted(a['rows'],new['row_index'][sel]);np.testing.assert_array_equal(a['rows'][after],new['row_index'][sel]);h=hashes.file(fileid)['masked85'];rec=next(q for q in files if q['fit_id']==fid and q['file_id']==fileid)
                if r['class_id'] in TARGETS:
                    expected,record=choose_rows(h,before,int(fileid));np.testing.assert_array_equal(after,expected);missing=np.setdiff1d(np.unique(h),np.unique(h[before]));new_patterns=np.unique(h[after]);np.testing.assert_array_equal(new_patterns,np.unique(h));assert np.isin(h[before],new_patterns).all();changed=before!=after;assert int(changed.sum())==len(missing)==len(np.setdiff1d(before,after))==rec['missing_patterns'];np.testing.assert_array_equal(before[~changed],after[~changed]);assert rec['rows']==len(after)==min(10000,len(a['rows'])) and rec['retained_original_slots_unchanged'];replacements+=len(missing);nt+=1
                    assert rec['added_raw_rows']==[int(a['rows'][i]) for i in record['added_positions']] and rec['removed_raw_rows']==[int(a['rows'][i]) for i in record['removed_positions']]
                else:np.testing.assert_array_equal(before,after);assert rec['non_target_unchanged'] and not rec['added_raw_rows'] and not rec['removed_raw_rows']
                assert rec['old_patterns']==len(np.unique(h[before])) and rec['new_patterns']==len(np.unique(h[after])) and rec['pool_patterns']==len(np.unique(h));nc+=1
            assert int(np.sum(old['row_index']!=new['row_index']))==replacements==ident['replaced_rows']==ident['row_id_slots_changed'];total_replacements+=replacements
            non_target=~np.isin(old['classes'],[CLASSES.index(c) for c in TARGETS]);np.testing.assert_array_equal(old['row_index'][non_target],new['row_index'][non_target]);old_x=x_for(old,features,m,inventory);parent=next(q for q in read_json(V16/'samples'/fid/'identities.json') if q['cap']==10000);assert array_sha(old_x)==parent['raw_training_x_sha256'];del old_x;x=x_for(new,features,m,inventory);assert array_sha(x)==ident['raw_training_x_sha256']
            raw,eff=hashes.frame(new);np.testing.assert_array_equal(raw,fingerprints(x,'<f4'));np.testing.assert_array_equal(eff,fingerprints(masker.transform(x),'<f4'));nh+=len(raw);control=old_refs(fid);expected_refs[fid]=dict(candidate_raw=np.unique(raw),candidate_effective=np.unique(eff),joint_raw=np.union1d(control['raw'],raw))
            with np.load(folder/'references.npz',allow_pickle=False) as a:
                for k,v in expected_refs[fid].items():np.testing.assert_array_equal(a[k],v)
            assert np.isin(control['effective'],eff).all();s=next(q for q in summary if q['fit_id']==fid);assert s==ident;ns+=1;print(json.dumps(dict(status='sample_audited',fit_id=fid,replacements=replacements)),flush=True);del old,new,x,raw,eff;gc.collect()
        for device,role in m['devices'].items():
            if role!='train':continue
            expected_common={k:[] for k in ('control_raw','control_effective','candidate_raw','candidate_effective')}
            for d in lock['fitsets']:
                if device in d['fit_devices']:continue
                c=old_refs(d['fit_id']);expected_common['control_raw'].append(c['raw']);expected_common['control_effective'].append(c['effective'])
                for k in ('candidate_raw','candidate_effective'):expected_common[k].append(expected_refs[d['fit_id']][k])
            with np.load(OUT/'common_references'/(device+'.npz'),allow_pickle=False) as a:
                for k,v in expected_common.items():np.testing.assert_array_equal(a[k],np.unique(np.concatenate(v)))
        held_done=set()
        for d in lock['fitsets']:
            fid=d['fit_id'];control=old_refs(fid);candidate=expected_refs[fid]
            for device in d['excluded_devices']:
                with np.load(score_path(fid,device,'mask_n10000'),allow_pickle=False) as a:frame={k:a[k] for k in FIELDS}
                raw,eff=hashes.frame(frame);ident=read_json(OUT/'cohorts'/fid/device/'identity.json');assert identity_digest(frame)==ident['identity_sha256']
                with np.load(OUT/'common_references'/(device+'.npz'),allow_pickle=False) as common,np.load(OUT/'cohorts'/fid/device/'masks.npz',allow_pickle=False) as masks,np.load(V16/'cohorts'/fid/device/'masks.npz',allow_pickle=False) as parent:
                    expected={}
                    for space,h in [('raw',raw),('effective',eff)]:
                        for group,old,new in [('unmatched',control[space],candidate['candidate_'+space]),('common',common['control_'+space],common['candidate_'+space])]:
                            expected['control_'+space+'_'+group]=~np.isin(h,old);expected['candidate_'+space+'_'+group]=~np.isin(h,new);expected['joint_'+space+'_'+group]=~np.isin(h,np.union1d(old,new));np.testing.assert_array_equal(expected['control_'+space+'_'+group],parent['joint_'+space+'_'+group])
                    for group in ('unmatched','common'):expected['fixed_raw_'+group]=parent['fixed_raw_'+group]
                    for k,v in expected.items():np.testing.assert_array_equal(v,masks[k])
                    for idx,cls in enumerate(CLASSES):
                        sel=frame['classes']==idx;q=next(q for q in overlap if q['fit_id']==fid and q['device']==device and q['class_id']==cls);assert q['all_rows']==int(sel.sum())
                        for k,v in expected.items():assert q[k]==int(np.sum(sel&v));nr+=1
                    if device not in held_done:
                        for idx,cls in enumerate(CLASSES):
                            for space,h in [('raw',raw),('effective',eff)]:
                                sel=frame['classes']==idx;new=sel&expected['joint_'+space+'_common'];old=sel&expected['control_'+space+'_common'];q=next(q for q in support if q['device']==device and q['class_id']==cls and q['space']==space);assert q['rows']==int(new.sum()) and q['control_rows']==int(old.sum()) and q['all_rows']==int(sel.sum()) and q['newly_matched_rows']==int(np.sum(old&~new)) and q['unique_new_patterns']==len(np.unique(h[new])) and q['unique_control_patterns']==len(np.unique(h[old]));nr+=1
                        held_done.add(device)
                ns+=1
        expected_ready=readiness(support);actual=read_json(OUT/'readiness.json')
        for k,v in expected_ready.items():assert actual[k]==v
        assert not actual['fit_authorized'] and not (OUT/'models').exists() and not (OUT/'scores').exists() and not list(OUT.rglob('*.joblib'))
    finally:features.close()
    assert nf==13 and nt==78 and nc==270 and ns==30 and len(held_done)==5
    for folder in (V21,V16,V10,ROOT/'results/rf_coverage_v15'):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();verify(deep=True);result=dict(status='passed',sample_units=10,cohort_units=20,target_source_files_hash_reproduced=nf,target_file_choices_reproduced=nt,total_file_groups_checked=nc,input_hash_rows_checked=nh,direct_overlap_and_support_checks=nr,minimal_replacement_rows_verified=total_replacements,all_retained_row_slots_unchanged=True,benign_and_other_classes_unchanged=True,all_samples_frozen_before_held_overlap_audit=True,selector_own_fit_files_only=True,old_2k_and_10k_models_confirmed=20,current_reference_unchanged=True,HH_jit_L001_mean_active=True,old_models_dataset_cache_and_parent_results_unchanged=True,new_models=0,new_predictions=0,fit_authorized=False,readiness=actual['status'],preparation_sha256=lock['sha256']);write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

if __name__=='__main__':audit()
