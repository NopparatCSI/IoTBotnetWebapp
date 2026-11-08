import argparse
import gc
import json
import os
import subprocess
import sys
import numpy as np
from src.common import read_json, write_json, digest
from src.benchmark_protocol import sha256, verify_record
from src.experiments.rf_learning_curve_v16.run import inputs
from rf_inner_device_v4.data import Features
from rf_inner_device_v4.methods import calibration_cutoff
from .common import (ROOT, OUT, V23, ARMS, META, prepare, verify, seal, check,
                     load_npz, assignments, save_table, cohort, score_folder)
from .sampling import choose
from .data import append, joined, identity
from .metrics import summarize, decide, bootstrap

def freeze_inputs(lock):
    marker = OUT / 'all_inputs_frozen.json'
    if marker.exists():
        frozen = verify_record(read_json(marker))
        assert frozen['experiment_sha256'] == lock['sha256'] and frozen['before_first_fit']
        for rel, h in frozen['units'].items():
            check(OUT / rel, lock)
            assert sha256(OUT / rel / 'completion.json') == h
        return
    assert not (OUT / 'models').exists()
    _, m = inputs(); device_codes = sorted(m['devices'])
    own_files = [r for r in lock['files'] if r['device_id'] in lock['definition']['fit_devices']]
    plans = {r['file_id']: r for r in read_json(V23 / 'fit_pool_plan.json') if r['fit_id'] == 'fit_07'}
    g = load_npz(V23 / 'groups/groups.npz'); units = {}; selections = []
    parts = {arm: {k: [] for k in META} for arm in ARMS}
    for r in own_files:
        a = load_npz(assignments(r['file_id']) / 'rows.npz')
        eligible = a['fit_positions']
        assert np.all(a['role'][eligible] == 0)
        groups = a['group_id'][eligible]
        budget = plans[r['file_id']]['budget']
        uniform = None
        for arm in ARMS:
            target = arm == 'coverage10k' and r['class_id'] in lock['sampling_targets']
            selected, info = choose(groups, budget, r['file_id'], target)
            positions = eligible[selected]
            append(parts[arm], r, a, positions, device_codes)
            if uniform is None:
                uniform = positions
            else:
                if not target:
                    np.testing.assert_array_equal(positions, uniform)
                assert np.isin(a['group_id'][uniform], a['group_id'][positions]).all()
            record = dict(info, arm=arm, file_id=r['file_id'], device=r['device_id'],
                          class_id=r['class_id'], budget=budget, target=target)
            for prefix in ('added', 'removed'):
                positions_local = np.asarray(record[prefix + '_positions'], np.int64)
                record[prefix + '_raw_row_ids'] = a['row_index'][eligible[positions_local]].tolist()
            selections.append(record)
    features = Features()
    try:
        samples = {}
        for arm in ARMS:
            folder = OUT / 'samples' / arm
            if folder.exists():
                raise FileExistsError('Partial sample preserved')
            folder.mkdir(parents=True)
            frame = joined(parts[arm]); samples[arm] = frame
            assert len(frame['classes']) == 257797 and np.sum(frame['classes'] == 0) == 7797
            assert set(map(int, np.unique(frame['classes']))) == set(range(11))
            assert np.all(g['role'][frame['group_id']] == 0)
            np.savez_compressed(folder / 'rows.npz', **frame)
            write_json(folder / 'identity.json', dict(arm=arm, fit_id='fit_07',
                       fit_devices=lock['definition']['fit_devices'], **identity(frame, features)))
            seal(folder, lock); units[str(folder.relative_to(OUT))] = sha256(folder / 'completion.json')
        for k in ('classes', 'devices', 'file_id', 'blocks'):
            np.testing.assert_array_equal(samples[ARMS[0]][k], samples[ARMS[1]][k])
        non_target = ~np.isin(samples[ARMS[0]]['classes'],
                             [lock['classes'].index(c) for c in lock['sampling_targets']])
        np.testing.assert_array_equal(samples[ARMS[0]]['row_index'][non_target],
                                      samples[ARMS[1]]['row_index'][non_target])
        for device in lock['definition']['excluded_devices']:
            for role, code in [('calibration', 1), ('evaluation', 2)]:
                pp = {k: [] for k in META}
                for r in lock['files']:
                    if r['device_id'] != device or (code == 1 and r['class_id'] != 'benign'):
                        continue
                    a = load_npz(assignments(r['file_id']) / 'rows.npz')
                    append(pp, r, a, np.flatnonzero(a['role'] == code), device_codes)
                frame = joined(pp)
                assert np.all(g['role'][frame['group_id']] == code)
                if code == 1:
                    assert np.all(frame['classes'] == 0)
                for arm in ARMS:
                    assert not np.intersect1d(samples[arm]['group_id'], frame['group_id']).size
                folder = cohort(device, role)
                if folder.exists():
                    raise FileExistsError('Partial cohort preserved')
                folder.mkdir(parents=True)
                np.savez_compressed(folder / 'rows.npz', **frame)
                write_json(folder / 'identity.json', dict(device=device, role=role,
                           original_role='train', metadata_device_code_order=device_codes,
                           **identity(frame, features)))
                seal(folder, lock); units[str(folder.relative_to(OUT))] = sha256(folder / 'completion.json')
    finally:
        features.close()
    save_table('file_selection', selections)
    record = dict(experiment_sha256=lock['sha256'], units=units, before_first_fit=True,
                  models=2, cohort_bundles=4, fit_only_pools=True,
                  parent_assignments_frozen_sha256=sha256(V23 / 'all_assignments_frozen.json'))
    record['sha256'] = digest(record)
    write_json(marker, record)
    print(json.dumps(dict(status='inputs_frozen', samples=2, cohorts=4,
                         replaced_rows=sum(r['replacements'] for r in selections))), flush=True)

def evaluate(lock):
    frozen = verify_record(read_json(OUT / 'all_models_scores_frozen.json'))
    assert frozen['before_new_cutoffs']
    records = []; calibration = []; bundles = []
    for route in lock['routes']:
        device, caldevice = route['evaluation_device'], route['calibration_device']
        frame = load_npz(cohort(device, 'evaluation') / 'rows.npz')
        bb = dict(device=device, frame=frame, scores=[], cutoffs=[])
        for arm in ARMS:
            cal = load_npz(score_folder(arm, caldevice, 'calibration') / 'scores.npz')
            assert np.all(cal['classes'] == 0)
            cutoff, blocks = calibration_cutoff(cal['scores'], cal['blocks'])
            calibration.append(dict(arm=arm, device=caldevice, threshold=cutoff, blocks=blocks,
                                    score_sha256=sha256(score_folder(arm, caldevice, 'calibration') / 'scores.npz')))
            score = load_npz(score_folder(arm, device, 'evaluation') / 'scores.npz')
            for k in META:
                np.testing.assert_array_equal(frame[k], score[k])
            metrics = summarize(frame, score['scores'], score['closed_set'], score['candidate_class'], cutoff)
            records.append(dict(**route, arm=arm, threshold=cutoff, calibration_blocks=blocks,
                                metrics=metrics, cohort='V23 global EVAL groups only'))
            bb['scores'].append(score['scores']); bb['cutoffs'].append(cutoff)
        bundles.append(bb)
    save_table('calibration', calibration)
    write_json(OUT / 'route_metrics.json', records)
    decision = decide(records); write_json(OUT / 'decision.json', decision)
    ci, draws = bootstrap(bundles, lock['bootstrap_replicates'])
    save_table('group_bootstrap_intervals', ci)
    np.savez_compressed(OUT / 'group_bootstrap_draws.npz', **draws)
    record = dict(experiment_sha256=lock['sha256'], before_report=True,
                  files={n: sha256(OUT / n) for n in ('route_metrics.json', 'decision.json',
                         'calibration.json', 'group_bootstrap_intervals.json', 'group_bootstrap_draws.npz')})
    record['sha256'] = digest(record); write_json(OUT / 'all_decisions_frozen.json', record)
    print(json.dumps(dict(status='pilot_evaluated', decision=decision)), flush=True)

def worker(*args):
    env = dict(os.environ, OMP_NUM_THREADS='2', MKL_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2')
    subprocess.run([sys.executable, '-m', 'src.experiments.rf_group_holdout_v24.worker',
                    *map(str, args)], cwd=ROOT, env=env, check=True)

def run():
    lock = verify(deep=True)
    if (OUT / 'all_decisions_frozen.json').exists():
        raise FileExistsError('Completed pilot preserved')
    write_json(OUT / 'workflow_status.json', dict(status='running', stage='freeze_inputs'))
    freeze_inputs(lock); gc.collect()
    write_json(OUT / 'workflow_status.json', dict(status='running', stage='fit_and_score'))
    try:
        for arm in ARMS:
            worker('fit', arm)
            for dev in lock['definition']['excluded_devices']:
                for role in ('calibration', 'evaluation'):
                    worker('score', arm, dev, role)
        units = {}
        for arm in ARMS:
            folder = OUT / 'models' / arm; check(folder, lock)
            units[str(folder.relative_to(OUT))] = sha256(folder / 'completion.json')
            for dev in lock['definition']['excluded_devices']:
                for role in ('calibration', 'evaluation'):
                    folder = score_folder(arm, dev, role); check(folder, lock)
                    units[str(folder.relative_to(OUT))] = sha256(folder / 'completion.json')
        record = dict(experiment_sha256=lock['sha256'], units=units,
                      new_models=2, new_score_bundles=8, before_new_cutoffs=True)
        record['sha256'] = digest(record); write_json(OUT / 'all_models_scores_frozen.json', record)
        evaluate(lock)
        write_json(OUT / 'workflow_status.json', dict(status='pilot_complete_awaiting_audit'))
    except Exception as exc:
        write_json(OUT / 'workflow_status.json', dict(status='failed', message=str(exc)))
        raise

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('command', choices=('prepare', 'run', 'samples'))
    a = p.parse_args()
    if a.command == 'prepare': prepare()
    elif a.command == 'samples': freeze_inputs(verify(deep=True))
    else: run()
