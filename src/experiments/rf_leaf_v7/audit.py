import argparse,gc,json
from pathlib import Path
import numpy as np,joblib
from sklearn.metrics import f1_score,roc_auc_score
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import match_rows
from multidevice_v1.data import subset,identity_digest
from measurements_4_6_v1.run import verify_manifest
from rf_inner_device_v4.data import Features,train_frame
from rf_multical_v5.common import dataset_unchanged
from .common import OUT,PARENT,BASE,INPUTS,JOB,key,verify,check
from .methods import LEAVES,changed_parameters,select

FIELDS=('classes','devices','file_id','row_index','blocks')


def audit():
    lock=verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256'] and sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256']
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inventory);hashes=features.hashes(m,outer,inventory);models=scores_checked=tree_checks=class_checks=type_checks=auc_checks=0;calcounts=[]
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in definition['fit_devices']]);fit=subset(outer,mask);refs=np.unique(hashes[mask]);parent_fit=read_json(PARENT/'models'/fid/'fit_identity.json');assert identity_digest(fit)==parent_fit['fit_identity_sha256'] and outer_id==parent_fit['outer_identity_sha256']
            assert len(definition['fit_devices'])==3 and len(set(definition['fit_devices']+definition['excluded_devices']))==5 and set(np.unique(fit['classes']))==set(range(11))
            for arm in ('binary','multiclass'):
                control=read_json(PARENT/'models'/fid/f'{arm}_baseline'/'reference.json');assert sha256(control['model_path'])==control['model_sha256'];original=joblib.load(control['model_path']);params=original.get_params();del original;gc.collect()
                for candidate,minimum in LEAVES.items():
                    folder=OUT/'models'/fid/f'{arm}_{candidate}';check(folder,lock);r=read_json(folder/'reference.json');rf=joblib.load(r['model_path']);assert sha256(r['model_path'])==r['model_sha256'];assert r['control_model_sha256']==control['model_sha256'] and r['fit_identity_sha256']==identity_digest(fit) and r['fit_rows']==len(fit['classes']) and r['roundtrip_verified'] and r['no_extra_sample_weights']
                    assert changed_parameters(params,rf.get_params())=={'min_samples_leaf':dict(before=1,after=minimum)} and rf.get_params()==r['RF_parameters'];assert rf.n_features_in_==115 and rf.n_estimators==300 and rf.random_state==44;assert rf.classes_.tolist()==([0,1] if arm=='binary' else list(range(11)))
                    for tree in rf.estimators_:
                        leaves=tree.tree_.children_left==-1;assert np.min(tree.tree_.n_node_samples[leaves])>=minimum;tree_checks+=1
                    del rf;gc.collect();models+=1
                    for d in definition['excluded_devices']:
                        path=OUT/'scores'/fid/f'{arm}_{candidate}'/d;check(path,lock);meta=read_json(path/'identity.json');assert meta['model_sha256']==r['model_sha256'] and meta['original_role']=='train' and m['devices'][d]=='train';assert sha256(meta['reference_score_path'])==meta['reference_score_sha256']
                        with np.load(path/'scores.npz',allow_pickle=False) as a,np.load(meta['reference_score_path'],allow_pickle=False) as b:
                            for field in FIELDS:np.testing.assert_array_equal(a[field],b[field])
                            frame={n:a[n] for n in FIELDS};assert identity_digest(frame)==meta['evaluation_identity_sha256'] and np.all(frame['devices']==sorted(m['devices']).index(d))
                            query=features.hashes(m,frame,inventory);common_refs=np.unique(hashes[outer['devices']!=sorted(m['devices']).index(d)]);np.testing.assert_array_equal(a['matched'],match_rows(query,refs));np.testing.assert_array_equal(a['common_unmatched'],~match_rows(query,common_refs))
                            for name in ('matched','common_unmatched'):np.testing.assert_array_equal(a[name],b[name])
                            assert np.isfinite(a['scores']).all() and np.all((a['scores']>=0)&(a['scores']<=1))
                        scores_checked+=1
            print(json.dumps(dict(status='candidate_models_scores_checked',fit_id=fid)),flush=True);del fit;gc.collect()
        records=read_json(OUT/'route_metrics.json');parent_records=read_json(PARENT/'route_metrics.json');copied=0
        for r in records:
            if r['family'] in ('baseline','weighted'):
                old=next(q for q in parent_records if all(q[k]==r[k] for k in ('fit_id','arm','family','calibration_device','evaluation_device')))
                assert {k:v for k,v in r.items() if k not in ('source_stage','source_metrics_sha256')}==old and r['source_metrics_sha256']==sha256(PARENT/'route_metrics.json');copied+=1;continue
            root=OUT/'scores'/r['fit_id']/f"{r['arm']}_{r['family']}";cal=root/r['calibration_device'];ev=root/r['evaluation_device'];check(OUT/'routes'/r['evaluation_device']/r['calibration_device']/f"{r['arm']}_{r['family']}",lock)
            assert len(set(r['fit_devices']+[r['calibration_device'],r['evaluation_device']]))==5 and sha256(cal/'scores.npz')==r['calibration_score_sha256'] and sha256(ev/'scores.npz')==r['evaluation_score_sha256']
            with np.load(cal/'scores.npz',allow_pickle=False) as c,np.load(ev/'scores.npz',allow_pickle=False) as e:
                z=c['classes']==0;boundaries=[];cut=r['threshold']
                for block in range(5):
                    values=np.sort(c['scores'][z&(c['blocks']==block)]);n=len(values);budget=int(np.floor(.01*n+1e-12));actual=int(np.sum(values>=cut));assert n>=1000 and actual<=budget;boundaries.append(float(np.nextafter(values[n-budget-1],np.inf)))
                    assert r['calibration_groups'][block]==dict(block=block,normal_rows=n,FP=actual,FP_budget=budget);calcounts.append(dict(arm=r['arm'],candidate=r['family'],held=r['evaluation_device'],calibration=r['calibration_device'],block=block,normal_rows=n,FP=actual,FP_budget=budget))
                assert cut==max(boundaries);pred=e['scores']>=cut
                for subgroup,mask in [('overall',np.ones(len(pred),bool)),('unmatched',~e['matched']),('common_unmatched',e['common_unmatched'])]:
                    metric=r['metrics'][subgroup]
                    for idx,cls in enumerate(CLASSES):
                        sel=mask&(e['classes']==idx);p=metric['per_class'][cls];assert p['support']==int(sel.sum()) and p['alerts']==int(np.sum(sel&pred));class_checks+=1
                    assert metric['FP']==metric['per_class']['benign']['alerts'] and metric['TP']==sum(p['alerts'] for cls,p in metric['per_class'].items() if cls!='benign')
                    assert metric['FN']==sum(p['support']-p['alerts'] for cls,p in metric['per_class'].items() if cls!='benign')
                for block in range(5):
                    sel=(e['classes']==0)&(e['blocks']==block);p=r['metrics']['normal_blocks'][block];assert p['normal_rows']==int(sel.sum()) and p['FP']==int(np.sum(sel&pred))
                if r['arm']=='multiclass':
                    actual=f1_score(e['classes'],e['closed_set'],labels=np.unique(e['classes']),average='macro',zero_division=0);assert abs(actual-r['metrics']['types']['present_class_macro_f1'])<1e-12;type_checks+=1
        assert models==40 and scores_checked==80 and copied==80
        decisions=read_json(OUT/'decisions.json');old_decisions=read_json(PARENT/'decisions.json')
        for arm in ('binary','multiclass'):
            assert select([r for r in records if r['arm']==arm])==decisions[arm]
            for family in ('baseline','weighted'):assert decisions[arm]['candidates'][family]==old_decisions[arm]['candidates'][family]
        # Auxiliary ranking analysis is not used by the selector.
        ranking=read_json(OUT/'ranking_metrics.json');cached=None;bundle=None
        for row in ranking:
            location=Path(row['score_path'])
            if cached!=location:
                if bundle is not None:bundle.close()
                bundle=np.load(location,allow_pickle=False);cached=location
            positive=bundle['common_unmatched']&(bundle['classes']==CLASSES.index(row['class_id']));normal=bundle['classes']==0;assert int(positive.sum())==row['support']
            if row['support']:
                ys=np.r_[np.zeros(int(normal.sum()),dtype=np.uint8),np.ones(row['support'],dtype=np.uint8)];s=np.r_[bundle['scores'][normal],bundle['scores'][positive]];assert abs(roc_auc_score(ys,s)-row['auc'])<1e-12;auc_checks+=1
            else:assert row['auc'] is None
        if bundle is not None:bundle.close()
        verify_manifest(PARENT/'REPORT_MANIFEST.json');verify_manifest(ROOT/'results/rf_inner_device_v4/REPORT_MANIFEST.json');dataset_unchanged()
    finally:features.close()
    write_csv(OUT/'calibration_direct_counts.csv',calcounts)
    result=dict(status='passed',new_models=models,new_predictions=scores_checked,trees_minimum_leaf_samples_checked=tree_checks,source_calibration_groups_recounted=len(calcounts),independent_class_counts=class_checks,
        present_class_F1_checks=type_checks,reference_metrics_exactly_copied=copied,reference_candidate_guards_identical_to_v6=True,arm_decisions_reproduced=2,sklearn_auxiliary_AUC_checks=auc_checks,
        candidate_parameters_only_min_samples_leaf_changed=True,fit_rows_and_evaluation_cohorts_same_as_v6=True,old_v6_v4_results_and_models_unchanged=True,supplied25_and_extracted89_files_unchanged=True,
        old_models_replaced=False,AE_modified=False,outer_test=False,experiment_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');v=read_json(OUT/'visual_review.json');assert a['status']==v['status']=='passed' and v['figures_reviewed']==4
    for name,h in v['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'completion.json').exists():raise FileExistsError('Completed leaf experiment preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_step2_leaf_pilot',new_models=40,pilot_jobs=1,topic_resolved=False,experiment_sha256=lock['sha256'],outer_test=False,old_models_replaced=False));write_json(OUT/'workflow_status.json',dict(status='verified_delivery',step2_pilot_complete=True,topic_resolved=False))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf_leaf_v7').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf_leaf_v7_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=a)
    r['sha256']=digest(r);write_json(OUT/'REPORT_MANIFEST.json',r);print(json.dumps(dict(status='delivery_verified',sha256=r['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));args=p.parse_args();audit() if args.command=='audit' else finalize()
