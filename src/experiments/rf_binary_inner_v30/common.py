import json,shutil
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_signed_margin_v29.common import OUT as V29,verify as verify29,V28,V27,V25,V24,V23,load_npz,verify_manifest,dataset_unchanged
from src.experiments.rf_pattern_v3.common import seal,check
OUT=ROOT/'results/rf_binary_inner_v30';SOURCE=ROOT/'src/experiments/rf_binary_inner_v30';PROTOCOL=ROOT/'docs/protocols/RF_BINARY_INNER_V30_PROTOCOL_TH.md'
ARMS=('rf11','binary');META=('classes','devices','file_id','row_index','group_id','blocks')


def prepare():
    if OUT.exists():raise FileExistsError('Existing binary experiment preserved')
    p=verify29(deep=True);verify_manifest(V29/'REPORT_MANIFEST.json');dataset_unchanged();p25=read_json(V25/'experiment_lock.json');model=p['model'];sources=sorted(model['fit_devices'])
    folds=[dict(fold_id=f'inner_{i:02d}',fit_devices=[x for x in sources if x!=held],evaluation_devices=[held],calibration_devices=[x for x in sources if x!=held],inner=True) for i,held in enumerate(sources)]
    folds.append(dict(fold_id='confirmation',fit_devices=sources,evaluation_devices=sorted(p25['source_sets']),calibration_devices=p25['train_devices'],inner=False))
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_binary_inner_v30').glob('*.py')),PROTOCOL]
    bindings=dict(p['bindings']);bindings.update({str(ROOT/rel):h for rel,h in read_json(V29/'REPORT_MANIFEST.json')['files'].items()});bindings[str(V29/'REPORT_MANIFEST.json')]=sha256(V29/'REPORT_MANIFEST.json');bindings.update({str(f):sha256(f) for f in files})
    OUT.mkdir()
    for f in files:
        q=OUT/'source_snapshot'/f.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
    lock=dict(version=30,folds=folds,source_devices=sources,original_train_devices=p25['train_devices'],confirmation_source_sets=p25['source_sets'],files=p25['files'],retained_RF11=model,RF_parameters=model['RF_parameters'],mask_indices=model['mask_indices'],active_columns=85,arms=list(ARMS),sample_policy='exact V24 coverage selected slots filtered to each source device set; no resampling',binary_target='classes>0',weights='balanced_subsample recalculated on binary labels vs canonical RF11 labels; objective and class weighting both differ',extra_sample_weight=False,primary_budget=.01,minimum_CAL_block_rows=1000,max_device_FPR=.012,max_block_FPR=.02,max_class_recall_drop=.01,max_macro_attack_recall_drop=.001,max_present_type_macro_F1_drop=.01,bootstrap_replicates=2000,bootstrap_seed='[44,24,2400,class_index]',planned_inner_models=6,planned_inner_score_bundles=18,conditional_confirmation_models=1,conditional_confirmation_score_bundles=7,fit_authorized=True,all_inputs_frozen_before_first_fit=True,all_scores_frozen_before_cutoffs=True,all_cutoffs_frozen_before_metrics=True,confirmation_requires_inner_pass=True,selection_uses_source3_EVAL_only=True,prior_Danmini_Samsung_results_known=True,posthoc_development=True,current_reference_changed=False,auto_promote=False,outer_validation_or_test=False,dataset_modified=False,AE_modified=False,runtime=runtime_versions(),bindings=bindings,cache_inputs=p['cache_inputs'],parent_manifest_sha256=read_json(V29/'REPORT_MANIFEST.json')['sha256'])
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],inner_models=6)),flush=True)


def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    assert sha256(lock['retained_RF11']['model_path'])==lock['retained_RF11']['model_sha256']
    return lock


def fold(lock,name):return next(f for f in lock['folds'] if f['fold_id']==name)
def sample(name):return OUT/'samples'/name
def cohort(device,role):return OUT/'cohorts'/device/role
def modeldir(name,arm):return OUT/'models'/name/arm
def scoredir(name,arm,device,role,audit=False):return OUT/('score_audits' if audit else 'scores')/name/arm/device/role
def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
