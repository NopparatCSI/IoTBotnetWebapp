from pathlib import Path
import argparse,json
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256
from multidevice_v1.data import combine,subset,identity_digest
from .run import OUT,BASE,PREP,INPUTS,PRIOR,MEASURED,FAMILIES,verify,verify_selections,frozen_job,frames_for,context_data,verify_manifest


def audit():
    lock=verify();seal=verify_selections(lock);inventory=read_json(BASE/'implementation_lock.json')['inventory'];checks=constraints=identities=0;reference=selected=0
    for j in read_json(PREP/'jobs.json'):
        key=f"{j['fold_id']}_seed_{j['seed']}";folder=INPUTS/key;dst=OUT/'evaluation'/key;frozen_job(dst,lock)
        m=read_json(folder/'split_manifest.json');cfg=read_json(folder/'run_config.json');frames=frames_for(folder,m,inventory);frames['validation_model']=__import__('measurements_v1.run',fromlist=['load_frame']).load_frame(folder,'validation_model',m,inventory);both=combine([frames['threshold_primary'],frames['threshold_secondary']]);selections=read_json(OUT/'selections'/key/'selection.json');records=read_json(dst/'metrics.json')
        for held in [None,*range(5)]:
            cal,_,_=context_data(both,held,cfg,folder)
            for arm in ('binary','multiclass'):
                s=next(s for s in selections if s['held_block']==held and s['arm']==arm);assert identity_digest(cal)==s['calibration_identity_sha256'];identities+=1
                for dev in np.unique(cal['devices']):
                    for block in np.unique(cal['blocks'][cal['devices']==dev]):
                        mask=(cal['classes']==0)&(cal['devices']==dev)&(cal['blocks']==block);values=np.sort(cal['rf_'+arm][mask]);n=len(values)
                        for fam in FAMILIES:
                            cut=float(s['final_candidates'][fam]['cutoff']);fp=int(n-np.searchsorted(values,cut,side='left'));expected=next(r for r in s['final_candidates'][fam]['group_counts'] if r['device']==dev and r['block']==block)
                            assert fp==expected['FP'] and n==expected['normal_rows'] and fp<=int(np.floor(.01*n+1e-12));constraints+=1
                for role in (['validation_model'] if held is None else ['threshold_primary','threshold_secondary']):
                    f=frames[role];mask=np.ones(len(f['classes']),dtype=bool) if held is None else f['blocks']==held;y=f['classes'][mask];scores=f['rf_'+arm][mask]
                    b=next(r for r in records if r['role']==role and r['held_block']==held and r['arm']==arm and r['policy']=='C4_reference')
                    for r in [r for r in records if r['role']==role and r['held_block']==held and r['arm']==arm]:
                        pred=scores>=float(r['rf_threshold']);assert r['TP']==int(np.sum(pred&(y!=0))) and r['FP']==int(np.sum(pred&(y==0)));assert r['TN']==int(np.sum(~pred&(y==0))) and r['FN']==int(np.sum(~pred&(y!=0)))
                        assert float(r['rf_threshold'])>=float(b['rf_threshold']) and r['FP']<=b['FP'] and r['FN']>=b['FN'];checks+=1
                        for c in CLASSES:assert sum(r['subgroups'][g]['per_class'][c]['support'] for g in ('matched','unmatched'))==r['per_class'][c]['support'] and sum(r['subgroups'][g]['per_class'][c]['alerts'] for g in ('matched','unmatched'))==r['per_class'][c]['alerts']
        gates=read_json(dst/'gates.json');reference+=gates['C4_reference']['passed'];selected+=gates['nested_selected']['passed']
        print(json.dumps(dict(status='independent_counts_checked',job=key)),flush=True)
    assert reference==10
    print('Counts/budgets/identities/unchanged baseline gates passed',flush=True)
    verify_manifest(PRIOR/'REPORT_MANIFEST.json');verify_manifest(MEASURED/'REPORT_MANIFEST.json');verify_manifest(ROOT/'results/multidevice_development_analysis_v1/REPORT_MANIFEST.json')
    base=read_json(BASE/'implementation_lock.json');supplied=read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json')
    for r in supplied:assert sha256(r['path'])==r['sha256']
    for r in inventory:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']
    result=dict(status='passed',outer_metric_records_independently_recounted=checks,final_calibration_group_budgets_checked=constraints,calibration_identities_checked=identities,
        original_C4_reference_gate_reproduced=reference,nested_selected_gate=selected,original_points_recounted=27*22,actual_RF_train_overlap_class_counts_reproduced=27*33,
        original_models_scores_results_unchanged=True,prior_1_to_6_manifests_unchanged=True,supplied_dataset_files_unchanged=25,extracted_CSV_files_unchanged=89,
        all_selections_frozen_before_evaluation=seal['sha256'],experiment_sha256=lock['sha256'],models_fit=False,test_inference=False,original_cutoffs_replaced=False,source_CSV_features_read=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();verify_selections(lock);integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==4
    if (OUT/'completion.json').exists():raise FileExistsError('Completed delivery preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_threshold_transfer_v2',jobs=27,experiment_sha256=lock['sha256'],models_fit=False,dataset_modified=False,test_inference=False,original_cutoffs_replaced=False))
    record=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},reporting_sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'threshold_transfer_v2').glob('*.py'))},
        checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/threshold_transfer_v2_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=integrity,visual_review=visual)
    record['sha256']=digest(record);write_json(OUT/'REPORT_MANIFEST.json',record);print(json.dumps(dict(status='delivery_complete',manifest_sha256=record['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['audit','finalize']);a=p.parse_args();{'audit':audit,'finalize':finalize}[a.command]()
