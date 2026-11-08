from time import perf_counter
import argparse,gc,json
import numpy as np,joblib
from sklearn.base import clone
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_inner_device_v4.methods import calibration_cutoff,evaluated
from rf_pattern_v3.train import score
from measurements_v1.metrics import measured
from rf_group_mask_v10.run import array_sha,FIELDS
from .common import OUT,PARENT,ORIGINAL,BASE,INPUTS,JOB,key,prepare,verify,seal,check
from .methods import select
from .weights import pattern_weights,validate_file_weights
from rf_group_mask_v10.pipeline import MaskMIH
from src.overlap import fingerprints
from src.benchmark_protocol import verify_record

FAMILY='mask_weighted'

def prepare_all_weights(lock,outer,outer_id,m,inventory):
    marker=OUT/'all_weights_frozen.json'
    if marker.exists():
        r=verify_record(read_json(marker));assert r['experiment_sha256']==lock['sha256']
        for fid,h in r['weight_units'].items():check(OUT/'weights'/fid,lock);assert sha256(OUT/'weights'/fid/'completion.json')==h
        return
    assert not (OUT/'models').exists(),'Freeze every weight vector before first model fit'
    units={};di=sorted(m['devices']);byid={r['file_id']:r for r in inventory};masker=MaskMIH(tuple(lock['mask_indices']))
    for definition in lock['fitsets']:
        fid=definition['fit_id'];sel=np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]);fit=subset(outer,sel);old=read_json(PARENT/'models'/fid/'fit_identity.json');assert identity_digest(fit)==old['fit_identity_sha256'] and outer_id==old['outer_identity_sha256']
        dst=OUT/'weights'/fid
        if (dst/'completion.json').exists():check(dst,lock);units[fid]=sha256(dst/'completion.json');continue
        if dst.exists():raise FileExistsError('Incomplete weights preserved')
        dst.mkdir(parents=True);rawsha=array_sha(fit['x']);projected=masker.transform(fit['x']);hh=fingerprints(projected,'<f4');del projected;w,summary=pattern_weights(hh,fit['file_id']);validate_file_weights(hh,fit['file_id'],w);assert array_sha(fit['x'])==rawsha
        for item in summary:
            info=byid[item['file_id']];assert info['device_id'] in definition['fit_devices'];item.update(source_file=info['source_file'],device_id=info['device_id'],class_id=info['class_id'])
        np.save(dst/'sample_weights.npy',w,allow_pickle=False);np.save(dst/'effective_hashes.npy',hh,allow_pickle=False)
        write_json(dst/'file_summary.json',summary);write_json(dst/'identity.json',dict(fit_id=fid,fit_devices=definition['fit_devices'],fit_identity_sha256=identity_digest(fit),outer_identity_sha256=outer_id,fit_rows=len(w),raw_training_x_sha256=rawsha,frequency_space='effective masked float32 input',only_fit3_sources=True,rows_with_nonunit_sample_weight=int(np.sum(abs(w-1)>1e-12)),minimum_weight=float(w.min()),maximum_weight=float(w.max()),weights_sha256=sha256(dst/'sample_weights.npy'),effective_hashes_sha256=sha256(dst/'effective_hashes.npy')));seal(dst,lock);units[fid]=sha256(dst/'completion.json')
        print(json.dumps(dict(status='weights_ready',fit_id=fid,rows=len(w),changed_rows=int(np.sum(abs(w-1)>1e-12)))),flush=True);del fit,w,hh;gc.collect()
    record=dict(experiment_sha256=lock['sha256'],weight_units=units,fitsets=10,frozen_before_first_model_fit=True,source_calibration_or_held_used=False)
    record['sha256']=digest(record);write_json(marker,record);print('All ten fit3-only weight vectors frozen before model fitting',flush=True)


def model(definition,fit,lock):
    fid=definition['fit_id'];dst=OUT/'models'/fid
    if (dst/'completion.json').exists():check(dst,lock);return read_json(dst/'reference.json')
    if dst.exists():raise FileExistsError('Incomplete candidate preserved')
    dst.mkdir(parents=True);control=read_json(PARENT/'models'/fid/'multiclass_mask_mih/reference.json');assert sha256(control['model_path'])==control['model_sha256'] and control['fit_identity_sha256']==identity_digest(fit)
    old=joblib.load(control['model_path']);params=old.named_steps['rf'].get_params();assert params['max_features']=='sqrt' and tuple(old.named_steps['mask'].indices)==tuple(lock['mask_indices']);pipe=clone(old).set_params(rf__n_jobs=2);del old
    before=array_sha(fit['x']);assert before==control['raw_training_x_sha256'];frozen=verify_record(read_json(OUT/'all_weights_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'];check(OUT/'weights'/fid,lock);wm=read_json(OUT/'weights'/fid/'identity.json');assert wm['fit_identity_sha256']==identity_digest(fit);w=np.load(OUT/'weights'/fid/'sample_weights.npy',allow_pickle=False);wsha=sha256(OUT/'weights'/fid/'sample_weights.npy');start=perf_counter();print(json.dumps(dict(status='fit_started',fit_id=fid,arm='multiclass',rows=len(fit['classes']))),flush=True)
    pipe.fit(fit['x'],fit['classes'],rf__sample_weight=w);seconds=perf_counter()-start;pipe.named_steps['rf'].n_jobs=1;after_params=pipe.named_steps['rf'].get_params();assert after_params==params and array_sha(fit['x'])==before and sha256(OUT/'weights'/fid/'sample_weights.npy')==wsha
    path=dst/'model.joblib';joblib.dump(pipe,path,compress=3);restored=joblib.load(path);probe=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];np.testing.assert_array_equal(pipe.predict_proba(probe),restored.predict_proba(probe));altered=probe.copy();altered[:,lock['mask_indices']]=123456;np.testing.assert_array_equal(restored.predict_proba(probe),restored.predict_proba(altered))
    r=dict(fit_id=fid,arm='multiclass',family=FAMILY,fit_devices=definition['fit_devices'],fit_rows=len(fit['classes']),fit_identity_sha256=identity_digest(fit),raw_training_x_sha256=before,model_path=str(path),model_sha256=sha256(path),RF_parameters=after_params,control_model_path=control['model_path'],control_model_sha256=control['model_sha256'],control_reference_sha256=sha256(PARENT/'models'/fid/'multiclass_mask_mih/reference.json'),fit_seconds=seconds,roundtrip_verified=True,persisted_mask_invariance=True,masked_pattern_weights_used=True,sample_weights_path=str(OUT/'weights'/fid/'sample_weights.npy'),sample_weights_sha256=wsha,weight_identity_sha256=sha256(OUT/'weights'/fid/'identity.json'),all_weights_frozen_sha256=sha256(OUT/'all_weights_frozen.json'))
    write_json(dst/'reference.json',r);seal(dst,lock);print(json.dumps(dict(status='model_ready',fit_id=fid,fit_seconds=seconds)),flush=True);del pipe,restored;gc.collect();return r

def prediction(definition,r,device,pipe,features,m,inventory,lock):
    fid=definition['fit_id'];dst=OUT/'scores'/fid/device
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Incomplete scores preserved')
    dst.mkdir(parents=True);frame=features.full_device(JOB,device,inventory);before=array_sha(frame['x']);s,types=score(pipe,frame['x'],'multiclass');assert array_sha(frame['x'])==before
    parent=PARENT/'scores'/fid/'multiclass_mask_mih'/device/'scores.npz';ident=read_json(parent.parent/'identity.json');assert before==ident['raw_feature_sha256']
    with np.load(parent,allow_pickle=False) as a:
        for n in FIELDS:np.testing.assert_array_equal(frame[n],a[n])
        masks={n:a[n] for n in ('matched','common_unmatched','effective_matched','effective_common_unmatched')}
        np.savez_compressed(dst/'scores.npz',**{n:frame[n] for n in FIELDS},scores=s,closed_set=types['closed_set'],**masks)
    write_json(dst/'identity.json',dict(fit_id=fid,device=device,original_role='train',model_sha256=r['model_sha256'],rows=len(s),evaluation_identity_sha256=identity_digest(frame),raw_feature_sha256=before,reference_score_path=str(parent),reference_score_sha256=sha256(parent),same_effective_projection_as_V10=True));seal(dst,lock)
    print(json.dumps(dict(status='scores_ready',fit_id=fid,device=device,rows=len(s))),flush=True);del frame,s,types;gc.collect()

def run():
    lock=verify()
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed trial preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='masked_pattern_weight_preparation'))
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inventory);di=sorted(m['devices'])
    try:
        prepare_all_weights(lock,outer,outer_id,m,inventory)
        write_json(OUT/'workflow_status.json',dict(status='running',stage='weighted_RF11_training'))
        for definition in lock['fitsets']:
            sel=np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]);fit=subset(outer,sel);old=read_json(PARENT/'models'/definition['fit_id']/'fit_identity.json');assert identity_digest(fit)==old['fit_identity_sha256'] and outer_id==old['outer_identity_sha256'] and set(np.unique(fit['classes']))==set(range(11))
            r=model(definition,fit,lock);pipe=joblib.load(r['model_path'])
            for device in definition['excluded_devices']:prediction(definition,r,device,pipe,features,m,inventory,lock)
            del pipe,fit;gc.collect()
        write_json(OUT/'all_models_scores_frozen.json',dict(experiment_sha256=lock['sha256'],new_models=10,new_score_bundles=20,new_thresholds_not_yet_evaluated=True))
        records=[dict(r,source_stage='V10_reference_unchanged',source_metrics_sha256=sha256(PARENT/'route_metrics.json')) for r in read_json(PARENT/'route_metrics.json') if r['arm']=='multiclass']
        for route in lock['routes']:
            assert len(set(route['fit_devices']+[route['calibration_device'],route['evaluation_device']]))==5
            root=OUT/'scores'/route['fit_id'];caldir=root/route['calibration_device'];evdir=root/route['evaluation_device'];check(caldir,lock);check(evdir,lock)
            with np.load(caldir/'scores.npz',allow_pickle=False) as cal,np.load(evdir/'scores.npz',allow_pickle=False) as ev:
                normal=cal['classes']==0;cut,groups=calibration_cutoff(cal['scores'][normal],cal['blocks'][normal]);metrics=evaluated(ev,ev['scores'],cut,ev['matched'],{'closed_set':ev['closed_set']});metrics['common_unmatched']=measured(ev['classes'],ev['scores']>=cut,ev['common_unmatched']);auxiliary={g:measured(ev['classes'],ev['scores']>=cut,mask) for g,mask in [('effective_unmatched',~ev['effective_matched']),('effective_common_unmatched',ev['effective_common_unmatched'])]}
            r=dict(JOB,**route,arm='multiclass',family=FAMILY,threshold=cut,calibration_groups=groups,metrics=metrics,auxiliary_masked_input=auxiliary,calibration_score_sha256=sha256(caldir/'scores.npz'),evaluation_score_sha256=sha256(evdir/'scores.npz'),source_stage='V13_masked_pattern_weights_candidate');records.append(r)
            dst=OUT/'routes'/route['evaluation_device']/route['calibration_device'];dst.mkdir(parents=True,exist_ok=True);write_json(dst/'evaluation.json',r);seal(dst,lock)
        assert len(records)==60;write_json(OUT/'route_metrics.json',records);decisions=select(records);write_json(OUT/'decisions.json',decisions)
        frozen=dict(experiment_sha256=lock['sha256'],route_metrics_sha256=sha256(OUT/'route_metrics.json'),decisions_sha256=sha256(OUT/'decisions.json'),new_models=10,new_predictions=20,total_route_evaluations=60,outer_test=False);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',new_models=10,new_predictions=20,total_route_evaluations=60,outer_test=False));print(json.dumps(dict(status='trial_complete',selected_qualified_family=decisions['selected_qualified_family'],preferred_research_family=decisions['research_comparison']['preferred_research_family'])),flush=True)
    except Exception as e:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(e).__name__,message=str(e)));raise
    finally:features.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
