import argparse,json,gc
from pathlib import Path
import numpy as np,joblib
from sklearn.metrics import f1_score,roc_auc_score
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints,match_rows
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_pattern_v3.train import score
from rf_group_mask_v10.pipeline import MaskMIH
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from .common import OUT,PARENT,ORIGINAL,BASE,INPUTS,JOB,key,verify,check,V11,V12
from .run import FIELDS,array_sha
from .methods import select
from .weights import pattern_weights,validate_file_weights,effective_bootstrap_weights

def audit():
    lock=verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'] and sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256']
    inv=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inv);h=features.hashes(m,outer,inv);masker=MaskMIH(tuple(lock['mask_indices']));tmp=masker.transform(outer['x']);mh=fingerprints(tmp,'<f4');del tmp;di=sorted(m['devices'])
    models=predictions=trees=class_checks=type_checks=auc_checks=weight_files=0;calcounts=[];roots=[]
    wf=verify_record(read_json(OUT/'all_weights_frozen.json'));assert wf['experiment_sha256']==lock['sha256'] and wf['frozen_before_first_model_fit'] and not wf['source_calibration_or_held_used'] and len(wf['weight_units'])==10
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];sel=np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]);fit=subset(outer,sel);oldid=read_json(PARENT/'models'/fid/'fit_identity.json');assert identity_digest(fit)==oldid['fit_identity_sha256'] and outer_id==oldid['outer_identity_sha256']
            wd=OUT/'weights'/fid;check(wd,lock);assert sha256(wd/'completion.json')==wf['weight_units'][fid];wm=read_json(wd/'identity.json');assert wm['fit_identity_sha256']==identity_digest(fit) and wm['raw_training_x_sha256']==array_sha(fit['x']) and wm['only_fit3_sources']
            hh=np.load(wd/'effective_hashes.npy',allow_pickle=False);w=np.load(wd/'sample_weights.npy',allow_pickle=False);np.testing.assert_array_equal(hh,mh[sel]);expected_w,expected_summary=pattern_weights(hh,fit['file_id']);np.testing.assert_array_equal(w,expected_w);validate_file_weights(hh,fit['file_id'],w)
            assert sha256(wd/'sample_weights.npy')==wm['weights_sha256'] and sha256(wd/'effective_hashes.npy')==wm['effective_hashes_sha256'];summ=read_json(wd/'file_summary.json')
            for item in summ:
                expected=next(q for q in expected_summary if q['file_id']==item['file_id']);assert all(item[k]==v for k,v in expected.items()) and item['device_id'] in definition['fit_devices'];weight_files+=1
            folder=OUT/'models'/fid;check(folder,lock);r=read_json(folder/'reference.json');assert sha256(r['model_path'])==r['model_sha256'] and sha256(r['control_model_path'])==r['control_model_sha256'];pipe=joblib.load(r['model_path']);control=joblib.load(r['control_model_path']);rf=pipe.named_steps['rf'];cp=control.named_steps['rf'].get_params();np_=rf.get_params();assert np_==cp==r['RF_parameters'] and np_['max_features']=='sqrt' and np_['class_weight']=='balanced_subsample' and np_['bootstrap']
            assert sha256(r['sample_weights_path'])==r['sample_weights_sha256']==wm['weights_sha256'] and r['all_weights_frozen_sha256']==sha256(OUT/'all_weights_frozen.json') and r['weight_identity_sha256']==sha256(wd/'identity.json')
            assert pipe.named_steps['mask'].get_params()==control.named_steps['mask'].get_params() and tuple(pipe.named_steps['mask'].indices)==tuple(lock['mask_indices']);assert rf.n_features_in_==115 and rf.n_estimators==300 and rf.random_state==44 and rf.min_samples_leaf==1 and rf.classes_.tolist()==list(range(11)) and r['masked_pattern_weights_used'] and r['roundtrip_verified']
            assert r['raw_training_x_sha256']==array_sha(fit['x']) and r['fit_identity_sha256']==identity_digest(fit)
            for tr in rf.estimators_:
                assert tr.max_features_==10 and not np.isin(tr.tree_.feature,lock['mask_indices']).any();trees+=1
            for ti in (0,149,299):
                tr=rf.estimators_[ti];ew=effective_bootstrap_weights(tr,fit['classes'],w,rf.max_samples);expected=float(ew.sum());actual=float(tr.tree_.weighted_n_node_samples[0]);assert np.isclose(expected,actual,rtol=1e-10,atol=1e-7);roots.append(dict(fit_id=fid,tree_index=ti,expected_weighted_root_mass=expected,actual_weighted_root_mass=actual,absolute_error=abs(expected-actual)))
            assert np.all(rf.feature_importances_[lock['mask_indices']]==0)
            probe=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];altered=probe.copy();altered[:,lock['mask_indices']]=-987654;np.testing.assert_array_equal(pipe.predict_proba(probe),pipe.predict_proba(altered));np.testing.assert_array_equal(pipe.named_steps['mask'].transform(probe),control.named_steps['mask'].transform(probe));del control;models+=1
            for d in definition['excluded_devices']:
                dst=OUT/'scores'/fid/d;check(dst,lock);meta=read_json(dst/'identity.json');assert meta['original_role']=='train' and m['devices'][d]=='train' and meta['model_sha256']==r['model_sha256'] and sha256(meta['reference_score_path'])==meta['reference_score_sha256']
                frame=features.full_device(JOB,d,inv);before=array_sha(frame['x']);s,types=score(pipe,frame['x'],'multiclass');query=features.hashes(m,frame,inv);mx=masker.transform(frame['x']);mq=fingerprints(mx,'<f4');del mx
                with np.load(dst/'scores.npz',allow_pickle=False) as a,np.load(meta['reference_score_path'],allow_pickle=False) as b:
                    assert identity_digest(frame)==meta['evaluation_identity_sha256'] and before==meta['raw_feature_sha256']==array_sha(frame['x'])
                    for field in FIELDS:np.testing.assert_array_equal(a[field],frame[field]);np.testing.assert_array_equal(a[field],b[field])
                    np.testing.assert_array_equal(s,a['scores']);np.testing.assert_array_equal(types['closed_set'],a['closed_set']);assert np.isfinite(s).all() and np.all((s>=0)&(s<=1))
                    expected={'matched':match_rows(query,np.unique(h[sel])),'common_unmatched':~match_rows(query,np.unique(h[outer['devices']!=di.index(d)])),'effective_matched':match_rows(mq,np.unique(mh[sel])),'effective_common_unmatched':~match_rows(mq,np.unique(mh[outer['devices']!=di.index(d)]))}
                    for field,values in expected.items():np.testing.assert_array_equal(a[field],values);np.testing.assert_array_equal(a[field],b[field])
                predictions+=1;del frame,s,types,query,mq;gc.collect()
            print(json.dumps(dict(status='model_scores_verified',fit_id=fid,models=models,score_bundles=predictions)),flush=True);del fit,pipe,rf;gc.collect()
        records=read_json(OUT/'route_metrics.json');prior=read_json(PARENT/'route_metrics.json');copied=0
        for r in records:
            if r['family']!='mask_weighted':
                old=next(q for q in prior if all(q[k]==r[k] for k in ('arm','family','fit_id','evaluation_device','calibration_device')));omit=('source_stage','source_metrics_sha256');assert {k:v for k,v in r.items() if k not in omit}=={k:v for k,v in old.items() if k not in omit} and r['source_metrics_sha256']==sha256(PARENT/'route_metrics.json');copied+=1;continue
            root=OUT/'scores'/r['fit_id'];cal=root/r['calibration_device'];ev=root/r['evaluation_device'];check(OUT/'routes'/r['evaluation_device']/r['calibration_device'],lock);assert len(set(r['fit_devices']+[r['calibration_device'],r['evaluation_device']]))==5 and sha256(cal/'scores.npz')==r['calibration_score_sha256'] and sha256(ev/'scores.npz')==r['evaluation_score_sha256']
            with np.load(cal/'scores.npz',allow_pickle=False) as c,np.load(ev/'scores.npz',allow_pickle=False) as e:
                z=c['classes']==0;cut=r['threshold'];bounds=[]
                for b in range(5):
                    v=np.sort(c['scores'][z&(c['blocks']==b)]);n=len(v);budget=int(np.floor(.01*n+1e-12));actual=int(np.sum(v>=cut));assert n>=1000 and actual<=budget;bounds.append(float(np.nextafter(v[n-budget-1],np.inf)));assert r['calibration_groups'][b]==dict(block=b,normal_rows=n,FP=actual,FP_budget=budget);calcounts.append(dict(fit_id=r['fit_id'],held=r['evaluation_device'],calibration=r['calibration_device'],block=b,normal_rows=n,FP=actual,budget=budget))
                assert cut==max(bounds);pred=e['scores']>=cut
                for group,mask in [('overall',np.ones(len(pred),bool)),('unmatched',~e['matched']),('common_unmatched',e['common_unmatched']),('effective_unmatched',~e['effective_matched']),('effective_common_unmatched',e['effective_common_unmatched'])]:
                    metric=r['metrics'][group] if group in r['metrics'] else r['auxiliary_masked_input'][group]
                    for idx,cls in enumerate(CLASSES):
                        selected=mask&(e['classes']==idx);p=metric['per_class'][cls];assert p['support']==int(selected.sum()) and p['alerts']==int(np.sum(selected&pred));class_checks+=1
                    assert metric['FP']==metric['per_class']['benign']['alerts'] and metric['FN']==sum(q['support']-q['alerts'] for cls,q in metric['per_class'].items() if cls!='benign')
                for b in range(5):
                    sel=(e['classes']==0)&(e['blocks']==b);p=r['metrics']['normal_blocks'][b];assert p['normal_rows']==int(sel.sum()) and p['FP']==int(np.sum(sel&pred))
                assert abs(f1_score(e['classes'],e['closed_set'],labels=np.unique(e['classes']),average='macro',zero_division=0)-r['metrics']['types']['present_class_macro_f1'])<1e-12;type_checks+=1
        assert models==10 and predictions==20 and trees==3000 and copied==40 and len(roots)==30
        d=read_json(OUT/'decisions.json');assert select(records)==d;olddec=read_json(PARENT/'decisions.json')['multiclass']['candidates']
        for family in ('baseline','mask_mih'):assert d['original_quality_assessments'][family]==olddec[family]
        cached=None;a=b=None
        for r in read_json(OUT/'ranking_metrics.json'):
            pair=(r['score_path'],r['effective_mask_path'])
            if pair!=cached:
                if a is not None:a.close();b.close()
                a=np.load(pair[0],allow_pickle=False);b=np.load(pair[1],allow_pickle=False);cached=pair
            cohort=a['common_unmatched'] if r['subgroup']=='common_unmatched' else b['effective_common_unmatched'];pos=cohort&(a['classes']==CLASSES.index(r['class_id']));normal=a['classes']==0;assert int(pos.sum())==r['support']
            if r['support']:
                v=roc_auc_score(np.r_[np.zeros(normal.sum()),np.ones(pos.sum())],np.r_[a['scores'][normal],a['scores'][pos]]);assert abs(v-r['auc'])<1e-12;auc_checks+=1
            else:assert r['auc'] is None
        if a is not None:a.close();b.close()
        for p in (PARENT/'REPORT_MANIFEST.json',ORIGINAL/'REPORT_MANIFEST.json',V11/'REPORT_MANIFEST.json',V12/'REPORT_MANIFEST.json',ROOT/'results/rf_inner_device_v4/REPORT_MANIFEST.json'):verify_manifest(p)
        dataset_unchanged();verify()
    finally:features.close()
    write_csv(OUT/'calibration_direct_counts.csv',calcounts);write_csv(OUT/'bootstrap_weight_checks.csv',roots);r=dict(status='passed',new_models=models,new_full_score_bundles_reproduced=predictions,trees_max_features10_and_no_masked_splits=trees,no_RF_parameters_changed=True,only_training_factor='rf__sample_weight',fit_only_effective_weight_vectors_reproduced=10,weight_source_file_groups_checked=weight_files,bootstrap_effective_weight_roots_checked=len(roots),all_weights_frozen_before_any_fit=True,same_pipeline_projection_rows_labels_schema=True,raw_inputs_unchanged=True,source_calibration_blocks=len(calcounts),independent_class_counts=class_checks,present_class_F1_checks=type_checks,reference_routes_exactly_copied=copied,reference_quality_guards_identical_to_V10=True,original_and_effective_AUC_sklearn_checks=auc_checks,selection_and_research_preference_reproduced=True,parent_V4_V6_V10_V11_V12_unchanged=True,supplied25_extracted89_unchanged=True,outer_test=False,AE_modified=False,old_models_replaced=False,topic_resolved=False,experiment_sha256=lock['sha256']);write_json(OUT/'integrity.json',r);print(json.dumps(r),flush=True)

def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');v=read_json(OUT/'visual_review.json');assert a['status']==v['status']=='passed' and v['figures_reviewed']==4
    for name,h in v['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'REPORT_MANIFEST.json').exists():raise FileExistsError('Preserve completed experiment')
    write_json(OUT/'completion.json',dict(status='complete_verified_RF11_masked_pattern_weight_trial',new_models=10,new_score_bundles=20,total_route_evaluations=60,topic_resolved=False,experiment_sha256=lock['sha256'],outer_test=False,old_models_replaced=False));write_json(OUT/'workflow_status.json',dict(status='verified_delivery',pilot_complete=True,topic_resolved=False))
    m=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf_masked_weights_v13').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf_masked_weights_v13_checks').glob('*.log')) if p.name!='finalize.log'},integrity=a);m['sha256']=digest(m);write_json(OUT/'REPORT_MANIFEST.json',m);verify_manifest(OUT/'REPORT_MANIFEST.json');print(json.dumps(dict(status='complete_verified',sha256=m['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));args=p.parse_args();audit() if args.command=='audit' else finalize()
