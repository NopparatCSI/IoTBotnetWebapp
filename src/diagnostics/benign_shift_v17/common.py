import json,shutil
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_learning_curve_v16.common import OUT as PARENT,BASE,INPUTS,JOB,key,FIELDS,FAMILIES,HASH_ROOT,score_path,verify as verify16
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/benign_shift_v17';SOURCE=ROOT/'src/diagnostics/benign_shift_v17';PROTOCOL=ROOT/'docs/protocols/BENIGN_SHIFT_V17_PROTOCOL_TH.md'
PRIMARY=dict(fit_id='fit_07',calibration_device='Danmini_Doorbell',evaluation_device='Samsung_SNH_1011_N_Webcam')

def prepare():
    if OUT.exists():raise FileExistsError('Existing diagnosis preserved')
    parent=verify16(deep=True);verify_manifest(PARENT/'REPORT_MANIFEST.json');dataset_unchanged()
    base=read_json(BASE/'implementation_lock.json');m=read_json(INPUTS/key(JOB)/'split_manifest.json')
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/benign_shift_v17').glob('*.py')),PROTOCOL,PARENT/'REPORT_MANIFEST.json',PARENT/'INTERPRETATION_TH.md',PARENT/'route_metrics.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',BASE/'feature_schema.json',BASE/'implementation_lock.json',INPUTS/key(JOB)/'split_manifest.json']
    for definition in parent['fitsets']:
        fid=definition['fit_id'];sources.extend([PARENT/'samples'/fid/'completion.json',PARENT/'samples'/fid/'rows_2000.npz',PARENT/'samples'/fid/'rows_10000.npz'])
        for device in definition['excluded_devices']:
            sources.extend(score_path(fid,device,f) for f in FAMILIES.values())
    sources.extend(HASH_ROOT/f"file_{r['file_id']:03d}.npz" for r in base['inventory'] if m['devices'][r['device_id']]=='train')
    OUT.mkdir()
    for p in sources:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],primary=PRIMARY,bindings={str(p):sha256(p) for p in sources},runtime=runtime_versions(),mask_indices=parent['mask_indices'],post_hoc_development=True,route_count=20,caps=[2000,5000,10000],feature_analysis_active_only=85,examples_per_transition=12,groups=['added_FP','resolved_FP','persistent_FP','stable_TN'],selected_and_full_pool_benign_fit3_only=True,crossover_uses_only_existing_cutoff_values=True,crossover_order_averages_not_causal=True,minimum_group_for_feature_ranking=20,new_models=0,new_model_inference=False,new_deployable_threshold=False,outer_validation_or_test=False,dataset_modified=False,old_models_replaced=False)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:verify16(deep=True)
    return lock
