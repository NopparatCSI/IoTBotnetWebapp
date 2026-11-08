import json,shutil
from pathlib import Path
import sklearn.ensemble._forest as forest
import sklearn.utils.class_weight as class_weight
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_coverage_v15.common import PARENT,ORIGINAL,BASE,INPUTS,JOB,key,HASH_ROOT,verify as verify15
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from .sampling import CAPS

OUT=ROOT/'results/rf_learning_curve_v16';SOURCE=ROOT/'src/experiments/rf_learning_curve_v16'
PROTOCOL=ROOT/'docs/protocols/RF_LEARNING_CURVE_V16_PROTOCOL_TH.md'
FAMILIES={2000:'mask_mih',5000:'mask_n5000',10000:'mask_n10000'}
FIELDS=('classes','devices','file_id','row_index','blocks')
PRIOR=ROOT/'results/rf_coverage_v15'

def prepare():
    if OUT.exists():raise FileExistsError('Existing learning curve preserved')
    verify15();dataset_unchanged()
    for folder in (PARENT,ORIGINAL,PRIOR,ROOT/'results/coverage_diagnostics_v14'):verify_manifest(folder/'REPORT_MANIFEST.json')
    parent=read_json(PARENT/'experiment_lock.json');reference=verify_record(read_json(ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json'))
    assert reference['family']=='mask_mih' and reference['max_features']=='sqrt'
    inv=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json')
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_learning_curve_v16').glob('*.py')),PROTOCOL,PRIOR/'STEP2_READINESS_TH.md',PRIOR/'REPORT_MANIFEST.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'configs/compat/runtime_layout.json',ROOT/'docs/organization/migration_v2/DOCUMENT_LOCATIONS.json',ROOT/'src/experiments/rf_coverage_v15/run.py',ROOT/'src/experiments/rf_masked_weights_v13/methods.py']
    sources.extend(HASH_ROOT/f"file_{r['file_id']:03d}.npz" for r in inv if m['devices'][r['device_id']]=='train')
    OUT.mkdir()
    for p in sources:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    dependencies=[Path(forest.__file__).resolve(),Path(class_weight.__file__).resolve()]
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],caps=list(CAPS),families={str(k):v for k,v in FAMILIES.items()},runtime=runtime_versions(),mask_indices=parent['mask_indices'],bindings={str(p):sha256(p) for p in sources},dependencies={str(p):sha256(p) for p in dependencies},sampling_seed='default_rng([44,file_id,16])',only_attack_cap_changed=True,benign_rows_unchanged=True,nested_original_rows_retained=True,all_samples_and_cohorts_frozen_before_first_fit=True,new_models=20,new_score_bundles=40,reused_control_models=10,reproduced_control_performance_bundles=20,outer_test=False,dataset_modified=False,AE_modified=False,old_models_replaced=False,auto_update_reference=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=20)),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in {**lock['bindings'],**lock['dependencies']}.items():assert sha256(p)==h,p
    if deep:verify15()
    return lock

def reference(fid,cap):
    return read_json((PARENT/'models'/fid/'multiclass_mask_mih' if cap==2000 else OUT/'models'/fid/str(cap))/'reference.json')

def score_path(fid,device,family):
    if family in ('baseline','mask_mih'):return (ORIGINAL if family=='baseline' else PARENT)/'scores'/fid/('multiclass_'+family)/device/'scores.npz'
    cap=next(k for k,v in FAMILIES.items() if v==family);return OUT/'scores'/fid/str(cap)/device/'scores.npz'
