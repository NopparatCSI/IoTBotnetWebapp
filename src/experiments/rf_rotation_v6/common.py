import shutil,json
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from rf_pattern_v3.common import seal,check
from rf_inner_device_v4.common import OUT as V4,BASE,INPUTS,key,verify as verify4
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from .methods import design

OUT=ROOT/'results/rf_rotation_v6';JOB=dict(fold_id='fold_04',seed=44);PROTOCOL=ROOT/'RF_ROTATION_V6_PROTOCOL_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Preserve prior rotation pilot')
    parent=verify4();verify_manifest(V4/'REPORT_MANIFEST.json');verify_manifest(ROOT/'results/fit_device_comparison_v1/REPORT_MANIFEST.json');dataset_unchanged()
    m=read_json(INPUTS/key(JOB)/'split_manifest.json');inventory=read_json(BASE/'implementation_lock.json')['inventory'];fitsets,routes=design(m,inventory);old=[]
    for d,r in sorted(m['devices'].items()):
        if r=='train':
            p=V4/'inner'/key(JOB)/d;old.append(dict(folder=str(p),**read_json(p/'split.json')))
    for f in fitsets:
        matches=[r for r in old if r['fit_devices']==f['fit_devices']]
        f['reused_v4_folder']=matches[0]['folder'] if matches else None
        f['reused_evaluation_device']=matches[0]['evaluation_device'] if matches else None
    assert len(fitsets)==10 and len(routes)==20 and sum(f['reused_v4_folder'] is not None for f in fitsets)==5
    for route in routes:route['legacy_v4_direction']=any(r['evaluation_device']==route['evaluation_device'] and r['calibration_device']==route['calibration_device'] for r in old)
    sources=[*sorted((ROOT/'rf_rotation_v6').glob('*.py')),*sorted((ROOT/'tests_rf_rotation_v6').glob('*.py')),PROTOCOL,V4/'REPORT_MANIFEST.json',ROOT/'results/fit_device_comparison_v1/REPORT_MANIFEST.json']
    OUT.mkdir()
    for p in sources:
        dst=OUT/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    lock=dict(job=JOB,fitsets=fitsets,routes=routes,new_forests=20,reused_forests=20,unique_models=40,route_evaluations=80,new_full_device_score_bundles=60,reused_full_device_score_bundles=20,
        runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},parent_v4_sha256=parent['sha256'],
        fixed_historical_VM_configurations=True,fit_device_count=3,calibration_device_count=1,evaluation_device_count=1,
        same_model_cutoff_only=True,no_raw_score_pooling=True,outer_test=False,old_models_replaced=False,step='1 design and single-fold stress pilot only')
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_forests=20,reused_forests=20,route_evaluations=80)),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert lock['runtime']==runtime_versions();verify4()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    return lock
