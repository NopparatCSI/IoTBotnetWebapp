from time import perf_counter
import argparse,gc,json
import numpy as np,joblib
from sklearn.base import clone
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import match_rows
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_inner_device_v4.methods import evaluated
from rf_pattern_v3.methods import pattern_weights
from rf_pattern_v3.train import score
from .common import OUT,BASE,INPUTS,JOBS,PARENT,key,prepare,verify,seal,check
from .methods import cuts,decide,expansion


def job(j,arms,lock,features,inventory):
    k=key(j);dst=OUT/'jobs'/k
    if (dst/'completion.json').exists():check(dst,lock);return read_json(dst/'decisions.json')
    m=read_json(INPUTS/k/'split_manifest.json');outer,outer_id=train_frame(j,features,inventory);hashes=features.hashes(m,outer,inventory);records={a:[] for a in arms}
    for definition in [r for r in lock['inner_splits'] if r['fold_id']==j['fold_id'] and r['seed']==j['seed']]:
        held=definition['evaluation_device'];round_folder=dst/held;round_folder.mkdir(parents=True,exist_ok=True)
        fit_mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in definition['fit_devices']]);fit=subset(outer,fit_mask);fit_hash=hashes[fit_mask]
        assert len(definition['fit_devices'])==2 and set(np.unique(fit['classes']))==set(range(11))
        assert len(set(definition['fit_devices']+definition['calibration_devices']+[held]))==5
        weights,weight_info=pattern_weights(fit_hash,fit['file_id']);refs=np.unique(fit_hash)
        cals=[features.full_device(j,d,inventory,True) for d in definition['calibration_devices']];ev=features.full_device(j,held,inventory);matched=match_rows(features.hashes(m,ev,inventory),refs)
        identity=dict(definition,outer_identity_sha256=outer_id,fit_identity_sha256=identity_digest(fit),evaluation_identity_sha256=identity_digest(ev),calibration_identity_sha256=[identity_digest(c) for c in cals],fit_rows=len(fit['classes']),evaluation_rows=len(ev['classes']),reference_unique_patterns=len(refs))
        if (round_folder/'split.json').exists():assert read_json(round_folder/'split.json')==identity
        else:write_json(round_folder/'split.json',identity)
        for arm in arms:
            original=joblib.load(INPUTS/k/'artifacts'/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib'))
            for family in ('baseline','weighted'):
                unit=round_folder/f'{arm}_{family}'
                if (unit/'completion.json').exists():check(unit,lock);records[arm].append(read_json(unit/'evaluation.json'));continue
                if unit.exists():raise FileExistsError('Incomplete model preserved: '+str(unit))
                unit.mkdir();model=clone(original);model.set_params(n_jobs=2);labels=(fit['classes']!=0).astype(np.uint8) if arm=='binary' else fit['classes'];start=perf_counter()
                print(json.dumps(dict(status='fit_started',job=k,evaluation_device=held,arm=arm,family=family,rows=len(labels))),flush=True)
                model.fit(fit['x'],labels,**({'sample_weight':weights} if family=='weighted' else {}));model.n_jobs=1;seconds=perf_counter()-start;joblib.dump(model,unit/'model.joblib',compress=3);restored=joblib.load(unit/'model.joblib');probe=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];np.testing.assert_array_equal(model.predict_proba(probe),restored.predict_proba(probe));del model;gc.collect()
                caldata=[]
                for i,(device,cal) in enumerate(zip(definition['calibration_devices'],cals)):
                    s,_=score(restored,cal['x'],arm);caldata.append(dict(device=device,scores=s,blocks=cal['blocks']));np.savez_compressed(unit/f'calibration_{i}.npz',scores=s,blocks=cal['blocks'],row_index=cal['row_index'],file_id=cal['file_id'])
                thresholds,groups=cuts(caldata);evscore,types=score(restored,ev['x'],arm)
                policies={p:evaluated(ev,evscore,cut,matched,types) for p,cut in thresholds.items()}
                for kind in ('overall','unmatched'):
                    assert policies['two'][kind]['FP']<=policies['one'][kind]['FP'] and policies['two'][kind]['FN']>=policies['one'][kind]['FN']
                np.savez_compressed(unit/'held_scores.npz',**{n:ev[n] for n in ('classes','devices','file_id','row_index','blocks')},scores=evscore,matched=matched,**({'closed_set':types['closed_set']} if types is not None else {}))
                record=dict(j,arm=arm,family=family,evaluation_device=held,fit_devices=definition['fit_devices'],calibration_devices=definition['calibration_devices'],thresholds=thresholds,calibration_groups=groups,policies=policies,fit_seconds=seconds,roundtrip_verified=True,model_sha256=sha256(unit/'model.joblib'),RF_parameters=restored.get_params())
                if family=='weighted':np.save(unit/'sample_weights.npy',weights);write_json(unit/'weights_summary.json',weight_info)
                write_json(unit/'evaluation.json',record);seal(unit,lock);records[arm].append(record)
                print(json.dumps(dict(status='evaluated',job=k,evaluation_device=held,arm=arm,family=family,FPR_one=policies['one']['overall']['fpr'],FPR_two=policies['two']['overall']['fpr'],FN_one=policies['one']['overall']['FN'],FN_two=policies['two']['overall']['FN'])),flush=True)
                del restored,types,evscore,caldata;gc.collect()
            del original;gc.collect()
        del fit,cals,ev,matched,weights;gc.collect()
    decision=dict(j,arms=arms,decisions={a:decide(records[a]) for a in arms});write_json(dst/'decisions.json',decision);seal(dst,lock);print(json.dumps(dict(status='job_decisions_frozen',job=k,selected={a:d['selected_family'] for a,d in decision['decisions'].items()})),flush=True)
    del outer,hashes;gc.collect();return decision


def run():
    lock=verify();inventory=read_json(BASE/'implementation_lock.json')['inventory'];features=Features();decisions=[]
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed run preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='pilot_3folds_seed44'))
    try:
        for j in JOBS[:3]:decisions.append(job(j,['binary','multiclass'],lock,features,inventory))
        trigger=expansion(decisions);record=dict(arms=trigger,criterion='candidate eligible and improved in all three pilot folds for that arm',pilot_decisions={key(j):sha256(OUT/'jobs'/key(j)/'completion.json') for j in JOBS[:3]});record['sha256']=digest(record);write_json(OUT/'expansion_decision.json',record)
        active=[a for a,yes in trigger.items() if yes]
        if active:
            write_json(OUT/'workflow_status.json',dict(status='running',stage='conditional_seed42_43',arms=active))
            for j in JOBS[3:]:decisions.append(job(j,active,lock,features,inventory))
        frozen=dict(experiment_sha256=lock['sha256'],jobs=len(decisions),expansion_arms=active,model_units=sum(len(d['arms'])*10 for d in decisions),job_seals={key(j):sha256(OUT/'jobs'/key(j)/'completion.json') for j in JOBS if (OUT/'jobs'/key(j)/'completion.json').exists()},no_outer_results_used=True);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen)
        write_json(OUT/'workflow_status.json',dict(status='experiment_complete',jobs=len(decisions),models=frozen['model_units'],conditional_expansion=bool(active),outer_test=False))
    except Exception as e:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(e).__name__,message=str(e)));raise
    finally:features.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));args=p.parse_args();prepare() if args.command=='prepare' else run()
