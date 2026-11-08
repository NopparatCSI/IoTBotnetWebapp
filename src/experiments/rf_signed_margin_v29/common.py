import json,shutil
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.diagnostics.margin_lost_attacks_v28.common import OUT as V28,verify as verify28,V27,V25,V24,V23,load_npz,verify_manifest,dataset_unchanged
from src.experiments.rf_class_confidence_v27.common import META,derived_folder as prior_folder
OUT=ROOT/'results/rf_signed_margin_v29';SOURCE=ROOT/'src/experiments/rf_signed_margin_v29';PROTOCOL=ROOT/'docs/protocols/RF_SIGNED_MARGIN_V29_PROTOCOL_TH.md'
METHODS=('attack_sum','signed_margin')


def prepare():
    if OUT.exists():raise FileExistsError('Existing signed-margin trial preserved')
    p=verify28(deep=True);verify_manifest(V28/'REPORT_MANIFEST.json');dataset_unchanged();p27=read_json(V27/'experiment_lock.json')
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_signed_margin_v29').glob('*.py')),PROTOCOL]
    bindings=dict(p['bindings']);bindings.update({str(ROOT/rel):h for rel,h in read_json(V28/'REPORT_MANIFEST.json')['files'].items()});bindings[str(V28/'REPORT_MANIFEST.json')]=sha256(V28/'REPORT_MANIFEST.json');bindings.update({str(f):sha256(f) for f in files})
    OUT.mkdir()
    for f in files:
        q=OUT/'source_snapshot'/f.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
    lock=dict(version=29,job=p27['job'],routes=p27['routes'],train_devices=p27['train_devices'],source_sets=p27['source_sets'],model=p['model'],methods=list(METHODS),primary_method='signed_margin',formula='A-(1-S), float64 cached, no clipping or epsilon',calibration_policy='4source_20blocks_max_1pct_integer',minimum_CAL_rows_per_block=1000,score_range=[-1,1],threshold_comparator='>=',cutoff_order_statistic='nextafter(sorted(values)[n-floor(.01*n+1e-12)-1],+inf)',max_device_FPR=.012,max_block_FPR=.02,max_class_recall_drop=.01,max_macro_attack_recall_drop=.001,max_present_type_macro_F1_drop=.01,bootstrap_replicates=2000,bootstrap_seed='[44,24,2400,class_index]',new_models=0,new_model_predictions=0,derived_score_bundles=7,planned_cutoffs=4,prior_EVAL_results_known=True,posthoc_development=True,fit_authorized=False,threshold_selection_CAL_only=True,all_cutoffs_frozen_before_EVAL_metrics=True,current_reference_changed=False,outer_validation_or_test=False,dataset_modified=False,auto_promote=False,runtime=runtime_versions(),bindings=bindings,cache_inputs=p['cache_inputs'],parent_manifest_sha256=read_json(V28/'REPORT_MANIFEST.json')['sha256'])
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)


def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    assert sha256(lock['model']['model_path'])==lock['model']['model_sha256']
    return lock


def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))


def folder(role,device):return OUT/'derived_scores'/role/device
