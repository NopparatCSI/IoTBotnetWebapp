import shutil,json
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_pattern_v3.common import seal,check
from src.diagnostics.source_diversity_v35.common import OUT as V35,verify as verify35,V34,V33,V30,V23,load_npz,META

OUT=ROOT/'results/rf_benign_diversity_v36';SOURCE=ROOT/'src/experiments/rf_benign_diversity_v36'
PROTOCOL=ROOT/'docs/protocols/RF_BENIGN_DIVERSITY_V36_PROTOCOL_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Existing benign diversity experiment preserved')
    parent=verify35(deep=True);manifest=verify_record(read_json(V35/'REPORT_MANIFEST.json'))
    for rel,h in manifest['files'].items():assert sha256(ROOT/rel)==h,rel
    assert read_json(V35/'integrity.json')['status']=='passed'
    p34=read_json(V34/'experiment_lock.json')
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_benign_diversity_v36').glob('*.py')),PROTOCOL]
    bindings=dict(parent['bindings']);bindings.update({str(p):sha256(p) for p in [*sources,V35/'REPORT_MANIFEST.json',V35/'NEXT_EXPERIMENT_PROPOSAL_TH.md']})
    cache=dict(parent['cache_inputs']);cache.update({str(ROOT/rel):h for rel,h in manifest['files'].items()})
    OUT.mkdir()
    for p in sources:
        dst=OUT/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    lock=dict(version=36,folds=p34['folds'],files=p34['files'],original_train_devices=p34['original_train_devices'],
              RF_parameters=p34['RF_parameters'],mask_indices=p34['mask_indices'],active_columns=85,
              sample_policy='source2 V33 metadata, replacing only benign slots by exact source4 V33 benign slots; attack slots unchanged',
              fit_authorized=True,planned_new_models=3,planned_new_score_bundles=15,reused_score_bundles=30,
              arms=['source2','hybrid','source4_context'],expected_input_units=11,extra_sample_weight=False,
              primary_comparison='hybrid_CAL4_vs_source2_CAL4',practical_comparison='hybrid_CAL4_vs_RF11_V30_CAL2',
              context='full source4 V34; descriptive, never substituted for primary/practical controls',
              class_naming='each RF11 model own closed/candidate class head',both_comparisons_required=True,
              paired_target_slots_tree_seeds_bootstrap_required=True,bootstrap_replicates=2000,
              bootstrap_seed='[44,24,2400,class_index]',CAL_devices=4,CAL_blocks=20,CAL_budget=.01,minimum_CAL_block_rows=1000,
              max_device_FPR=.012,max_block_FPR=.02,max_class_recall_drop=.01,max_macro_attack_recall_drop=.001,max_present_type_macro_F1_drop=.01,
              all_inputs_frozen_before_fit=True,all_scores_frozen_before_cutoffs=True,all_cutoffs_frozen_before_EVAL_metrics=True,
              source_role_change=p34['source_role_change'],posthoc_development=True,prior_EVAL_results_known=True,
              current_reference_changed=False,dataset_modified=False,AE_modified=False,outer_validation_or_test=False,auto_promote=False,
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
def modeldir(name):return OUT/'models'/name/'hybrid'
def scoredir(name,device,role,audit=False):return OUT/('score_audits' if audit else 'scores')/name/'hybrid'/device/role
def scorepath(name,arm,device,role):
    if arm=='hybrid':return scoredir(name,device,role)/'scores.npz'
    return V34/'scores'/name/('source4' if arm=='source4_context' else 'source2')/device/role/'scores.npz'
def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
