import json
import shutil
from pathlib import Path
import sklearn.ensemble._forest as forest
import sklearn.utils.class_weight as class_weight
import sklearn.pipeline as pipeline_module
from src.common import ROOT, CLASSES, read_json, write_json, digest
from src.benchmark_protocol import sha256, verify_record, runtime_versions
from src.experiments.pattern_holdout_v23.common import (
    OUT as V23, verify as verify23, load_npz, assignments,
    seal, check, verify_manifest, dataset_unchanged,
)

OUT = ROOT / 'results/rf_group_holdout_v24'
SOURCE = ROOT / 'src/experiments/rf_group_holdout_v24'
PROTOCOL = ROOT / 'docs/protocols/RF_GROUP_HOLDOUT_V24_PROTOCOL_TH.md'
ARMS = ('uniform10k', 'coverage10k')
META = ('classes', 'devices', 'file_id', 'row_index', 'group_id', 'blocks')

def prepare():
    if OUT.exists():
        raise FileExistsError('Existing pilot preserved')
    parent = verify23(deep=True)
    verify_manifest(V23 / 'REPORT_MANIFEST.json')
    dataset_unchanged()
    assert read_json(V23 / 'readiness.json')['design_feasible']
    definition = next(r for r in parent['fitsets'] if r['fit_id'] == 'fit_07')
    routes = [r for r in parent['routes'] if r['fit_id'] == 'fit_07']
    assert len(routes) == 2 and len(definition['fit_devices']) == 3
    oldref = ROOT / 'results/rf_learning_curve_v16/models/fit_07/10000/reference.json'
    params = read_json(oldref)['RF_parameters']
    assert params['random_state'] == 44 and params['n_estimators'] == 300
    assert params['max_features'] == 'sqrt' and params['class_weight'] == 'balanced_subsample'
    paths = [*sorted(SOURCE.glob('*.py')),
             *sorted((ROOT / 'tests/experiments/rf_group_holdout_v24').glob('*.py')),
             PROTOCOL, oldref, V23 / 'REPORT_MANIFEST.json']
    bindings = dict(parent['bindings'])
    for rel, h in read_json(V23 / 'REPORT_MANIFEST.json')['files'].items():
        bindings[str(ROOT / rel)] = h
    bindings.update({str(p): sha256(p) for p in paths})
    dependencies = {str(Path(m.__file__).resolve()): sha256(m.__file__)
                    for m in (forest, class_weight, pipeline_module)}
    OUT.mkdir()
    for p in paths:
        if p.suffix in ('.py', '.md'):
            dst = OUT / 'source_snapshot' / p.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
    lock = dict(version=24, job=parent['job'], definition=definition, routes=routes,
                files=parent['files'], train_devices=parent['devices'], classes=CLASSES,
                mask_indices=parent['mask_indices'], active_columns=85,
                RF_parameters=params, arms=list(ARMS),
                bindings=bindings, cache_inputs=parent['cache_inputs'],
                dependencies=dependencies, runtime=runtime_versions(),
                parent_manifest_sha256=read_json(V23 / 'REPORT_MANIFEST.json')['sha256'],
                user_authorization='User requested the two new RF11 experiments after V23 design; pilot fit_07 as recommended',
                fit_authorized=True, planned_new_models=2, planned_score_bundles=8,
                uniform_seed='[44,file_id,24,0]', coverage_seed='[44,file_id,24,1]',
                bootstrap_seed='[44,24,2400,class_index]', bootstrap_replicates=2000,
                sampling_targets=['gafgyt_tcp', 'gafgyt_udp', 'mirai_scan'],
                calibration_budget=.01, minimum_benign_block_rows=1000,
                max_device_FPR=.012, max_block_FPR=.02,
                max_macro_attack_recall_drop=.001, max_class_recall_drop=.01,
                max_present_type_macro_F1_drop=.01, extra_sample_weight=False,
                all_samples_and_cohorts_frozen_before_first_fit=True,
                source_benign_only_calibration=True, outer_validation_or_test=False,
                dataset_modified=False, AE_modified=False, auto_update_reference=False,
                split_scope='posthoc development / frequency-anchored exact85 new-pattern stress test')
    lock['sha256'] = digest(lock)
    write_json(OUT / 'experiment_lock.json', lock)
    print(json.dumps(dict(status='prepared', sha256=lock['sha256'], models=2)), flush=True)

def verify(deep=False):
    lock = verify_record(read_json(OUT / 'experiment_lock.json'))
    assert runtime_versions() == lock['runtime']
    for p, h in {**lock['bindings'], **lock['dependencies']}.items():
        assert sha256(p) == h, p
    if deep:
        for p, h in lock['cache_inputs'].items():
            assert sha256(p) == h, p
    return lock

def save_table(name, rows):
    from src.common import write_csv
    write_json(OUT / (name + '.json'), rows)
    write_csv(OUT / (name + '.csv'), rows,
              fields=list(dict.fromkeys(k for row in rows for k in row)))

def cohort(device, role):
    return OUT / 'cohorts' / device / role

def score_folder(arm, device, role, audit=False):
    return OUT / ('score_audits' if audit else 'scores') / arm / device / role
