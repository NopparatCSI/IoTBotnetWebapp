import json,shutil
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_pattern_v3.common import seal,check
from src.experiments.rf_benign_diversity_v36.common import OUT as V36,V35,V34,V33,V30,V23,verify as verify36,load_npz,META
OUT=ROOT/'results/rf_benign_coverage_v37';SOURCE=ROOT/'src/experiments/rf_benign_coverage_v37'
PROTOCOL=ROOT/'docs/protocols/RF_BENIGN_COVERAGE_V37_PROTOCOL_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Existing FIT-only coverage experiment preserved')
    p=verify36(deep=True);m=verify_record(read_json(V36/'REPORT_MANIFEST.json'))
    for rel,h in m['files'].items():assert sha256(ROOT/rel)==h,rel
    assert read_json(V36/'integrity.json')['status']=='passed'
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_benign_coverage_v37').glob('*.py')),PROTOCOL]
    bindings=dict(p['bindings']);bindings.update({str(f):sha256(f) for f in [*sources,V36/'REPORT_MANIFEST.json',V36/'NEXT_STEP_TH.md']})
    cache=dict(p['cache_inputs']);cache.update({str(ROOT/rel):h for rel,h in m['files'].items()})
    OUT.mkdir()
    for f in sources:
        dst=OUT/'source_snapshot'/f.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
    lock=dict(version=37,folds=p['folds'],files=p['files'],original_train_devices=p['original_train_devices'],
        RF_parameters=p['RF_parameters'],mask_indices=p['mask_indices'],active_columns=85,fit_authorized=True,
        selector='per-source benign V23FIT only; row-weighted empirical-midrank85; one representative per group; center-nearest then deterministic farthest-first',
        group_representative='lowest raw row of source FIT group; group ID ascending resolves distance ties',
        source_quota='exact per-device benign slot counts from V36 (1299/1300); total5198; no redistribution',
        attack_policy='exact V36/source2 attack metadata in every slot; labels/counts/targetvector unchanged',
        ranking_prefix_reuse='independent source-only geometry; prefix for1299/1300; held source ranking never used in its fold',
        geometry_for_selector_only=True,RF_preprocessing_unchanged=True,extra_sample_weight=False,
        planned_new_models=3,planned_new_score_bundles=15,reused_score_bundles=45,expected_input_units=11,
        comparisons=['primary','anchor','practical'],primary='coverage_vs_V36_CAL4',anchor='coverage_vs_source2_CAL4',practical='coverage_vs_RF11_V30_CAL2',
        all_three_comparisons_required=True,source4_full_context_only=True,bootstrap_replicates=2000,bootstrap_seed='[44,24,2400,class_index]',
        CAL_devices=4,CAL_blocks=20,CAL_budget=.01,minimum_CAL_block_rows=1000,max_device_FPR=.012,max_block_FPR=.02,
        max_class_recall_drop=.01,max_macro_attack_recall_drop=.001,max_present_type_macro_F1_drop=.01,
        selector_excludes_CAL_EVAL_scores_labels=True,selections_frozen_before_cohort_feature_audit=True,
        all_inputs_before_fit=True,all_scores_before_cutoffs=True,all_cutoffs_before_metrics=True,
        prior_EVAL_results_known=True,posthoc_development=True,source_role_change=p['source_role_change'],
        dataset_modified=False,AE_modified=False,current_reference_changed=False,outer_validation_or_test=False,auto_promote=False,
        runtime=runtime_versions(),bindings=bindings,cache_inputs=cache)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock)
    print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=3,new_scores=15)),flush=True)


def verify(deep=False):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    return lock


def fold(lock,name):return next(s for s in lock['folds'] if s['fold_id']==name)
def sample(name):return OUT/'samples'/name
def cohort(device,role):return OUT/'cohorts'/device/role
def modeldir(name):return OUT/'models'/name/'coverage'
def scoredir(name,device,role,audit=False):return OUT/('score_audits' if audit else 'scores')/name/'coverage'/device/role
def scorepath(name,arm,device,role):
    if arm=='coverage':return scoredir(name,device,role)/'scores.npz'
    if arm=='hybrid':return V36/'scores'/name/'hybrid'/device/role/'scores.npz'
    return V34/'scores'/name/('source4' if arm=='source4_context' else 'source2')/device/role/'scores.npz'
def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
