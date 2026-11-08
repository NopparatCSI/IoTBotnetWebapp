import json,shutil
from pathlib import Path
import sklearn.ensemble._forest as forest
import sklearn.utils.class_weight as class_weight
import sklearn.pipeline as pipeline_module
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_learning_curve_v16.common import OUT as V16,PARENT as V10,ORIGINAL,BASE,INPUTS,JOB,key,FIELDS,verify as verify16,reference as control_reference,score_path as old_score_path
from src.diagnostics.feature_coverage_v20.main import OUT as V20,verify as verify20
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/rf_jitter_ablation_v21';SOURCE=ROOT/'src/experiments/rf_jitter_ablation_v21';PROTOCOL=ROOT/'docs/protocols/RF_JITTER_ABLATION_V21_PROTOCOL_TH.md';FAMILY='mask_jit_mean';FAMILIES=('baseline','mask_mih','mask_n10000',FAMILY)

def prepare():
    if OUT.exists():raise FileExistsError('Existing ablation preserved')
    parent=verify16(deep=True);verify20();dataset_unchanged()
    for folder in (V20,V16,V10,ORIGINAL):verify_manifest(folder/'REPORT_MANIFEST.json')
    schema=read_json(BASE/'feature_schema.json')['feature_names'];assert schema[78]=='HH_jit_L0.01_mean' and 78 not in parent['mask_indices'];indices=sorted(parent['mask_indices']+[78]);assert len(indices)==31
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_jitter_ablation_v21').glob('*.py')),PROTOCOL,V20/'REPORT_MANIFEST.json',V20/'interpretation.json',V16/'REPORT_MANIFEST.json',V16/'route_metrics.json',V16/'all_samples_frozen.json',BASE/'feature_schema.json',BASE/'implementation_lock.json',INPUTS/key(JOB)/'split_manifest.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'configs/compat/runtime_layout.json',ROOT/'docs/organization/migration_v2/DOCUMENT_LOCATIONS.json',ROOT/'src/experiments/rf_masked_weights_v13/methods.py',ROOT/'src/experiments/rf_learning_curve_v16/run.py']
    for definition in parent['fitsets']:
        fid=definition['fit_id'];files.extend([V16/'samples'/fid/'rows_10000.npz',V16/'samples'/fid/'identities.json',V16/'samples'/fid/'references.npz',V16/'samples'/fid/'completion.json',V16/'models'/fid/'10000/reference.json'])
        for device in definition['excluded_devices']:files.extend([V16/'cohorts'/fid/device/'masks.npz',V16/'cohorts'/fid/device/'identity.json',V16/'cohorts'/fid/device/'completion.json'])
    index=ROOT/'results/rf_inner_device_v4/train_device_features/index.json';files.append(index);m=read_json(INPUTS/key(JOB)/'split_manifest.json');inv={r['file_id']:r for r in read_json(BASE/'implementation_lock.json')['inventory']};cache={}
    for r in read_json(index):
        if m['devices'][inv[r['file_id']]['device_id']]!='train':continue
        folder=Path(r['folder']);files.append(folder/'source_identity.json')
        for name,h in r['files'].items():p=folder/name;assert sha256(p)==h;cache[str(p)]=h
    OUT.mkdir()
    for p in files:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    deps=[Path(module.__file__).resolve() for module in (forest,class_weight,pipeline_module)]
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],runtime=runtime_versions(),bindings={str(p):sha256(p) for p in files},cache_inputs=cache,dependencies={str(p):sha256(p) for p in deps},candidate=FAMILY,mask_indices=indices,parent_mask_indices=parent['mask_indices'],ablated_feature_index=78,ablated_feature='HH_jit_L0.01_mean',input_columns=115,active_columns=84,rows_labels_order_RF_parameters_seed_and_weights_identical_to_10k=True,extra_sample_weight=False,class_weight='balanced_subsample',new_models=10,new_scores=20,all_84dim_references_and_cohorts_frozen_before_fit=True,source_benign_only_calibration=True,preservation_against_both_2k_and_10k=True,post_hoc_development_candidate=True,outer_validation_or_test=False,dataset_modified=False,AE_modified=False,old_models_replaced=False,auto_update_reference=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=10,active_features=84)),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in {**lock['bindings'],**lock['dependencies']}.items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
        verify16(deep=True);verify20()
    return lock

def score_path(fid,device,family):return OUT/'scores'/fid/device/'scores.npz' if family==FAMILY else old_score_path(fid,device,family)
def reference(fid):return read_json(OUT/'models'/fid/'reference.json')
