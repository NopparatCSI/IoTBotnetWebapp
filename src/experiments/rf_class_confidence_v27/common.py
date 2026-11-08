import json,shutil
from pathlib import Path
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.diagnostics.samsung_fp_v26.common import OUT as V26,verify as verify26
from src.experiments.rf_multisource_cal_v25.common import OUT as V25,V24,V23,load_npz,seal,check,verify_manifest,dataset_unchanged,cal_score,eval_score

OUT=ROOT/'results/rf_class_confidence_v27';SOURCE=ROOT/'src/experiments/rf_class_confidence_v27';PROTOCOL=ROOT/'docs/protocols/RF_CLASS_CONFIDENCE_V27_PROTOCOL_TH.md'
METHODS=('attack_sum','max_attack','benign_margin','attack_confidence')
META=('classes','devices','file_id','row_index','group_id','blocks')

def prepare():
    if OUT.exists():raise FileExistsError('Existing score comparison preserved')
    parent=verify26(deep=True);verify_manifest(V26/'REPORT_MANIFEST.json');dataset_unchanged()
    p25=read_json(V25/'experiment_lock.json');ref=p25['retained_model']
    assert sha256(ref['model_path'])==ref['model_sha256']
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_class_confidence_v27').glob('*.py')),PROTOCOL,V26/'REPORT_MANIFEST.json']
    bindings=dict(parent['bindings'])
    for rel,h in read_json(V26/'REPORT_MANIFEST.json')['files'].items():bindings[str(ROOT/rel)]=h
    bindings.update({str(p):sha256(p) for p in files});OUT.mkdir()
    for p in files:
        if p.suffix in ('.py','.md'):
            dst=OUT/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    lock=dict(version=27,job=p25['job'],routes=p25['routes'],train_devices=p25['train_devices'],source_sets=p25['source_sets'],model=ref,methods=list(METHODS),primary_method='max_attack',secondary_methods=['benign_margin','attack_confidence'],formulas=dict(attack_sum='S=1-P(benign)',max_attack='A=max_{c>0}P(c)',benign_margin='max(A-(1-S),0)',attack_confidence='A*(attack_P1-attack_P2)'),calibration_policy='block_max_4source_20blocks_1pct_integer',minimum_CAL_rows_per_block=1000,max_device_FPR=.012,max_block_FPR=.02,max_class_recall_drop=.01,max_macro_attack_recall_drop=.001,max_present_type_macro_F1_drop=.01,bootstrap_replicates=2000,bootstrap_seed='[44,24,2400,class_index]',new_models=0,new_model_predictions=0,derived_score_bundles=7,fit_authorized=False,threshold_experiment_authorized=True,raw_scores_reused=True,thresholds_derived_from_CAL_only=True,prior_EVAL_results_known=True,secondary_methods_not_selected_from_EVAL=True,auto_promote=False,current_reference_changed=False,outer_validation_or_test=False,dataset_modified=False,runtime=runtime_versions(),bindings=bindings,cache_inputs=parent['cache_inputs'],parent_manifest_sha256=read_json(V26/'REPORT_MANIFEST.json')['sha256'])
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock)
    print(json.dumps(dict(status='prepared',sha256=lock['sha256'],primary='max_attack',new_models=0)),flush=True)

def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    return lock

def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))

def original_path(role,device):
    return cal_score(device,read_json(V25/'experiment_lock.json')) if role=='CAL' else eval_score(device)

def derived_folder(role,device):return OUT/'derived_scores'/role/device
