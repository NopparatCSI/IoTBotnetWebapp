import argparse,gc,json
from pathlib import Path
import numpy as np,joblib
from sklearn.metrics import f1_score,roc_auc_score
from src.common import CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from rf_masked_weights_v13.weights import effective_bootstrap_weights
from src.experiments.rf_learning_curve_v16.run import inputs,load_fit
from .common import ROOT,OUT,V16,V17,V10,ORIGINAL,FAMILY,FAMILIES,FIELDS,verify,check,control_reference,reference,score_path,verify_manifest,dataset_unchanged
from .weights import benign_weights
from .methods import select
from .run import worker

def models(lock):
    frozen=verify_record(read_json(OUT/'all_weights_frozen.json'));assert frozen['all_before_first_fit'] and frozen['experiment_sha256']==lock['sha256'];stages=verify_record(read_json(OUT/'all_models_scores_frozen.json'));assert stages['experiment_sha256']==lock['sha256'] and stages['before_candidate_cutoffs']
    for rel,h in stages['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    inv,m=inputs();features=Features();roots=[];trees=0;row_checks=[]
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];check(OUT/'weights'/fid,lock);assert sha256(OUT/'weights'/fid/'completion.json')==frozen['units'][fid];wi=read_json(OUT/'weights'/fid/'identity.json');assert sha256(wi['parent_rows_path'])==wi['parent_rows_sha256'] and sha256(V16/'samples'/fid/'completion.json')==wi['parent_sample_seal_sha256'];frame=load_fit(fid,10000,features,m,inv);w=np.load(OUT/'weights'/fid/'weights.npy',allow_pickle=False);np.testing.assert_array_equal(w,benign_weights(frame['classes']));assert array_sha(w)==wi['weights_array_sha256'] and identity_digest(frame)==wi['parent_fit_identity_sha256'] and array_sha(frame['x'])==wi['parent_raw_X_sha256']
            info={r['file_id']:r for r in inv}
            for fileid in np.unique(frame['file_id']):
                r=info[int(fileid)];assert r['device_id'] in definition['fit_devices'] and r['device_id'] not in definition['excluded_devices'];mask=frame['file_id']==fileid;assert np.all(frame['classes'][mask]==CLASSES.index(r['class_id'])) and np.all(w[mask]==(2 if r['class_id']=='benign' else 1));row_checks.append(dict(fit_id=fid,file_id=int(fileid),class_id=r['class_id'],rows=int(mask.sum()),raw_X_same_as_10k=True,sample_weight=2 if r['class_id']=='benign' else 1))
            ref=reference(fid);control=control_reference(fid,10000);assert sha256(ref['model_path'])==ref['model_sha256'] and sha256(control['model_path'])==control['model_sha256'] and ref['weights_array_sha256']==array_sha(w) and ref['all_weights_frozen_sha256']==sha256(OUT/'all_weights_frozen.json') and ref['weight_completion_sha256']==sha256(OUT/'weights'/fid/'completion.json');model=joblib.load(ref['model_path']);old=joblib.load(control['model_path']);rf=model.named_steps['rf'];oldrf=old.named_steps['rf'];assert rf.get_params()==oldrf.get_params()==ref['RF_parameters'] and model.named_steps['mask'].get_params()==old.named_steps['mask'].get_params() and rf.n_estimators==300 and rf.classes_.tolist()==list(range(11))
            for tree,oldtree in zip(rf.estimators_,oldrf.estimators_):
                assert tree.random_state==oldtree.random_state and tree.max_features_==10 and not np.isin(tree.tree_.feature,lock['mask_indices']).any();v=tree.tree_.value[0,0];np.testing.assert_allclose(v/v.sum(),np.r_[1/6,np.repeat(1/12,10)],rtol=1e-8,atol=1e-8);trees+=1
            for index in (0,149,299):
                tree=rf.estimators_[index];effective=effective_bootstrap_weights(tree,frame['classes'],w,rf.max_samples);expected=np.array([effective[frame['classes']==c].sum() for c in range(11)]);total=float(tree.tree_.weighted_n_node_samples[0]);assert np.isclose(effective.sum(),total,rtol=1e-10,atol=1e-7);root=tree.tree_.value[0,0];np.testing.assert_allclose(root/root.sum(),expected/expected.sum(),rtol=1e-8,atol=1e-8);roots.append(dict(fit_id=fid,tree_index=index,expected_total=float(effective.sum()),actual_total=total,expected_benign_fraction=float(expected[0]/expected.sum()),actual_benign_fraction=float(root[0]/root.sum())))
            assert Path(ref['model_path']).stat().st_size==ref['model_bytes'] and ref['fit_worker_peak_RSS_bytes']>0
            print(json.dumps(dict(status='model_weights_audited',fit_id=fid)),flush=True);del frame,w,model,old,rf,oldrf,effective;gc.collect()
    finally:features.close()
    assert trees==3000 and len(roots)==30 and len(row_checks)==270;write_csv(OUT/'bootstrap_weight_checks.csv',roots);write_csv(OUT/'training_row_checks.csv',row_checks)

def metric_audit(lock):
    records=read_json(OUT/'route_metrics.json');frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'] and sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256'];old_records=read_json(V16/'route_metrics.json');ranking=read_json(OUT/'ranking_metrics.json');counts=[];copied=nc=nt=na=0
    for r in records:
        fid=r['fit_id'];held=r['evaluation_device'];family=r['family'];assert len(set(r['fit_devices']+[held,r['calibration_device']]))==5
        if family!=FAMILY:
            old=next(q for q in old_records if all(q[k]==r[k] for k in ('fit_id','family','evaluation_device','calibration_device')));assert old==r;copied+=1
        else:
            with np.load(score_path(fid,r['calibration_device'],family),allow_pickle=False) as a:
                bounds=[]
                for b in range(5):
                    v=np.sort(a['scores'][(a['classes']==0)&(a['blocks']==b)]);n=len(v);budget=int(np.floor(.01*n+1e-12));fp=int(np.sum(v>=r['threshold']));assert n>=1000 and fp<=budget and r['calibration_groups'][b]==dict(block=b,normal_rows=n,FP=fp,FP_budget=budget);bounds.append(float(np.nextafter(v[n-budget-1],np.inf)));counts.append(dict(fit_id=fid,held=held,calibration=r['calibration_device'],block=b,normal_rows=n,FP=fp,budget=budget))
                assert max(bounds)==r['threshold']
        with np.load(score_path(fid,held,family),allow_pickle=False) as a,np.load(V16/'cohorts'/fid/held/'masks.npz',allow_pickle=False) as masks:
            pred=a['scores']>=r['threshold'];groups=[(r['metrics']['overall'],np.ones(len(pred),bool))]
            for field,prefix in [('metrics','fixed_raw'),('joint_raw_metrics','joint_raw'),('joint_effective_metrics','joint_effective')]:groups.extend([(r[field]['unmatched'],masks[prefix+'_unmatched']),(r[field]['common_unmatched'],masks[prefix+'_common'])])
            for metric,mask in groups:
                for index,cls in enumerate(CLASSES):
                    sel=mask&(a['classes']==index);q=metric['per_class'][cls];assert q['support']==int(sel.sum()) and q['alerts']==int(np.sum(sel&pred));nc+=1
                assert metric['FP']==metric['per_class']['benign']['alerts'] and metric['FN']==sum(q['support']-q['alerts'] for cls,q in metric['per_class'].items() if cls!='benign')
            for b in range(5):
                sel=(a['classes']==0)&(a['blocks']==b);q=r['metrics']['normal_blocks'][b];assert q['normal_rows']==int(sel.sum()) and q['FP']==int(np.sum(sel&pred))
            assert abs(f1_score(a['classes'],a['closed_set'],labels=np.unique(a['classes']),average='macro',zero_division=0)-r['metrics']['types']['present_class_macro_f1'])<1e-12;nt+=1
            for q in (q for q in ranking if q['fit_id']==fid and q['evaluation_device']==held and q['calibration_device']==r['calibration_device'] and q['family']==family):
                pos=masks[q['subgroup']]&(a['classes']==CLASSES.index(q['class_id']));neg=a['classes']==0;assert int(pos.sum())==q['support']
                if pos.any():
                    value=roc_auc_score(np.r_[np.zeros(neg.sum()),np.ones(pos.sum())],np.r_[a['scores'][neg],a['scores'][pos]]);assert abs(value-q['auc'])<1e-12;na+=1
                else:assert q['auc'] is None
    assert copied==60 and len(counts)==100 and nt==80 and nc==6160 and select(records)==read_json(OUT/'decisions.json');write_csv(OUT/'calibration_direct_counts.csv',counts);return dict(reference_routes_reused_exact=copied,calibration_blocks=100,independent_class_counts=nc,type_F1_checks=nt,AUC_sklearn_checks=na)

def audit():
    lock=verify(deep=True);models(lock)
    for definition in lock['fitsets']:
        for device in definition['excluded_devices']:worker('audit-score',definition['fit_id'],device)
    metrics=metric_audit(lock)
    for folder in (V16,V17,V10,ORIGINAL):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();verify(deep=True);r=dict(status='passed',new_models=10,full_score_bundles_reproduced=20,trees_all_root_masses_and_masks_checked=3000,independent_bootstrap_weight_products=30,fit_source_groups_checked=270,all_10k_rows_labels_order_raw_X_unchanged=True,weights_2_for_benign_1_for_all_attacks=True,all_weights_frozen_before_first_fit=True,**metrics,dataset_and_parent_artifacts_unchanged=True,old_models_replaced=False,outer_test=False,experiment_sha256=lock['sha256']);write_json(OUT/'integrity.json',r);print(json.dumps(r),flush=True)

def finalize():
    lock=verify(deep=True);integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==3
    for name,h in visual['figures'].items():assert sha256(OUT/name)==h
    path=OUT/'REPORT_MANIFEST.json'
    if path.exists():raise FileExistsError('Completed experiment preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_benign_weight2_on_frozen_10k_rows',new_models=10,new_scores=20,old_models_replaced=False,outer_test=False,experiment_sha256=lock['sha256']));write_json(OUT/'workflow_status.json',dict(status='verified_delivery'));r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=path},integrity=integrity);r['sha256']=digest(r);write_json(path,r);verify_manifest(path);print(json.dumps(dict(status='complete_verified',sha256=r['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));a=p.parse_args();audit() if a.command=='audit' else finalize()
