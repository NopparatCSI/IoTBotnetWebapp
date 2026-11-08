"""Recount persisted development outputs without fitting or opening source CSVs."""
from pathlib import Path
import math
import numpy as np
import joblib
from sklearn.metrics import confusion_matrix,f1_score
from src.common import read_json,write_json
from src.benchmark_protocol import sha256
from src.evaluate import predictions
from src.benchmark_training import load_models
from src.train_rf import attack_score
from src.train_ae import errors
from src.multiclass import predict_class_probabilities
from .data import check_models,combine,subset,identity_digest
from .calibration import groups


def load_bundles(folder):
    with np.load(Path(folder)/'scores.npz',allow_pickle=False) as f:
        common={k:f[k].copy() for k in ('ae','classes','devices','blocks','roles','file_id','row_index','rank')}
        return {arm:dict(common,rf=f['rf_'+arm].copy()) for arm in ('binary','multiclass')}


def direct_counts(bundle,point,mask):
    truth=bundle['classes'][mask]!=0;pred=predictions(bundle['rf'],bundle['ae'],point)[mask]
    return dict(TP=int(np.sum(truth&pred)),FP=int(np.sum(~truth&pred)),TN=int(np.sum(~truth&~pred)),FN=int(np.sum(truth&~pred)))


def verify_run(output):
    output=Path(output);summary=read_json(output/'run_summary.json');cfg=read_json(output/'run_config.json')
    seal=read_json(output/'models_frozen_before_calibration.json');check_models(output/'artifacts',seal)
    identity=read_json(output/'artifacts/training_identity.json')
    if identity['RF_binary']!=identity['RF_multiclass'] or identity['train_devices']!=5:raise ValueError('Paired training identity differs')
    for name,expected in read_json(output/'artifact_manifest.json')['files'].items():
        if sha256(output/name)!=expected:raise ValueError('Artifact manifest changed')
    states={name:load_bundles(output/'scores'/name) for name in ('validation_model','threshold_primary','threshold_secondary')}
    for role,state in states.items():
        np.testing.assert_array_equal(state['binary']['ae'],state['multiclass']['ae'])
        p=np.load(output/'scores'/role/'class_probabilities.npy',mmap_mode='r')
        with np.load(output/'scores'/role/'type_outputs.npz',allow_pickle=False) as types:
            np.testing.assert_allclose(np.sum(p,axis=1),1,atol=1e-10,rtol=0)
            np.testing.assert_array_equal(np.argmax(p,axis=1),types['closed_set'])
            np.testing.assert_array_equal(1-p[:,0],state['multiclass']['rf'])
            metrics=read_json(output/'scores'/role/'classification_argmax.json')['classes']
            y=state['multiclass']['classes']
            if confusion_matrix(y,types['closed_set'],labels=np.arange(11)).tolist()!=metrics['confusion_matrix']:raise ValueError('Class confusion differs')
            if abs(f1_score(y,types['closed_set'],labels=np.arange(11),average='macro',zero_division=0)-metrics['macro_f1'])>1e-12:raise ValueError('Class Macro-F1 differs')
    manifest=read_json(output/'split_manifest.json');devices=sorted(manifest['devices']);primary=devices.index(manifest['threshold_devices']['primary'])
    both={arm:combine([states['threshold_primary'][arm],states['threshold_secondary'][arm]]) for arm in ('binary','multiclass')}
    thresholds=read_json(output/'thresholds.json');total=0;constraints=0
    def check_selected(bundle,selected):
        nonlocal constraints
        for policy,definition in selected.items():
            chosen=subset(bundle,bundle['devices']==primary) if policy=='C1_primary' else bundle
            if identity_digest(chosen)!=definition['source_identity_sha256']:raise ValueError('Calibration identities differ')
            for budget,points in definition['budgets'].items():
                for point in points.values():
                    for name,mask in groups(chosen,policy,primary):
                        fp=direct_counts(chosen,point,mask)['FP'];n=int(mask.sum())
                        if fp>math.floor(float(budget)*n+1e-12):raise ValueError('Persisted calibration point exceeds group FP budget')
                        constraints+=1
    for arm in ('binary','multiclass'):
        check_selected(both[arm],thresholds[arm])
        c1=read_json(output/f'{arm}_C1_frozen.json')
        if c1!={'C1_primary':thresholds[arm]['C1_primary']}:raise ValueError('C1 control changed')
    for filename in ('validation_model_metrics.json','threshold_validation_metrics.json'):
        for record in read_json(output/filename):
            bundle=states['validation_model'][record['arm']] if filename.startswith('validation_model') else both[record['arm']]
            point=thresholds[record['arm']][record['policy']]['budgets'][str(record['budget'])][record['method']]
            counts=direct_counts(bundle,point,bundle['devices']==record['device_id'])
            if any(counts[k]!=record[k] for k in counts):raise ValueError('Full validation metrics recount failed')
            total+=1
    gated=read_json(output/'gated_type_metrics.json')
    for record in gated:
        state=states[record['role']]['multiclass'];role_path=output/'scores'/record['role']
        with np.load(role_path/'type_outputs.npz',allow_pickle=False) as types:
            cutoff=float(thresholds['multiclass'][record['policy']]['budgets'][record['budget']]['E1']['rf_threshold'])
            predicted=np.where(state['rf']>=cutoff,types['candidate_class'],0)
            matrix=confusion_matrix(state['classes'],predicted,labels=np.arange(11)).tolist()
            if matrix!=record['metrics']['confusion_matrix']:raise ValueError('Gated type confusion differs')
    membership=read_json(output/'blocked_membership.json');collected_held=[]
    for held in range(5):
        selected={arm:read_json(output/'blocked'/f'held_{held}'/f'{arm}_thresholds.json') for arm in both}
        held_states={}
        for arm,bundle in both.items():
            ev=bundle['blocks']==held;cal=np.ones(len(ev),dtype=bool)
            for file in np.unique(bundle['file_id']):
                group=bundle['file_id']==file;rank=bundle['rank'];at=rank[group&ev]
                cal[group&(rank>=max(0,int(at.min())-cfg['calibration_gap']))&(rank<int(at.max())+1+cfg['calibration_gap'])]=False
            if np.any(cal&ev):raise ValueError('Held rows leaked into calibration')
            record=next(r for r in membership if r['arm']==arm and r['held_block']==held)
            if identity_digest(bundle,cal)!=record['calibration_identity_sha256'] or identity_digest(bundle,ev)!=record['held_identity_sha256']:raise ValueError('Held/gap membership differs')
            check_selected(subset(bundle,cal),selected[arm]);held_states[arm]=subset(bundle,ev)
        this_held=read_json(output/'blocked'/f'held_{held}'/'held_metrics.json');collected_held.extend(this_held)
        for record in this_held:
            bundle=held_states[record['arm']];point=selected[record['arm']][record['policy']]['budgets'][str(record['budget'])][record['method']]
            counts=direct_counts(bundle,point,bundle['devices']==record['device_id'])
            if any(counts[k]!=record[k] for k in counts):raise ValueError('Held metrics recount failed')
            total+=1
    if collected_held!=read_json(output/'held_block_metrics.json'):raise ValueError('Combined held metrics differ from per-block records')
    from .pipeline import pilot_gate
    if pilot_gate(collected_held,thresholds,cfg)!=read_json(output/'pilot_gate.json'):raise ValueError('Gate differs from checked held metrics')
    rf,ae,prep=load_models(output/'artifacts');rf11=joblib.load(output/'artifacts/rf_multiclass.joblib')
    with np.load(output/'roundtrip_reference.npz',allow_pickle=False) as ref:
        np.testing.assert_array_equal(attack_score(rf,ref['x']),ref['binary_score'])
        p,_=predict_class_probabilities(rf11,ref['x'],cfg['inference_batch']);np.testing.assert_array_equal(p,ref['class_probabilities'])
        np.testing.assert_allclose(errors(ae,prep.transform(ref['x']),cfg['inference_batch']),ref['AE_error'],rtol=1e-6,atol=1e-7)
    reads=read_json(output/'data_access_log.json')['reads']
    if any(r['role']=='test' or manifest['devices'][r['source_file'].split('/')[0]]=='test' for r in reads):raise ValueError('Test read detected')
    if any((output/'cache'/name).exists() for name in ('test','validation_threshold')):raise ValueError('Unexpected merged/test cache')
    result=dict(status='passed',detection_points_recounted=total,group_constraints_recounted=constraints,
        paired_RF_rows='identical',shared_AE='identical',model_and_probability_roundtrip='passed',class_metrics='passed',
        C1_preserved_after_secondary=True,blocked_identities_and_gap='passed',gated_type_confusions='passed',gate_consistent_with_recounted_metrics=True,test_features_read=False,
        profile=summary['profile'],real_training_performed=summary['real_training_performed'])
    write_json(output/'verification.json',result)
    return result
