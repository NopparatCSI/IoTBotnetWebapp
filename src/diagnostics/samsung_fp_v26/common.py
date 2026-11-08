import json,shutil
from pathlib import Path
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_multisource_cal_v25.common import OUT as V25,V24,V23,verify as verify25,load_npz,assignments,seal,check,verify_manifest,dataset_unchanged,cal_score,eval_score
OUT=ROOT/'results/samsung_fp_v26';SOURCE=ROOT/'src/diagnostics/samsung_fp_v26';PROTOCOL=ROOT/'docs/protocols/SAMSUNG_FP_V26_PROTOCOL_TH.md'
DEVICE='Samsung_SNH_1011_N_Webcam'

def prepare():
    if OUT.exists():raise FileExistsError('Existing diagnostic preserved')
    parent=verify25(deep=True);verify_manifest(V25/'REPORT_MANIFEST.json');dataset_unchanged()
    cut=next(r for r in read_json(V25/'cutoffs.json') if r['evaluation_device']==DEVICE and r['policy']=='block_max')
    old=next(r for r in read_json(V25/'cutoffs.json') if r['evaluation_device']==DEVICE and r['policy']=='single_source')
    schema=ROOT/'results/multidevice_preparation_v1/feature_schema.json'
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/samsung_fp_v26').glob('*.py')),PROTOCOL,schema,V25/'REPORT_MANIFEST.json',ROOT/'src/diagnostics/feature_coverage_v20/methods.py']
    bindings=dict(parent['bindings'])
    for rel,h in read_json(V25/'REPORT_MANIFEST.json')['files'].items():bindings[str(ROOT/rel)]=h
    bindings.update({str(p):sha256(p) for p in files});OUT.mkdir()
    for p in files:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(version=26,device=DEVICE,threshold=cut['threshold'],previous_threshold=old['threshold'],source_devices=cut['source_devices'],fit_devices=parent['definition']['fit_devices'],files=parent['files'],mask_indices=parent['mask_indices'],active_features=85,feature_schema=read_json(schema)['feature_names'],model=parent['retained_model'],parent_manifest_sha256=read_json(V25/'REPORT_MANIFEST.json')['sha256'],bindings=bindings,cache_inputs=parent['cache_inputs'],runtime=runtime_versions(),expected_FP_rows=397,expected_TN_rows=20400,expected_resolved_rows=322,matched_TN_seed='[44,26,block]',distance_basis='selected FIT benign empirical-midrank percentiles; 85 active columns',distance='Euclidean / sqrt85, unique exact85 patterns per reference, no distance fitting on EVAL',distance_queries='all FP397, block-matched TN397, resolved FP322; unique group query then map back to all rows',feature_comparisons=['FP_vs_TN_all','FP_vs_TN_block_matched','FP_vs_CAL_all','FP_vs_CAL_alert_tail','FP_vs_resolved_FP','FP_closed_benign_vs_TN_all','FP_closed_attack_vs_TN_all'],association_only=True,posthoc_development=True,new_models=0,new_predictions=0,new_threshold=False,fit_authorized=False,outer_validation_or_test=False,dataset_modified=False,model_modified=False,current_reference_changed=False)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    return lock

def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
