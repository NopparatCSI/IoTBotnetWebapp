"""Independent quota/role/exclusion audit for readiness; no estimator calls."""
import ast
import json
from pathlib import Path
import numpy as np
from src.common import CLASSES, digest, read_json, write_json
from .prepare import ROOT, OUT, V23, V30, SOURCE, META, load, sha, inspect_frame, ordered_candidate, frame_parts
from .methods import select_fit


def audit():
    lock = read_json(OUT / 'preparation_lock.json')
    assert digest({k: v for k, v in lock.items() if k != 'sha256'}) == lock['sha256']
    assert not lock['fit_authorized'] and lock['new_models'] == lock['new_predictions'] == 0
    for p, h in lock['bindings'].items(): assert sha(p) == h, p
    frozen = read_json(OUT / 'all_selected_rows_frozen.json')
    assert digest({k: v for k, v in frozen.items() if k != 'sha256'}) == frozen['sha256']
    assert frozen['preparation_sha256'] == lock['sha256'] and frozen['before_any_fit']
    for rel, h in frozen['units'].items(): assert sha(OUT / rel) == h, rel
    groups = load(V23 / 'groups/groups.npz'); codes = lock['device_codes']
    files = {r['file_id']: r for r in lock['files']}
    assignments = {fid: load(V23 / 'assignments' / f'file_{fid:03d}/rows.npz') for fid in files}
    cache_index = {r['file_id']: r for r in read_json(ROOT / 'results/rf_inner_device_v4/train_device_features/index.json')}
    support = read_json(OUT / 'EVAL_support.json'); quota_table = read_json(OUT / 'quota_plan.json')
    assert quota_table == lock['quota_plan']
    selection = read_json(OUT / 'selection_summary.json'); quota_count = 0; feature_rows = 0
    for spec in lock['folds']:
        name = spec['fold_id']; held = spec['evaluation_devices'][0]
        control = load(OUT / 'samples' / name / 'source2/rows.npz')
        candidate = load(OUT / 'samples' / name / 'source4/rows.npz')
        original = load(V30 / 'samples' / name / 'rows.npz')
        for k in META: np.testing.assert_array_equal(control[k], original[k])
        np.testing.assert_array_equal(candidate['classes'], original['classes'])
        assert set(spec['source4_devices']) == set(lock['original_train_devices']) - {held}
        assert len(spec['fit_devices']) == 2 and len(spec['source4_devices']) == 4
        assert held not in spec['fit_devices'] and held not in spec['source4_devices']
        pieces = []
        for cls, class_name in enumerate(CLASSES):
            n = int(np.sum(original['classes'] == cls)); assert n > 0
            participants = sorted(r['device_id'] for r in files.values()
                                  if r['class_id'] == class_name and r['device_id'] in spec['source4_devices'])
            per_device = n // len(participants); remainder = n % len(participants)
            for i, device in enumerate(participants):
                q = next(q for q in quota_table if q['fold_id'] == name and q['class_id'] == class_name and q['device'] == device)
                expected_quota = per_device + int(i < remainder)
                assert q['quota'] == expected_quota and q['participating_sources'] == len(participants)
                r = files[q['file_id']]; a = assignments[r['file_id']]; at = np.flatnonzero(a['role'] == 0)
                gids = a['group_id'][at]
                assert expected_quota <= len(at) and r['device_id'] == device and r['class_id'] == class_name
                chosen = (candidate['classes'] == cls) & (candidate['devices'] == codes.index(device))
                assert int(chosen.sum()) == expected_quota
                selected_groups = candidate['group_id'][chosen]
                assert np.isin(selected_groups, gids).all()
                if len(np.unique(gids)) <= expected_quota:
                    np.testing.assert_array_equal(np.unique(gids), np.unique(selected_groups))
                # Replay frozen FIT-only selector. Independent invariants above do
                # not depend on this replay for counts, sources or role separation.
                ix, record = select_fit(gids, expected_quota, r['file_id'])
                chosen_rows = frame_parts(r, a, at[ix], codes); pieces.append(chosen_rows)
                summary = next(s for s in selection if s['fold_id'] == name and s['device'] == device and s['class_id'] == class_name)
                assert summary['selected_patterns'] == len(np.unique(selected_groups))
                assert summary['policy'] == record['policy']
                quota_count += 1
        replay = ordered_candidate(original, pieces)
        for k in META: np.testing.assert_array_equal(replay[k], candidate[k])
        for arm, frame, devices in [('source2', control, spec['fit_devices']), ('source4', candidate, spec['source4_devices'])]:
            identity = inspect_frame(frame, devices, assignments, groups, files, codes, cache_index, lock['mask_indices'])
            saved = read_json(OUT / 'samples' / name / arm / 'identity.json')
            assert saved == dict(fold_id=name, arm=arm, **identity)
            feature_rows += len(frame['classes'])
        evaluation = load(V30 / 'cohorts' / held / 'EVAL/rows.npz')
        assert np.all(groups['role'][evaluation['group_id']] == 2)
        cal = []
        for d in spec['source4_devices']:
            a = load(V30 / 'cohorts' / d / 'CAL/rows.npz')
            assert np.all(a['classes'] == 0) and np.all(a['devices'] == codes.index(d))
            assert np.all(groups['role'][a['group_id']] == 1)
            assert all(np.sum(a['blocks'] == block) >= 1000 for block in range(5))
            cal.append(a['group_id'])
        calibration = np.concatenate(cal)
        for frame in (control, candidate):
            assert not np.intersect1d(frame['group_id'], calibration).size
            assert not np.intersect1d(frame['group_id'], evaluation['group_id']).size
        assert not np.intersect1d(calibration, evaluation['group_id']).size
        for cls, class_name in enumerate(CLASSES):
            s = next(r for r in support if r['fold_id'] == name and r['class_id'] == class_name)
            chosen = evaluation['classes'] == cls
            assert s['rows'] == int(chosen.sum()) and s['groups'] == len(np.unique(evaluation['group_id'][chosen]))
    assert quota_count == len(quota_table) == len(selection)
    for path in SOURCE.glob('*.py'):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        forbidden = {'fit', 'fit_predict', 'fit_transform', 'predict', 'predict_proba', 'decision_function'}
        assert not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in forbidden
                       for node in ast.walk(tree)), str(path)
    for folder in ('models', 'scores', 'score_audits', 'cutoffs'):
        assert not (OUT / folder).exists()
    for p, h in lock['bindings'].items(): assert sha(p) == h, p
    result = dict(status='passed', preparation_sha256=lock['sha256'], paired_FIT_samples_verified=6,
                  quota_allocations_independently_verified=quota_count, selected_feature_rows_rechecked=feature_rows,
                  source2_original_slots_and_feature_identity_preserved=True,
                  exact_canonical_target_vectors_preserved=True, source4_selection_reproduced=True,
                  role_and_source_exclusion_independently_verified=True, CAL_blocks_verified=60,
                  parent_bindings_raw_sources_caches_models_reference_unchanged=True,
                  no_fit_or_predict_calls_in_readiness_source=True, new_models=0, new_predictions=0,
                  outer_validation_or_test=False, dataset_modified=False)
    write_json(OUT / 'integrity.json', result)
    write_json(OUT / 'workflow_status.json', dict(status='readiness_passed_no_training', new_models=0, new_predictions=0))
    print(json.dumps(result), flush=True)


if __name__ == '__main__': audit()
