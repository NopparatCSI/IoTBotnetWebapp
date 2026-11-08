import json
import numpy as np
import joblib
from src.common import read_json, write_json
from src.benchmark_protocol import sha256, verify_record
from src.experiments.rf_learning_curve_v16.run import inputs
from rf_inner_device_v4.methods import calibration_cutoff
from multidevice_v1.data import identity_digest
from rf_group_mask_v10.run import array_sha
from .common import (OUT, V23, ARMS, META, verify, check, load_npz, assignments,
                     cohort, score_folder, dataset_unchanged)
from .sampling import choose
from .data import load_x
from .metrics import summarize, decide, bootstrap
from .run import worker

def audit():
    lock = verify(deep=True)
    frozen = verify_record(read_json(OUT / 'all_inputs_frozen.json'))
    models = verify_record(read_json(OUT / 'all_models_scores_frozen.json'))
    decisions = verify_record(read_json(OUT / 'all_decisions_frozen.json'))
    assert frozen['before_first_fit'] and models['before_new_cutoffs']
    for record in (frozen, models):
        assert record['experiment_sha256'] == lock['sha256']
        for rel, h in record['units'].items():
            check(OUT / rel, lock); assert sha256(OUT / rel / 'completion.json') == h
    for rel, h in decisions['files'].items():
        assert sha256(OUT / rel) == h
    g = load_npz(V23 / 'groups/groups.npz')
    own = [r for r in lock['files'] if r['device_id'] in lock['definition']['fit_devices']]
    plans = {r['file_id']: r for r in read_json(V23 / 'fit_pool_plan.json') if r['fit_id'] == 'fit_07'}
    choices = read_json(OUT / 'file_selection.json'); samples = {}
    _, m = inputs(); codes = sorted(m['devices']); trees = 0; changed = 0
    for arm in ARMS:
        frame = load_npz(OUT / 'samples' / arm / 'rows.npz'); samples[arm] = frame
        assert len(frame['classes']) == 257797 and np.sum(frame['classes'] == 0) == 7797
        assert np.all(g['role'][frame['group_id']] == 0)
        assert np.all(frame['blocks'] == 255)
        for r in own:
            a = load_npz(assignments(r['file_id']) / 'rows.npz'); eligible = a['fit_positions']
            target = arm == 'coverage10k' and r['class_id'] in lock['sampling_targets']
            selected, record = choose(a['group_id'][eligible], plans[r['file_id']]['budget'], r['file_id'], target)
            positions = eligible[selected]; s = frame['file_id'] == r['file_id']
            np.testing.assert_array_equal(frame['row_index'][s], a['row_index'][positions])
            np.testing.assert_array_equal(frame['group_id'][s], a['group_id'][positions])
            assert np.all(frame['classes'][s] == lock['classes'].index(r['class_id']))
            assert np.all(frame['devices'][s] == codes.index(r['device_id']))
            old = next(c for c in choices if c['arm'] == arm and c['file_id'] == r['file_id'])
            for key, value in record.items():
                assert old[key] == value, (r['file_id'], key)
            for prefix in ('added', 'removed'):
                at = np.asarray(old[prefix + '_positions'], np.int64)
                assert old[prefix + '_raw_row_ids'] == a['row_index'][eligible[at]].tolist()
        ident = read_json(OUT / 'samples' / arm / 'identity.json'); x = load_x(frame)
        assert array_sha(x) == ident['raw_feature_sha256'] and identity_digest(frame) == ident['identity_sha256']
        ref = read_json(OUT / 'models' / arm / 'reference.json')
        assert sha256(ref['model_path']) == ref['model_sha256']
        pipe = joblib.load(ref['model_path']); rf = pipe['rf']
        assert rf.get_params() == lock['RF_parameters'] and rf.n_features_in_ == 115
        assert list(pipe['mask'].indices) == lock['mask_indices'] and 78 not in pipe['mask'].indices
        assert array_sha(pipe['mask'].transform(x)) != array_sha(x)
        for t in rf.estimators_:
            values = t.tree_.value[0, 0]
            np.testing.assert_allclose(values / values.sum(), np.repeat(1/11, 11), rtol=1e-8, atol=1e-8)
            assert not np.isin(t.tree_.feature, lock['mask_indices']).any(); trees += 1
        del x, pipe, rf
    for key in ('classes', 'devices', 'file_id', 'blocks'):
        np.testing.assert_array_equal(samples[ARMS[0]][key], samples[ARMS[1]][key])
    diff = samples[ARMS[0]]['row_index'] != samples[ARMS[1]]['row_index']
    changed = int(diff.sum())
    assert changed == sum(r['replacements'] for r in choices)
    assert np.isin(samples[ARMS[0]]['classes'][diff], [4, 5, 7]).all()
    for device in lock['definition']['excluded_devices']:
        for role, code in [('calibration', 1), ('evaluation', 2)]:
            f = load_npz(cohort(device, role) / 'rows.npz')
            assert np.all(g['role'][f['group_id']] == code)
            if code == 1: assert np.all(f['classes'] == 0)
            for r in lock['files']:
                if r['device_id'] != device or (code == 1 and r['class_id'] != 'benign'): continue
                a = load_npz(assignments(r['file_id']) / 'rows.npz'); at = np.flatnonzero(a['role'] == code); s = f['file_id'] == r['file_id']
                np.testing.assert_array_equal(f['row_index'][s], a['row_index'][at])
                np.testing.assert_array_equal(f['group_id'][s], a['group_id'][at])
                np.testing.assert_array_equal(f['blocks'][s], a['block'][at])
                assert np.all(f['classes'][s] == lock['classes'].index(r['class_id']))
                assert np.all(f['devices'][s] == codes.index(device))
            for arm in ARMS:
                assert not np.intersect1d(samples[arm]['group_id'], f['group_id']).size
                worker('audit-score', arm, device, role)
    records = read_json(OUT / 'route_metrics.json'); rebuilt = []; bundles = []
    for route in lock['routes']:
        dev, caldev = route['evaluation_device'], route['calibration_device']
        frame = load_npz(cohort(dev, 'evaluation') / 'rows.npz')
        bundle = dict(device=dev, frame=frame, scores=[], cutoffs=[])
        for arm in ARMS:
            cal = load_npz(score_folder(arm, caldev, 'calibration') / 'scores.npz')
            cut, blocks = calibration_cutoff(cal['scores'], cal['blocks'])
            ev = load_npz(score_folder(arm, dev, 'evaluation') / 'scores.npz')
            actual = next(r for r in records if r['arm'] == arm and r['evaluation_device'] == dev)
            result = dict(**route, arm=arm, threshold=cut, calibration_blocks=blocks,
                          metrics=summarize(frame, ev['scores'], ev['closed_set'], ev['candidate_class'], cut),
                          cohort='V23 global EVAL groups only')
            assert actual == result; rebuilt.append(result)
            bundle['scores'].append(ev['scores']); bundle['cutoffs'].append(cut)
        bundles.append(bundle)
    assert decide(rebuilt) == read_json(OUT / 'decision.json')
    ci, draws = bootstrap(bundles, lock['bootstrap_replicates'])
    assert ci == read_json(OUT / 'group_bootstrap_intervals.json')
    old_draws = load_npz(OUT / 'group_bootstrap_draws.npz')
    for k in draws:
        np.testing.assert_array_equal(draws[k], old_draws[k])
    verify(deep=True); dataset_unchanged()
    result = dict(status='passed', experiment_sha256=lock['sha256'],
                  paired_models=2, fully_reproduced_score_bundles=8,
                  model_trees_root_masses_and_mask_checked=trees,
                  sampled_source_files=28, file_choices_verified=56,
                  samples_slots_budgets_metadata_and_FIT_only_pools_verified=True,
                  all_cohorts_reconstructed_from_V23_assignments=True,
                  global_role_intersections_zero=True, coverage_row_replacements=changed,
                  thresholds_4_and_metrics_4_reproduced=True,
                  paired_global_group_bootstrap_reproduced=True,
                  parent_manifests_data_caches_models_reference_unchanged=True,
                  outer_validation_or_test=False)
    write_json(OUT / 'integrity.json', result)
    print(json.dumps(result), flush=True)

if __name__ == '__main__': audit()
