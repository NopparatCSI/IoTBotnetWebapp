import argparse,gc,json
import numpy as np,joblib
from sklearn.metrics import f1_score,roc_auc_score
from src.common import CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_group_mask_v10.pipeline import MaskMIH
from rf_group_mask_v10.run import array_sha
from rf_masked_weights_v13.weights import effective_bootstrap_weights
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from src.experiments.rf_coverage_v15.run import Hashes
from .common import ROOT,OUT,PARENT,ORIGINAL,PRIOR,BASE,INPUTS,JOB,key,CAPS,FAMILIES,FIELDS,verify,seal,check,reference,score_path
from .run import load_fit,worker
from .sampling import nested_samples
from .methods import select

def models_and_samples(lock):
    inv=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');byid={r['file_id']:r for r in inv};di=sorted(m['devices']);features=Features();hashes=Hashes(features,m,inv);outer,outer_id=train_frame(JOB,features,inv);masker=MaskMIH(tuple(lock['mask_indices']));file_checks=[];weights=[];models=trees=0;seen={}
    frozen=verify_record(read_json(OUT/'all_samples_frozen.json'));assert frozen['all_before_first_fit'] and frozen['experiment_sha256']==lock['sha256']
    for rel,h in frozen['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];baseline=subset(outer,np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]))
            metadata=read_json(OUT/'samples'/fid/'file_rows.json');identities=read_json(OUT/'samples'/fid/'identities.json')
            with np.load(OUT/'samples'/fid/'references.npz',allow_pickle=False) as refs:
                for cap in CAPS:
                    fit=load_fit(fid,cap,features,m,inv);ident=next(r for r in identities if r['cap']==cap);assert identity_digest(fit)==ident['fit_identity_sha256'] and array_sha(fit['x'])==ident['raw_training_x_sha256']
                    if cap==2000:
                        for name in ('classes','devices','file_id','row_index','x'):np.testing.assert_array_equal(fit[name],baseline[name])
                    for r in (r for r in metadata if r['cap']==cap):
                        fileid=r['file_id'];info=byid[fileid];assert info['device_id'] in definition['fit_devices'] and info['device_id'] not in definition['excluded_devices'];s=fit['file_id']==fileid;o=baseline['file_id']==fileid;newrows=fit['row_index'][s];oldrows=baseline['row_index'][o];a=features.arrays_for(m,info['source_file'],fileid);oldat=np.searchsorted(a['rows'],oldrows);at=np.searchsorted(a['rows'],newrows)
                        assert np.array_equal(a['rows'][at],newrows) and len(np.unique(newrows))==len(newrows) and np.isin(oldrows,newrows).all()
                        assert np.all(fit['classes'][s]==CLASSES.index(info['class_id'])) and np.all(fit['devices'][s]==di.index(info['device_id']))
                        if info['class_id']=='benign':np.testing.assert_array_equal(newrows,oldrows)
                        else:
                            expected=nested_samples(len(a['rows']),oldat,[44,fileid,16])[cap];np.testing.assert_array_equal(at,expected);assert len(newrows)==min(cap,len(a['rows']))
                        token=(fileid,cap);signature=array_sha(newrows)
                        assert token not in seen or seen[token]==signature;seen[token]=signature
                        file_checks.append(dict(fit_id=fid,cap=cap,file_id=fileid,class_id=info['class_id'],old_rows=len(oldrows),selected_rows=len(newrows),added_rows=len(newrows)-len(oldrows),benign_unchanged=info['class_id']=='benign'))
                    raw=fingerprints(fit['x'],'<f4');eff=fingerprints(masker.transform(fit['x']),'<f4');rr,ee=hashes.frame(fit);np.testing.assert_array_equal(raw,rr);np.testing.assert_array_equal(eff,ee);np.testing.assert_array_equal(np.unique(raw),refs[f'c{cap}_raw']);np.testing.assert_array_equal(np.unique(eff),refs[f'c{cap}_effective'])
                    if cap>2000:
                        folder=OUT/'models'/fid/str(cap);check(folder,lock);ref=reference(fid,cap);control=reference(fid,2000);assert sha256(ref['model_path'])==ref['model_sha256'] and sha256(control['model_path'])==control['model_sha256'];model=joblib.load(ref['model_path']);old=joblib.load(control['model_path']);rf=model.named_steps['rf'];oldrf=old.named_steps['rf']
                        assert rf.get_params()==oldrf.get_params()==ref['RF_parameters'] and ref['no_extra_sample_weights'] and ref['all_samples_frozen_sha256']==sha256(OUT/'all_samples_frozen.json') and ref['sample_completion_sha256']==sha256(OUT/'samples'/fid/'completion.json')
                        assert rf.classes_.tolist()==list(range(11)) and rf.n_estimators==300 and model.named_steps['mask'].get_params()==old.named_steps['mask'].get_params()
                        for tree,oldtree in zip(rf.estimators_,oldrf.estimators_):assert tree.random_state==oldtree.random_state and tree.max_features_==10 and not np.isin(tree.tree_.feature,lock['mask_indices']).any();trees+=1
                        for index in (0,149,299):
                            expected=float(effective_bootstrap_weights(rf.estimators_[index],fit['classes'],np.ones(len(fit['classes'])),rf.max_samples).sum());actual=float(rf.estimators_[index].tree_.weighted_n_node_samples[0]);assert np.isclose(expected,actual,rtol=1e-10,atol=1e-7);weights.append(dict(fit_id=fid,cap=cap,tree_index=index,expected=expected,actual=actual))
                        assert ref['fit_worker_peak_RSS_bytes']>0 and ref['fit_seconds']>0 and ref['model_bytes']==__import__('pathlib').Path(ref['model_path']).stat().st_size
                        models+=1;del model,old,rf,oldrf
                    del fit,raw,eff,rr,ee;gc.collect()
            del baseline;gc.collect();print(json.dumps(dict(status='models_samples_audited',fit_id=fid)),flush=True)
        del outer;gc.collect()
        for definition in lock['fitsets']:
            fid=definition['fit_id']
            for device in definition['excluded_devices']:
                frame=features.full_device(JOB,device,inv);raw,eff=hashes.frame(frame);cohort=OUT/'cohorts'/fid/device
                for space in ('raw','effective'):
                    for cap in CAPS:
                        parts=[]
                        for other in lock['fitsets']:
                            if device in other['fit_devices']:continue
                            with np.load(OUT/'samples'/other['fit_id']/'references.npz',allow_pickle=False) as a:parts.append(a[f'c{cap}_{space}'])
                        with np.load(OUT/'common_references'/(device+'.npz'),allow_pickle=False) as a:np.testing.assert_array_equal(np.unique(np.concatenate(parts)),a[f'c{cap}_{space}'])
                with np.load(cohort/'masks.npz',allow_pickle=False) as masks,np.load(OUT/'samples'/fid/'references.npz',allow_pickle=False) as fit,np.load(OUT/'common_references'/(device+'.npz'),allow_pickle=False) as common:
                    for space,h in [('raw',raw),('effective',eff)]:
                        np.testing.assert_array_equal(fit['joint_'+space],fit['c10000_'+space]);np.testing.assert_array_equal(common['joint_'+space],common['c10000_'+space])
                        for name in [*(f'c{cap}' for cap in CAPS),'joint']:
                            np.testing.assert_array_equal(~np.isin(h,fit[f'{name}_{space}']),masks[f'{name}_{space}_unmatched']);np.testing.assert_array_equal(~np.isin(h,common[f'{name}_{space}']),masks[f'{name}_{space}_common'])
                    at=np.linspace(0,len(raw)-1,min(1000,len(raw)),dtype=int);np.testing.assert_array_equal(fingerprints(frame['x'][at],'<f4'),raw[at]);np.testing.assert_array_equal(fingerprints(masker.transform(frame['x'][at]),'<f4'),eff[at])
                del frame,raw,eff;gc.collect()
    finally:features.close()
    assert models==20 and trees==6000 and len(file_checks)==810 and len(weights)==60
    write_csv(OUT/'sampling_audit.csv',file_checks);write_csv(OUT/'bootstrap_weight_checks.csv',weights);write_json(OUT/'model_sample_audit.json',dict(status='passed',new_models=models,trees_checked=trees,fit_source_cap_groups=len(file_checks),bootstrap_class_weight_checks=len(weights),all_nested_selections_reproduced=True,all_benign_rows_unchanged=True,all_class_labels_and_fit_devices_verified=True,all_cohorts_independently_reproduced=True))

def metric_audit(lock):
    records=read_json(OUT/'route_metrics.json');frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'] and sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256']
    prior=read_json(PARENT/'route_metrics.json');counts=[];class_checks=type_checks=reference_checks=auc_checks=0;ranking=read_json(OUT/'ranking_metrics.json')
    for r in records:
        fid=r['fit_id'];held=r['evaluation_device'];cap=r['cap'];family=r['family'];assert len(set(r['fit_devices']+[held,r['calibration_device']]))==5
        if cap==2000:
            old=next(q for q in prior if q['arm']=='multiclass' and all(q[k]==r[k] for k in ('fit_id','family','evaluation_device','calibration_device')));assert old['metrics']==r['metrics'] and old['threshold']==r['threshold'];reference_checks+=1
        else:
            with np.load(score_path(fid,r['calibration_device'],family),allow_pickle=False) as a:
                bounds=[]
                for b in range(5):
                    values=np.sort(a['scores'][(a['classes']==0)&(a['blocks']==b)]);n=len(values);budget=int(np.floor(.01*n+1e-12));fp=int(np.sum(values>=r['threshold']));assert n>=1000 and fp<=budget and r['calibration_groups'][b]==dict(block=b,normal_rows=n,FP=fp,FP_budget=budget);bounds.append(float(np.nextafter(values[n-budget-1],np.inf)));counts.append(dict(fit_id=fid,cap=cap,held=held,calibration=r['calibration_device'],block=b,normal_rows=n,FP=fp,budget=budget))
                assert max(bounds)==r['threshold']
        with np.load(score_path(fid,held,family),allow_pickle=False) as a,np.load(OUT/'cohorts'/fid/held/'masks.npz',allow_pickle=False) as masks:
            pred=a['scores']>=r['threshold'];groups=[(r['metrics']['overall'],np.ones(len(pred),bool))]
            for field,prefix in [('metrics','fixed_raw'),('joint_raw_metrics','joint_raw'),('joint_effective_metrics','joint_effective')]:groups.extend([(r[field]['unmatched'],masks[prefix+'_unmatched']),(r[field]['common_unmatched'],masks[prefix+'_common'])])
            for metric,mask in groups:
                for index,cls in enumerate(CLASSES):
                    s=mask&(a['classes']==index);q=metric['per_class'][cls];assert q['support']==int(s.sum()) and q['alerts']==int(np.sum(s&pred));class_checks+=1
                assert metric['FP']==metric['per_class']['benign']['alerts'] and metric['FN']==sum(q['support']-q['alerts'] for cls,q in metric['per_class'].items() if cls!='benign')
            for b in range(5):
                s=(a['classes']==0)&(a['blocks']==b);q=r['metrics']['normal_blocks'][b];assert q['normal_rows']==int(s.sum()) and q['FP']==int(np.sum(s&pred))
            assert abs(f1_score(a['classes'],a['closed_set'],labels=np.unique(a['classes']),average='macro',zero_division=0)-r['metrics']['types']['present_class_macro_f1'])<1e-12;type_checks+=1
            for q in (q for q in ranking if q['fit_id']==fid and q['evaluation_device']==held and q['calibration_device']==r['calibration_device'] and q['family']==family):
                pos=masks[q['subgroup']]&(a['classes']==CLASSES.index(q['class_id']));neg=a['classes']==0;assert int(pos.sum())==q['support']
                if pos.any():
                    value=roc_auc_score(np.r_[np.zeros(neg.sum()),np.ones(pos.sum())],np.r_[a['scores'][neg],a['scores'][pos]]);assert abs(value-q['auc'])<1e-12;auc_checks+=1
                else:assert q['auc'] is None
    assert reference_checks==40 and len(counts)==200 and type_checks==80 and class_checks==6160 and select(records)==read_json(OUT/'decisions.json')
    write_csv(OUT/'calibration_direct_counts.csv',counts);return dict(reference_fixed_routes_reproduced=reference_checks,calibration_blocks=len(counts),independent_class_counts=class_checks,type_F1_checks=type_checks,AUC_sklearn_checks=auc_checks)

def audit():
    lock=verify(deep=True);models_and_samples(lock)
    for definition in lock['fitsets']:
        for cap in CAPS:
            for device in definition['excluded_devices']:worker('audit-score',definition['fit_id'],cap,device)
    metrics=metric_audit(lock)
    for folder in (PARENT,ORIGINAL,PRIOR,ROOT/'results/coverage_diagnostics_v14'):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();verify(deep=True)
    result=dict(read_json(OUT/'model_sample_audit.json'),**metrics,new_score_bundles_reproduced=40,control_score_bundles_reproduced=20,total_full_score_bundles_reproduced=60,dataset_and_parent_artifacts_unchanged=True,old_models_replaced=False,outer_test=False,experiment_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

def finalize():
    lock=verify(deep=True);integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==3
    for path,h in visual['figures'].items():assert sha256(OUT/path)==h
    manifest=OUT/'REPORT_MANIFEST.json'
    if manifest.exists():raise FileExistsError('Completed experiment preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_RF11_attack_cap_learning_curve',step2_complete=True,new_models=20,new_scores=40,control_reproduced=20,outer_test=False,old_models_replaced=False,experiment_sha256=lock['sha256']))
    write_json(OUT/'workflow_status.json',dict(status='verified_delivery',step2_complete=True))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=manifest},integrity=integrity);r['sha256']=digest(r);write_json(manifest,r);verify_manifest(manifest);print(json.dumps(dict(status='complete_verified',sha256=r['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));args=p.parse_args();audit() if args.command=='audit' else finalize()
