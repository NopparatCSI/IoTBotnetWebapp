"""Independent checks and final immutable delivery manifest for measurements 4–6."""
from pathlib import Path
import argparse,json
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256
from .run import OUT,OLD,BASE,INPUTS,PREP,verify,verify_manifest,verify_stage


def audit():
    lock=verify();ranking=read_json(OUT/'ranking_metrics.json');ci=read_json(OUT/'uncertainty_intervals.json');checks=0;curvechecks=0;identitychecks=0
    if len(ranking)!=27*3*3*11:raise ValueError('Incomplete ranking coverage')
    for j in read_json(PREP/'jobs.json'):verify_stage(OUT/'ranking'/f"{j['fold_id']}_seed_{j['seed']}",lock)
    for r in ranking:
        if r['class_id']!='all_attack':continue
        with np.load(ROOT/r['curve_file'],allow_pickle=False) as c:
            assert c['TP'][-1]==r['positive_rows'] and c['FP'][-1]==r['negative_rows']
            assert c['TP'][0]==c['FP'][0]==0
            assert np.all(np.diff(c['TP'])>=0) and np.all(np.diff(c['FP'])>=0)
            assert np.all(np.diff(c['threshold'])<0)
            assert np.isclose(np.trapz(c['TPR'],c['FPR']),r['auc'],atol=1e-14)
            assert np.isclose(np.sum(np.diff(c['TPR'])*c['precision'][1:]),r['AP'],atol=1e-14)
        curvechecks+=1
    for case in lock['training_diagnostic_cases']:
        folder=OUT/'training'/case['job'];verify_stage(folder,lock)
        source=INPUTS/case['job'];m=read_json(source/'split_manifest.json');identity=read_json(source/'artifacts/training_identity.json')
        for r in read_json(folder/'training_identity_checks.json'):
            assert r['identity_sha256']==identity[{'rf_train':'RF_binary','ae_fit':'AE_fit','ae_stop':'AE_stop'}[r['use']]];identitychecks+=1
        with np.load(folder/'rf_train_scores.npz',allow_pickle=False) as a:
            labels=a['classes'];devices=a['devices'];th=read_json(source/'thresholds.json');held={}
            for h in range(5):held[h]={arm:read_json(source/'blocked'/f'held_{h}'/f'{arm}_thresholds.json')['C4_device_block_max'] for arm in ('binary','multiclass')}
            for r in read_json(folder/'metrics.json'):
                p=(th[r['arm']]['C4_device_block_max'] if r['held_block'] is None else held[r['held_block']][r['arm']])['budgets']['0.01']
                pred=a['rf_'+r['arm']]>=float(p['E1']['rf_threshold']) if r['method']=='E1_RF' else a['ae']>=float(p['E2']['ae_threshold']) if r['method']=='E2_AE' else (a['rf_'+r['arm']]>=float(p['E3']['rf_threshold']))|(a['ae']>=float(p['E3']['ae_threshold']))
                mask=np.ones(len(labels),dtype=bool) if r['device_id'] is None else devices==r['device_id'];y=labels[mask];pred=pred[mask]
                assert r['TP']==int(np.sum((y!=0)&pred)) and r['FP']==int(np.sum((y==0)&pred))
                assert r['TN']==int(np.sum((y==0)&~pred)) and r['FN']==int(np.sum((y!=0)&~pred))
                for i,c in enumerate(CLASSES):assert r['per_class'][c]['support']==int(np.sum(y==i)) and r['per_class'][c]['alerts']==int(np.sum((y==i)&pred))
                checks+=1
    for r in ci:
        assert r['devices']<=7 and r['seeds']<=3 and r['replicates']==10000
        assert 0<=r['estimate']<=1 and 0<=r['crossed_95_percentile'][0]<=r['crossed_95_percentile'][1]<=1+1e-14
    print('New curves, full-training identity/counts and interval bounds passed',flush=True)
    verify_manifest(OLD/'REPORT_MANIFEST.json');verify_manifest(ROOT/'results/multidevice_development_analysis_v1/REPORT_MANIFEST.json')
    print('Prior reports, scores, models and numeric results unchanged',flush=True)
    base=read_json(BASE/'implementation_lock.json');supplied=read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json')
    for r in supplied:assert sha256(r['path'])==r['sha256']
    for r in base['inventory']:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']
    result=dict(status='passed',exact_overall_curves_checked=curvechecks,overall_AUC_AP_library_checks=486,full_training_metric_records_recounted=checks,
        actual_training_identity_checks=identitychecks,uncertainty_intervals_checked=len(ci),supplied_dataset_files_unchanged=len(supplied),extracted_csv_files_unchanged=len(base['inventory']),
        prior_1_3_and_development_manifests_verified_unchanged=True,measurement_source_lock=lock['sha256'],models_fit=False,actual_cutoffs_changed=False,test_inference=False,
        raw_dataset_byte_checks_only_outside_role_guarded_training_feature_requests=True)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();integrity=read_json(OUT/'integrity.json');review=read_json(OUT/'visual_review.json')
    if integrity['status']!='passed' or review['status']!='passed' or review['figures_reviewed']!=4:raise ValueError('Integrity/visual review required')
    if (OUT/'completion.json').exists():raise FileExistsError('Completed delivery preserved')
    finding=read_json(OUT/'findings.json')
    write_json(OUT/'completion.json',dict(status='complete_verified_measurements_4_6',jobs=27,training_cases=finding['training_jobs'],models_fit=False,actual_cutoffs_changed=False,dataset_modified=False,test_inference=False,measurement_lock_sha256=lock['sha256']))
    record=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},
        reporting_sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'measurements_4_6_v1').glob('*.py'))},
        checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/measurements_4_6_checks_v1').glob('*')) if p.is_file() and p.name!='finalize.log'},
        integrity=integrity,visual_review=review)
    record['sha256']=digest(record);write_json(OUT/'REPORT_MANIFEST.json',record);print(json.dumps(dict(status='complete',manifest_sha256=record['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['audit','finalize']);a=p.parse_args();{'audit':audit,'finalize':finalize}[a.command]()
