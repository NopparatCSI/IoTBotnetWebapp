import json,shutil
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.diagnostics.binary_new_fp_v31.common import OUT as V31,verify as verify31,V30,V23,load_npz,verify_manifest,dataset_unchanged
from src.experiments.rf_pattern_v3.common import seal,check
OUT=ROOT/'results/rf_equal_weights_v32';SOURCE=ROOT/'src/experiments/rf_equal_weights_v32';PROTOCOL=ROOT/'docs/protocols/RF_EQUAL_WEIGHTS_V32_PROTOCOL_TH.md'
ARMS=('rf11','binary');META=('classes','devices','file_id','row_index','group_id','blocks')


def prepare():
    if OUT.exists():raise FileExistsError('Existing equal-weight experiment preserved')
    p=verify31(deep=True);verify_manifest(V31/'REPORT_MANIFEST.json');dataset_unchanged();p30=read_json(V30/'experiment_lock.json')
    import sklearn.ensemble._forest as forest
    import sklearn.pipeline as pipeline
    import sklearn.utils.class_weight as class_weight
    deps={str(m.__file__):sha256(m.__file__) for m in (forest,pipeline,class_weight)}
    params=dict(p30['RF_parameters'],class_weight=None)
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_equal_weights_v32').glob('*.py')),PROTOCOL]
    bindings=dict(p['bindings']);bindings.update({str(ROOT/rel):h for rel,h in read_json(V31/'REPORT_MANIFEST.json')['files'].items()});bindings[str(V31/'REPORT_MANIFEST.json')]=sha256(V31/'REPORT_MANIFEST.json');bindings.update({str(f):sha256(f) for f in files});bindings.update(deps);OUT.mkdir()
    for f in files:
        q=OUT/'source_snapshot'/f.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
    lock=dict(version=32,folds=p['folds'],source_devices=p30['source_devices'],RF_parameters=params,mask_indices=p['mask_indices'],active_columns=85,arms=list(ARMS),weight_formula='N/(11*N_canonical_class) from FIT only; identical float64 vector for RF11 and binary before binarize',weight_parameter='rf__sample_weight',class_weight=None,expected_global_benign_weight_fraction=1/11,fit_authorized=True,planned_new_models=6,planned_new_score_bundles=18,expected_input_units=9,sample_policy='exact V30 source2 selected slots and source3 CAL/EVAL metadata; no resampling',primary_comparison='binary_fixed_vs_RF11_fixed; naming paired fixed RF11',practical_comparison='binary_fixed_vs_RF11_V30; naming V30 RF11 for both detector arms',both_comparisons_required=True,identical_tree_seeds_and_bootstrap_draws_required=True,bootstrap_replicates=2000,bootstrap_seed='[44,24,2400,class_index]',source_CAL_devices=2,source_CAL_blocks=10,CAL_budget=.01,minimum_CAL_block_rows=1000,max_device_FPR=.012,max_block_FPR=.02,max_class_recall_drop=.01,max_macro_attack_recall_drop=.001,max_present_type_macro_F1_drop=.01,old_cases_secondary_only=True,all_inputs_weights_frozen_before_first_fit=True,all_models_scores_frozen_before_cutoffs=True,all_cutoffs_frozen_before_EVAL_metrics=True,no_extra_EVAL_based_weights=True,confirmation_run=False,auto_promote=False,current_reference_changed=False,dataset_modified=False,AE_modified=False,outer_validation_or_test=False,prior_EVAL_results_known=True,posthoc_development=True,runtime=runtime_versions(),bindings=bindings,cache_inputs=p['cache_inputs'],parent_manifest_sha256=read_json(V31/'REPORT_MANIFEST.json')['sha256'])
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=6)),flush=True)


def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    return lock


def fold(lock,name):return next(f for f in lock['folds'] if f['fold_id']==name)
def sample(name):return OUT/'samples'/name
def cohort(device,role):return OUT/'cohorts'/device/role
def modeldir(name,arm):return OUT/'models'/name/arm
def scoredir(name,arm,device,role,audit=False):return OUT/('score_audits' if audit else 'scores')/name/arm/device/role
def oldscore(name,arm,device,role):return V30/'scores'/name/arm/device/role/'scores.npz'
def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
