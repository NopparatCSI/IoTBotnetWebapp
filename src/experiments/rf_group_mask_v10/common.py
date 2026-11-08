import json,shutil
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from rf_rotation_v6.common import OUT as PARENT,BASE,INPUTS,JOB,key,verify as verify_parent
from rf_pattern_v3.common import seal,check
from measurements_4_6_v1.run import verify_manifest
from rf_multical_v5.common import dataset_unchanged
from .pipeline import indices_from_names

OUT=ROOT/'results/rf_group_mask_v10';PROTOCOL=ROOT/'RF_GROUP_MASK_V10_PROTOCOL_TH.md';V9=ROOT/'results/feature_diagnostics_v9'

def prepare():
    if OUT.exists():raise FileExistsError('Preserve prior experiment')
    parent=verify_parent()
    for p in (PARENT/'REPORT_MANIFEST.json',V9/'REPORT_MANIFEST.json',ROOT/'results/rf_leaf_v7/REPORT_MANIFEST.json',ROOT/'results/rf_inner_device_v4/REPORT_MANIFEST.json'):verify_manifest(p);print('Prior manifest verified: '+str(p),flush=True)
    dataset_unchanged();schema=read_json(BASE/'feature_schema.json');idx=indices_from_names(schema['feature_names'])
    sources=[*sorted((ROOT/'rf_group_mask_v10').glob('*.py')),*sorted((ROOT/'tests_rf_group_mask_v10').glob('*.py')),PROTOCOL,PARENT/'REPORT_MANIFEST.json',V9/'REPORT_MANIFEST.json',V9/'NEXT_EXPERIMENT_PROPOSAL_TH.md',BASE/'feature_schema.json']
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},parent_sha256=parent['sha256'],
        mask_indices=list(idx),masked_features=[schema['feature_names'][i] for i in idx],mask_value=0,new_models=20,new_score_bundles=40,reused_baseline_route_evaluations=40,total_route_evaluations=80,
        original_115_float32_overlap_cohorts_for_quality_gates=True,effective_masked_input_overlap_is_auxiliary=True,same_RF_parameters_rows_seed=True,no_extra_sample_weights=True,
        source_benign_only_calibration=True,outer_test=False,AE_modified=False,old_models_replaced=False,expand_jobs=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=20,new_score_bundles=40)),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'));verify_parent();assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    return lock
