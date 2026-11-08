from pathlib import Path
from time import perf_counter
import argparse,gc,json
import numpy as np,joblib
from sklearn.base import clone
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256
from src.overlap import match_rows
from multidevice_v1.data import subset,identity_digest
from rf_pattern_v3.methods import pattern_weights
from rf_pattern_v3.train import score
from .common import OUT,POOL,BASE,INPUTS,JOBS,key,prepare,verify,seal,check
from .data import Features,train_frame,build_cache
from .methods import calibration_cutoff,evaluated,choose


def fit_and_select():
    lock=verify();check(OUT/'train_device_features',lock);inventory=read_json(BASE/'implementation_lock.json')['inventory'];features=Features();selected={}
    if (OUT/'all_selections_frozen.json').exists():raise FileExistsError('Selections already frozen')
    try:
        for j in JOBS:
            k=key(j);m=read_json(INPUTS/k/'split_manifest.json');outer,original_identity=train_frame(j,features,inventory);outer_hash=features.hashes(m,outer,inventory);all_records={'binary':[],'multiclass':[]}
            for definition in [s for s in lock['inner_splits'] if s['fold_id']==j['fold_id'] and s['seed']==j['seed']]:
                held=definition['evaluation_device'];cal_device=definition['calibration_device'];ids=[sorted(m['devices']).index(d) for d in definition['fit_devices']];fit_mask=np.isin(outer['devices'],ids)
                fit=subset(outer,fit_mask);fit_hash=outer_hash[fit_mask]
                if set(np.unique(fit['classes']))!=set(range(11)):raise ValueError('All fit classes required')
                if set(definition['fit_devices'])&{held,cal_device} or held==cal_device:raise AssertionError('Inner device overlap')
                split_id=held;round_folder=OUT/'inner'/k/split_id;round_folder.mkdir(parents=True,exist_ok=True)
                cal=features.full_device(j,cal_device,inventory,True);ev=features.full_device(j,held,inventory);refs=np.unique(fit_hash);matches=match_rows(features.hashes(m,ev,inventory),refs);weights,weight_info=pattern_weights(fit_hash,fit['file_id']);split=dict(definition,outer_train_identity_sha256=original_identity,fit_identity_sha256=identity_digest(fit),calibration_identity_sha256=identity_digest(cal),evaluation_identity_sha256=identity_digest(ev),fit_rows=len(fit['classes']),calibration_rows=len(cal['classes']),evaluation_rows=len(ev['classes']),reference_unique_patterns=len(refs),fit_classes=sorted(map(int,np.unique(fit['classes']))),evaluation_present_classes=sorted(map(int,np.unique(ev['classes']))))
                if not (round_folder/'split.json').exists():write_json(round_folder/'split.json',split)
                elif read_json(round_folder/'split.json')!=split:raise ValueError('Resumed split changed')
                for arm in ('binary','multiclass'):
                    old=joblib.load(INPUTS/k/'artifacts'/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib'))
                    for family in ('baseline','weighted'):
                        dst=round_folder/f'{arm}_{family}'
                        if (dst/'completion.json').exists():check(dst,lock);all_records[arm].append(read_json(dst/'evaluation.json'));continue
                        if dst.exists():raise FileExistsError('Incomplete inner fit preserved')
                        dst.mkdir();model=clone(old);model.set_params(n_jobs=2);labels=(fit['classes']!=0).astype(np.uint8) if arm=='binary' else fit['classes'];start=perf_counter()
                        print(json.dumps(dict(status='inner_RF_fit_started',job=k,held=held,calibration=cal_device,arm=arm,family=family,fit_rows=len(labels))),flush=True)
                        model.fit(fit['x'],labels,**({'sample_weight':weights} if family=='weighted' else {}));model.n_jobs=1;seconds=perf_counter()-start;joblib.dump(model,dst/'model.joblib',compress=3);restored=joblib.load(dst/'model.joblib');sample=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];np.testing.assert_array_equal(model.predict_proba(sample),restored.predict_proba(sample));del model;gc.collect()
                        cal_score,_=score(restored,cal['x'],arm);cut,groups=calibration_cutoff(cal_score,cal['blocks']);ev_score,types=score(restored,ev['x'],arm);result=evaluated(ev,ev_score,cut,matches,types)
                        metadata={n:ev[n] for n in ('classes','devices','file_id','row_index','blocks')};np.savez_compressed(dst/'held_scores.npz',**metadata,rf_score=ev_score,matched=matches,**({'closed_set':types['closed_set']} if types is not None else {}));np.savez_compressed(dst/'calibration_scores.npz',row_index=cal['row_index'],file_id=cal['file_id'],blocks=cal['blocks'],rf_score=cal_score)
                        record=dict(j,arm=arm,family=family,evaluation_device=held,calibration_device=cal_device,fit_devices=definition['fit_devices'],rf_threshold=cut,calibration_group_counts=groups,metrics=result,fit_seconds=seconds,split_identity=dict(fit=split['fit_identity_sha256'],calibration=split['calibration_identity_sha256'],evaluation=split['evaluation_identity_sha256']),roundtrip_verified=True,model_sha256=sha256(dst/'model.joblib'))
                        write_json(dst/'evaluation.json',record)
                        if family=='weighted':np.save(dst/'sample_weights.npy',weights);write_json(dst/'weights_summary.json',weight_info)
                        seal(dst,lock);all_records[arm].append(record);print(json.dumps(dict(status='inner_RF_evaluated',job=k,held=held,arm=arm,family=family,fit_seconds=seconds,FPR=result['overall']['fpr'])),flush=True);del restored,types,cal_score,ev_score;gc.collect()
                    del old;gc.collect()
                del fit,cal,ev,weights;gc.collect()
            decision={a:choose(rs) for a,rs in all_records.items()};dst=OUT/'selections'/k
            if dst.exists():raise FileExistsError('Completed selection preserved')
            dst.mkdir(parents=True);write_json(dst/'selection.json',decision);seal(dst,lock);selected[k]=sha256(dst/'completion.json');print(json.dumps(dict(status='inner_family_choice_frozen',job=k,selected={a:r['selected_family'] for a,r in decision.items()})),flush=True);del outer,outer_hash;gc.collect()
    finally:features.close()
    record=dict(experiment_sha256=lock['sha256'],jobs=3,inner_forests=60,selections=selected,all_frozen_before_outer_replay=True,outer_metrics_used_for_family_selection=False);record['sha256']=digest(record);write_json(OUT/'all_selections_frozen.json',record)


def main():
    verify();write_json(OUT/'workflow_status.json',dict(status='running',stage='original_train_device_cache'))
    try:
        build_cache();write_json(OUT/'workflow_status.json',dict(status='running',stage='inner_fit_calibration_evaluation_and_family_selection'));fit_and_select();write_json(OUT/'workflow_status.json',dict(status='inner_selection_complete',jobs=3,inner_forests=60,outer_test_inference=False))
    except Exception as e:
        write_json(OUT/'workflow_status.json',dict(status='failed',error=type(e).__name__,message=str(e)));raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','verify','run']);a=p.parse_args();{'prepare':prepare,'verify':verify,'run':main}[a.command]()
