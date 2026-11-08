from time import perf_counter
import argparse,gc,json,hashlib
import numpy as np,joblib
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256
from src.overlap import match_rows,fingerprints
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_inner_device_v4.methods import calibration_cutoff,evaluated
from rf_pattern_v3.train import score
from measurements_v1.metrics import measured
from .common import OUT,PARENT,BASE,INPUTS,JOB,key,prepare,verify,seal,check
from .pipeline import MaskMIH,collision_summary
from .methods import select

FIELDS=('classes','devices','file_id','row_index','blocks')

def array_sha(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()

def model(definition,arm,fit,lock):
    dst=OUT/'models'/definition['fit_id']/f'{arm}_mask_mih'
    if (dst/'completion.json').exists():check(dst,lock);return read_json(dst/'reference.json')
    if dst.exists():raise FileExistsError('Incomplete candidate retained')
    dst.mkdir(parents=True);control=read_json(PARENT/'models'/definition['fit_id']/f'{arm}_baseline'/'reference.json');assert control['fit_identity_sha256']==identity_digest(fit) and sha256(control['model_path'])==control['model_sha256']
    old=joblib.load(control['model_path']);params=old.get_params();rf=clone(old);del old;rf.n_jobs=2;pipe=Pipeline([('mask',MaskMIH(tuple(lock['mask_indices']))),('rf',rf)])
    labels=(fit['classes']!=0).astype(np.uint8) if arm=='binary' else fit['classes'];raw_sha=array_sha(fit['x']);start=perf_counter();print(json.dumps(dict(status='fit_started',fit_id=definition['fit_id'],arm=arm,rows=len(labels))),flush=True)
    pipe.fit(fit['x'],labels);seconds=perf_counter()-start;pipe.named_steps['rf'].n_jobs=1;assert pipe.named_steps['rf'].get_params()==params and array_sha(fit['x'])==raw_sha
    path=dst/'model.joblib';joblib.dump(pipe,path,compress=3);restored=joblib.load(path);probe=fit['x'][np.linspace(0,len(labels)-1,min(500,len(labels)),dtype=int)]
    np.testing.assert_array_equal(pipe.predict_proba(probe),restored.predict_proba(probe));altered=probe.copy();altered[:,lock['mask_indices']]=123456;np.testing.assert_array_equal(restored.predict_proba(probe),restored.predict_proba(altered))
    r=dict(fit_id=definition['fit_id'],arm=arm,family='mask_mih',fit_devices=definition['fit_devices'],fit_rows=len(labels),fit_identity_sha256=identity_digest(fit),raw_training_x_sha256=raw_sha,model_path=str(path),model_sha256=sha256(path),RF_parameters=params,control_model_path=control['model_path'],control_model_sha256=control['model_sha256'],fit_seconds=seconds,roundtrip_verified=True,persisted_pipeline_mask_invariance_verified=True,no_extra_sample_weights=True)
    write_json(dst/'reference.json',r);seal(dst,lock);print(json.dumps(dict(status='model_ready',fit_id=definition['fit_id'],arm=arm,fit_seconds=seconds)),flush=True);del pipe,restored,rf;gc.collect();return r

def prediction(definition,reference,device,pipe,raw_refs,common_refs,effective_refs,effective_common,features,m,inventory,lock):
    dst=OUT/'scores'/definition['fit_id']/f"{reference['arm']}_mask_mih"/device
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Incomplete candidate scores retained')
    dst.mkdir(parents=True);frame=features.full_device(JOB,device,inventory);before=array_sha(frame['x']);s,types=score(pipe,frame['x'],reference['arm']);assert array_sha(frame['x'])==before
    hashes=features.hashes(m,frame,inventory);matched=match_rows(hashes,raw_refs);common=~match_rows(hashes,common_refs[device]);transformed=pipe.named_steps['mask'].transform(frame['x']);effective_hash=fingerprints(transformed,'<f4');del transformed
    effective_matched=match_rows(effective_hash,effective_refs);effective_unmatched=~match_rows(effective_hash,effective_common[device]);assert not np.any(effective_unmatched&effective_matched)
    parent=PARENT/'scores'/definition['fit_id']/f"{reference['arm']}_baseline"/device/'scores.npz'
    with np.load(parent,allow_pickle=False) as a:
        for n in FIELDS:np.testing.assert_array_equal(frame[n],a[n])
        np.testing.assert_array_equal(matched,a['matched']);np.testing.assert_array_equal(common,a['common_unmatched'])
    assert np.all(~matched|effective_matched) and np.all(~effective_unmatched|common)
    np.savez_compressed(dst/'scores.npz',**{n:frame[n] for n in FIELDS},scores=s,matched=matched,common_unmatched=common,effective_matched=effective_matched,effective_common_unmatched=effective_unmatched,**({'closed_set':types['closed_set']} if types is not None else {}))
    write_json(dst/'identity.json',dict(fit_id=definition['fit_id'],arm=reference['arm'],family='mask_mih',device=device,original_role='train',model_sha256=reference['model_sha256'],evaluation_identity_sha256=identity_digest(frame),raw_feature_sha256=before,rows=len(s),reference_score_path=str(parent),reference_score_sha256=sha256(parent),mask_applied_inside_persisted_pipeline=True))
    seal(dst,lock);print(json.dumps(dict(status='scores_ready',fit_id=definition['fit_id'],arm=reference['arm'],device=device,rows=len(s))),flush=True);del frame,s,types,effective_hash;gc.collect()

def run():
    lock=verify()
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed pilot preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='masking_models_and_scores'))
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inventory);h=features.hashes(m,outer,inventory);x=MaskMIH(tuple(lock['mask_indices'])).transform(outer['x']);mh=fingerprints(x,'<f4');del x
    devices=sorted(d for d,role in m['devices'].items() if role=='train');di=sorted(m['devices']);common_refs={d:np.unique(h[outer['devices']!=di.index(d)]) for d in devices};effective_common={d:np.unique(mh[outer['devices']!=di.index(d)]) for d in devices}
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];sel=np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]);fit=subset(outer,sel);refs=np.unique(h[sel]);erefs=np.unique(mh[sel]);parent=read_json(PARENT/'models'/fid/'fit_identity.json');assert identity_digest(fit)==parent['fit_identity_sha256'] and outer_id==parent['outer_identity_sha256'] and set(np.unique(fit['classes']))==set(range(11))
            unit=OUT/'models'/fid;unit.mkdir(parents=True,exist_ok=True);write_json(unit/'fit_identity.json',dict(fit_id=fid,fit_devices=definition['fit_devices'],fit_identity_sha256=identity_digest(fit),outer_identity_sha256=outer_id,fit_rows=len(fit['classes']),original_patterns=len(refs),effective_patterns=len(erefs),label_collisions={arm:{kind:collision_summary(hashes,labels) for kind,hashes in [('original',h[sel]),('masked',mh[sel])]} for arm,labels in [('binary',(fit['classes']!=0).astype(np.uint8)),('multiclass',fit['classes'])]}))
            for arm in ('binary','multiclass'):
                r=model(definition,arm,fit,lock);pipe=joblib.load(r['model_path'])
                for device in definition['excluded_devices']:prediction(definition,r,device,pipe,refs,common_refs,erefs,effective_common,features,m,inventory,lock)
                del pipe;gc.collect()
            del fit;gc.collect()
        write_json(OUT/'all_models_scores_frozen.json',dict(experiment_sha256=lock['sha256'],new_models=20,new_score_bundles=40,new_thresholds_not_yet_evaluated=True))
        records=[dict(r,source_stage='v6_baseline_unchanged',source_metrics_sha256=sha256(PARENT/'route_metrics.json')) for r in read_json(PARENT/'route_metrics.json') if r['family']=='baseline']
        for route in lock['routes']:
            assert len(set(route['fit_devices']+[route['calibration_device'],route['evaluation_device']]))==5
            for arm in ('binary','multiclass'):
                root=OUT/'scores'/route['fit_id']/f'{arm}_mask_mih';caldir=root/route['calibration_device'];evdir=root/route['evaluation_device'];check(caldir,lock);check(evdir,lock)
                with np.load(caldir/'scores.npz',allow_pickle=False) as cal,np.load(evdir/'scores.npz',allow_pickle=False) as ev:
                    normal=cal['classes']==0;cut,groups=calibration_cutoff(cal['scores'][normal],cal['blocks'][normal]);types={'closed_set':ev['closed_set']} if arm=='multiclass' else None;metrics=evaluated(ev,ev['scores'],cut,ev['matched'],types);metrics['common_unmatched']=measured(ev['classes'],ev['scores']>=cut,ev['common_unmatched'])
                    auxiliary={label:measured(ev['classes'],ev['scores']>=cut,mask) for label,mask in [('effective_unmatched',~ev['effective_matched']),('effective_common_unmatched',ev['effective_common_unmatched'])]}
                r=dict(JOB,**route,arm=arm,family='mask_mih',threshold=cut,calibration_groups=groups,metrics=metrics,auxiliary_masked_input=auxiliary,calibration_score_sha256=sha256(caldir/'scores.npz'),evaluation_score_sha256=sha256(evdir/'scores.npz'),source_stage='v10_mask_candidate');records.append(r)
                dst=OUT/'routes'/route['evaluation_device']/route['calibration_device']/f'{arm}_mask_mih';dst.mkdir(parents=True,exist_ok=True);write_json(dst/'evaluation.json',r);seal(dst,lock)
        assert len(records)==80;write_json(OUT/'route_metrics.json',records);decisions={a:select([r for r in records if r['arm']==a]) for a in ('binary','multiclass')};write_json(OUT/'decisions.json',decisions)
        frozen=dict(experiment_sha256=lock['sha256'],route_metrics_sha256=sha256(OUT/'route_metrics.json'),decisions_sha256=sha256(OUT/'decisions.json'),new_models=20,new_predictions=40,total_route_evaluations=80,outer_test=False);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',new_models=20,new_predictions=40,total_route_evaluations=80,outer_test=False));print(json.dumps(dict(status='mask_pilot_complete',selected={a:d['selected_family'] for a,d in decisions.items()})),flush=True)
    except Exception as e:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(e).__name__,message=str(e)));raise
    finally:features.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
