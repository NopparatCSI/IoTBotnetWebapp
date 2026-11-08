import argparse,json,gc
from collections import Counter
import numpy as np,joblib
from sklearn.metrics import f1_score,roc_auc_score
from src.common import CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_group_mask_v10.pipeline import MaskMIH
from rf_masked_weights_v13.weights import effective_bootstrap_weights
from rf_pattern_v3.train import score
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from .common import ROOT,OUT,PARENT,ORIGINAL,BASE,INPUTS,JOB,key,FAMILY,FIELDS,verify,check
from .run import load_fit,Hashes,make_masks,source_score,array_sha
from .sampling import replace_redundant_rows
from .methods import select


def audit():
    lock=verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256']
    assert sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256']
    samples=verify_record(read_json(OUT/'all_samples_frozen.json'));assert samples['all_frozen_before_first_fit'] and not samples['calibration_or_held_used_for_sampling']
    inv=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();hashes=Hashes(features,m,inv);outer,outer_id=train_frame(JOB,features,inv);di=sorted(m['devices']);byid={r['file_id']:r for r in inv};masker=MaskMIH(tuple(lock['mask_indices']))
    file_checks=[];roots=[];counts=[];n_models=n_scores=n_trees=n_class=n_types=n_auc=0;consistent_files={}
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];unit=OUT/'samples'/fid;check(unit,lock);assert sha256(unit/'completion.json')==samples['sample_units'][fid]
            fit=load_fit(fid,features,m,inv);baseline=subset(outer,np.isin(outer['devices'],[di.index(d) for d in definition['fit_devices']]))
            for name in ('classes','devices','file_id'):np.testing.assert_array_equal(fit[name],baseline[name])
            ident=read_json(unit/'identity.json');assert identity_digest(fit)==ident['fit_identity_sha256'] and array_sha(fit['x'])==ident['raw_training_x_sha256'] and identity_digest(baseline)==ident['control_fit_identity_sha256'] and array_sha(baseline['x'])==ident['control_raw_training_x_sha256'] and outer_id==ident['outer_identity_sha256']
            raw=fingerprints(fit['x'],'<f4');effective=fingerprints(masker.transform(fit['x']),'<f4');cached_raw,cached_eff=hashes.frame(fit);np.testing.assert_array_equal(raw,cached_raw);np.testing.assert_array_equal(effective,cached_eff)
            with np.load(unit/'references.npz',allow_pickle=False) as refs:
                np.testing.assert_array_equal(np.unique(raw),refs['candidate_raw']);np.testing.assert_array_equal(np.unique(effective),refs['candidate_effective'])
            for r in read_json(unit/'file_rows.json'):
                fileid=r['file_id'];info=byid[fileid];assert info['device_id'] in definition['fit_devices'] and info['device_id'] not in definition['excluded_devices']
                s=fit['file_id']==fileid;oldrows=baseline['row_index'][s];newrows=fit['row_index'][s];a=features.arrays_for(m,info['source_file'],fileid)
                assert len(newrows)==len(oldrows)==r['budget'] and len(np.unique(newrows))==len(newrows)
                oldat=np.searchsorted(a['rows'],oldrows);newat=np.searchsorted(a['rows'],newrows);assert np.array_equal(a['rows'][newat],newrows)
                if info['class_id'] in ('gafgyt_tcp','gafgyt_udp'):
                    h=hashes.file(fileid)['masked85'];cnt=Counter(bytes(v) for v in h);oldpatterns=set(bytes(v) for v in h[oldat]);newpatterns=set(bytes(v) for v in h[newat])
                    assert newpatterns==set(cnt) and oldpatterns<=newpatterns and len(newrows)==2000
                    added=set(map(int,newrows))-set(map(int,oldrows));removed=set(map(int,oldrows))-set(map(int,newrows));assert added==set(r['added_raw_rows']) and removed==set(r['removed_raw_rows']) and len(added)==len(removed)==len(cnt)-len(oldpatterns)
                    expected,_=replace_redundant_rows(h,oldat,[44,fileid,15],2000);np.testing.assert_array_equal(newat,expected)
                    rowtuple=tuple(map(int,newrows));assert fileid not in consistent_files or consistent_files[fileid]==rowtuple;consistent_files[fileid]=rowtuple
                else:np.testing.assert_array_equal(newrows,oldrows)
                file_checks.append(dict(fit_id=fid,file_id=fileid,class_id=info['class_id'],selected_rows=len(newrows),added=len(r['added_raw_rows']),removed=len(r['removed_raw_rows']),non_target_unchanged=info['class_id'] not in ('gafgyt_tcp','gafgyt_udp')))
            modeldir=OUT/'models'/fid;check(modeldir,lock);ref=read_json(modeldir/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256'] and sha256(ref['control_model_path'])==ref['control_model_sha256']
            assert ref['no_extra_sample_weights'] and ref['all_samples_frozen_sha256']==sha256(OUT/'all_samples_frozen.json') and ref['sample_completion_sha256']==sha256(unit/'completion.json')
            model=joblib.load(ref['model_path']);control=joblib.load(ref['control_model_path']);rf=model.named_steps['rf'];oldrf=control.named_steps['rf']
            assert rf.get_params()==oldrf.get_params()==ref['RF_parameters'] and rf.n_estimators==300 and rf.n_features_in_==115 and rf.classes_.tolist()==list(range(11))
            assert model.named_steps['mask'].get_params()==control.named_steps['mask'].get_params()
            for tree,oldtree in zip(rf.estimators_,oldrf.estimators_):
                assert tree.random_state==oldtree.random_state and tree.max_features_==10 and not np.isin(tree.tree_.feature,lock['mask_indices']).any();n_trees+=1
            for index in (0,149,299):
                tree=rf.estimators_[index];w=effective_bootstrap_weights(tree,fit['classes'],np.ones(len(fit['classes'])),rf.max_samples);expected=float(w.sum());actual=float(tree.tree_.weighted_n_node_samples[0]);assert np.isclose(expected,actual,rtol=1e-10,atol=1e-7)
                roots.append(dict(fit_id=fid,tree_index=index,expected_class_bootstrap_root_weight=expected,actual_root_weight=actual))
            n_models+=1
            for device in definition['excluded_devices']:
                folder=OUT/'scores'/fid/device;check(folder,lock);frame=features.full_device(JOB,device,inv);before=array_sha(frame['x']);values,types=score(model,frame['x'],'multiclass');recomputed_masks=make_masks(fid,device,frame,hashes)
                with np.load(folder/'scores.npz',allow_pickle=False) as a:
                    np.testing.assert_array_equal(values,a['scores']);np.testing.assert_array_equal(types['closed_set'],a['closed_set'])
                    for name in FIELDS:np.testing.assert_array_equal(frame[name],a[name])
                    for name,v in recomputed_masks.items():np.testing.assert_array_equal(v,a[name])
                    at=np.linspace(0,len(values)-1,min(1000,len(values)),dtype=int);rr,ee=hashes.frame({n:frame[n][at] for n in FIELDS});np.testing.assert_array_equal(fingerprints(frame['x'][at],'<f4'),rr);np.testing.assert_array_equal(fingerprints(masker.transform(frame['x'][at]),'<f4'),ee)
                assert array_sha(frame['x'])==before;n_scores+=1;del frame,values,types;gc.collect()
            print(json.dumps(dict(status='model_and_scores_audited',fit_id=fid)),flush=True);del fit,baseline,model,control,raw,effective,cached_raw,cached_eff;gc.collect()
        records=read_json(OUT/'route_metrics.json');prior=read_json(PARENT/'route_metrics.json');copied=0
        for r in records:
            fid=r['fit_id'];held=r['evaluation_device'];family=r['family'];assert len(set(r['fit_devices']+[held,r['calibration_device']]))==5
            if family!=FAMILY:
                old=next(q for q in prior if q['arm']=='multiclass' and all(q[k]==r[k] for k in ('fit_id','family','evaluation_device','calibration_device')));assert r['metrics']==old['metrics'] and r['threshold']==old['threshold'];copied+=1
            else:
                with np.load(source_score(fid,r['calibration_device'],family),allow_pickle=False) as a:
                    z=a['classes']==0;bound=[]
                    for b in range(5):
                        values=np.sort(a['scores'][z&(a['blocks']==b)]);n=len(values);budget=int(np.floor(.01*n+1e-12));fp=int(np.sum(values>=r['threshold']));assert n>=1000 and fp<=budget
                        bound.append(float(np.nextafter(values[n-budget-1],np.inf)));assert r['calibration_groups'][b]==dict(block=b,normal_rows=n,FP=fp,FP_budget=budget)
                        counts.append(dict(fit_id=fid,held=held,calibration=r['calibration_device'],block=b,normal_rows=n,FP=fp,budget=budget))
                    assert max(bound)==r['threshold']
            with np.load(source_score(fid,held,family),allow_pickle=False) as a,np.load(source_score(fid,held,FAMILY),allow_pickle=False) as masks:
                pred=a['scores']>=r['threshold'];groups=[(r['metrics']['overall'],np.ones(len(pred),bool))]
                for key,prefix in [('metrics','fixed_raw'),('joint_raw_metrics','joint_raw'),('joint_effective_metrics','joint_effective')]:
                    groups.extend([(r[key]['unmatched'],masks[prefix+'_unmatched']),(r[key]['common_unmatched'],masks[prefix+'_common'])])
                for metric,mask in groups:
                    for index,cls in enumerate(CLASSES):
                        s=mask&(a['classes']==index);q=metric['per_class'][cls];assert q['support']==int(s.sum()) and q['alerts']==int(np.sum(s&pred));n_class+=1
                    assert metric['FP']==metric['per_class']['benign']['alerts'] and metric['FN']==sum(q['support']-q['alerts'] for cls,q in metric['per_class'].items() if cls!='benign')
                for b in range(5):
                    s=(a['classes']==0)&(a['blocks']==b);q=r['metrics']['normal_blocks'][b];assert q['normal_rows']==int(s.sum()) and q['FP']==int(np.sum(s&pred))
                assert abs(f1_score(a['classes'],a['closed_set'],labels=np.unique(a['classes']),average='macro',zero_division=0)-r['metrics']['types']['present_class_macro_f1'])<1e-12;n_types+=1
        assert n_models==10 and n_scores==20 and n_trees==3000 and copied==40 and len(counts)==100
        assert select(records)==read_json(OUT/'decisions.json')
        for r in read_json(OUT/'ranking_metrics.json'):
            with np.load(r['score_path'],allow_pickle=False) as a,np.load(source_score(r['fit_id'],r['evaluation_device'],FAMILY),allow_pickle=False) as masks:
                pos=masks[r['subgroup']]&(a['classes']==CLASSES.index(r['class_id']));neg=a['classes']==0;assert int(pos.sum())==r['support']
                if r['support']:
                    value=roc_auc_score(np.r_[np.zeros(neg.sum()),np.ones(pos.sum())],np.r_[a['scores'][neg],a['scores'][pos]]);assert abs(value-r['auc'])<1e-12;n_auc+=1
                else:assert r['auc'] is None
        for stage in (PARENT,ORIGINAL,ROOT/'results/coverage_diagnostics_v14',ROOT/'results/rf_masked_weights_v13'):verify_manifest(stage/'REPORT_MANIFEST.json')
        dataset_unchanged();verify()
    finally:features.close()
    write_csv(OUT/'sampling_audit.csv',file_checks);write_csv(OUT/'calibration_direct_counts.csv',counts);write_csv(OUT/'bootstrap_weight_checks.csv',roots)
    result=dict(status='passed',new_models=n_models,full_score_bundles_reproduced=n_scores,trees_max_features10_no_masked_splits=n_trees,fit_source_groups_checked=len(file_checks),unique_target_file_selections_consistent_across_fitsets=len(consistent_files),bootstrap_class_weight_checks=len(roots),calibration_blocks=len(counts),independent_class_counts=n_class,type_F1_checks=n_types,AUC_sklearn_checks=n_auc,reference_fixed_routes_reproduced=copied,all_samples_frozen_before_first_fit=True,labels_order_budgets_RF_parameters_unchanged=True,sampling_fit3_only=True,dataset_and_parent_artifacts_unchanged=True,old_models_replaced=False,outer_test=False,experiment_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==3
    for name,h in visual['figures'].items():assert sha256(OUT/name)==h
    path=OUT/'REPORT_MANIFEST.json'
    if path.exists():raise FileExistsError('Completed experiment preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_RF11_training_row_coverage_trial',new_models=10,new_scores=20,step1_complete=True,step2_started=False,outer_test=False,experiment_sha256=lock['sha256']))
    write_json(OUT/'workflow_status.json',dict(status='verified_delivery',step1_complete=True,step2_started=False))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=path},integrity=integrity);r['sha256']=digest(r);write_json(path,r);verify_manifest(path);print(json.dumps(dict(status='complete_verified',sha256=r['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));a=p.parse_args();audit() if a.command=='audit' else finalize()
