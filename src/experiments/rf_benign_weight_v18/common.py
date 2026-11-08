import json,shutil
from pathlib import Path
import sklearn.ensemble._forest as forest
import sklearn.utils.class_weight as class_weight
import sklearn.pipeline as pipeline_module
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_learning_curve_v16.common import OUT as V16,PARENT as V10,ORIGINAL,BASE,INPUTS,JOB,key,FIELDS,verify as verify16,reference as control_reference,score_path as old_score_path
from src.diagnostics.benign_shift_v17.common import OUT as V17,verify as verify17
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/rf_benign_weight_v18';SOURCE=ROOT/'src/experiments/rf_benign_weight_v18';PROTOCOL=ROOT/'docs/protocols/RF_BENIGN_WEIGHT_V18_PROTOCOL_TH.md';FAMILY='mask_benign2';FAMILIES=('baseline','mask_mih','mask_n10000',FAMILY)

def prepare():
    if OUT.exists():raise FileExistsError('Existing benign-weight experiment preserved')
    parent=verify16(deep=True);verify17(deep=True);dataset_unchanged()
    for folder in (V16,V17,V10,ORIGINAL):verify_manifest(folder/'REPORT_MANIFEST.json')
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_benign_weight_v18').glob('*.py')),PROTOCOL,V17/'NEXT_EXPERIMENT_PROPOSAL_TH.md',V17/'REPORT_MANIFEST.json',V16/'REPORT_MANIFEST.json',V16/'route_metrics.json',V16/'all_samples_frozen.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'configs/compat/runtime_layout.json',ROOT/'docs/organization/migration_v2/DOCUMENT_LOCATIONS.json',ROOT/'src/experiments/rf_masked_weights_v13/weights.py',ROOT/'src/experiments/rf_masked_weights_v13/methods.py',ROOT/'src/experiments/rf_learning_curve_v16/run.py',ROOT/'src/experiments/rf_learning_curve_v16/resources.py']
    for definition in parent['fitsets']:
        fid=definition['fit_id'];sources.extend([V16/'samples'/fid/'rows_10000.npz',V16/'samples'/fid/'identities.json',V16/'samples'/fid/'completion.json',V16/'models'/fid/'10000/reference.json'])
        for device in definition['excluded_devices']:sources.extend([V16/'cohorts'/fid/device/'masks.npz',V16/'cohorts'/fid/device/'identity.json',V16/'cohorts'/fid/device/'completion.json'])
    OUT.mkdir()
    for p in sources:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    dependencies=[Path(forest.__file__).resolve(),Path(class_weight.__file__).resolve(),Path(pipeline_module.__file__).resolve()]
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],mask_indices=parent['mask_indices'],runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},dependencies={str(p):sha256(p) for p in dependencies},candidate=FAMILY,attack_cap=10000,benign_sample_weight=2.,attack_sample_weight=1.,class_weight='balanced_subsample',rows_labels_order_parameters_mask_identical_to_V16_10k=True,all_weights_frozen_before_first_fit=True,source_only_recalibration=True,preservation_against_both_current_2k_and_10k=True,new_models=10,new_scores=20,outer_validation_or_test=False,dataset_modified=False,AE_modified=False,old_models_replaced=False,auto_update_reference=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=10)),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in {**lock['bindings'],**lock['dependencies']}.items():assert sha256(p)==h,p
    if deep:verify16(deep=True);verify17()
    return lock

def score_path(fid,device,family):return OUT/'scores'/fid/device/'scores.npz' if family==FAMILY else old_score_path(fid,device,family)

def reference(fid):return read_json(OUT/'models'/fid/'reference.json')
