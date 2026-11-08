import json,shutil
from pathlib import Path
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_learning_curve_v16.common import OUT as V16,PARENT as V10,BASE,INPUTS,JOB,key,HASH_ROOT,FIELDS,reference as control_reference,score_path
from src.experiments.rf_jitter_ablation_v21.common import OUT as V21,verify as verify21
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/rf_coverage10k_v22';SOURCE=ROOT/'src/experiments/rf_coverage10k_v22';PROTOCOL=ROOT/'docs/protocols/RF_COVERAGE10K_V22_PROTOCOL_TH.md'

def prepare():
    if OUT.exists():raise FileExistsError('Existing preparation preserved')
    verify21(deep=True);dataset_unchanged()
    for folder in (V21,V16,V10,ROOT/'results/rf_coverage_v15'):verify_manifest(folder/'REPORT_MANIFEST.json')
    parent=read_json(V16/'experiment_lock.json');current=verify_record(read_json(ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json'));assert current['family']=='mask_mih' and current['parent_version']==10;schema=read_json(BASE/'feature_schema.json')['feature_names'];assert schema[78]=='HH_jit_L0.01_mean' and 78 not in parent['mask_indices'] and len(parent['mask_indices'])==30
    index=ROOT/'results/rf_inner_device_v4/train_device_features/index.json';m=read_json(INPUTS/key(JOB)/'split_manifest.json');inv={r['file_id']:r for r in read_json(BASE/'implementation_lock.json')['inventory']};cache={};files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_coverage10k_v22').glob('*.py')),PROTOCOL,V21/'REPORT_MANIFEST.json',V21/'INTERPRETATION_TH.md',V16/'REPORT_MANIFEST.json',V16/'experiment_lock.json',V16/'all_samples_frozen.json',V10/'experiment_lock.json',ROOT/'results/rf_coverage_v15/REPORT_MANIFEST.json',ROOT/'results/rf_coverage_v15/SUMMARY_SIMPLE_TH.md',BASE/'feature_schema.json',BASE/'implementation_lock.json',INPUTS/key(JOB)/'split_manifest.json',index,ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'src/experiments/rf_coverage_v15/sampling.py',ROOT/'configs/compat/runtime_layout.json',ROOT/'docs/organization/migration_v2/DOCUMENT_LOCATIONS.json']
    for r in read_json(index):
        if m['devices'][inv[r['file_id']]['device_id']]!='train':continue
        folder=Path(r['folder']);files.append(folder/'source_identity.json');cache[str(HASH_ROOT/f"file_{r['file_id']:03d}.npz")]=sha256(HASH_ROOT/f"file_{r['file_id']:03d}.npz")
        for name,h in r['files'].items():p=folder/name;assert sha256(p)==h;cache[str(p)]=h
    for d in parent['fitsets']:
        fid=d['fit_id'];files.extend([V16/'samples'/fid/'rows_10000.npz',V16/'samples'/fid/'identities.json',V16/'samples'/fid/'references.npz',V16/'samples'/fid/'completion.json'])
        for cap in (2000,10000):
            ref=control_reference(fid,cap);files.extend([Path(ref['model_path']),V10/'models'/fid/'multiclass_mask_mih/reference.json' if cap==2000 else V16/'models'/fid/'10000/reference.json'])
        for device in d['excluded_devices']:files.extend([score_path(fid,device,'mask_n10000'),V16/'cohorts'/fid/device/'masks.npz',V16/'cohorts'/fid/device/'identity.json'])
    OUT.mkdir()
    for p in files:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],mask_indices=parent['mask_indices'],active_columns=85,jitter_mean_index78_active=True,bindings={str(p):sha256(p) for p in files},cache_inputs=cache,runtime=runtime_versions(),targets=['gafgyt_tcp','gafgyt_udp','mirai_scan'],cap=10000,sampling_seed='[44,file_id,22]',policy='minimal replacement of redundant selected rows, one representative per missing own-fit-file masked85 pattern',preserve_old_represented_patterns=True,benign_and_other_classes_unchanged=True,labels_devices_files_slot_order_and_counts_unchanged=True,selector_receives_no_held_scores_labels_or_metrics=True,all_samples_frozen_before_held_overlap_audit=True,current_reference_family='mask_mih',new_models=0,new_predictions=0,fit_authorized=False,restore_original_model_configuration=True,outer_validation_or_test=False,dataset_modified=False,AE_modified=False,old_models_replaced=False)
    lock['retained_row_slots_unchanged']=True;lock['sha256']=digest(lock);write_json(OUT/'preparation_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=0)),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'preparation_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
        verify21(deep=True)
    return lock
