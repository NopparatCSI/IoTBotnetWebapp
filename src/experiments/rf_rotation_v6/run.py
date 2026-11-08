from pathlib import Path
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
from rf_pattern_v3.methods import pattern_weights
from rf_pattern_v3.train import score
from .common import OUT,V4,BASE,INPUTS,JOB,key,prepare,verify,seal,check
from .methods import select

FIELDS=('classes','devices','file_id','row_index','blocks')


def model_unit(definition,arm,family,fit,weights,weight_info,lock):
    dst=OUT/'models'/definition['fit_id']/f'{arm}_{family}'
    if (dst/'completion.json').exists():check(dst,lock);r=read_json(dst/'reference.json');assert sha256(r['model_path'])==r['model_sha256'];return r
    if dst.exists():raise FileExistsError('Incomplete model preserved')
    dst.mkdir(parents=True);reused=definition['reused_v4_folder'] is not None;seconds=None
    if reused:
        old=Path(definition['reused_v4_folder'])/f'{arm}_{family}';p=old/'model.joblib';meta=read_json(old/'evaluation.json');assert sha256(p)==meta['model_sha256'];assert meta['fit_devices']==definition['fit_devices'];assert identity_digest(fit)==read_json(old.parent/'split.json')['fit_identity_sha256']
    else:
        old=joblib.load(INPUTS/key(JOB)/'artifacts'/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib'));model=clone(old);model.set_params(n_jobs=2);del old
        labels=(fit['classes']!=0).astype(np.uint8) if arm=='binary' else fit['classes'];began=perf_counter();print(json.dumps(dict(status='new_fit_started',fit_id=definition['fit_id'],arm=arm,family=family,rows=len(labels))),flush=True)
        model.fit(fit['x'],labels,**({'sample_weight':weights} if family=='weighted' else {}));seconds=perf_counter()-began;model.n_jobs=1;p=dst/'model.joblib';joblib.dump(model,p,compress=3);restored=joblib.load(p);x=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];np.testing.assert_array_equal(model.predict_proba(x),restored.predict_proba(x));del model,restored;gc.collect()
        if family=='weighted':np.save(dst/'sample_weights.npy',weights);write_json(dst/'weights_summary.json',weight_info)
    r=dict(fit_id=definition['fit_id'],arm=arm,family=family,fit_devices=definition['fit_devices'],fit_identity_sha256=identity_digest(fit),model_path=str(p),model_sha256=sha256(p),reused=reused,fit_seconds=seconds,roundtrip_verified=not reused or meta['roundtrip_verified'])
    write_json(dst/'reference.json',r);seal(dst,lock);print(json.dumps(dict(status='model_ready',fit_id=definition['fit_id'],arm=arm,family=family,reused=reused)),flush=True);return r


def scores(definition,reference,device,model,fit_refs,common_refs,features,manifest,inventory,lock):
    dst=OUT/'scores'/definition['fit_id']/(reference['arm']+'_'+reference['family'])/device
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Incomplete scores preserved')
    dst.mkdir(parents=True);reuse=definition['reused_evaluation_device']==device;source=None
    if reuse:
        source=Path(definition['reused_v4_folder'])/(reference['arm']+'_'+reference['family'])/'held_scores.npz'
        with np.load(source,allow_pickle=False) as a:
            frame={n:a[n] for n in FIELDS};s=a['rf_score'];types={'closed_set':a['closed_set']} if 'closed_set' in a.files else None
    else:
        frame=features.full_device(JOB,device,inventory);s,types=score(model,frame['x'],reference['arm'])
    hashes=features.hashes(manifest,frame,inventory);matched=match_rows(hashes,fit_refs);common=~match_rows(hashes,common_refs[device]);assert not np.any(common&matched)
    if reference['reused']:
        old=Path(definition['reused_v4_folder'])/(reference['arm']+'_'+reference['family'])
        if device!=definition['reused_evaluation_device']:
            with np.load(old/'calibration_scores.npz',allow_pickle=False) as a:
                z=frame['classes']==0;np.testing.assert_array_equal(frame['row_index'][z],a['row_index']);np.testing.assert_array_equal(s[z],a['rf_score'])
    np.savez_compressed(dst/'scores.npz',**{n:frame[n] for n in FIELDS},scores=s,matched=matched,common_unmatched=common,**({'closed_set':types['closed_set']} if types is not None else {}))
    meta=dict(fit_id=definition['fit_id'],device=device,model_sha256=reference['model_sha256'],evaluation_identity_sha256=identity_digest(frame),rows=len(s),reused_v4_scores=reuse,
        reused_source=str(source) if source is not None else None,reused_source_sha256=sha256(source) if source is not None else None,original_role='train',common_reference='union of actual fit references across four rotations excluding this evaluation device')
    write_json(dst/'identity.json',meta);seal(dst,lock);print(json.dumps(dict(status='scores_ready',fit_id=definition['fit_id'],arm=reference['arm'],family=reference['family'],device=device,reused=reuse)),flush=True)
    del frame,s,types;gc.collect()


def run():
    lock=verify()
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed rotation pilot preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='fit3_models_and_two_excluded_device_scores'))
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];features=Features();m=read_json(INPUTS/key(JOB)/'split_manifest.json');outer,outer_id=train_frame(JOB,features,inventory);hashes=features.hashes(m,outer,inventory);devices=sorted(d for d,r in m['devices'].items() if r=='train')
    common_refs={d:np.unique(hashes[outer['devices']!=sorted(m['devices']).index(d)]) for d in devices}
    try:
        for definition in lock['fitsets']:
            mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in definition['fit_devices']]);fit=subset(outer,mask);refs=np.unique(hashes[mask]);weights,info=pattern_weights(hashes[mask],fit['file_id']);assert set(np.unique(fit['classes']))==set(range(11))
            meta=dict(definition,outer_identity_sha256=outer_id,fit_identity_sha256=identity_digest(fit),fit_rows=len(fit['classes']),reference_unique_patterns=len(refs));folder=OUT/'models'/definition['fit_id'];folder.mkdir(parents=True,exist_ok=True)
            if (folder/'fit_identity.json').exists():assert read_json(folder/'fit_identity.json')==meta
            else:write_json(folder/'fit_identity.json',meta)
            for arm in ('binary','multiclass'):
                for family in ('baseline','weighted'):
                    reference=model_unit(definition,arm,family,fit,weights,info,lock);model=joblib.load(reference['model_path']);model.n_jobs=1
                    for device in definition['excluded_devices']:scores(definition,reference,device,model,refs,common_refs,features,m,inventory,lock)
                    del model;gc.collect()
            del fit,weights;gc.collect()
        write_json(OUT/'all_models_scores_frozen.json',dict(experiment_sha256=lock['sha256'],models=40,scores=80,new_rotation_cutoffs_not_yet_evaluated=True))
        records=[]
        for route in lock['routes']:
            assert len(set(route['fit_devices']+[route['calibration_device'],route['evaluation_device']]))==5
            for arm in ('binary','multiclass'):
                for family in ('baseline','weighted'):
                    parent=OUT/'scores'/route['fit_id']/f'{arm}_{family}';caldir=parent/route['calibration_device'];evdir=parent/route['evaluation_device'];check(caldir,lock);check(evdir,lock)
                    with np.load(caldir/'scores.npz',allow_pickle=False) as cal,np.load(evdir/'scores.npz',allow_pickle=False) as ev:
                        z=cal['classes']==0;cut,groups=calibration_cutoff(cal['scores'][z],cal['blocks'][z]);types={'closed_set':ev['closed_set']} if arm=='multiclass' else None;metric=evaluated(ev,ev['scores'],cut,ev['matched'],types);metric['common_unmatched']=measured(ev['classes'],ev['scores']>=cut,ev['common_unmatched'])
                    record=dict(JOB,**route,arm=arm,family=family,threshold=cut,calibration_groups=groups,metrics=metric,
                        calibration_score_sha256=sha256(caldir/'scores.npz'),evaluation_score_sha256=sha256(evdir/'scores.npz'));records.append(record)
                    dst=OUT/'routes'/route['evaluation_device']/route['calibration_device']/f'{arm}_{family}';dst.mkdir(parents=True,exist_ok=True);write_json(dst/'evaluation.json',record);seal(dst,lock)
        assert len(records)==80;write_json(OUT/'route_metrics.json',records);decisions={arm:select([r for r in records if r['arm']==arm]) for arm in ('binary','multiclass')};write_json(OUT/'decisions.json',decisions)
        frozen=dict(experiment_sha256=lock['sha256'],decisions_sha256=sha256(OUT/'decisions.json'),route_metrics_sha256=sha256(OUT/'route_metrics.json'),new_models=20,reused_models=20,route_evaluations=80,outer_test=False);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',pilot_jobs=1,new_models=20,reused_models=20,route_evaluations=80,outer_test=False));print(json.dumps(dict(status='pilot_complete',selected={a:r['selected_family'] for a,r in decisions.items()})),flush=True)
    except Exception as e:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(e).__name__,message=str(e)));raise
    finally:features.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
