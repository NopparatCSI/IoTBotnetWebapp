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
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from .common import OUT,PARENT,BASE,INPUTS,JOB,key,verify,check,V9
from .pipeline import MaskMIH,collision_summary
from .methods import select
from .run import FIELDS,array_sha

def audit():
    lock=verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'] and sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256']
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inventory);raw_hash=features.hashes(m,outer,inventory);masker=MaskMIH(tuple(lock['mask_indices']));tmp=masker.transform(outer['x']);masked_hash=fingerprints(tmp,'<f4');del tmp
    names=read_json(BASE/'feature_schema.json')['feature_names'];assert [names[i] for i in lock['mask_indices']]==lock['masked_features']
    models=scores_checked=trees=class_checks=type_checks=auc_checks=0;calcounts=[];di=sorted(m['devices'])
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];sel=np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]);fit=subset(outer,sel);original=read_json(PARENT/'models'/fid/'fit_identity.json');meta=read_json(OUT/'models'/fid/'fit_identity.json')
            assert meta['fit_identity_sha256']==identity_digest(fit)==original['fit_identity_sha256'] and outer_id==meta['outer_identity_sha256']==original['outer_identity_sha256']
            assert len(definition['fit_devices'])==3 and len(set(definition['fit_devices']+definition['excluded_devices']))==5
            for arm in ('binary','multiclass'):
                labels=(fit['classes']!=0).astype(np.uint8) if arm=='binary' else fit['classes']
                for kind,hh in [('original',raw_hash[sel]),('masked',masked_hash[sel])]:assert collision_summary(hh,labels)==meta['label_collisions'][arm][kind]
                dst=OUT/'models'/fid/f'{arm}_mask_mih';check(dst,lock);r=read_json(dst/'reference.json');assert sha256(r['model_path'])==r['model_sha256'] and sha256(r['control_model_path'])==r['control_model_sha256'];pipe=joblib.load(r['model_path']);rf=pipe.named_steps['rf'];control=joblib.load(r['control_model_path']);assert rf.get_params()==control.get_params()==r['RF_parameters'];del control
                assert tuple(pipe.named_steps['mask'].indices)==tuple(lock['mask_indices']) and rf.n_features_in_==115 and rf.n_estimators==300 and rf.random_state==44 and rf.min_samples_leaf==1 and r['no_extra_sample_weights'] and r['roundtrip_verified'];assert rf.classes_.tolist()==([0,1] if arm=='binary' else list(range(11)))
                assert r['raw_training_x_sha256']==array_sha(fit['x']) and r['fit_identity_sha256']==identity_digest(fit)
                for tr in rf.estimators_:
                    assert not np.isin(tr.tree_.feature,lock['mask_indices']).any();trees+=1
                assert np.all(rf.feature_importances_[lock['mask_indices']]==0)
                probe=fit['x'][np.linspace(0,len(fit['x'])-1,min(500,len(fit['x'])),dtype=int)];changed=probe.copy();changed[:,lock['mask_indices']]=-987654;np.testing.assert_array_equal(pipe.predict_proba(probe),pipe.predict_proba(changed));np.testing.assert_array_equal(pipe.predict_proba(probe),rf.predict_proba(masker.transform(probe)));models+=1
                for d in definition['excluded_devices']:
                    folder=OUT/'scores'/fid/f'{arm}_mask_mih'/d;check(folder,lock);ident=read_json(folder/'identity.json');assert ident['original_role']=='train' and m['devices'][d]=='train' and ident['model_sha256']==r['model_sha256'] and sha256(ident['reference_score_path'])==ident['reference_score_sha256']
                    frame=features.full_device(JOB,d,inventory);before=array_sha(frame['x']);s,types=score(pipe,frame['x'],arm);query=features.hashes(m,frame,inventory);mx=masker.transform(frame['x']);mq=fingerprints(mx,'<f4');del mx
                    with np.load(folder/'scores.npz',allow_pickle=False) as a,np.load(ident['reference_score_path'],allow_pickle=False) as b:
                        assert identity_digest(frame)==ident['evaluation_identity_sha256'] and before==ident['raw_feature_sha256']==array_sha(frame['x'])
                        for field in FIELDS:np.testing.assert_array_equal(frame[field],a[field]);np.testing.assert_array_equal(a[field],b[field])
                        np.testing.assert_array_equal(s,a['scores']);assert np.isfinite(s).all() and np.all((s>=0)&(s<=1))
                        for field,actual in [('matched',match_rows(query,np.unique(raw_hash[sel]))),('common_unmatched',~match_rows(query,np.unique(raw_hash[outer['devices']!=di.index(d)]))),('effective_matched',match_rows(mq,np.unique(masked_hash[sel]))),('effective_common_unmatched',~match_rows(mq,np.unique(masked_hash[outer['devices']!=di.index(d)])))]:np.testing.assert_array_equal(a[field],actual)
                        for field in ('matched','common_unmatched'):np.testing.assert_array_equal(a[field],b[field])
                        if arm=='multiclass':np.testing.assert_array_equal(types['closed_set'],a['closed_set'])
                    scores_checked+=1;del frame,s,types,query,mq;gc.collect()
                del pipe,rf;gc.collect()
            print(json.dumps(dict(status='models_predictions_verified',fit_id=fid,models=models,score_bundles=scores_checked)),flush=True);del fit;gc.collect()
        records=read_json(OUT/'route_metrics.json');old=read_json(PARENT/'route_metrics.json');copied=0
        for r in records:
            if r['family']=='baseline':
                b=next(q for q in old if all(q[k]==r[k] for k in ('fit_id','arm','family','calibration_device','evaluation_device')));assert {k:v for k,v in r.items() if k not in ('source_stage','source_metrics_sha256')}==b and r['source_metrics_sha256']==sha256(PARENT/'route_metrics.json');copied+=1;continue
            root=OUT/'scores'/r['fit_id']/f"{r['arm']}_mask_mih";cal=root/r['calibration_device'];ev=root/r['evaluation_device'];check(OUT/'routes'/r['evaluation_device']/r['calibration_device']/f"{r['arm']}_mask_mih",lock)
            assert len(set(r['fit_devices']+[r['calibration_device'],r['evaluation_device']]))==5 and sha256(cal/'scores.npz')==r['calibration_score_sha256'] and sha256(ev/'scores.npz')==r['evaluation_score_sha256']
            with np.load(cal/'scores.npz',allow_pickle=False) as c,np.load(ev/'scores.npz',allow_pickle=False) as e:
                z=c['classes']==0;cut=r['threshold'];bounds=[]
                for block in range(5):
                    v=np.sort(c['scores'][z&(c['blocks']==block)]);n=len(v);budget=int(np.floor(.01*n+1e-12));actual=int(np.sum(v>=cut));assert n>=1000 and actual<=budget;bounds.append(float(np.nextafter(v[n-budget-1],np.inf)));assert r['calibration_groups'][block]==dict(block=block,normal_rows=n,FP=actual,FP_budget=budget);calcounts.append(dict(fit_id=r['fit_id'],arm=r['arm'],calibration=r['calibration_device'],held=r['evaluation_device'],block=block,normal_rows=n,FP=actual,budget=budget))
                assert cut==max(bounds);pred=e['scores']>=cut
                for subgroup,mask in [('overall',np.ones(len(pred),bool)),('unmatched',~e['matched']),('common_unmatched',e['common_unmatched']),('effective_unmatched',~e['effective_matched']),('effective_common_unmatched',e['effective_common_unmatched'])]:
                    metric=r['metrics'][subgroup] if subgroup in r['metrics'] else r['auxiliary_masked_input'][subgroup]
                    for idx,cls in enumerate(CLASSES):
                        sel=mask&(e['classes']==idx);p=metric['per_class'][cls];assert p['support']==int(sel.sum()) and p['alerts']==int(np.sum(sel&pred));class_checks+=1
                    assert metric['FP']==metric['per_class']['benign']['alerts'];assert metric['FN']==sum(p['support']-p['alerts'] for cls,p in metric['per_class'].items() if cls!='benign')
                for block in range(5):
                    sel=(e['classes']==0)&(e['blocks']==block);b=r['metrics']['normal_blocks'][block];assert b['normal_rows']==int(sel.sum()) and b['FP']==int(np.sum(sel&pred))
                if r['arm']=='multiclass':assert abs(f1_score(e['classes'],e['closed_set'],labels=np.unique(e['classes']),average='macro',zero_division=0)-r['metrics']['types']['present_class_macro_f1'])<1e-12;type_checks+=1
        assert models==20 and scores_checked==40 and trees==6000 and copied==40
        decisions=read_json(OUT/'decisions.json');prior=read_json(PARENT/'decisions.json')
        for arm in ('binary','multiclass'):assert select([r for r in records if r['arm']==arm])==decisions[arm] and decisions[arm]['candidates']['baseline']==prior[arm]['candidates']['baseline']
        for r in read_json(OUT/'ranking_metrics.json'):
            with np.load(r['score_path'],allow_pickle=False) as a:
                z=a['classes']==0;p=a['common_unmatched']&(a['classes']==CLASSES.index(r['class_id']));assert r['support']==int(p.sum())
                if r['support']:
                    v=roc_auc_score(np.r_[np.zeros(z.sum()),np.ones(p.sum())],np.r_[a['scores'][z],a['scores'][p]]);assert abs(v-r['auc'])<1e-12;auc_checks+=1
                else:assert r['auc'] is None
        for parent in (PARENT/'REPORT_MANIFEST.json',V9/'REPORT_MANIFEST.json',ROOT/'results/rf_leaf_v7/REPORT_MANIFEST.json',ROOT/'results/rf_inner_device_v4/REPORT_MANIFEST.json'):verify_manifest(parent)
        dataset_unchanged();verify()
    finally:features.close()
    write_csv(OUT/'calibration_direct_counts.csv',calcounts);r=dict(status='passed',new_models=models,full_new_score_bundles_reproduced=scores_checked,trees_no_masked_feature_splits=trees,RF_parameters_and_training_rows_unchanged=True,raw_inputs_unchanged=True,persisted_pipeline_mask_invariance=True,source_calibration_blocks_recounted=len(calcounts),independent_class_counts=class_checks,present_class_F1_checks=type_checks,reference_route_metrics_exact_copies=copied,baseline_guards_identical_to_V6=True,AUC_sklearn_checks=auc_checks,old_V4_V6_V7_V9_unchanged=True,supplied25_extracted89_unchanged=True,outer_test=False,AE_modified=False,old_models_replaced=False,topic_resolved=False,experiment_sha256=lock['sha256']);write_json(OUT/'integrity.json',r);print(json.dumps(r),flush=True)

def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');v=read_json(OUT/'visual_review.json');assert a['status']==v['status']=='passed' and v['figures_reviewed']==4
    for name,h in v['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'completion.json').exists():raise FileExistsError('Preserve finalized experiment')
    write_json(OUT/'completion.json',dict(status='complete_verified_group_mask_pilot',new_models=20,new_score_bundles=40,total_route_evaluations=80,topic_resolved=False,experiment_sha256=lock['sha256'],outer_test=False,old_models_replaced=False));write_json(OUT/'workflow_status.json',dict(status='verified_delivery',pilot_complete=True,topic_resolved=False))
    m=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf_group_mask_v10').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf_group_mask_v10_checks').glob('*.log')) if p.name!='finalize.log'},integrity=a);m['sha256']=digest(m);write_json(OUT/'REPORT_MANIFEST.json',m);verify_manifest(OUT/'REPORT_MANIFEST.json');print(json.dumps(dict(status='complete_verified',sha256=m['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));a=p.parse_args();audit() if a.command=='audit' else finalize()
