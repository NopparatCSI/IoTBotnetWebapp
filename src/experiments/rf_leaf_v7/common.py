import shutil,json
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from rf_rotation_v6.common import OUT as PARENT,BASE,INPUTS,JOB,key,verify as verify_parent
from rf_pattern_v3.common import seal,check
from measurements_4_6_v1.run import verify_manifest
from rf_multical_v5.common import dataset_unchanged
from .methods import LEAVES

OUT=ROOT/'results/rf_leaf_v7';PROTOCOL=ROOT/'RF_LEAF_V7_PROTOCOL_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing leaf experiment')
    parent=verify_parent();verify_manifest(PARENT/'REPORT_MANIFEST.json');dataset_unchanged();sources=[*sorted((ROOT/'rf_leaf_v7').glob('*.py')),*sorted((ROOT/'tests_rf_leaf_v7').glob('*.py')),PROTOCOL,PARENT/'REPORT_MANIFEST.json']
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],candidates=LEAVES,new_models=40,new_full_device_predictions=80,reused_reference_models=40,reused_reference_route_evaluations=80,total_route_evaluations=160,
        runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},parent_sha256=parent['sha256'],
        single_training_change='min_samples_leaf=5 or20 versus unweighted baseline1; weighted1 is previous context reference only',
        same_rows_features_seed_and_remaining_RF_parameters=True,source_calibration_benign_only=True,outer_test=False,AE_modified=False,old_models_replaced=False,expand_jobs=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=40,new_predictions=80,route_evaluations=160)),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'));verify_parent();assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    return lock
