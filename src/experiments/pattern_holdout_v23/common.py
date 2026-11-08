"""Immutable inputs for preparation of a new development partition; no trainer."""
import json,shutil
from pathlib import Path
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_coverage10k_v22.common import OUT as V22,verify as verify22,BASE,INPUTS,JOB,key,HASH_ROOT,seal,check,verify_manifest,dataset_unchanged

OUT=ROOT/'results/pattern_holdout_v23'
SOURCE=ROOT/'src/experiments/pattern_holdout_v23'
PROTOCOL=ROOT/'docs/protocols/PATTERN_HOLDOUT_V23_PROTOCOL_TH.md'

def prepare():
    if OUT.exists():raise FileExistsError('Existing preparation preserved')
    parent=verify22(deep=True);verify_manifest(V22/'REPORT_MANIFEST.json');dataset_unchanged()
    inventory=read_json(BASE/'implementation_lock.json')['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');devices=sorted(d for d,role in m['devices'].items() if role=='train');files=sorted((r for r in inventory if r['device_id'] in devices),key=lambda r:r['file_id'])
    assert len(devices)==5 and len(files)==45 and sum(r['valid_rows'] for r in files)==3435722
    paths=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/pattern_holdout_v23').glob('*.py')),PROTOCOL,V22/'REPORT_MANIFEST.json',V22/'EVALUATION_NEXT_STEP_TH.md',V22/'readiness.json',V22/'preparation_lock.json',BASE/'implementation_lock.json',INPUTS/key(JOB)/'split_manifest.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'configs/compat/runtime_layout.json',ROOT/'docs/organization/migration_v2/DOCUMENT_LOCATIONS.json']
    # Preserve the parent-bound models, source identities and controls without loading them.
    bindings={**parent['bindings'],**{str(p):sha256(p) for p in paths}}
    cache=dict(parent['cache_inputs']);OUT.mkdir()
    for p in paths:
        if p.suffix in ('.py','.md'):
            dst=OUT/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    lock=dict(version=23,job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],files=files,devices=devices,classes=CLASSES,mask_indices=parent['mask_indices'],active_columns=85,group_space='masked85 float32 exact-input BLAKE2b-128',group_seed=[44,23,'label_membership_bitmask'],anchor_policy='highest source-file row frequency, ties by sorted global hash; union forced to FIT',benign_membership_weights=[.2,.4,.4],pure_attack_weights=[.75,0.,.25],budget_caps={'benign':13113,'attack':10000},minimum_fit_file_rows=1000,minimum_benign_rows_per_block=1000,blocks=5,target_min_rows_per_device=20,target_min_devices=2,bindings=bindings,cache_inputs=cache,runtime=runtime_versions(),parent_manifest_sha256=read_json(V22/'REPORT_MANIFEST.json')['sha256'],split_scope='original outer train5 only; development and posthoc',models_must_be_refitted_for_new_partition=True,fit_authorized=False,new_models=0,new_predictions=0,outer_validation_or_test=False,dataset_modified=False,current_reference_changed=False)
    lock['sha256']=digest(lock);write_json(OUT/'preparation_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'preparation_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    return lock

def load_npz(path):
    import numpy as np
    with np.load(path,allow_pickle=False) as a:return {k:a[k] for k in a.files}

def save_table(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for row in rows for k in row)))

def assignments(file_id):return OUT/'assignments'/f'file_{file_id:03d}'
