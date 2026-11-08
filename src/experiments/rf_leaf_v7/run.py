from time import perf_counter
import argparse,gc,json
import numpy as np,joblib
from sklearn.base import clone
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256
from src.overlap import match_rows
from measurements_v1.metrics import measured
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_inner_device_v4.methods import calibration_cutoff,evaluated
from rf_pattern_v3.train import score
from .common import OUT,PARENT,BASE,INPUTS,JOB,key,prepare,verify,seal,check
from .methods import LEAVES,changed_parameters,select

FIELDS=('classes','devices','file_id','row_index','blocks')


def model(definition,arm,candidate,fit,lock):
    dst=OUT/'models'/definition['fit_id']/f'{arm}_{candidate}'
    if (dst/'completion.json').exists():check(dst,lock);return read_json(dst/'reference.json')
    if dst.exists():raise FileExistsError('Incomplete candidate preserved')
    dst.mkdir(parents=True);source=read_json(PARENT/'models'/definition['fit_id']/f'{arm}_baseline'/'reference.json');assert source['fit_identity_sha256']==identity_digest(fit) and sha256(source['model_path'])==source['model_sha256']
    original=joblib.load(source['model_path']);reference_params=original.get_params();rf=clone(original);del original;rf.set_params(min_samples_leaf=LEAVES[candidate],n_jobs=2);labels=(fit['classes']!=0).astype(np.uint8) if arm=='binary' else fit['classes'];start=perf_counter();print(json.dumps(dict(status='fit_started',fit_id=definition['fit_id'],arm=arm,candidate=candidate,rows=len(labels))),flush=True)
    rf.fit(fit['x'],labels);seconds=perf_counter()-start;rf.n_jobs=1;assert changed_parameters(reference_params,rf.get_params())=={'min_samples_leaf':dict(before=1,after=LEAVES[candidate])};path=dst/'model.joblib';joblib.dump(rf,path,compress=3);restored=joblib.load(path);probe=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];np.testing.assert_array_equal(rf.predict_proba(probe),restored.predict_proba(probe));del rf,restored;gc.collect()
    r=dict(fit_id=definition['fit_id'],arm=arm,candidate=candidate,fit_devices=definition['fit_devices'],fit_rows=len(labels),fit_identity_sha256=identity_digest(fit),model_path=str(path),model_sha256=sha256(path),RF_parameters=reference_params|{'min_samples_leaf':LEAVES[candidate]},control_model_path=source['model_path'],control_model_sha256=source['model_sha256'],fit_seconds=seconds,roundtrip_verified=True,no_extra_sample_weights=True)
    write_json(dst/'reference.json',r);seal(dst,lock);print(json.dumps(dict(status='model_ready',fit_id=definition['fit_id'],arm=arm,candidate=candidate,fit_seconds=seconds)),flush=True);return r


def prediction(definition,reference,device,rf,refs,common_refs,features,manifest,inventory,lock):
    folder=OUT/'scores'/definition['fit_id']/(reference['arm']+'_'+reference['candidate'])/device
    if (folder/'completion.json').exists():check(folder,lock);return
    if folder.exists():raise FileExistsError('Incomplete candidate scores preserved')
    folder.mkdir(parents=True);frame=features.full_device(JOB,device,inventory);scores,types=score(rf,frame['x'],reference['arm']);hashes=features.hashes(manifest,frame,inventory);matched=match_rows(hashes,refs);common=~match_rows(hashes,common_refs[device]);parent=PARENT/'scores'/definition['fit_id']/f"{reference['arm']}_baseline"/device/'scores.npz'
    with np.load(parent,allow_pickle=False) as a:
        for n in FIELDS:np.testing.assert_array_equal(frame[n],a[n])
        np.testing.assert_array_equal(matched,a['matched']);np.testing.assert_array_equal(common,a['common_unmatched'])
    np.savez_compressed(folder/'scores.npz',**{n:frame[n] for n in FIELDS},scores=scores,matched=matched,common_unmatched=common,**({'closed_set':types['closed_set']} if types is not None else {}))
    write_json(folder/'identity.json',dict(fit_id=definition['fit_id'],arm=reference['arm'],candidate=reference['candidate'],device=device,original_role='train',model_sha256=reference['model_sha256'],evaluation_identity_sha256=identity_digest(frame),rows=len(scores),reference_score_path=str(parent),reference_score_sha256=sha256(parent)));seal(folder,lock)
    print(json.dumps(dict(status='scores_ready',fit_id=definition['fit_id'],arm=reference['arm'],candidate=reference['candidate'],device=device)),flush=True);del frame,scores,types;gc.collect()


def run():
    lock=verify()
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed leaf pilot preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='leaf_candidates_fit_and_score'))
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inventory);hashes=features.hashes(m,outer,inventory);devices=sorted(d for d,r in m['devices'].items() if r=='train');common_refs={d:np.unique(hashes[outer['devices']!=sorted(m['devices']).index(d)]) for d in devices}
    try:
        for definition in lock['fitsets']:
            mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in definition['fit_devices']]);fit=subset(outer,mask);refs=np.unique(hashes[mask]);parent=read_json(PARENT/'models'/definition['fit_id']/'fit_identity.json');assert identity_digest(fit)==parent['fit_identity_sha256'] and outer_id==parent['outer_identity_sha256'] and set(np.unique(fit['classes']))==set(range(11))
            for arm in ('binary','multiclass'):
                for candidate in LEAVES:
                    r=model(definition,arm,candidate,fit,lock);rf=joblib.load(r['model_path']);rf.n_jobs=1
                    for device in definition['excluded_devices']:prediction(definition,r,device,rf,refs,common_refs,features,m,inventory,lock)
                    del rf;gc.collect()
            del fit;gc.collect()
        write_json(OUT/'all_models_scores_frozen.json',dict(experiment_sha256=lock['sha256'],new_models=40,new_score_bundles=80,new_rotation_thresholds_not_yet_evaluated=True))
        records=[]
        for parent_record in read_json(PARENT/'route_metrics.json'):records.append(dict(parent_record,source_stage='v6_reference_unchanged',source_metrics_sha256=sha256(PARENT/'route_metrics.json')))
        for route in lock['routes']:
            assert len(set(route['fit_devices']+[route['calibration_device'],route['evaluation_device']]))==5
            for arm in ('binary','multiclass'):
                for candidate in LEAVES:
                    root=OUT/'scores'/route['fit_id']/f'{arm}_{candidate}';caldir=root/route['calibration_device'];evdir=root/route['evaluation_device'];check(caldir,lock);check(evdir,lock)
                    with np.load(caldir/'scores.npz',allow_pickle=False) as cal,np.load(evdir/'scores.npz',allow_pickle=False) as ev:
                        normal=cal['classes']==0;cut,groups=calibration_cutoff(cal['scores'][normal],cal['blocks'][normal]);types={'closed_set':ev['closed_set']} if arm=='multiclass' else None;metrics=evaluated(ev,ev['scores'],cut,ev['matched'],types);metrics['common_unmatched']=measured(ev['classes'],ev['scores']>=cut,ev['common_unmatched'])
                    record=dict(JOB,**route,arm=arm,family=candidate,threshold=cut,calibration_groups=groups,metrics=metrics,calibration_score_sha256=sha256(caldir/'scores.npz'),evaluation_score_sha256=sha256(evdir/'scores.npz'),source_stage='v7_leaf_candidate');records.append(record)
                    dst=OUT/'routes'/route['evaluation_device']/route['calibration_device']/f'{arm}_{candidate}';dst.mkdir(parents=True,exist_ok=True);write_json(dst/'evaluation.json',record);seal(dst,lock)
        assert len(records)==160;write_json(OUT/'route_metrics.json',records);decisions={a:select([r for r in records if r['arm']==a]) for a in ('binary','multiclass')};write_json(OUT/'decisions.json',decisions)
        frozen=dict(experiment_sha256=lock['sha256'],route_metrics_sha256=sha256(OUT/'route_metrics.json'),decisions_sha256=sha256(OUT/'decisions.json'),new_models=40,new_predictions=80,total_route_evaluations=160,outer_test=False);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',new_models=40,new_predictions=80,total_route_evaluations=160,outer_test=False));print(json.dumps(dict(status='leaf_pilot_complete',selected={a:d['selected_family'] for a,d in decisions.items()})),flush=True)
    except Exception as e:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(e).__name__,message=str(e)));raise
    finally:features.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
