from pathlib import Path
import shutil,json
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from measurements_v1.run import BASE,PREP,INPUTS
from measurements_4_6_v1.run import verify_manifest
from multidevice_batch_v1.protocol import verify as verify_batch

OUT=ROOT/'results/rf_pattern_v3'
PRIOR=ROOT/'results/threshold_transfer_v2'
JOBS=[dict(fold_id=f'fold_{fold:02d}',seed=seed) for fold in (1,4,5) for seed in (42,43,44)]
def key(j):return f"{j['fold_id']}_seed_{j['seed']}"


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing RF experiment')
    verify_batch(PREP)
    for folder in (PRIOR,ROOT/'results/multidevice_measurements_4_6_v1',ROOT/'results/multidevice_measurements_v1',ROOT/'results/multidevice_development_analysis_v1'):verify_manifest(folder/'REPORT_MANIFEST.json')
    OUT.mkdir();sources=[*sorted((ROOT/'rf_pattern_v3').glob('*.py')),*sorted((ROOT/'tests_rf_pattern_v3').glob('*.py')),ROOT/'RF_PATTERN_V3_PROTOCOL_TH.md',PRIOR/'REPORT_MANIFEST.json',PREP/'batch_lock.json']
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    base=read_json(BASE/'implementation_lock.json');supplied=read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json')
    for r in supplied:assert sha256(r['path'])==r['sha256']
    for r in base['inventory']:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']
    import sklearn.ensemble._forest as forest
    lock=dict(version='rf-pattern-v3',jobs=JOBS,bindings={str(p):sha256(p) for p in sources},runtime=runtime_versions(),sklearn_forest_source=str(Path(forest.__file__).resolve()),sklearn_forest_source_sha256=sha256(forest.__file__),
        training_authorized=True,new_models=18,weights=dict(exponent=.5,minimum=.25,maximum=4.,normalization='source-file mean one'),primary_budget=.01,calibration_policy='C4_original',test_inference=False,AE_modified=False,replace_old_models=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',jobs=9,new_models=18,sha256=lock['sha256'])),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'))
    if lock['runtime']!=runtime_versions():raise ValueError('Runtime changed')
    for p,h in lock['bindings'].items():
        if sha256(p)!=h:raise ValueError('RF experiment source changed: '+p)
    if sha256(lock['sklearn_forest_source'])!=lock['sklearn_forest_source_sha256']:raise ValueError('RF library implementation changed')
    verify_batch(PREP);return lock


def seal(folder,lock):
    record=dict(experiment_sha256=lock['sha256'],files={str(p.relative_to(folder)):sha256(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='completion.json'})
    record['sha256']=digest(record);write_json(folder/'completion.json',record)


def check(folder,lock):
    r=verify_record(read_json(folder/'completion.json'))
    if r['experiment_sha256']!=lock['sha256']:raise ValueError('Wrong experiment stage')
    for p,h in r['files'].items():
        if sha256(folder/p)!=h:raise ValueError('Sealed output changed: '+str(folder/p))
    return r


def models_frozen(lock):
    frozen=verify_record(read_json(OUT/'all_models_frozen.json'))
    if frozen['experiment_sha256']!=lock['sha256']:raise ValueError('Wrong model freeze')
    for k,h in frozen['model_stages'].items():
        folder=OUT/'models'/k
        if sha256(folder/'completion.json')!=h:raise ValueError('Model-stage seal changed')
        check(folder,lock)
    return frozen
