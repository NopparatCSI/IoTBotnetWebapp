import json,shutil
from pathlib import Path
import sklearn.ensemble._forest as forest
import sklearn.utils.class_weight as class_weight_module
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from rf_group_mask_v10.common import OUT as PARENT,PARENT as ORIGINAL,BASE,INPUTS,JOB,key,verify as verify10
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/rf_masked_weights_v13';PROTOCOL=ROOT/'RF_MASKED_WEIGHTS_V13_PROTOCOL_TH.md'
V11=ROOT/'results/rf11_transfer_v11';V12=ROOT/'results/rf_max_features_v12'

def prepare():
    if OUT.exists():raise FileExistsError('Preserve prior experiment')
    parent=verify10();control=verify_record(read_json(ROOT/'CURRENT_RESEARCH_REFERENCE.json'));assert control['family']=='mask_mih' and control['max_features']=='sqrt' and not control['selected_for_deployment']
    for q in control['models']:assert sha256(q['model_path'])==q['model_sha256'] and sha256(q['reference_path'])==q['reference_sha256']
    for p in (PARENT/'REPORT_MANIFEST.json',ORIGINAL/'REPORT_MANIFEST.json',V11/'REPORT_MANIFEST.json',V12/'REPORT_MANIFEST.json',ROOT/'results/rf_inner_device_v4/REPORT_MANIFEST.json'):verify_manifest(p);print('Verified prior manifest: '+str(p),flush=True)
    dataset_unchanged();sources=[*sorted((ROOT/'rf_masked_weights_v13').glob('*.py')),*sorted((ROOT/'tests_rf_masked_weights_v13').glob('*.py')),PROTOCOL,PARENT/'REPORT_MANIFEST.json',V12/'REPORT_MANIFEST.json',ROOT/'CURRENT_RESEARCH_REFERENCE.json',ROOT/'NEXT_STEP_AFTER_V12_TH.md',ROOT/'rf_pattern_v3/methods.py']
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    deps=[Path(forest.__file__).resolve(),Path(class_weight_module.__file__).resolve()]
    lock=dict(job=JOB,arm='multiclass',fitsets=parent['fitsets'],routes=parent['routes'],runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},dependencies={str(p):sha256(p) for p in deps},
        mask_indices=parent['mask_indices'],masked_features=parent['masked_features'],candidate='mask_weighted',max_features='sqrt',weights=dict(exponent=.5,minimum=.25,maximum=4.,normalization='source-file mean one',frequency_space='effective masked float32 input',fit3_only=True),
        all_ten_weight_vectors_frozen_before_any_model_fit=True,new_models=10,new_score_bundles=20,reused_reference_route_evaluations=40,total_route_evaluations=60,
        single_training_factor='rf__sample_weight',same_RF_parameters_mask_rows_labels_schema_seed=True,original_quality_gates_unchanged=True,
        preservation_vs_current_mask=True,outer_test=False,AE_modified=False,old_models_replaced=False,expand_jobs=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=10,new_score_bundles=20)),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'));verify10();assert lock['runtime']==runtime_versions()
    for p,h in {**lock['bindings'],**lock['dependencies']}.items():assert sha256(p)==h,p
    return lock
