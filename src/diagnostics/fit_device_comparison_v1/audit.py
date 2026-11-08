import argparse,gc,json
import joblib,numpy as np
from sklearn.metrics import roc_auc_score
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import match_rows
from multidevice_v1.data import subset,identity_digest
from rf_inner_device_v4.data import Features,train_frame
from rf_pattern_v3.common import check
from rf_inner_device_v4.common import verify as verify3
from rf_multical_v5.common import verify as verify2,dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from .common import OUT,FIT2,FIT3,BASE,INPUTS,JOBS,key,verify
from .methods import cohorts,aligned


def audit():
    lock=verify();parents={2:verify2(),3:verify3()};results=read_json(OUT/'paired_results.json');inventory=read_json(BASE/'implementation_lock.json')['inventory'];features=Features();reference_rounds=auc_checks=units=groups=class_checks=weight_checks=0
    try:
        for j in JOBS:
            k=key(j);m=read_json(INPUTS/k/'split_manifest.json');outer,outer_id=train_frame(j,features,inventory);hashes=features.hashes(m,outer,inventory)
            for held in sorted({r['evaluation_device'] for r in results if (r['fold_id'],r['seed'])==(j['fold_id'],j['seed'])}):
                root2=FIT2/'jobs'/k/held;root3=FIT3/'inner'/k/held;s2=read_json(root2/'split.json');s3=read_json(root3/'split.json')
                assert s2['outer_identity_sha256']==s3['outer_train_identity_sha256']==outer_id
                fitted={};refs={};masks={}
                for n,s in [(2,s2),(3,s3)]:
                    mask=np.isin(outer['devices'],[sorted(m['devices']).index(d) for d in s['fit_devices']]);masks[n]=mask;fitted[n]=subset(outer,mask);refs[n]=np.unique(hashes[mask]);assert identity_digest(fitted[n])==s['fit_identity_sha256'];assert set(np.unique(fitted[n]['classes']))==set(range(11))
                    assert held not in s['fit_devices'] and s3['calibration_device'] not in s['fit_devices']
                assert np.all(~masks[2]|masks[3]);share=np.isin(fitted[3]['devices'],[sorted(m['devices']).index(d) for d in s2['fit_devices']])
                for field in ('classes','devices','file_id','row_index'):np.testing.assert_array_equal(fitted[2][field],fitted[3][field][share])
                rs=[r for r in results if (r['fold_id'],r['seed'],r['evaluation_device'])==(j['fold_id'],j['seed'],held)]
                with np.load(root2/'binary_baseline/held_scores.npz',allow_pickle=False) as h:frame={name:h[name] for name in ('classes','devices','file_id','row_index','blocks')}
                assert identity_digest(frame)==s2['evaluation_identity_sha256']==s3['evaluation_identity_sha256'];expected_hash=features.hashes(m,frame,inventory);matched={n:match_rows(expected_hash,refs[n]) for n in (2,3)};fixed=cohorts(matched[2],matched[3]);reference_rounds+=1
                for r in rs:
                    unit={2:root2/(r['arm']+'_'+r['family']),3:root3/(r['arm']+'_'+r['family'])};parameters=[]
                    for n in (2,3):
                        folder=unit[n];check(folder,parents[n]);model=joblib.load(folder/'model.joblib');parameters.append(model.get_params());assert model.n_estimators==300 and model.n_features_in_==115 and model.random_state==44;del model;gc.collect();units+=1
                        srcmeta=read_json(folder/'evaluation.json');assert sha256(folder/'model.joblib')==srcmeta['model_sha256']
                        with np.load(folder/'held_scores.npz',allow_pickle=False) as h,np.load(folder/('calibration_0.npz' if n==2 else 'calibration_scores.npz'),allow_pickle=False) as cal:
                            for field in frame:np.testing.assert_array_equal(frame[field],h[field])
                            np.testing.assert_array_equal(h['matched'],matched[n]);s=h['scores' if n==2 else 'rf_score'];y=frame['classes'];normal=y==0;cs=cal['scores' if n==2 else 'rf_score'];cb=cal['blocks'];stored=r['models'][str(n)]
                            if n==2:cal_identity={name:cal[name].copy() for name in ('row_index','file_id','blocks')}
                            else:aligned(cal_identity,cal,('row_index','file_id','blocks'))
                            for policy,values,blocks in [('source_one',cs,cb),('target_benign_oracle',s[normal],frame['blocks'][normal])]:
                                cut=stored['operating_points'][policy]['threshold'];boundaries=[]
                                for block in range(5):
                                    v=np.sort(values[blocks==block]);budget=int(np.floor(.01*len(v)+1e-12));assert len(v)>=1000 and np.sum(v>=cut)<=budget;boundaries.append(float(np.nextafter(v[len(v)-budget-1],np.inf)));groups+=1
                                assert cut==max(boundaries);pred=s>=cut
                                for name,mask in fixed.items():
                                    point=stored['operating_points'][policy]['cohorts'][name]
                                    for i,c in enumerate(CLASSES):
                                        z=mask&(y==i);assert point['per_class'][c]['support']==int(z.sum()) and point['per_class'][c]['alerts']==int(np.sum(z&pred));class_checks+=1
                            # Primary common-unmatched class AUC checked independently against sklearn.
                            for idx in (4,5,10):
                                positive=fixed['common_unmatched']&(y==idx);n_positive=int(positive.sum())
                                actual=stored['rankings']['common_unmatched']['classes'][str(idx)]
                                assert actual['support']==n_positive
                                if n_positive:
                                    ys=np.r_[np.zeros(int(normal.sum()),dtype=np.uint8),np.ones(n_positive,dtype=np.uint8)];scores=np.r_[s[normal],s[positive]]
                                    assert abs(roc_auc_score(ys,scores)-actual['auc'])<1e-12;auc_checks+=1
                            actual=roc_auc_score((y!=0).astype(np.uint8),s);assert abs(actual-stored['rankings']['all']['attack_auc'])<1e-12;auc_checks+=1
                    assert parameters[0]==parameters[1]
                    if r['family']=='weighted':np.testing.assert_array_equal(np.load(unit[2]/'sample_weights.npy',allow_pickle=False),np.load(unit[3]/'sample_weights.npy',allow_pickle=False)[share]);weight_checks+=1
                print(json.dumps(dict(status='paired_round_independently_checked',job=k,held=held)),flush=True)
                del fitted,refs;gc.collect()
            del outer,hashes;gc.collect()
    finally:features.close()
    assert reference_rounds==15 and units==120
    verify_manifest(FIT2/'REPORT_MANIFEST.json');verify_manifest(FIT3/'REPORT_MANIFEST.json');dataset_unchanged()
    result=dict(status='passed',model_pairs=60,models_parameters_and_SHA_checked=units,nested_actual_fit_and_reference_rounds=reference_rounds,shared_sample_weights_equal_checks=weight_checks,
        source_and_oracle_benign_groups=groups,independent_class_count_checks=class_checks,sklearn_AUC_checks=auc_checks,old_v4_v5_results_and_models_unchanged=True,
        supplied_25_and_extracted_89_files_unchanged=True,new_fit=False,new_inference=False,outer_test=False,cutoff_or_family_selected=False,analysis_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();audit=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert audit['status']==visual['status']=='passed' and visual['figures_reviewed']==3
    for name,h in visual['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'completion.json').exists():raise FileExistsError('Completed paired analysis preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_paired_diagnostic',model_pairs=60,analysis_sha256=lock['sha256'],topic_resolved=False,new_fit=False,outer_test=False))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},
        sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'fit_device_comparison_v1').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/fit_device_comparison_v1_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=audit)
    r['sha256']=digest(r);write_json(OUT/'REPORT_MANIFEST.json',r);print(json.dumps(dict(status='verified_delivery',sha256=r['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));a=p.parse_args();audit() if a.command=='audit' else finalize()
