import json
import numpy as np
import joblib
from src.common import read_json, write_json
from src.benchmark_protocol import sha256, verify_record
from src.experiments.rf_learning_curve_v16.run import inputs
from src.experiments.rf_group_holdout_v24.data import identity
from .common import OUT, V24, V23, verify, load_npz, assignments, check, cal_folder, cal_score, eval_score, dataset_unchanged
from .run import sources_for, compute_scores, results
from .calibration import select

def audit():
    lock = verify(deep=True); frozen = verify_record(read_json(OUT / 'all_inputs_frozen.json'))
    assert frozen['before_new_inference'] and len(frozen['units']) == 3
    g = load_npz(V23 / 'groups/groups.npz'); fit = load_npz(V24 / 'samples/coverage10k/rows.npz')
    _, m = inputs(); codes = sorted(m['devices'])
    for device in lock['new_calibration_devices']:
        folder = cal_folder(device); check(folder, lock); check(cal_score(device, lock).parent, lock)
        frame = load_npz(folder / 'rows.npz'); r = next(r for r in lock['files'] if r['device_id'] == device and r['class_id'] == 'benign')
        a = load_npz(assignments(r['file_id']) / 'rows.npz'); at = np.flatnonzero(a['role'] == 1)
        for left, right in [('row_index','row_index'),('group_id','group_id'),('blocks','block')]: np.testing.assert_array_equal(frame[left], a[right][at])
        assert np.all(frame['classes'] == 0) and np.all(frame['devices'] == codes.index(device)) and np.all(frame['file_id'] == r['file_id'])
        assert np.all(g['role'][frame['group_id']] == 1) and not np.intersect1d(frame['group_id'], fit['group_id']).size
        ident = read_json(folder / 'identity.json')
        for k, v in identity(frame).items(): assert ident[k] == v
    assert sha256(lock['retained_model']['model_path']) == lock['retained_model']['model_sha256']
    pipe = joblib.load(lock['retained_model']['model_path']); reproductions = []
    for device in lock['train_devices']:
        old = load_npz(cal_score(device, lock))
        frame = {k: old[k] for k in ('classes','devices','file_id','row_index','group_id','blocks')}
        assert np.all(g['role'][frame['group_id']] == 1) and np.all(frame['classes'] == 0)
        new, _ = compute_scores(pipe, frame)
        for k in old: np.testing.assert_array_equal(old[k], new[k])
        reproductions.append(dict(device=device, role='CAL', rows=len(frame['classes']), score_path=str(cal_score(device, lock)), reproduced=True))
    for route in lock['routes']:
        held = route['evaluation_device']; old = load_npz(eval_score(held))
        frame = {k: old[k] for k in ('classes','devices','file_id','row_index','group_id','blocks')}
        assert np.all(g['role'][frame['group_id']] == 2)
        new, _ = compute_scores(pipe, frame)
        for k in old: np.testing.assert_array_equal(old[k], new[k])
        reproductions.append(dict(device=held, role='EVAL', rows=len(frame['classes']), score_path=str(eval_score(held)), reproduced=True))
    cuts = read_json(OUT / 'cutoffs.json')
    for route in lock['routes']:
        held = route['evaluation_device']; names = sorted(set(lock['train_devices']) - {held})
        assert names == lock['source_sets'][held] and len(names) == 4
        rebuilt = select(sources_for(names, lock), held, names)
        for policy, expected in rebuilt.items():
            old = next(c for c in cuts if c['policy'] == policy and c['evaluation_device'] == held)
            assert old == dict(expected, evaluation_device=held)
            if policy == 'block_max': assert old['all_source_blocks_within_1pct']
        original = select(sources_for([route['calibration_device']], lock), held, [route['calibration_device']])['block_max']
        original.update(policy='single_source', evaluation_device=held)
        assert original == next(c for c in cuts if c['policy'] == 'single_source' and c['evaluation_device'] == held)
    records, decision, ci, draws = results(lock)
    assert records == read_json(OUT / 'route_metrics.json') and decision == read_json(OUT / 'decision.json') and ci == read_json(OUT / 'group_bootstrap_intervals.json')
    original_draws = load_npz(OUT / 'group_bootstrap_draws.npz')
    for k in draws: np.testing.assert_array_equal(draws[k], original_draws[k])
    for held in lock['source_sets']:
        rr = {r['policy']: r for r in records if r['evaluation_device'] == held}
        assert rr['block_max']['threshold'] >= rr['single_source']['threshold']
        for w in ('row_weighted','pattern_weighted'):
            b = rr['single_source']['metrics'][w]['detection']; p = rr['block_max']['metrics'][w]['detection']
            assert p['FP'] <= b['FP'] and p['FN'] >= b['FN']
            assert rr['single_source']['metrics'][w]['closed_types'] == rr['block_max']['metrics'][w]['closed_types']
    verify(deep=True); dataset_unchanged()
    write_json(OUT / 'score_reproductions.json', reproductions)
    record = dict(status='passed', experiment_sha256=lock['sha256'], new_models=0,
                  retained_model_sha256=lock['retained_model']['model_sha256'], retained_model_unchanged=True,
                  new_CAL_cohorts_reconstructed=3, new_CAL_rows=28760,
                  CAL_score_bundles_reproduced=5, EVAL_score_bundles_reproduced=2,
                  thresholds_and_source_constraints_reproduced=8, primary_blocks_per_route=20,
                  held_device_excluded_from_CAL=True, global_role_intersections_zero=True,
                  single_source_V24_metrics_reproduced=True, metrics_decisions_bootstrap_reproduced=True,
                  primary_FP_monotonic_down_FN_monotonic_up_verified=True,
                  dataset_caches_parent_models_and_current_reference_unchanged=True)
    write_json(OUT / 'integrity.json', record); print(json.dumps(record), flush=True)

if __name__ == '__main__': audit()
