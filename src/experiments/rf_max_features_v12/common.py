import json,shutil
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from rf_group_mask_v10.common import OUT as PARENT,PARENT as ORIGINAL,BASE,INPUTS,JOB,key,verify as verify10
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/rf_max_features_v12';PROTOCOL=ROOT/'RF_MAX_FEATURES_V12_PROTOCOL_TH.md';V11=ROOT/'results/rf11_transfer_v11'

def prepare():
    if OUT.exists():raise FileExistsError('Preserve prior experiment')
    parent=verify10()
    for p in (PARENT/'REPORT_MANIFEST.json',ORIGINAL/'REPORT_MANIFEST.json',V11/'REPORT_MANIFEST.json',ROOT/'results/rf_inner_device_v4/REPORT_MANIFEST.json'):verify_manifest(p);print('Verified prior manifest: '+str(p),flush=True)
    dataset_unchanged();sources=[*sorted((ROOT/'rf_max_features_v12').glob('*.py')),*sorted((ROOT/'tests_rf_max_features_v12').glob('*.py')),PROTOCOL,PARENT/'REPORT_MANIFEST.json',V11/'REPORT_MANIFEST.json',V11/'INTERPRETATION_TH.md']
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(job=JOB,arm='multiclass',fitsets=parent['fitsets'],routes=parent['routes'],runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},
        mask_indices=parent['mask_indices'],masked_features=parent['masked_features'],candidate='mask_mf030',max_features_before='sqrt',max_features_after=.30,
        new_models=10,new_score_bundles=20,reused_reference_route_evaluations=40,total_route_evaluations=60,
        single_RF_parameter_changed='max_features',same_mask_training_rows_labels_schema_seed=True,original_quality_gates_unchanged=True,
        additional_research_preservation_vs_current_mask=True,outer_test=False,AE_modified=False,old_models_replaced=False,expand_jobs=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=10,new_score_bundles=20)),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'));verify10();assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    return lock
