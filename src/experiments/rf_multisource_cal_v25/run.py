import argparse
import json
from time import perf_counter
import numpy as np
import joblib
from src.common import read_json, write_json, digest
from src.benchmark_protocol import sha256, verify_record
from src.multiclass import predict_class_probabilities
from src.experiments.rf_learning_curve_v16.run import inputs
from src.experiments.rf_group_holdout_v24.data import append, joined, identity, load_x
from src.experiments.rf_group_holdout_v24.metrics import summarize, bootstrap
from rf_group_mask_v10.run import array_sha
from .common import (OUT, V24, V23, META, POLICIES, prepare, verify, seal, check, load_npz,
                     assignments, save_table, cal_folder, cal_score, eval_score)
from .calibration import select, assess

def compute_scores(pipe, frame):
    x = load_x(frame); before = array_sha(x)
    probabilities, result = predict_class_probabilities(pipe, x, 5000)
    assert array_sha(x) == before
    return dict(**frame, scores=result['attack_score'], closed_set=result['closed_set'],
                candidate_class=result['candidate_class'], candidate_score=result['candidate_score'],
                class_margin=result['class_margin']), before

def freeze_inputs(lock):
    if (OUT / 'all_inputs_frozen.json').exists(): raise FileExistsError('Frozen inputs preserved')
    _, manifest = inputs(); codes = sorted(manifest['devices']); units = {}
    roles = load_npz(V23 / 'groups/groups.npz')['role']
    fit = load_npz(V24 / 'samples/coverage10k/rows.npz')
    for device in lock['new_calibration_devices']:
        records = [r for r in lock['files'] if r['device_id'] == device and r['class_id'] == 'benign']
        assert len(records) == 1
        r = records[0]; a = load_npz(assignments(r['file_id']) / 'rows.npz')
        parts = {k: [] for k in META}
        append(parts, r, a, np.flatnonzero(a['role'] == 1), codes); frame = joined(parts)
        assert np.all(frame['classes'] == 0) and np.all(roles[frame['group_id']] == 1)
        assert not np.intersect1d(frame['group_id'], fit['group_id']).size
        assert min(np.sum(frame['blocks'] == b) for b in range(5)) >= 1000
        folder = cal_folder(device)
        if folder.exists(): raise FileExistsError('Partial CAL cohort preserved')
        folder.mkdir(parents=True); np.savez_compressed(folder / 'rows.npz', **frame)
        write_json(folder / 'identity.json', dict(device=device, original_role='train',
                   global_role='CAL', source_file=r['source_file'], **identity(frame)))
        seal(folder, lock); units[str(folder.relative_to(OUT))] = sha256(folder / 'completion.json')
    assert sum(read_json(cal_folder(d) / 'identity.json')['rows'] for d in lock['new_calibration_devices']) == 28760
    record = dict(experiment_sha256=lock['sha256'], before_new_inference=True,
                  units=units, new_CAL_source_devices=lock['new_calibration_devices'],
                  new_CAL_rows=28760, reused_model_sha256=lock['retained_model']['model_sha256'])
    record['sha256'] = digest(record); write_json(OUT / 'all_inputs_frozen.json', record)

def score_cal(lock):
    frozen = verify_record(read_json(OUT / 'all_inputs_frozen.json'))
    assert frozen['before_new_inference'] and frozen['experiment_sha256'] == lock['sha256']
    assert sha256(lock['retained_model']['model_path']) == lock['retained_model']['model_sha256']
    pipe = joblib.load(lock['retained_model']['model_path'])
    for device in lock['new_calibration_devices']:
        check(cal_folder(device), lock)
        frame = load_npz(cal_folder(device) / 'rows.npz')
        start = perf_counter(); result, before = compute_scores(pipe, frame); elapsed = perf_counter() - start
        assert before == read_json(cal_folder(device) / 'identity.json')['raw_feature_sha256']
        folder = cal_score(device, lock).parent
        if folder.exists(): raise FileExistsError('Partial CAL scores preserved')
        folder.mkdir(parents=True); np.savez_compressed(folder / 'scores.npz', **result)
        write_json(folder / 'performance.json', dict(device=device, rows=len(frame['classes']),
                   model_sha256=lock['retained_model']['model_sha256'], raw_feature_sha256=before,
                   score_and_input_seconds=elapsed, original_role='train', global_role='CAL'))
        seal(folder, lock)
        print(json.dumps(dict(status='CAL_scored', device=device, rows=len(frame['classes']))), flush=True)
    record = dict(experiment_sha256=lock['sha256'], before_cutoffs=True,
                  score_files={str(cal_score(d, lock)): sha256(cal_score(d, lock)) for d in lock['train_devices']},
                  new_score_bundles=3, reused_CAL_score_bundles=2, new_models=0)
    record['sha256'] = digest(record); write_json(OUT / 'all_CAL_scores_frozen.json', record)

def sources_for(names, lock):
    result = {}
    for name in names:
        score = load_npz(cal_score(name, lock))
        result[name] = dict(score, role='calibration')
    return result

def freeze_cutoffs(lock):
    frozen = verify_record(read_json(OUT / 'all_CAL_scores_frozen.json')); assert frozen['before_cutoffs']
    for p, h in frozen['score_files'].items(): assert sha256(p) == h
    cuts = []
    for route in lock['routes']:
        held = route['evaluation_device']; names = lock['source_sets'][held]
        assert len(names) == 4 and held not in names
        selected = select(sources_for(names, lock), held, names)
        single = select(sources_for([route['calibration_device']], lock), held,
                        [route['calibration_device']])['block_max']
        single['policy'] = 'single_source'
        cuts.append(dict(single, evaluation_device=held))
        for policy in ('pooled', 'device_max', 'block_max'):
            cuts.append(dict(selected[policy], evaluation_device=held))
        assert selected['block_max']['threshold'] >= single['threshold']
    write_json(OUT / 'cutoffs.json', cuts)
    record = dict(experiment_sha256=lock['sha256'], before_re_evaluation=True,
                  prior_EVAL_results_known=True, thresholds_derived_from_CAL_only=True,
                  cutoffs_sha256=sha256(OUT / 'cutoffs.json'), cutoffs=8, primary='block_max')
    record['sha256'] = digest(record); write_json(OUT / 'all_cutoffs_frozen.json', record)
    print(json.dumps(dict(status='cutoffs_frozen', values=[dict(device=c['evaluation_device'], policy=c['policy'], threshold=c['threshold']) for c in cuts])), flush=True)

def results(lock):
    cuts = read_json(OUT / 'cutoffs.json'); records = []; bundles = []
    for route in lock['routes']:
        held = route['evaluation_device']; score = load_npz(eval_score(held))
        baseline = next(c for c in cuts if c['evaluation_device'] == held and c['policy'] == 'single_source')
        primary = next(c for c in cuts if c['evaluation_device'] == held and c['policy'] == 'block_max')
        for policy in POLICIES:
            cut = next(c for c in cuts if c['evaluation_device'] == held and c['policy'] == policy)
            metrics = summarize(score, score['scores'], score['closed_set'], score['candidate_class'], cut['threshold'])
            records.append(dict(**route, policy=policy, threshold=cut['threshold'],
                                source_devices=cut['source_devices'], metrics=metrics))
        bundles.append(dict(device=held, frame=score, scores=[score['scores'], score['scores']],
                            cutoffs=[baseline['threshold'], primary['threshold']]))
    ci, draws = bootstrap(bundles, lock['bootstrap_replicates'])
    for r in ci: r['delta_primary_minus_single'] = r.pop('delta_coverage_minus_uniform')
    return records, assess(records), ci, draws

def evaluate(lock):
    frozen = verify_record(read_json(OUT / 'all_cutoffs_frozen.json'))
    assert frozen['before_re_evaluation'] and sha256(OUT / 'cutoffs.json') == frozen['cutoffs_sha256']
    records, decision, ci, draws = results(lock)
    old = read_json(V24 / 'route_metrics.json')
    for r in records:
        if r['policy'] == 'single_source':
            baseline = next(b for b in old if b['arm'] == 'coverage10k' and b['evaluation_device'] == r['evaluation_device'])
            assert r['threshold'] == baseline['threshold'] and r['metrics'] == baseline['metrics']
    write_json(OUT / 'route_metrics.json', records); write_json(OUT / 'decision.json', decision)
    save_table('group_bootstrap_intervals', ci); np.savez_compressed(OUT / 'group_bootstrap_draws.npz', **draws)
    names = ('route_metrics.json', 'decision.json', 'group_bootstrap_intervals.json', 'group_bootstrap_draws.npz')
    record = dict(experiment_sha256=lock['sha256'], files={n: sha256(OUT / n) for n in names})
    record['sha256'] = digest(record); write_json(OUT / 'all_decisions_frozen.json', record)
    print(json.dumps(dict(status='evaluated', decision=decision)), flush=True)

def run():
    lock = verify(deep=True)
    if (OUT / 'all_decisions_frozen.json').exists(): raise FileExistsError('Completed trial preserved')
    write_json(OUT / 'workflow_status.json', dict(status='running'))
    freeze_inputs(lock); score_cal(lock); freeze_cutoffs(lock); evaluate(lock)
    write_json(OUT / 'workflow_status.json', dict(status='complete_awaiting_audit', new_models=0))

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('command', choices=('prepare', 'run')); a = p.parse_args()
    if a.command == 'prepare': prepare()
    else: run()
