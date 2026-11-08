import json,shutil
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_binary_inner_v30.common import OUT as V30,V23,verify as verify30,load_npz,verify_manifest,dataset_unchanged,META,sample,scoredir
OUT=ROOT/'results/binary_new_fp_v31';SOURCE=ROOT/'src/diagnostics/binary_new_fp_v31';PROTOCOL=ROOT/'docs/protocols/BINARY_NEW_FP_V31_PROTOCOL_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Existing false-positive diagnostic preserved')
    p=verify30(deep=True);verify_manifest(V30/'REPORT_MANIFEST.json');dataset_unchanged();assert not read_json(V30/'run_complete.json')['confirmation_run']
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/binary_new_fp_v31').glob('*.py')),PROTOCOL]
    bindings=dict(p['bindings']);bindings.update({str(ROOT/rel):h for rel,h in read_json(V30/'REPORT_MANIFEST.json')['files'].items()});bindings[str(V30/'REPORT_MANIFEST.json')]=sha256(V30/'REPORT_MANIFEST.json');bindings.update({str(f):sha256(f) for f in files});OUT.mkdir()
    for f in files:
        q=OUT/'source_snapshot'/f.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
    schema=read_json(ROOT/'results/multidevice_preparation_v1/feature_schema.json')['feature_names']
    lock=dict(version=31,folds=[f for f in p['folds'] if f['inner']],files=p['files'],mask_indices=p['mask_indices'],feature_names=schema,active_columns=85,expected_new_FP={'inner_00':51,'inner_01':234,'inner_02':128},expected_resolved_FP={'inner_00':2,'inner_01':60,'inner_02':0},expected_total_new_FP=413,expected_lost_attack_rows=1,control_policy='stable TN where both arms below frozen cut; same number per EVAL rank block; RNG[44,31,fold_index,block]',distance_basis='selected source FIT benign empirical-midrank percentiles, 85 active features; Euclidean/sqrt85; one representative per reference group',reference_sets=['selected_FIT_benign','full_FIT_benign','CAL_all','CAL_binary_tail','selected_FIT_attack'],query_sets=['new_FP','TN_block_matched','resolved_FP','lost_attack'],feature_comparisons=['new_FP_vs_stable_TN','new_FP_vs_TN_block_matched','new_FP_vs_CAL_all','new_FP_vs_CAL_binary_tail','new_FP_vs_persistent_FP'],posthoc_development=True,association_only=True,new_models=0,new_model_predictions=0,new_thresholds=0,fit_authorized=False,dataset_modified=False,current_reference_changed=False,outer_validation_or_test=False,runtime=runtime_versions(),bindings=bindings,cache_inputs=p['cache_inputs'],parent_manifest_sha256=read_json(V30/'REPORT_MANIFEST.json')['sha256'])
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
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
