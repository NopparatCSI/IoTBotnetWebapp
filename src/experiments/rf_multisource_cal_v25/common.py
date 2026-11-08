import json
import shutil
from pathlib import Path
from src.common import ROOT, CLASSES, read_json, write_json, digest
from src.benchmark_protocol import sha256, verify_record, runtime_versions
from src.experiments.rf_group_holdout_v24.common import (
    OUT as V24, V23, META, verify as verify24, load_npz, assignments,
    seal, check, verify_manifest, dataset_unchanged,
)

OUT = ROOT / 'results/rf_multisource_cal_v25'
SOURCE = ROOT / 'src/experiments/rf_multisource_cal_v25'
PROTOCOL = ROOT / 'docs/protocols/RF_MULTISOURCE_CAL_V25_PROTOCOL_TH.md'
POLICIES = ('single_source', 'pooled', 'device_max', 'block_max')

def prepare():
    if OUT.exists(): raise FileExistsError('Existing calibration trial preserved')
    parent = verify24(deep=True)
    verify_manifest(V24 / 'REPORT_MANIFEST.json')
    dataset_unchanged()
    ref = read_json(V24 / 'models/coverage10k/reference.json')
    assert sha256(ref['model_path']) == ref['model_sha256']
    paths = [*sorted(SOURCE.glob('*.py')),
             *sorted((ROOT / 'tests/experiments/rf_multisource_cal_v25').glob('*.py')), PROTOCOL,
             V24 / 'REPORT_MANIFEST.json']
    bindings = dict(parent['bindings'])
    for rel, h in read_json(V24 / 'REPORT_MANIFEST.json')['files'].items(): bindings[str(ROOT / rel)] = h
    bindings.update({str(p): sha256(p) for p in paths})
    OUT.mkdir()
    for p in paths:
        if p.suffix in ('.py', '.md'):
            dst = OUT / 'source_snapshot' / p.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, dst)
    source_sets = {r['evaluation_device']: sorted(set(parent['train_devices']) - {r['evaluation_device']})
                   for r in parent['routes']}
    assert all(len(s) == 4 for s in source_sets.values())
    lock = dict(version=25, job=parent['job'], definition=parent['definition'],
                routes=parent['routes'], files=parent['files'], train_devices=parent['train_devices'],
                source_sets=source_sets, retained_model=ref, mask_indices=parent['mask_indices'],
                primary_policy='block_max', secondary_diagnostics=['pooled', 'device_max'],
                policies=list(POLICIES), calibration_budget=.01, minimum_block_rows=1000,
                max_device_FPR=.012, max_block_FPR=.02,
                max_class_recall_drop=.01, max_macro_attack_recall_drop=.001,
                max_present_type_macro_F1_drop=.01,
                bootstrap_replicates=2000, bootstrap_seed='[44,24,2400,class_index]',
                new_calibration_devices=parent['definition']['fit_devices'],
                expected_new_CAL_rows=28760, planned_new_score_bundles=3, new_models=0,
                fit_authorized=False, calibration_authorized=True,
                user_authorization='User requested keeping coverage and testing multi-source benign CAL',
                prior_EVAL_results_already_known=True,
                thresholds_frozen_before_re_evaluation=True,
                threshold_selection_uses_CAL_only=True, secondary_policies_not_selected_from_EVAL=True,
                runtime=runtime_versions(), bindings=bindings, cache_inputs=parent['cache_inputs'],
                dependencies=parent['dependencies'],
                parent_manifest_sha256=read_json(V24 / 'REPORT_MANIFEST.json')['sha256'],
                outer_validation_or_test=False, dataset_modified=False, AE_modified=False,
                current_reference_changed=False, auto_promote=False)
    lock['sha256'] = digest(lock); write_json(OUT / 'experiment_lock.json', lock)
    write_json(OUT / 'retained_candidate.json', dict(model_path=ref['model_path'],
               model_sha256=ref['model_sha256'], original_model_bytes_unchanged=True,
               purpose='retained research candidate for calibration development',
               reference_promotion=False, new_model=False))
    print(json.dumps(dict(status='prepared', sha256=lock['sha256'], new_models=0)), flush=True)

def verify(deep=False):
    lock = verify_record(read_json(OUT / 'experiment_lock.json'))
    assert lock['runtime'] == runtime_versions()
    for p, h in {**lock['bindings'], **lock['dependencies']}.items(): assert sha256(p) == h, p
    if deep:
        for p, h in lock['cache_inputs'].items(): assert sha256(p) == h, p
    return lock

def save_table(name, rows):
    from src.common import write_csv
    write_json(OUT / (name + '.json'), rows)
    write_csv(OUT / (name + '.csv'), rows, fields=list(dict.fromkeys(k for r in rows for k in r)))

def cal_folder(device): return OUT / 'calibration_inputs' / device

def cal_score(device, lock):
    if device in lock['new_calibration_devices']: return OUT / 'calibration_scores' / device / 'scores.npz'
    return V24 / 'scores/coverage10k' / device / 'calibration/scores.npz'

def eval_score(device): return V24 / 'scores/coverage10k' / device / 'evaluation/scores.npz'
