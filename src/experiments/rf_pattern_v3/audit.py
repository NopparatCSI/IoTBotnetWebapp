from pathlib import Path
import argparse,gc,json
import joblib,numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import subset,blocked_split,identity_digest,combine
from measurements_v1.run import load_frame
from measurements_v1.hashes import HashIndex
from measurements_4_6_v1.run import verify_manifest
from .common import OUT,BASE,INPUTS,PRIOR,JOBS,key,verify,check,models_frozen
from .data import guard,ROOT_MEASURED
from .evaluate import load_new,rf_references,VARIANTS
from .methods import pattern_weights,choose_model


def audit():
    lock=verify();freeze=models_frozen(lock);inventory=read_json(BASE/'implementation_lock.json')['inventory'];index=HashIndex(ROOT_MEASURED/'fingerprint_index');count=budgets=weights_checked=decisions=type_checks=0
    for stage in ('train_vm','threshold'):
        check(OUT/'features'/stage,lock)
        for request in read_json(OUT/'features'/stage/'authorized_requests.json'):
            m=read_json(INPUTS/key(request)/'split_manifest.json');role='train' if request['role']=='train' else 'validation_model' if request['role']=='validation_model' else 'validation_threshold';guard(m,request['source_file'],role,stage=='threshold')
    try:
        for j in JOBS:
            k=key(j);folder=INPUTS/k;dst=OUT/'evaluation'/k;check(dst,lock);m=read_json(folder/'split_manifest.json');cfg=read_json(folder/'run_config.json');sel=read_json(OUT/'models'/k/'model_selection.json');train_identity=read_json(OUT/'models'/k/'training_identity.json');original_identity=read_json(folder/'artifacts/training_identity.json')
            assert train_identity['actual_RF_train_identity_sha256']==original_identity['RF_binary']==original_identity['RF_multiclass']
            by_source={r['source_file']:r for r in inventory};hashes=[];fileids=[]
            with np.load(BASE/'rows'/j['fold_id']/f"seed_{j['seed']}"/'row_manifest.npz',allow_pickle=False) as a:
                for e in sorted((e for e in m['entries'] if e['role']=='train' and e['use']=='rf_train'),key=lambda e:e['source_file']):
                    fid=by_source[e['source_file']]['file_id'];r=a[e['rows_key']];hashes.append(index.selected(fid,r,'hash32'));fileids.append(np.full(len(r),fid,dtype=np.uint16))
            files=np.concatenate(fileids);expected,_=pattern_weights(np.concatenate(hashes),files);actual=np.load(OUT/'models'/k/'sample_weights.npy',allow_pickle=False);np.testing.assert_array_equal(expected,actual);assert len(actual)==train_identity['rows']
            for f in np.unique(files):assert abs(actual[files==f].mean()-1)<1e-12 and np.all((actual[files==f]>=.25)&(actual[files==f]<=4));weights_checked+=1
            for arm in ('binary','multiclass'):
                assert choose_model(sel[arm]['baseline'],sel[arm]['weighted'])==sel[arm]['decision'];decisions+=1
                model=joblib.load(OUT/'models'/k/f'rf_{arm}_weighted.joblib');old=joblib.load(folder/'artifacts'/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib'));assert model.get_params()==old.get_params();assert model.n_features_in_==115 and model.n_estimators==300
                assert model.classes_.tolist()==([0,1] if arm=='binary' else list(range(11)));del model,old;gc.collect()
            roles=('validation_model','threshold_primary','threshold_secondary');old={r:load_frame(folder,r,m,inventory) for r in roles};new={r:load_new(j,r,old[r]) for r in roles};both={v:combine([frames['threshold_primary'],frames['threshold_secondary']]) for v,frames in [('baseline',old),('weighted',new)]}
            for record in read_json(dst/'thresholds.json'):
                frame=both[record['variant']]
                if record['held_block'] is not None:
                    mask,_,_=blocked_split(frame,record['held_block'],cfg['calibration_gap'],cfg['minimum_calibration_benign_rows']);frame=subset(frame,mask)
                assert identity_digest(frame)==record['calibration_identity_sha256']
                for group in record['group_counts']:
                    # Independent masks from the persisted group name.
                    normal=frame['classes']==0
                    if record['policy']=='C1_primary':normal &= frame['devices']==sorted(m['devices']).index(m['threshold_devices']['primary'])
                    else:
                        dev,block=group['group'].split('/');normal &= (frame['devices']==int(dev.split('_')[1]))&(frame['blocks']==int(block.split('_')[1]))
                    fp=int(np.sum(frame['rf_'+record['arm']][normal]>=float(record['rf_threshold'])));assert int(normal.sum())==group['normal_rows'] and fp==group['FP'] and fp<=group['FP_budget'];budgets+=1
            for r in read_json(dst/'metrics.json'):
                v=sel[r['arm']]['decision']['selected_variant'] if r['variant']=='validation_guard_selected' else r['variant'];assert v==r['source_variant'];f=old[r['role']] if v=='baseline' else new[r['role']];mask=np.ones(len(f['classes']),dtype=bool) if r['held_block'] is None else f['blocks']==r['held_block'];y=f['classes'][mask];pred=f['rf_'+r['arm']][mask]>=float(r['rf_threshold'])
                assert r['TP']==int(np.sum((y!=0)&pred)) and r['FP']==int(np.sum((y==0)&pred)) and r['FN']==int(np.sum((y!=0)&~pred)) and r['TN']==int(np.sum((y==0)&~pred));count+=1
                for c in CLASSES:
                    if r['policy']=='C4_device_block_max':assert sum(r['subgroups'][g]['per_class'][c]['support'] for g in ('matched','unmatched'))==r['per_class'][c]['support'] and sum(r['subgroups'][g]['per_class'][c]['alerts'] for g in ('matched','unmatched'))==r['per_class'][c]['alerts']
            for r in read_json(dst/'type_metrics.json'):
                for kind in ('argmax','gated'):
                    a=np.array(r[kind]['confusion_matrix']);n=len(old[r['role']]['classes']) if r['held_block'] is None else int(np.sum(old[r['role']]['blocks']==r['held_block']))
                    assert a.shape==(11,11) and int(a.sum())==n;type_checks+=1
            assert read_json(dst/'gates.json')['baseline']==read_json(folder/'pilot_gate.json')
            print(json.dumps(dict(status='RF_audit_job_passed',job=k)),flush=True);del old,new,both,hashes,fileids;gc.collect()
    finally:index.close()
    print('RF weights, parameters, selections, calibration and evaluation counts checked',flush=True)
    for folder in (PRIOR,ROOT/'results/multidevice_measurements_4_6_v1',ROOT/'results/multidevice_measurements_v1',ROOT/'results/multidevice_development_analysis_v1'):verify_manifest(folder/'REPORT_MANIFEST.json')
    base=read_json(BASE/'implementation_lock.json');supplied=read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json')
    for r in supplied:assert sha256(r['path'])==r['sha256']
    for r in inventory:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']
    result=dict(status='passed',jobs=9,new_models_trained=18,actual_train_identities_checked=9,source_weight_groups_checked=weights_checked,validation_decisions_reproduced=decisions,
        outer_metric_records_recounted=count,calibration_group_budgets_recounted=budgets,RF11_type_confusions_checked=type_checks,baseline_gates_reproduced=9,
        original_models_scores_results_unchanged=True,prior_manifests_unchanged=True,supplied_dataset_files_unchanged=25,extracted_CSV_files_unchanged=89,
        models_frozen_before_calibration=freeze['sha256'],experiment_sha256=lock['sha256'],test_inference=False,original_models_replaced=False,dataset_modified=False,AE_modified=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();models_frozen(lock);integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==4
    if (OUT/'completion.json').exists():raise FileExistsError('Completed RF delivery preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_RF_pattern_v3',jobs=9,new_RF_models_trained=18,experiment_sha256=lock['sha256'],test_inference=False,original_models_replaced=False,dataset_modified=False,AE_modified=False))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},reporting_sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf_pattern_v3').glob('*.py'))},
        checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf_pattern_v3_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=integrity,visual_review=visual)
    r['sha256']=digest(r);write_json(OUT/'REPORT_MANIFEST.json',r);print(json.dumps(dict(status='delivery_complete',sha256=r['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['audit','finalize']);a=p.parse_args();audit() if a.command=='audit' else finalize()
