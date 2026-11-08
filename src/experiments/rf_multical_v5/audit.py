import argparse,gc,json
import numpy as np,joblib
from sklearn.metrics import f1_score
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import match_rows
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_pattern_v3.methods import pattern_weights
from measurements_v1.metrics import measured
from measurements_4_6_v1.run import verify_manifest
from .common import OUT,BASE,INPUTS,JOBS,PARENT,key,verify,check,dataset_unchanged
from .methods import decide,expansion


def audit():
    lock=verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256']
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];byid={r['file_id']:r for r in inventory};features=Features();units=references=weights_checked=type_checks=0;calcounts=[];decisions=[]
    try:
        for j in JOBS:
            k=key(j)
            if k not in frozen['job_seals']:continue
            dst=OUT/'jobs'/k;assert sha256(dst/'completion.json')==frozen['job_seals'][k];check(dst,lock);saved=read_json(dst/'decisions.json');decisions.append(saved)
            m=read_json(INPUTS/k/'split_manifest.json');outer,outer_id=train_frame(j,features,inventory);hashes=features.hashes(m,outer,inventory);collected={a:[] for a in saved['arms']}
            original=read_json(ROOT/'results/rf_pattern_v3/models'/k/'model_selection.json')
            for definition in [r for r in lock['inner_splits'] if r['fold_id']==j['fold_id'] and r['seed']==j['seed']]:
                held=definition['evaluation_device'];root=dst/held;s=read_json(root/'split.json')
                assert all(m['devices'][d]=='train' for d in definition['fit_devices']+definition['calibration_devices']+[held])
                assert len(set(definition['fit_devices']+definition['calibration_devices']+[held]))==5
                mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in definition['fit_devices']]);fit=subset(outer,mask);assert identity_digest(fit)==s['fit_identity_sha256'] and outer_id==s['outer_identity_sha256']
                assert set(np.unique(fit['classes']))==set(range(11));refs=np.unique(hashes[mask]);weights,_=pattern_weights(hashes[mask],fit['file_id'])
                first=root/f"{saved['arms'][0]}_baseline"
                with np.load(first/'held_scores.npz',allow_pickle=False) as a:frame={n:a[n] for n in ('classes','devices','file_id','row_index','blocks')}
                assert identity_digest(frame)==s['evaluation_identity_sha256'];assert np.all(frame['devices']==sorted(m['devices']).index(held))
                for fid in np.unique(frame['file_id']):
                    r=byid[int(fid)];z=frame['file_id']==fid;assert r['device_id']==held and np.all(frame['classes'][z]==CLASSES.index(r['class_id']))
                    arr=features.arrays_for(m,r['source_file'],int(fid));np.testing.assert_array_equal(frame['row_index'][z],arr['rows'])
                    np.testing.assert_array_equal(frame['blocks'][z],np.minimum(np.arange(int(z.sum()))*5//int(z.sum()),4))
                expected_matches=match_rows(features.hashes(m,frame,inventory),refs);references+=1
                for arm in saved['arms']:
                    path=INPUTS/k/'artifacts'/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib');assert sha256(path)==original[arm]['baseline_model_sha256']
                    for family in ('baseline','weighted'):
                        unit=root/f'{arm}_{family}';check(unit,lock);r=read_json(unit/'evaluation.json');collected[arm].append(r);assert r['roundtrip_verified']
                        owncuts=[]
                        for i,dev in enumerate(definition['calibration_devices']):
                            with np.load(unit/f'calibration_{i}.npz',allow_pickle=False) as a:
                                fid=int(a['file_id'][0]);meta=byid[fid];assert len(np.unique(a['file_id']))==1 and meta['device_id']==dev and meta['class_id']=='benign'
                                source=features.arrays_for(m,meta['source_file'],fid);np.testing.assert_array_equal(a['row_index'],source['rows'])
                                n=len(a['row_index']);np.testing.assert_array_equal(a['blocks'],np.minimum(np.arange(n)*5//n,4))
                                identity=dict(file_id=a['file_id'],row_index=a['row_index'],classes=np.zeros(n,dtype=np.uint8),devices=np.full(n,sorted(m['devices']).index(dev),dtype=np.uint8));assert identity_digest(identity)==s['calibration_identity_sha256'][i]
                                cut=max(float(np.nextafter(np.sort(a['scores'][a['blocks']==b])[int(np.sum(a['blocks']==b))-int(np.floor(.01*np.sum(a['blocks']==b)+1e-12))-1],np.inf)) for b in range(5));owncuts.append(cut)
                                for b in range(5):
                                    v=a['scores'][a['blocks']==b];n=len(v);actual=int(np.sum(v>=r['thresholds']['two']));budget=int(np.floor(.01*n+1e-12));assert n>=1000 and actual<=budget
                                    calcounts.append(dict(j,evaluation_device=held,arm=arm,family=family,calibration_device=dev,block=b,rows=n,FP=actual,FP_budget=budget))
                                    old=next(t for t in r['calibration_groups'] if t['device']==dev and t['block']==b);assert old['FP']==int(np.sum(v>=cut)) and old['normal_rows']==n and old['FP_budget']==budget
                        assert r['thresholds']==dict(one=owncuts[0],two=max(owncuts))
                        with np.load(unit/'held_scores.npz',allow_pickle=False) as a:
                            for name in frame:np.testing.assert_array_equal(a[name],frame[name])
                            np.testing.assert_array_equal(a['matched'],expected_matches)
                            for policy,cut in r['thresholds'].items():
                                pred=a['scores']>=cut
                                for subgroup,sel in [('overall',None),('unmatched',~expected_matches)]:
                                    actual=measured(frame['classes'],pred,sel)
                                    for field in ('TP','FP','TN','FN','per_class'):assert actual[field]==r['policies'][policy][subgroup][field]
                                for block in range(5):
                                    z=(frame['classes']==0)&(frame['blocks']==block);actual=int(np.sum(z&pred));row=r['policies'][policy]['normal_blocks'][block];assert row['FP']==actual and row['normal_rows']==int(z.sum())
                            if arm=='multiclass':
                                actual=f1_score(frame['classes'],a['closed_set'],labels=np.unique(frame['classes']),average='macro',zero_division=0)
                                for policy in ('one','two'):assert abs(actual-r['policies'][policy]['types']['present_class_macro_f1'])<1e-12
                                type_checks+=1
                        if family=='weighted':np.testing.assert_array_equal(np.load(unit/'sample_weights.npy',allow_pickle=False),weights);weights_checked+=1
                        model=joblib.load(unit/'model.joblib');assert model.get_params()==r['RF_parameters']==original[arm]['RF_parameters'];assert model.n_estimators==300 and model.n_features_in_==115
                        assert model.classes_.tolist()==([0,1] if arm=='binary' else list(range(11)));assert sha256(unit/'model.joblib')==r['model_sha256'];del model;gc.collect();units+=1
                print(json.dumps(dict(status='round_checked',job=k,evaluation_device=held)),flush=True);del fit;gc.collect()
            for arm in saved['arms']:assert decide(collected[arm])==saved['decisions'][arm]
            del outer,hashes;gc.collect()
    finally:features.close()
    pilot=[r for r in decisions if r['seed']==44];trigger=verify_record(read_json(OUT/'expansion_decision.json'));assert expansion(pilot)==trigger['arms']
    for k,h in trigger['pilot_decisions'].items():assert h==frozen['job_seals'][k]
    assert frozen['expansion_arms']==[a for a,yes in trigger['arms'].items() if yes]
    for j in JOBS[3:]:
        exists=key(j) in frozen['job_seals'];assert exists==any(trigger['arms'].values())
        if exists:assert read_json(OUT/'jobs'/key(j)/'decisions.json')['arms']==[a for a,yes in trigger['arms'].items() if yes]
    assert units==frozen['model_units'];verify_manifest(PARENT/'REPORT_MANIFEST.json');verify_manifest(ROOT/'results/rf_pattern_v3/REPORT_MANIFEST.json');verify_manifest(ROOT/'results/threshold_transfer_diagnostics_v1/REPORT_MANIFEST.json');dataset_unchanged()
    write_csv(OUT/'calibration_direct_counts.csv',calcounts)
    result=dict(status='passed',new_models_checked=units,fit_calibration_evaluation_disjoint_rounds=references,fit_only_reference_masks_checked=references,weight_arrays_reproduced=weights_checked,
        two_device_calibration_groups_recounted=len(calcounts),present_class_type_F1_checks=type_checks,job_selections_reproduced=sum(len(r['arms']) for r in decisions),expansion_rule_reproduced=True,
        original_v3_v4_and_diagnostic_results_unchanged=True,original_dataset_25_and_89_files_unchanged=True,old_models_replaced=False,AE_modified=False,outer_test=False,experiment_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==4
    for name,h in visual['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'completion.json').exists():raise FileExistsError('Completed delivery preserved')
    findings=read_json(OUT/'findings.json');write_json(OUT/'completion.json',dict(status='complete_verified_experiment',models=integrity['new_models_checked'],topic_resolved=findings['topic_resolved'],experiment_sha256=lock['sha256'],outer_test=False,old_models_replaced=False))
    write_json(OUT/'workflow_status.json',dict(status='verified_delivery',topic_resolved=findings['topic_resolved']))
    record=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},
        reporting_sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf_multical_v5').glob('*.py'))},
        checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf_multical_v5_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=integrity)
    record['sha256']=digest(record);write_json(OUT/'REPORT_MANIFEST.json',record);print(json.dumps(dict(status='delivery_verified',sha256=record['sha256'],topic_resolved=findings['topic_resolved'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));args=p.parse_args();audit() if args.command=='audit' else finalize()
