import argparse,gc,json
from pathlib import Path
import numpy as np,joblib
from sklearn.metrics import f1_score
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import match_rows
from multidevice_v1.data import subset,identity_digest
from measurements_v1.metrics import measured
from measurements_4_6_v1.run import verify_manifest
from rf_inner_device_v4.data import Features,train_frame
from rf_pattern_v3.methods import pattern_weights
from rf_multical_v5.common import dataset_unchanged
from .common import OUT,V4,BASE,INPUTS,JOB,key,verify,check
from .methods import select

FIELDS=('classes','devices','file_id','row_index','blocks')


def audit():
    lock=verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));assert frozen['experiment_sha256']==lock['sha256'] and sha256(OUT/'decisions.json')==frozen['decisions_sha256'] and sha256(OUT/'route_metrics.json')==frozen['route_metrics_sha256']
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];byid={r['file_id']:r for r in inventory};m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();outer,outer_id=train_frame(JOB,features,inventory);hashes=features.hashes(m,outer,inventory);records=read_json(OUT/'route_metrics.json');params=read_json(ROOT/'results/rf_pattern_v3/models'/key(JOB)/'model_selection.json')
    models=reused_models=score_units=reused_scores=weights_count=types_count=legacy=class_counts=0;calcounts=[];held_masks={}
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];metadata=read_json(OUT/'models'/fid/'fit_identity.json');mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in definition['fit_devices']]);fit=subset(outer,mask);refs=np.unique(hashes[mask]);weights,_=pattern_weights(hashes[mask],fit['file_id'])
            assert metadata['fit_identity_sha256']==identity_digest(fit) and metadata['outer_identity_sha256']==outer_id and len(definition['fit_devices'])==3
            assert len(set(definition['fit_devices']+definition['excluded_devices']))==5 and set(np.unique(fit['classes']))==set(range(11))
            assert all(m['devices'][d]=='train' for d in definition['fit_devices']+definition['excluded_devices'])
            for arm in ('binary','multiclass'):
                for family in ('baseline','weighted'):
                    root=OUT/'models'/fid/f'{arm}_{family}';check(root,lock);r=read_json(root/'reference.json');assert r['fit_identity_sha256']==metadata['fit_identity_sha256'] and sha256(r['model_path'])==r['model_sha256'];model=joblib.load(r['model_path'])
                    assert model.get_params()==params[arm]['RF_parameters'] and model.n_features_in_==115 and model.n_estimators==300 and model.random_state==44;assert model.classes_.tolist()==([0,1] if arm=='binary' else list(range(11)));del model;gc.collect();models+=1;reused_models+=int(r['reused'])
                    if family=='weighted':
                        p=Path(definition['reused_v4_folder'])/f'{arm}_{family}'/'sample_weights.npy' if r['reused'] else root/'sample_weights.npy';np.testing.assert_array_equal(np.load(p,allow_pickle=False),weights);weights_count+=1
                    for d in definition['excluded_devices']:
                        folder=OUT/'scores'/fid/f'{arm}_{family}'/d;check(folder,lock);meta=read_json(folder/'identity.json');assert meta['model_sha256']==r['model_sha256'] and meta['original_role']=='train';reused_scores+=int(meta['reused_v4_scores'])
                        with np.load(folder/'scores.npz',allow_pickle=False) as a:
                            frame={n:a[n] for n in FIELDS};assert identity_digest(frame)==meta['evaluation_identity_sha256'] and np.all(frame['devices']==sorted(m['devices']).index(d))
                            assert np.isfinite(a['scores']).all() and np.all((a['scores']>=0)&(a['scores']<=1))
                            for source_id in np.unique(frame['file_id']):
                                source=byid[int(source_id)];z=frame['file_id']==source_id;assert source['device_id']==d and np.all(frame['classes'][z]==CLASSES.index(source['class_id']));arr=features.arrays_for(m,source['source_file'],int(source_id));np.testing.assert_array_equal(frame['row_index'][z],arr['rows']);np.testing.assert_array_equal(frame['blocks'][z],np.minimum(np.arange(int(z.sum()))*5//int(z.sum()),4))
                            query=features.hashes(m,frame,inventory);np.testing.assert_array_equal(a['matched'],match_rows(query,refs));common_refs=np.unique(hashes[outer['devices']!=sorted(m['devices']).index(d)]);np.testing.assert_array_equal(a['common_unmatched'],~match_rows(query,common_refs))
                            held_masks.setdefault((d,arm,family),[]).append((~a['matched'],a['common_unmatched'].copy()))
                            if meta['reused_v4_scores']:
                                assert sha256(meta['reused_source'])==meta['reused_source_sha256']
                                with np.load(meta['reused_source'],allow_pickle=False) as old:
                                    for name in FIELDS:np.testing.assert_array_equal(a[name],old[name])
                                    np.testing.assert_array_equal(a['scores'],old['rf_score']);np.testing.assert_array_equal(a['matched'],old['matched'])
                                    if arm=='multiclass':np.testing.assert_array_equal(a['closed_set'],old['closed_set'])
                        score_units+=1
            print(json.dumps(dict(status='fitset_and_score_provenance_checked',fit_id=fid)),flush=True);del fit;gc.collect()
        for key_,masks in held_masks.items():
            assert len(masks)==4;intersection=np.logical_and.reduce([p[0] for p in masks])
            for _,common in masks:np.testing.assert_array_equal(intersection,common)
        for r in records:
            assert len(set(r['fit_devices']+[r['calibration_device'],r['evaluation_device']]))==5
            parent=OUT/'scores'/r['fit_id']/f"{r['arm']}_{r['family']}";cal=parent/r['calibration_device'];ev=parent/r['evaluation_device'];route=OUT/'routes'/r['evaluation_device']/r['calibration_device']/f"{r['arm']}_{r['family']}";check(route,lock)
            assert sha256(cal/'scores.npz')==r['calibration_score_sha256'] and sha256(ev/'scores.npz')==r['evaluation_score_sha256']
            with np.load(cal/'scores.npz',allow_pickle=False) as c,np.load(ev/'scores.npz',allow_pickle=False) as e:
                z=c['classes']==0;cut=r['threshold'];boundaries=[]
                for b in range(5):
                    v=np.sort(c['scores'][z&(c['blocks']==b)]);n=len(v);budget=int(np.floor(.01*n+1e-12));fp=int(np.sum(v>=cut));assert n>=1000 and fp<=budget
                    stored=r['calibration_groups'][b];assert stored==dict(block=b,normal_rows=n,FP=fp,FP_budget=budget);boundaries.append(float(np.nextafter(v[n-budget-1],np.inf)));calcounts.append(dict(arm=r['arm'],family=r['family'],held=r['evaluation_device'],calibration=r['calibration_device'],block=b,normal_rows=n,FP=fp,FP_budget=budget))
                assert max(boundaries)==cut;pred=e['scores']>=cut
                for subgroup,sel in [('overall',None),('unmatched',~e['matched']),('common_unmatched',e['common_unmatched'])]:
                    actual=measured(e['classes'],pred,sel)
                    for f in ('TP','FP','TN','FN','per_class'):assert actual[f]==r['metrics'][subgroup][f]
                    class_counts+=11
                for b in range(5):
                    z=(e['classes']==0)&(e['blocks']==b);point=r['metrics']['normal_blocks'][b];assert point['normal_rows']==int(z.sum()) and point['FP']==int(np.sum(z&pred))
                if r['arm']=='multiclass':
                    score=f1_score(e['classes'],e['closed_set'],labels=np.unique(e['classes']),average='macro',zero_division=0);assert abs(score-r['metrics']['types']['present_class_macro_f1'])<1e-12;types_count+=1
            if r['legacy_v4_direction']:
                old=read_json(V4/'inner'/key(JOB)/r['evaluation_device']/f"{r['arm']}_{r['family']}"/'evaluation.json');assert old['rf_threshold']==r['threshold']
                for subgroup in ('overall','unmatched'):
                    for f in ('TP','FP','TN','FN','per_class'):assert old['metrics'][subgroup][f]==r['metrics'][subgroup][f]
                legacy+=1
        decisions=read_json(OUT/'decisions.json')
        for arm in ('binary','multiclass'):assert select([r for r in records if r['arm']==arm])==decisions[arm]
        assert models==40 and reused_models==20 and score_units==80 and reused_scores==20 and legacy==20
        verify_manifest(V4/'REPORT_MANIFEST.json');verify_manifest(ROOT/'results/rf_multical_v5/REPORT_MANIFEST.json');verify_manifest(ROOT/'results/fit_device_comparison_v1/REPORT_MANIFEST.json');dataset_unchanged()
    finally:features.close()
    write_csv(OUT/'calibration_direct_counts.csv',calcounts)
    result=dict(status='passed',structural_design_passed=True,pilot_jobs=1,new_models=models-reused_models,reused_models=reused_models,new_full_device_predictions=score_units-reused_scores,reused_full_device_predictions=reused_scores,
        unique_fitsets=10,disjoint_cal_held_routes=20,route_evaluations=len(records),calibration_groups_recounted=len(calcounts),independent_class_support_alert_counts=class_counts,fit_only_weight_arrays=weights_count,
        common_mask_intersection_checks=len(held_masks),present_class_F1_checks=types_count,legacy_v4_exact_reproductions=legacy,decisions_reproduced=2,
        original_v4_v5_paired_results_and_models_unchanged=True,supplied_25_and_extracted_89_files_unchanged=True,old_models_replaced=False,AE_modified=False,outer_test=False,experiment_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert a['status']==visual['status']=='passed' and visual['figures_reviewed']==4
    for name,h in visual['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'completion.json').exists():raise FileExistsError('Completed rotation experiment preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_step1_pilot',experiment_sha256=lock['sha256'],structural_design_passed=True,topic_resolved=False,pilot_jobs=1,outer_test=False))
    write_json(OUT/'workflow_status.json',dict(status='verified_delivery',step1_design_pilot_complete=True,topic_resolved=False))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf_rotation_v6').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf_rotation_v6_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=a)
    r['sha256']=digest(r);write_json(OUT/'REPORT_MANIFEST.json',r);print(json.dumps(dict(status='delivery_verified',sha256=r['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));args=p.parse_args();audit() if args.command=='audit' else finalize()
