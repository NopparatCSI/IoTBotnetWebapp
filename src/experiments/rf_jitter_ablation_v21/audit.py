import argparse,gc,json
from pathlib import Path
import numpy as np,joblib
from sklearn.metrics import f1_score,roc_auc_score
from src.common import CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from rf_masked_weights_v13.weights import effective_bootstrap_weights
from src.experiments.rf_learning_curve_v16.run import inputs,load_fit
from .common import OUT,V16,V20,V10,ORIGINAL,FAMILY,FAMILIES,FIELDS,JOB,verify,check,control_reference,reference,score_path,verify_manifest,dataset_unchanged
from .pipeline import MaskMIHPlusJitter
from .cohorts import Hash84
from .run import worker
from .methods import select

def audit_models_and_cohorts(lock):
    frozen=verify_record(read_json(OUT/'all_cohorts_frozen.json'));assert frozen['all_before_first_fit'] and frozen['experiment_sha256']==lock['sha256'];models=verify_record(read_json(OUT/'all_models_scores_frozen.json'));assert models['before_candidate_cutoffs'] and models['experiment_sha256']==lock['sha256']
    for stage in (frozen,models):
        for rel,h in stage['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    inv,m=inputs();features=Features();hh=Hash84(features,m,inv);masker=MaskMIHPlusJitter(tuple(lock['mask_indices']));nf=nr=nt=nc=0;boots=[];row_checks=[]
    try:
        for r in inv:
            if m['devices'][r['device_id']]!='train':continue
            a=features.arrays_for(m,r['source_file'],r['file_id']);h=fingerprints(masker.transform(a['x']),'<f4');np.testing.assert_array_equal(h,hh.file(r['file_id']));nf+=1;nr+=len(h);del h;gc.collect()
        for definition in lock['fitsets']:
            fid=definition['fit_id'];frame=load_fit(fid,10000,features,m,inv);ref=reference(fid);oldref=control_reference(fid,10000);ident=read_json(OUT/'references84'/fid/'identity.json');assert identity_digest(frame)==ident['fit_identity_sha256']==ref['fit_identity_sha256'] and array_sha(frame['x'])==ident['raw_training_x_sha256']==ref['raw_training_x_sha256'];assert ref['all_cohorts_frozen_sha256']==sha256(OUT/'all_cohorts_frozen.json') and not ref['extra_sample_weight']
            for fileid in np.unique(frame['file_id']):
                r=next(r for r in inv if r['file_id']==fileid);sel=frame['file_id']==fileid;assert r['device_id'] in definition['fit_devices'] and r['device_id'] not in definition['excluded_devices'] and np.all(frame['classes'][sel]==CLASSES.index(r['class_id']));row_checks.append(dict(fit_id=fid,file_id=int(fileid),class_id=r['class_id'],rows=int(sel.sum()),raw_X_metadata_unchanged=True,explicit_sample_weight=False))
            h=fingerprints(masker.transform(frame['x']),'<f4');np.testing.assert_array_equal(h,hh.frame(frame))
            with np.load(OUT/'references84'/fid/'hashes.npz',allow_pickle=False) as a:np.testing.assert_array_equal(np.unique(h),a['hash84'])
            assert sha256(ref['model_path'])==ref['model_sha256'] and sha256(oldref['model_path'])==oldref['model_sha256'];model=joblib.load(ref['model_path']);old=joblib.load(oldref['model_path']);rf=model['rf'];oldrf=old['rf'];assert rf.get_params()==oldrf.get_params()==ref['RF_parameters'] and tuple(model['mask'].indices)==tuple(lock['mask_indices']) and rf.n_features_in_==115
            for tree,control in zip(rf.estimators_,oldrf.estimators_):
                assert tree.random_state==control.random_state and tree.max_features_==10 and not np.isin(tree.tree_.feature,lock['mask_indices']).any();v=tree.tree_.value[0,0];np.testing.assert_allclose(v/v.sum(),np.repeat(1/11,11),rtol=1e-8,atol=1e-8);nt+=1
            for index in (0,149,299):
                tree=rf.estimators_[index];weights=effective_bootstrap_weights(tree,frame['classes'],np.ones(len(frame['classes'])),rf.max_samples);total=float(tree.tree_.weighted_n_node_samples[0]);expected=np.array([weights[frame['classes']==c].sum() for c in range(11)]);assert np.isclose(weights.sum(),total,rtol=1e-10,atol=1e-7);root=tree.tree_.value[0,0];np.testing.assert_allclose(root/root.sum(),expected/expected.sum(),rtol=1e-8,atol=1e-8);boots.append(dict(fit_id=fid,tree=index,expected_weight_total=float(weights.sum()),actual_weight_total=total,normalized_benign_mass=float(root[0]/root.sum()),explicit_sample_weight=False))
            for device in definition['excluded_devices']:
                with np.load(score_path(fid,device,'mask_n10000'),allow_pickle=False) as a:meta={k:a[k] for k in FIELDS}
                h=hh.frame(meta)
                with np.load(OUT/'references84'/fid/'hashes.npz',allow_pickle=False) as fit,np.load(OUT/'common84'/(device+'.npz'),allow_pickle=False) as common,np.load(OUT/'cohorts'/fid/device/'masks.npz',allow_pickle=False) as masks:
                    np.testing.assert_array_equal(~np.isin(h,fit['hash84']),masks['joint_effective84_unmatched']);np.testing.assert_array_equal(~np.isin(h,common['hash84']),masks['joint_effective84_common'])
                    for group in ('unmatched','common'):assert np.all(~masks['joint_effective84_'+group]|masks['joint_effective85_'+group]) and np.all(~masks['joint_effective84_'+group]|masks['joint_raw_'+group])
                nc+=1
            assert Path(ref['model_path']).stat().st_size==ref['model_bytes'];print(json.dumps(dict(status='model_and_cohorts_audited',fit_id=fid)),flush=True);del frame,model,old,rf,oldrf,weights,h;gc.collect()
    finally:features.close()
    assert nf==45 and nt==3000 and nc==20 and len(boots)==30 and len(row_checks)==270;write_csv(OUT/'bootstrap_weight_checks.csv',boots);write_csv(OUT/'training_row_checks.csv',row_checks);return dict(hash84_files_reproduced=nf,hash84_source_rows_reproduced=nr,trees_mask_and_root_mass_checked=nt,independent_bootstrap_products=30,fit_source_groups_checked=270,cohort_bundles_reproduced=nc)

def audit_metrics(lock):
    records=read_json(OUT/'route_metrics.json');frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'] and sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256'];prior=read_json(V16/'route_metrics.json');ranking=read_json(OUT/'ranking_metrics.json');cal=[];nclass=ntype=nauc=nprior=0
    for r in records:
        fid=r['fit_id'];held=r['evaluation_device'];family=r['family'];assert len(set(r['fit_devices']+[held,r['calibration_device']]))==5
        if family!=FAMILY:
            old=next(q for q in prior if all(q[k]==r[k] for k in ('fit_id','evaluation_device','family')));assert old['threshold']==r['threshold'] and old['calibration_groups']==r['calibration_groups'] and old['metrics']==r['metrics'] and old['joint_raw_metrics']==r['joint_raw_metrics'] and old['joint_effective_metrics']==r['old85_diagnostics'];nprior+=1
        else:
            with np.load(score_path(fid,r['calibration_device'],family),allow_pickle=False) as a:
                cuts=[]
                for b in range(5):
                    v=np.sort(a['scores'][(a['classes']==0)&(a['blocks']==b)]);n=len(v);budget=int(np.floor(.01*n+1e-12));fp=int(np.sum(v>=r['threshold']));assert n>=1000 and fp<=budget and r['calibration_groups'][b]==dict(block=b,normal_rows=n,FP=fp,FP_budget=budget);cuts.append(float(np.nextafter(v[n-budget-1],np.inf)));cal.append(dict(fit_id=fid,held=held,calibration=r['calibration_device'],block=b,normal_rows=n,FP=fp,budget=budget))
                assert max(cuts)==r['threshold']
        with np.load(score_path(fid,held,family),allow_pickle=False) as a,np.load(OUT/'cohorts'/fid/held/'masks.npz',allow_pickle=False) as masks:
            pred=a['scores']>=r['threshold'];groups=[(r['metrics']['overall'],np.ones(len(pred),bool))]
            for field,prefix in [('metrics','fixed_raw'),('joint_raw_metrics','joint_raw'),('joint_effective_metrics','joint_effective84')]:groups.extend([(r[field]['unmatched'],masks[prefix+'_unmatched']),(r[field]['common_unmatched'],masks[prefix+'_common'])])
            for metric,mask in groups:
                for idx,cls in enumerate(CLASSES):sel=mask&(a['classes']==idx);q=metric['per_class'][cls];assert q['support']==int(sel.sum()) and q['alerts']==int(np.sum(sel&pred));nclass+=1
                assert metric['FP']==metric['per_class']['benign']['alerts'] and metric['FN']==sum(q['support']-q['alerts'] for cls,q in metric['per_class'].items() if cls!='benign')
            for b in range(5):sel=(a['classes']==0)&(a['blocks']==b);q=r['metrics']['normal_blocks'][b];assert q['normal_rows']==int(sel.sum()) and q['FP']==int(np.sum(sel&pred))
            assert abs(f1_score(a['classes'],a['closed_set'],labels=np.unique(a['classes']),average='macro',zero_division=0)-r['metrics']['types']['present_class_macro_f1'])<1e-12;ntype+=1
            for q in (q for q in ranking if q['fit_id']==fid and q['evaluation_device']==held and q['calibration_device']==r['calibration_device'] and q['family']==family):
                pos=masks[q['subgroup']]&(a['classes']==CLASSES.index(q['class_id']));neg=a['classes']==0;assert int(pos.sum())==q['support']
                if pos.any():actual=roc_auc_score(np.r_[np.zeros(neg.sum()),np.ones(pos.sum())],np.r_[a['scores'][neg],a['scores'][pos]]);assert abs(actual-q['AUC'])<1e-12;nauc+=1
                else:assert q['AUC'] is None
    assert nprior==60 and len(cal)==100 and nclass==6160 and ntype==80 and select(records)==read_json(OUT/'decisions.json');write_csv(OUT/'calibration_direct_counts.csv',cal);return dict(reference_routes_fixed_raw_joint_raw_and_old85_reused_exact=nprior,calibration_blocks=100,independent_class_counts=nclass,type_F1_checks=ntype,AUC_sklearn_checks=nauc)

def audit():
    lock=verify(deep=True);checks=audit_models_and_cohorts(lock)
    for definition in lock['fitsets']:
        for device in definition['excluded_devices']:worker('audit-score',definition['fit_id'],device)
    metrics=audit_metrics(lock)
    for folder in (V20,V16,V10,ORIGINAL):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();verify(deep=True);r=dict(status='passed',new_models=10,full_score_bundles_reproduced=20,**checks,**metrics,rows_labels_order_raw_X_RF_parameters_seed_and_weights_same_as_10k=True,only_added_feature78_masked=True,shared84_novelty_checked=True,parent_dataset_cache_models_unchanged=True,current_reference_changed=False,outer_test=False,experiment_sha256=lock['sha256']);write_json(OUT/'integrity.json',r);print(json.dumps(r),flush=True)

if __name__=='__main__':audit()
