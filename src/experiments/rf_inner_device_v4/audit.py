from pathlib import Path
import argparse,gc,json
import joblib,numpy as np
from sklearn.metrics import f1_score
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import match_rows
from measurements_v1.metrics import measured
from multidevice_v1.data import subset,identity_digest
from rf_pattern_v3.common import verify as verify_v3
from measurements_4_6_v1.run import verify_manifest
from .common import OUT,POOL,BASE,INPUTS,JOBS,key,verify,check
from .data import Features,train_frame,guard
from .methods import choose
from .replay import selections_frozen
from rf_pattern_v3.methods import pattern_weights


def audit():
    lock=verify();frozen=selections_frozen(lock);inventory=read_json(BASE/'implementation_lock.json')['inventory'];byid={r['file_id']:r for r in inventory};features=Features();units=groups=matches_count=type_count=weight_count=copy_count=0
    check(OUT/'train_device_features',lock)
    for request in read_json(OUT/'train_device_features/authorized_requests.json'):guard(read_json(INPUTS/key(request)/'split_manifest.json'),request['source_file'])
    try:
        for j in JOBS:
            k=key(j);m=read_json(INPUTS/k/'split_manifest.json');outer,identity=train_frame(j,features,inventory);hashes=features.hashes(m,outer,inventory);records={'binary':[],'multiclass':[]};parent_params=read_json(POOL/'models'/k/'model_selection.json')
            for definition in [r for r in lock['inner_splits'] if r['fold_id']==j['fold_id'] and r['seed']==j['seed']]:
                held=definition['evaluation_device'];caldev=definition['calibration_device'];root=OUT/'inner'/k/held;split=read_json(root/'split.json');assert not set(definition['fit_devices'])&{held,caldev} and held!=caldev
                mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in definition['fit_devices']]);fit=subset(outer,mask);assert identity_digest(fit)==split['fit_identity_sha256'] and identity==split['outer_train_identity_sha256'];fit_hash=hashes[mask];refs=np.unique(fit_hash);expected_weights,_=pattern_weights(fit_hash,fit['file_id'])
                with np.load(root/'binary_baseline/held_scores.npz',allow_pickle=False) as a:frame={n:a[n] for n in ('classes','devices','file_id','row_index','blocks')}
                assert np.all(frame['devices']==sorted(m['devices']).index(held)) and identity_digest(frame)==split['evaluation_identity_sha256']
                for fid in np.unique(frame['file_id']):
                    r=byid[int(fid)];q=frame['file_id']==fid;assert r['device_id']==held and np.all(frame['classes'][q]==CLASSES.index(r['class_id']))
                    a=features.arrays_for(m,r['source_file'],int(fid));np.testing.assert_array_equal(frame['row_index'][q],a['rows'])
                expected_matches=match_rows(features.hashes(m,frame,inventory),refs);matches_count+=1
                for arm in ('binary','multiclass'):
                    for family in ('baseline','weighted'):
                        folder=root/f'{arm}_{family}';check(folder,lock);r=read_json(folder/'evaluation.json');assert r['split_identity']==dict(fit=split['fit_identity_sha256'],calibration=split['calibration_identity_sha256'],evaluation=split['evaluation_identity_sha256']) and r['roundtrip_verified'];records[arm].append(r)
                        with np.load(folder/'held_scores.npz',allow_pickle=False) as a:
                            for n in frame:np.testing.assert_array_equal(a[n],frame[n])
                            np.testing.assert_array_equal(a['matched'],expected_matches);pred=a['rf_score']>=float(r['rf_threshold'])
                            all_m=measured(frame['classes'],pred);novel=measured(frame['classes'],pred,~expected_matches)
                            for name,actual in [('overall',all_m),('unmatched',novel)]:
                                for field in ('TP','FP','TN','FN','per_class'):assert actual[field]==r['metrics'][name][field]
                            if arm=='multiclass':
                                present=np.unique(frame['classes']);actual=f1_score(frame['classes'],a['closed_set'],labels=present,average='macro',zero_division=0);assert abs(actual-r['metrics']['types']['present_class_macro_f1'])<1e-12;type_count+=1
                        with np.load(folder/'calibration_scores.npz',allow_pickle=False) as a:
                            assert len(np.unique(a['file_id']))==1;fid=int(a['file_id'][0]);assert byid[fid]['device_id']==caldev and byid[fid]['class_id']=='benign';meta=dict(file_id=a['file_id'],row_index=a['row_index'],classes=np.zeros(len(a['row_index']),dtype=np.uint8),devices=np.full(len(a['row_index']),sorted(m['devices']).index(caldev),dtype=np.uint8));assert identity_digest(meta)==split['calibration_identity_sha256']
                            exacts=[]
                            for g in r['calibration_group_counts']:
                                v=np.sort(a['rf_score'][a['blocks']==g['block']]);fp=int(np.sum(v>=float(r['rf_threshold'])));assert len(v)==g['normal_rows'] and len(v)>=1000 and fp==g['FP'] and fp<=g['FP_budget'];exacts.append(float(np.nextafter(v[len(v)-int(np.floor(.01*len(v)+1e-12))-1],np.inf)));groups+=1
                            assert max(exacts)==r['rf_threshold']
                        if family=='weighted':np.testing.assert_array_equal(np.load(folder/'sample_weights.npy',allow_pickle=False),expected_weights);weight_count+=1
                        model=joblib.load(folder/'model.joblib');assert model.get_params()==parent_params[arm]['RF_parameters'] and model.n_estimators==300 and model.n_features_in_==115;assert model.classes_.tolist()==([0,1] if arm=='binary' else list(range(11)));del model;gc.collect();units+=1
                print(json.dumps(dict(status='inner_round_independently_checked',job=k,held=held)),flush=True);del fit;gc.collect()
            saved=read_json(OUT/'selections'/k/'selection.json')
            for arm in ('binary','multiclass'):assert choose(records[arm])==saved[arm]
            del outer,hashes;gc.collect()
    finally:features.close()
    for j in JOBS:
        parent=read_json(POOL/'evaluation'/key(j)/'metrics.json');choices=read_json(OUT/'selections'/key(j)/'selection.json');vm=read_json(POOL/'models'/key(j)/'model_selection.json')
        for r in read_json(OUT/'replayed_metrics.json'):
            if r['fold_id']!=j['fold_id'] or r['seed']!=j['seed']:continue
            source_variant='baseline' if r['variant']=='baseline' else 'validation_guard_selected' if r['variant']=='VM_selected_v3' else choices[r['arm']]['selected_family'];assert r['pool_record_variant']==source_variant
            old=next(q for q in parent if q['variant']==source_variant and q['arm']==r['arm'] and q['role']==r['role'] and q['held_block']==r['held_block'] and q['policy']==r['policy'])
            for field in ('TP','FP','TN','FN','rf_threshold','per_class'):assert r[field]==old[field]
            if r['policy']=='C4_device_block_max':assert r['subgroups']==old['subgroups']
            copy_count+=1
        parent_gates=read_json(POOL/'evaluation'/key(j)/'gates.json')
        for g in read_json(OUT/'gate_results.json'):
            if g['fold_id']!=j['fold_id'] or g['seed']!=j['seed']:continue
            for arm in ('binary','multiclass'):
                variant='baseline' if g['variant']=='baseline' else 'validation_guard_selected' if g['variant']=='VM_selected_v3' else choices[arm]['selected_family']
                assert next(a for a in g['arms'] if a['arm']==arm)==next(a for a in parent_gates[variant]['arms'] if a['arm']==arm)
            assert g['passed_both']==all(a['passed'] for a in g['arms'])
    assert units==60 and matches_count==15
    verify_manifest(POOL/'REPORT_MANIFEST.json');base=read_json(BASE/'implementation_lock.json')
    for r in read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json'):assert sha256(r['path'])==r['sha256']
    for r in inventory:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']
    result=dict(status='passed',jobs=3,new_inner_forests_checked=units,inner_device_isolation_and_reference_masks_checked=matches_count,calibration_groups_recounted=groups,present_class_F1_independently_checked=type_count,inner_weight_arrays_reproduced=weight_count,selections_reproduced=6,outer_metrics_exactly_copied=copy_count,
        original_v3_models_features_scores_results_unchanged=True,supplied_dataset_files_unchanged=25,extracted_CSV_files_unchanged=89,all_inner_selections_frozen_before_outer_replay=frozen['sha256'],experiment_sha256=lock['sha256'],test_inference=False,new_outer_inference=False,old_models_replaced=False,AE_modified=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();selections_frozen(lock);integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==4
    if (OUT/'completion.json').exists():raise FileExistsError('Completed v4 delivery preserved')
    write_json(OUT/'workflow_status.json',dict(status='complete',stage='verified_delivery',jobs=3,inner_forests=60,outer_test_inference=False))
    write_json(OUT/'completion.json',dict(status='complete_verified_inner_device_v4',jobs=3,new_inner_forests=60,new_full_models=0,experiment_sha256=lock['sha256'],old_models_replaced=False,dataset_modified=False,test_inference=False,AE_modified=False))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},reporting_sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf_inner_device_v4').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf_inner_device_v4_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=integrity,visual_review=visual)
    r['sha256']=digest(r);write_json(OUT/'REPORT_MANIFEST.json',r);print(json.dumps(dict(status='delivery_complete',sha256=r['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['audit','finalize']);a=p.parse_args();audit() if a.command=='audit' else finalize()
