from pathlib import Path
import shutil,json
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from measurements_v1.run import BASE,INPUTS
from rf_pattern_v3.common import verify as verify_v3,check,seal
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/rf_inner_device_v4'
POOL=ROOT/'results/rf_pattern_v3'
JOBS=[dict(fold_id=f'fold_{f:02d}',seed=44) for f in (1,4,5)]
def key(j):return f"{j['fold_id']}_seed_{j['seed']}"


def split_devices(manifest,inventory,held):
    devices=sorted(d for d,r in manifest['devices'].items() if r=='train')
    if len(devices)!=5 or held not in devices:raise PermissionError('Inner roles must stay within five original training devices')
    classes={d:{r['class_id'] for r in inventory if r['device_id']==d} for d in devices};pos=devices.index(held)
    for i in range(1,5):
        cal=devices[(pos+i)%5];fit=[d for d in devices if d not in (held,cal)]
        if classes[cal]==set(CLASSES) and set.union(*(classes[d] for d in fit))==set(CLASSES):return dict(fit_devices=fit,calibration_device=cal,evaluation_device=held)
    raise ValueError('No metadata-valid inner split')


def prepare():
    if OUT.exists():raise FileExistsError('Preserve prior v4 output')
    v3=verify_v3();verify_manifest(POOL/'REPORT_MANIFEST.json');base=read_json(BASE/'implementation_lock.json');inventory=base['inventory'];splits=[]
    for j in JOBS:
        m=read_json(INPUTS/key(j)/'split_manifest.json')
        for d,r in sorted(m['devices'].items()):
            if r=='train':splits.append(dict(j,**split_devices(m,inventory,d)))
    sources=[*sorted((ROOT/'rf_inner_device_v4').glob('*.py')),*sorted((ROOT/'tests_rf_inner_device_v4').glob('*.py')),ROOT/'RF_INNER_DEVICE_V4_PROTOCOL_TH.md',POOL/'REPORT_MANIFEST.json',POOL/'experiment_lock.json']
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    for r in read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json'):assert sha256(r['path'])==r['sha256']
    for r in inventory:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']
    lock=dict(version='rf-inner-device-v4',jobs=JOBS,inner_splits=splits,new_inner_forests=60,runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},
        parent_v3_sha256=v3['sha256'],conditional_RF_configuration_history='previous VM-selected configurations frozen identically for both rules; not a fresh train-only hyperparameter search',
        selection_inputs='original training devices only',outer_test_inference=False,replace_old_models=False,AE_modified=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',jobs=3,inner_splits=15,inner_forests=60,sha256=lock['sha256'])),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'))
    if lock['runtime']!=runtime_versions():raise ValueError('Runtime changed')
    for p,h in lock['bindings'].items():
        if sha256(p)!=h:raise ValueError('Locked v4 source changed: '+p)
    if verify_v3()['sha256']!=lock['parent_v3_sha256']:raise ValueError('V3 pool changed')
    return lock
