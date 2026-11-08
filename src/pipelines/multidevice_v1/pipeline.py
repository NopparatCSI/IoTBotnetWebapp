"""Paired model fitting, staged calibration, blocked evaluation; test is never exposed."""
from pathlib import Path
import gc
import shutil
from time import perf_counter
import joblib
import numpy as np
import torch
from src.common import CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256
from src.benchmark_training import rf_scores,ae_scores,load_models
from src.train_rf import train_rf,attack_score
from src.train_ae import train_ae,errors
from src.preprocessing import AEPreprocessor
from src.calibrate_thresholds import select_single
from src.multiclass import (predict_class_probabilities,choose_multiclass_candidate,multiclass_metrics,
    behavior_metrics,gated_classes,fingerprint_label_conflicts)
from src.overlap import overlap_counts
from .protocol import verify,resolved
from .data import MultiDeviceData,seal_models,check_models,row_ranks,identity_digest,combine,subset,blocked_split
from .calibration import calibrate,metrics


def fit_models(data,plan,config,schema,artifacts):
    artifacts.mkdir();candidates=data.output/'candidates';candidates.mkdir()
    train=data.train_caches();vm=data.validation_cache('validation_model');selection=[];chosen={}
    identity=identity_digest(train['rf_train'])
    for arm in ['binary','multiclass']:
        records=[]
        for depth in plan['rf']['max_depth_candidates']:
            for leaf in plan['rf']['min_samples_leaf_candidates']:
                name=f'{arm}_depth_{depth}_leaf_{leaf}';print(f'Selecting {name}',flush=True)
                labels=(train['rf_train']['classes']!=0).astype(np.uint8) if arm=='binary' else train['rf_train']['classes']
                model=train_rf(train['rf_train']['x'],labels,seed=data.manifest['seed'],n_estimators=plan['rf']['n_estimators'],
                    max_depth=depth,min_samples_leaf=leaf,n_jobs=config['rf_fit_threads'])
                model.n_jobs=config['rf_inference_threads']
                if arm=='binary':score=rf_scores(model,vm,config['inference_batch']);class_f1=None
                else:
                    p,output=predict_class_probabilities(model,vm['x'],config['inference_batch'])
                    score=output['attack_score'];class_f1=multiclass_metrics(vm['classes'],output['closed_set'])['macro_f1']
                    del p,output
                point,_=select_single(score,vm['classes'],'RF',config['primary_budget'])
                record=dict(candidate=name,**point,size=sum(t.tree_.node_count for t in model.estimators_),candidate_order=len(records),
                    training_identity_sha256=identity,selection_role='validation_model')
                if class_f1 is not None:record['macro_f1_11']=class_f1
                records.append(record);selection.append(dict(arm=arm,**record))
                joblib.dump(model,candidates/f'{name}.joblib',compress=3);del model,score;gc.collect()
        best=(choose_multiclass_candidate(records) if arm=='multiclass' else min(records,key=lambda r:(-r['macro_attack_recall'],r['size'],r['candidate_order'])))
        shutil.copyfile(candidates/f"{best['candidate']}.joblib",artifacts/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib'))
        chosen[arm]=best
    preprocessor=AEPreprocessor().fit(train['ae_fit']['x'],train['ae_fit']['classes'],train['ae_fit']['devices'],np.full(len(train['ae_fit']['x']),'ae_fit'))
    joblib.dump(preprocessor,artifacts/'ae_preprocessing.joblib')
    fit_z,stop_z=preprocessor.transform(train['ae_fit']['x']),preprocessor.transform(train['ae_stop']['x']);ae_records=[]
    for architecture in plan['ae']['architecture_candidates']:
        name='ae_'+'_'.join(map(str,architecture));cfg=plan['ae'];print(f'Selecting {name}',flush=True)
        model,history=train_ae(fit_z,stop_z,train['ae_stop']['devices'],train['ae_fit']['classes'],train['ae_stop']['classes'],
            architecture=architecture,seed=data.manifest['seed'],epochs=cfg['max_epochs'],patience=cfg['patience'],batch_size=cfg['batch_size'],learning_rate=cfg['learning_rate'])
        score=ae_scores(model,preprocessor,vm,config['inference_batch']);point,_=select_single(score,vm['classes'],'AE',config['primary_budget'])
        record=dict(candidate=name,**point,size=sum(p.numel() for p in model.parameters()),candidate_order=len(ae_records),architecture=architecture,selection_role='validation_model')
        ae_records.append(record);selection.append(dict(arm='shared_AE',**record))
        torch.save(model.state_dict(),candidates/f'{name}.pt');write_json(candidates/f'{name}_history.json',history)
        del model,score;gc.collect()
    best=min(ae_records,key=lambda r:(-r['macro_attack_recall'],r['size'],r['candidate_order']));chosen['AE']=best
    shutil.copyfile(candidates/f"{best['candidate']}.pt",artifacts/'ae_weights.pt');write_json(artifacts/'ae_architecture.json',best['architecture'])
    write_json(artifacts/'feature_schema.json',schema);write_json(artifacts/'class_schema.json',dict(classes=CLASSES,probability_order='canonical mapping from classes_',type_rejection_calibrated=False))
    write_json(artifacts/'training_identity.json',dict(row_manifest_sha256=data.manifest['sha256'],RF_binary=identity,RF_multiclass=identity,
        AE_fit=identity_digest(train['ae_fit']),AE_stop=identity_digest(train['ae_stop']),train_devices=5,metadata_as_features=False))
    write_json(data.output/'model_selection.json',dict(candidates=selection,selected=chosen))
    del fit_z,stop_z
    return train,vm


def score_role(cache,models,folder,role,config):
    folder.mkdir(parents=True);rf,rf11,ae,prep=models;batch=config['inference_batch']
    ae_error=ae_scores(ae,prep,cache,batch);binary_score=rf_scores(rf,cache,batch)
    probabilities,outputs=predict_class_probabilities(rf11,cache['x'],batch,path=folder/'class_probabilities.npy')
    rank,blocks=row_ranks(cache)
    common={key:np.asarray(cache[key]) for key in ['classes','devices','file_id','row_index']}
    common.update(ae=ae_error,rank=rank,blocks=blocks,roles=np.full(len(rank),role))
    bundles={'binary':dict(common,rf=binary_score),'multiclass':dict(common,rf=outputs['attack_score'])}
    np.savez_compressed(folder/'scores.npz',**common,rf_binary=binary_score,rf_multiclass=outputs['attack_score'])
    np.savez_compressed(folder/'type_outputs.npz',**outputs)
    write_json(folder/'classification_argmax.json',dict(classes=multiclass_metrics(cache['classes'],outputs['closed_set']),
        behaviors=behavior_metrics(cache['classes'],outputs['closed_set'])))
    return bundles,outputs


def roundtrip(artifacts,vm,config,output):
    rf,ae,prep=load_models(artifacts);rf11=joblib.load(artifacts/'rf_multiclass.joblib')
    x=np.asarray(vm['x'][np.linspace(0,len(vm['x'])-1,min(1000,len(vm['x'])),dtype=int)])
    b=attack_score(rf,x);a=errors(ae,prep.transform(x),config['inference_batch']);p,_=predict_class_probabilities(rf11,x,config['inference_batch'])
    restored,restored_ae,restored_prep=load_models(artifacts);restored11=joblib.load(artifacts/'rf_multiclass.joblib')
    np.testing.assert_array_equal(b,attack_score(restored,x));np.testing.assert_allclose(a,errors(restored_ae,restored_prep.transform(x),config['inference_batch']),rtol=1e-6,atol=1e-7)
    pp,_=predict_class_probabilities(restored11,x,config['inference_batch']);np.testing.assert_array_equal(p,pp)
    np.savez_compressed(output/'roundtrip_reference.npz',x=x,binary_score=b,AE_error=a,class_probabilities=p)
    write_json(output/'roundtrip_check.json',dict(status='passed',binary='exact',multiclass='exact',AE_rtol=1e-6,AE_atol=1e-7))
    return restored,restored11,restored_ae,restored_prep


def evaluate_calibration(output,arms,thresholds,config,role,held=None):
    records=[]
    for arm,bundle in arms.items():
        for policy,definition in thresholds[arm].items():
            for budget,points in definition['budgets'].items():
                for method,point in points.items():
                    for device in np.unique(bundle['devices']):
                        value=metrics(bundle,point,bundle['devices']==device)
                        records.append(dict(arm=arm,policy=policy,budget=float(budget),method=method,role=role,device_id=int(device),
                            held_block=held,**value))
    write_json(output,records)
    return records


def pilot_gate(records,thresholds,config):
    result=[];budget=config['primary_budget'];gate=config['pilot_gate']
    for arm in ['binary','multiclass']:
        a=[r for r in records if r['arm']==arm and r['budget']==budget and r['method']=='E1']
        device_recalls={};class_drop=[];device_fpr=[]
        for device in sorted({r['device_id'] for r in a}):
            values={policy:[r for r in a if r['policy']==policy and r['device_id']==device] for policy in ['C1_primary','C4_device_block_max']}
            if any(len(v)!=5 for v in values.values()):raise ValueError('Gate requires all five held blocks per device')
            device_fpr.append(sum(r['FP'] for r in values['C4_device_block_max'])/sum(r['FP']+r['TN'] for r in values['C4_device_block_max']))
            recalls={}
            for policy,rows in values.items():
                recalls[policy]=[]
                for cls in CLASSES[1:]:
                    n=sum(r['per_class'][cls]['support'] for r in rows)
                    if not n:raise ValueError('Gate class support missing')
                    tp=sum(r['per_class'][cls]['support']*r['per_class'][cls]['alert_rate'] for r in rows)
                    recalls[policy].append(tp/n)
            class_drop.extend(np.asarray(recalls['C1_primary'])-np.asarray(recalls['C4_device_block_max']))
            device_recalls[device]={p:float(np.mean(v)) for p,v in recalls.items()}
        macro_drop=float(np.mean([v['C1_primary']-v['C4_device_block_max'] for v in device_recalls.values()]))
        c4=[r for r in a if r['policy']=='C4_device_block_max'];max_block=max(r['fpr'] for r in c4)
        useful=all(thresholds[arm]['C4_device_block_max']['budgets'][str(budget)]['E1']['useful'] for _ in [0]) and all(r['macro_attack_recall']>0 for r in c4)
        passed=useful and max_block<=gate['max_block_fpr'] and max(device_fpr)<=gate['max_device_fpr'] and macro_drop<=gate['max_macro_recall_drop'] and max(class_drop)<=gate['max_class_recall_drop']
        result.append(dict(arm=arm,passed=bool(passed),maximum_held_block_FPR=max_block,maximum_device_aggregate_FPR=max(device_fpr),
            macro_device_attack_recall_drop=macro_drop,maximum_device_class_recall_drop=float(max(class_drop)),useful=bool(useful)))
    return dict(passed=all(r['passed'] for r in result),arms=result,engineering_gate_only=True,full_benchmark_started=False)


def run_pilot(preparation,execute=False):
    if not execute:raise PermissionError('Pilot requires an explicit run-pilot --execute instruction')
    preparation=resolved(preparation);verified=verify(preparation);lock=read_json(preparation/'implementation_lock.json')
    config,plan=lock['config'],lock['plan'];output=resolved(config['pilot_output'])
    if output.exists():raise FileExistsError('Existing output must be preserved; prepare a new version')
    folder=preparation/'rows'/config['pilot_fold']/f"seed_{config['pilot_seed']}"
    if config['pilot_fold']!='fold_01' or config['pilot_seed']!=42:raise PermissionError('Only the declared first development Pilot is executable')
    manifest=read_json(folder/'split_manifest.json');schema=read_json(preparation/'feature_schema.json')
    output.mkdir(parents=True);torch.set_num_threads(config['torch_threads']);started=perf_counter()
    shutil.copytree(preparation/'source_snapshot',output/'source_snapshot');shutil.copyfile(folder/'row_manifest.npz',output/'row_manifest.npz')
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
    write_json(output/'artifact_manifest.json',dict(files=artifact_hashes,test_inference_allowed=False))
    from .verification import verify_run
    checked=verify_run(output);summary.update(status='complete_verified',independent_detection_points=checked['detection_points_recounted'])
    write_json(output/'run_summary.json',summary)
    from src.benchmark_protocol import completion_record
    completion_record(output,verified['sha256'])
    print(summary,flush=True)
    return summary
