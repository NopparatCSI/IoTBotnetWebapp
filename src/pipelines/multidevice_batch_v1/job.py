"""General fold/seed driver using frozen multidevice selection/calibration helpers."""
from pathlib import Path
import re
import shutil
from time import perf_counter
import numpy as np
import torch
from src.common import ROOT,CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import sha256
from src.multiclass import gated_classes,multiclass_metrics,fingerprint_label_conflicts
from src.overlap import overlap_counts
from multidevice_v1.protocol import verify,resolved
from multidevice_v1.pipeline import fit_models,roundtrip,score_role,evaluate_calibration,pilot_gate
from multidevice_v1.data import MultiDeviceData,seal_models,check_models,combine,subset,blocked_split,identity_digest
from multidevice_v1.calibration import calibrate

def run_job(preparation,fold_id,seed,output,batch_protocol_sha256,execute=False,with_outer_test=False):
    if not execute:raise PermissionError('Batch job requires explicit execute')
    preparation=resolved(preparation);verified=verify(preparation);lock=read_json(preparation/'implementation_lock.json')
    config,plan=dict(lock['config']),lock['plan'];output=Path(output).resolve()
    config.update(pilot_fold=fold_id,pilot_seed=seed,pilot_output=str(output),full_benchmark_allowed=True)
    if not output.is_relative_to(ROOT/'results') or output.parent.name!=f'{fold_id}_seed_{seed}' or not re.fullmatch(r'attempt_\d{3}',output.name):raise PermissionError('Job output must be a generated attempt under project results')
    if output.exists():raise FileExistsError('Existing output must be preserved; prepare a new version')
    folder=preparation/'rows'/config['pilot_fold']/f"seed_{config['pilot_seed']}"
    if not any(j['fold_id']==fold_id and j['seed']==seed for j in read_json(preparation/'jobs.json')):raise PermissionError('Fold/seed is not in the frozen row queue')
    manifest=read_json(folder/'split_manifest.json');schema=read_json(preparation/'feature_schema.json')
    output.mkdir(parents=True);torch.set_num_threads(config['torch_threads']);started=perf_counter()
    shutil.copytree(preparation/'source_snapshot',output/'source_snapshot');shutil.copyfile(folder/'row_manifest.npz',output/'row_manifest.npz')
    shutil.copytree(ROOT/'multidevice_batch_v1',output/'source_snapshot/multidevice_batch_v1',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(ROOT/'run_multidevice_batch.py',output/'source_snapshot/run_multidevice_batch.py')
    write_json(output/'split_manifest.json',manifest);write_json(output/'run_config.json',config)
    data=MultiDeviceData(lock['data_root'],manifest,folder/'row_manifest.npz',lock['inventory'],schema['feature_names'],output,config['chunk_rows'])
    artifacts=output/'artifacts';train,vm=fit_models(data,plan,config,schema,artifacts)
    models=roundtrip(artifacts,vm,config,output);seal=seal_models(artifacts,manifest['sha256']);write_json(output/'models_frozen_before_calibration.json',seal)
    vm_scores,vm_types=score_role(vm,models,output/'scores/validation_model','validation_model',config)
    data.unlock_primary(artifacts,seal)
    primary_cache=data.threshold_cache('primary');primary_id=data.devices.index(manifest['threshold_devices']['primary'])
    primary_scores,primary_types=score_role(primary_cache,models,output/'scores/threshold_primary','validation_threshold',config)
    thresholds={};c1_paths={}
    for arm in ['binary','multiclass']:
        thresholds[arm]=calibrate(primary_scores[arm],primary_id,config,['C1_primary'])
        path=output/f'{arm}_C1_frozen.json';write_json(path,thresholds[arm]);c1_paths[arm]=path
    data.unlock_secondary(c1_paths)
    secondary_cache=data.threshold_cache('secondary')
    secondary_scores,secondary_types=score_role(secondary_cache,models,output/'scores/threshold_secondary','validation_threshold',config)
    both={arm:combine([primary_scores[arm],secondary_scores[arm]]) for arm in ['binary','multiclass']}
    for arm in both:thresholds[arm].update(calibrate(both[arm],primary_id,config,['C2_pooled','C3_device_max','C4_device_block_max']))
    write_json(output/'thresholds.json',thresholds)
    evaluate_calibration(output/'validation_model_metrics.json',vm_scores,thresholds,config,'validation_model')
    evaluate_calibration(output/'threshold_validation_metrics.json',both,thresholds,config,'calibration_reuse')
    # Gated type metrics are separate from the closed-set argmax and detection metrics.
    gated=[]
    for role,cache,types in [('validation_model',vm,vm_types),('threshold_primary',primary_cache,primary_types),('threshold_secondary',secondary_cache,secondary_types)]:
        for policy,value in thresholds['multiclass'].items():
            for budget,points in value['budgets'].items():
                labels=gated_classes(types,float(points['E1']['rf_threshold']))
                gated.append(dict(role=role,policy=policy,budget=budget,metrics=multiclass_metrics(cache['classes'],labels)))
    write_json(output/'gated_type_metrics.json',gated)
    held_records=[];membership=[]
    for held in range(config['blocks']):
        directory=output/'blocked'/f'held_{held}';directory.mkdir(parents=True);held_arms={};selected={}
        for arm in both:
            cal,ev,record=blocked_split(both[arm],held,config['calibration_gap'],config['minimum_calibration_benign_rows'])
            selected[arm]=calibrate(subset(both[arm],cal),primary_id,config);held_arms[arm]=subset(both[arm],ev)
            membership.append(dict(arm=arm,**record));write_json(directory/f'{arm}_thresholds.json',selected[arm])
        held_records.extend(evaluate_calibration(directory/'held_metrics.json',held_arms,selected,config,'held_block',held))
    write_json(output/'blocked_membership.json',membership);write_json(output/'held_block_metrics.json',held_records)
    gate=pilot_gate(held_records,thresholds,config);write_json(output/'pilot_gate.json',gate)
    overlap=[];conflicts=[]
    for role,cache in [('validation_model',vm),('threshold_primary',primary_cache),('threshold_secondary',secondary_cache)]:
        for key in ['hash64','hash32']:
            for use in ['rf_train','ae_fit','ae_stop']:
                _,counts=overlap_counts(cache[key],cache['classes'],train[use][key],CLASSES)
                overlap.extend(dict(role=role,precision=key,reference=use,**r) for r in counts)
            conflicts.append(dict(role=role,**fingerprint_label_conflicts(cache,key)))
    write_csv(output/'overlap.csv',overlap);write_json(output/'label_conflicts.json',conflicts)
    check_models(artifacts,seal)
    for arm,path in c1_paths.items():
        if read_json(path)!= {'C1_primary':thresholds[arm]['C1_primary']}:raise AssertionError('C1 changed after secondary')
    if any(r['role']=='test' for r in data.accesses):raise AssertionError('Test features accessed')
    for slot,values in [('primary',primary_scores),('secondary',secondary_scores)]:
        np.testing.assert_array_equal(values['binary']['ae'],values['multiclass']['ae'])
    summary=dict(status='pending_verification',profile=config['profile'],real_training_performed=config['profile']=='real',synthetic_execution_only=config['profile']=='synthetic',
        fold_id=manifest['fold_id'],seed=manifest['seed'],train_counts={u:len(c['x']) for u,c in train.items()},
        evaluation_rows=dict(validation_model=len(vm['x']),threshold_primary=len(primary_cache['x']),threshold_secondary=len(secondary_cache['x'])),
        paired_RF_identity_sha256=identity_digest(train['rf_train']),shared_AE=True,models_frozen_before_calibration=True,C1_frozen_before_secondary=True,
        full_metrics_records=2*len(config['policies'])*len(config['budgets'])*5*3,held_metrics_records=len(held_records),gate_passed=gate['passed'],
        test_features_read=False,full_benchmark_started=False,deployment_ready=False,prior_test_results_seen=True,provenance_unresolved=True,
        elapsed_seconds=perf_counter()-started,implementation_lock_sha256=verified['sha256'])
    write_json(output/'run_summary.json',summary);data.arrays.close()
    artifact_hashes={p.relative_to(output).as_posix():sha256(p) for p in artifacts.iterdir() if p.is_file()}
    write_json(output/'artifact_manifest.json',dict(files=artifact_hashes,test_inference_allowed=with_outer_test,outer_test_requires_separate_freeze=True))
    from multidevice_v1.verification import verify_run
    checked=verify_run(output);summary.update(status='complete_verified',independent_detection_points=checked['detection_points_recounted'])
    summary['elapsed_seconds']=perf_counter()-started
    write_json(output/'run_summary.json',summary)
    write_json(output/'development_verification.json',dict(checked,scope='development_only'))
    summary.update(batch_protocol_sha256=batch_protocol_sha256,evaluation_scope='outer_test' if with_outer_test else 'development_only',batch_job_started=True,full_benchmark_started=config['profile']=='real')
    outer=None
    if with_outer_test:
        from .outer import evaluate_outer
        outer=evaluate_outer(output,lock,train,models,config,manifest,batch_protocol_sha256,authorized=True)
        summary.update(test_features_read=True,outer_test_rows=outer['rows'])
    write_json(output/'run_summary.json',summary)
    write_json(output/'overall_verification.json',dict(status='passed',development=checked,outer_test=outer,test_features_read=with_outer_test,batch_protocol_sha256=batch_protocol_sha256))
    from src.benchmark_protocol import completion_record
    completion_record(output,batch_protocol_sha256)
    print(summary,flush=True)
    return summary
