import shutil,json
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from rf_inner_device_v4.common import BASE,INPUTS,OUT as PARENT,verify as verify_parent,key
from rf_pattern_v3.common import seal,check
from measurements_4_6_v1.run import verify_manifest
from .methods import split

OUT=ROOT/'results/rf_multical_v5'
JOBS=[dict(fold_id=f'fold_{f:02d}',seed=s) for s in (44,42,43) for f in (1,4,5)]
PROTOCOL=ROOT/'RF_MULTICAL_V5_PROTOCOL_TH.md'


def dataset_unchanged():
    for r in read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json'):assert sha256(r['path'])==r['sha256']
    base=read_json(BASE/'implementation_lock.json')
    from pathlib import Path
    for r in base['inventory']:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing results')
    parent=verify_parent();verify_manifest(PARENT/'REPORT_MANIFEST.json');verify_manifest(ROOT/'results/threshold_transfer_diagnostics_v1/REPORT_MANIFEST.json');dataset_unchanged()
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];splits=[]
    for j in JOBS:
        m=read_json(INPUTS/key(j)/'split_manifest.json')
        for d,role in sorted(m['devices'].items()):
            if role=='train':splits.append(dict(j,**split(m,inventory,d)))
    sources=[*sorted((ROOT/'rf_multical_v5').glob('*.py')),*sorted((ROOT/'tests_rf_multical_v5').glob('*.py')),PROTOCOL,PARENT/'REPORT_MANIFEST.json',ROOT/'results/threshold_transfer_diagnostics_v1/REPORT_MANIFEST.json']
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(version='rf-multical-v5',runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},jobs=JOBS,inner_splits=splits,
        pilot_models=60,maximum_models_if_both_arms_expand=180,parent_sha256=parent['sha256'],
        calibration='same fitted RF, first calibration device only versus max over two calibration devices; five blocks per device; benign only, >=, 1% exact budget',
        historical_VM_configurations=True,original_dataset_unchanged=True,outer_test_inference=False,old_models_replaced=False,AE_modified=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],pilot_models=60,conditional_maximum=180)),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'));verify_parent()
    assert lock['runtime']==runtime_versions()
    for name,h in lock['bindings'].items():assert sha256(name)==h,name
    return lock
