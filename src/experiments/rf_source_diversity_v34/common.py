import json
import shutil
from pathlib import Path
from src.common import ROOT, CLASSES, read_json, write_json, digest
from src.benchmark_protocol import sha256, verify_record, runtime_versions
from src.experiments.rf_pattern_v3.common import seal, check
from src.experiments.rf_source_diversity_v33.prepare import OUT as V33, V30, V23, load as load_npz

OUT = ROOT / 'results/rf_source_diversity_v34'
SOURCE = ROOT / 'src/experiments/rf_source_diversity_v34'
PROTOCOL = ROOT / 'docs/protocols/RF_SOURCE_DIVERSITY_V34_PROTOCOL_TH.md'
ARMS = ('source2', 'source4')
META = ('classes', 'devices', 'file_id', 'row_index', 'group_id', 'blocks')


def prepare():
    if OUT.exists(): raise FileExistsError('Existing source diversity experiment preserved')
    prior = verify_record(read_json(V33 / 'preparation_lock.json'))
    assert read_json(V33 / 'integrity.json')['status'] == 'passed'
    assert read_json(V33 / 'findings.json')['readiness_passed']
    assert not prior['fit_authorized']
    manifest = verify_record(read_json(V33 / 'REPORT_MANIFEST.json'))
    for rel, h in manifest['files'].items(): assert sha256(ROOT / rel) == h, rel
    for p, h in prior['bindings'].items(): assert sha256(p) == h, p
    import sklearn.ensemble._forest as forest
    import sklearn.pipeline as pipeline
    import sklearn.utils.class_weight as class_weight
    dependencies = [ROOT / name for name in (
        'src/core/common.py', 'src/core/benchmark_protocol.py', 'src/core/multiclass.py', 'src/core/overlap.py',
        'src/experiments/rf_group_mask_v10/pipeline.py', 'src/experiments/rf_group_mask_v10/run.py',
        'src/experiments/rf_inner_device_v4/data.py', 'src/experiments/rf_inner_device_v4/methods.py',
        'src/pipelines/multidevice_v1/data.py', 'src/pipelines/multidevice_v1/calibration.py',
        'src/diagnostics/measurements_v1/metrics.py', 'src/experiments/rf_learning_curve_v16/run.py',
        'src/experiments/rf_learning_curve_v16/resources.py', 'src/experiments/rf_group_holdout_v24/data.py',
        'src/experiments/rf_group_holdout_v24/metrics.py', 'src/experiments/rf_multisource_cal_v25/calibration.py',
        'src/experiments/rf_binary_inner_v30/methods.py', 'src/experiments/rf_pattern_v3/common.py',
        'src/experiments/rf_class_confidence_v27/scoring.py')]
    sources = [*sorted(SOURCE.glob('*.py')), *sorted((ROOT / 'tests/experiments/rf_source_diversity_v34').glob('*.py')), PROTOCOL]
    bindings = {str(p): sha256(p) for p in [*dependencies, *sources, V33 / 'preparation_lock.json', V33 / 'REPORT_MANIFEST.json',
                  V33 / 'all_selected_rows_frozen.json', V30 / 'inner_cutoffs.json', V30 / 'inner_route_metrics.json']}
    bindings.update({str(m.__file__): sha256(m.__file__) for m in (forest, pipeline, class_weight)})
    cache = dict(prior['bindings'])
    cache.update({str(ROOT / rel): h for rel, h in manifest['files'].items()})
    for spec in prior['folds']:
        name = spec['fold_id']; held = spec['evaluation_devices'][0]
        for d, role in [(d, 'CAL') for d in spec['calibration_devices']] + [(held, 'EVAL')]:
            path = V30 / 'scores' / name / 'rf11' / d / role / 'scores.npz'; cache[str(path)] = sha256(path)
    folds = [dict(fold_id=s['fold_id'], fit_devices=s['source4_devices'], source2_devices=s['fit_devices'],
                  calibration_devices=s['source4_devices'], evaluation_devices=s['evaluation_devices'],
                  original_calibration_devices=s['calibration_devices']) for s in prior['folds']]
    assert all(len(s['fit_devices']) == len(s['calibration_devices']) == 4 for s in folds)
    OUT.mkdir()
    for p in sources:
        dst = OUT / 'source_snapshot' / p.relative_to(ROOT); dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, dst)
    lock = dict(version=34, folds=folds, original_train_devices=prior['original_train_devices'],
                files=prior['files'], RF_parameters=prior['RF_parameters'], mask_indices=prior['mask_indices'],
                active_columns=85, arms=list(ARMS), fit_authorized=True, planned_new_models=3,
                planned_new_score_bundles=21, reused_score_bundles=9, total_compared_score_bundles=30,
                expected_input_units=14, readiness_sha256=prior['sha256'], readiness_manifest_sha256=manifest['sha256'],
                sample_policy='exact V33 source2/source4 frozen selected slots; no resampling or added weights',
                class_weight='balanced_subsample', extra_sample_weight=False,
                primary_comparison='source4_CAL4_vs_source2_CAL4', practical_comparison='source4_CAL4_vs_RF11_V30_CAL2',
                class_naming='each RF11 model supplies its own canonical closed and candidate class outputs',
                both_comparisons_required=True, identical_targets_tree_seeds_and_bootstrap_draws_required=True,
                bootstrap_replicates=2000, bootstrap_seed='[44,24,2400,class_index]',
                source_CAL_devices=4, source_CAL_blocks=20, CAL_budget=.01, minimum_CAL_block_rows=1000,
                max_device_FPR=.012, max_block_FPR=.02, max_class_recall_drop=.01,
                max_macro_attack_recall_drop=.001, max_present_type_macro_F1_drop=.01,
                all_inputs_frozen_before_first_fit=True, all_scores_frozen_before_cutoffs=True,
                all_cutoffs_frozen_before_EVAL_metrics=True, source_role_change=prior['source_role_change'],
                prior_EVAL_results_known=True, posthoc_development=True, auto_promote=False,
                current_reference_changed=False, dataset_modified=False, AE_modified=False,
                outer_validation_or_test=False, runtime=runtime_versions(), bindings=bindings, cache_inputs=cache)
    lock['sha256'] = digest(lock); write_json(OUT / 'experiment_lock.json', lock)
    print(json.dumps(dict(status='prepared', sha256=lock['sha256'], new_models=3, new_scores=21, reused_scores=9)), flush=True)


def verify(deep=False):
    lock = verify_record(read_json(OUT / 'experiment_lock.json')); assert runtime_versions() == lock['runtime']
    for p, h in lock['bindings'].items(): assert sha256(p) == h, p
    if deep:
        for p, h in lock['cache_inputs'].items(): assert sha256(p) == h, p
    return lock


def fold(lock, name): return next(s for s in lock['folds'] if s['fold_id'] == name)
def sample(name, arm): return OUT / 'samples' / name / arm
def cohort(device, role): return OUT / 'cohorts' / device / role
def modeldir(name, arm): return OUT / 'models' / name / arm
def scoredir(name, arm, device, role, audit=False): return OUT / ('score_audits' if audit else 'scores') / name / arm / device / role
def oldscore(name, device, role): return V30 / 'scores' / name / 'rf11' / device / role / 'scores.npz'
def save(name, rows):
    from src.common import write_csv
    write_json(OUT / (name + '.json'), rows)
    if rows: write_csv(OUT / (name + '.csv'), rows, fields=list(dict.fromkeys(k for row in rows for k in row)))
