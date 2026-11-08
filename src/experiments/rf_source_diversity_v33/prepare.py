"""Inspect and freeze source-diversity inputs, without fitting or inference."""
import argparse
import csv
import hashlib
import json
import platform
import shutil
from pathlib import Path
import numpy as np
from src.common import ROOT, CLASSES, digest, read_json, write_json
from src.overlap import fingerprints
from .methods import equal_quotas, select_fit

OUT = ROOT / 'results/rf_source_diversity_v33'
SOURCE = ROOT / 'src/experiments/rf_source_diversity_v33'
V23 = ROOT / 'results/pattern_holdout_v23'
V30 = ROOT / 'results/rf_binary_inner_v30'
V32 = ROOT / 'results/rf_equal_weights_v32'
PROTOCOL = ROOT / 'docs/protocols/RF_SOURCE_DIVERSITY_V33_READINESS_TH.md'
META = ('classes', 'devices', 'file_id', 'row_index', 'group_id', 'blocks')


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load(path):
    with np.load(path, allow_pickle=False) as a:
        return {k: a[k] for k in a.files}


def save_table(name, rows):
    write_json(OUT / (name + '.json'), rows)
    if rows:
        with (OUT / (name + '.csv')).open('w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
            w.writeheader(); w.writerows(rows)


def frame_parts(record, a, at, codes):
    n = len(at)
    return dict(classes=np.full(n, CLASSES.index(record['class_id']), np.uint8),
                devices=np.full(n, codes.index(record['device_id']), np.uint8),
                file_id=np.full(n, record['file_id'], np.uint16),
                row_index=a['row_index'][at], group_id=a['group_id'][at], blocks=a['block'][at])


def ordered_candidate(control, pieces):
    result = {k: np.empty_like(control[k]) for k in META}
    for cls in range(11):
        rows = [p for p in pieces if len(p['classes']) and int(p['classes'][0]) == cls]
        at = np.flatnonzero(control['classes'] == cls)
        for k in META:
            values = np.concatenate([p[k] for p in rows])
            assert len(values) == len(at)
            result[k][at] = values
    np.testing.assert_array_equal(result['classes'], control['classes'])
    return result


def inspect_frame(frame, spec, assignments, groups, files, codes, cache_index, mask):
    """Validate raw row/class/device identities and selected feature fingerprints."""
    n = len(frame['classes']); raw = hashlib.sha256()
    assert n and all(len(frame[k]) == n for k in META)
    assert set(codes[int(x)] for x in np.unique(frame['devices'])) == set(spec)
    assert np.all(groups['role'][frame['group_id']] == 0)
    pairs = np.rec.fromarrays([frame['file_id'], frame['row_index']])
    assert len(np.unique(pairs)) == n, 'Repeated raw rows within FIT sample'
    # Build X in slot order to bind exactly what a future estimator receives.
    x = np.empty((n, 115), np.float32)
    for fid in np.unique(frame['file_id']):
        fid = int(fid); record = files[fid]; a = assignments[fid]
        at = np.flatnonzero(frame['file_id'] == fid)
        pos = np.searchsorted(a['row_index'], frame['row_index'][at])
        np.testing.assert_array_equal(a['row_index'][pos], frame['row_index'][at])
        assert np.all(a['role'][pos] == 0)
        np.testing.assert_array_equal(a['group_id'][pos], frame['group_id'][at])
        np.testing.assert_array_equal(a['block'][pos], frame['blocks'][at])
        assert np.all(frame['classes'][at] == CLASSES.index(record['class_id']))
        assert np.all(frame['devices'][at] == codes.index(record['device_id']))
        folder = Path(cache_index[fid]['folder'])
        rows = np.load(folder / 'rows.npy', mmap_mode='r', allow_pickle=False)
        features = np.load(folder / 'x.npy', mmap_mode='r', allow_pickle=False)
        try:
            ix = np.searchsorted(rows, frame['row_index'][at])
            np.testing.assert_array_equal(rows[ix], frame['row_index'][at])
            x[at] = features[ix]
        finally:
            rows._mmap.close(); features._mmap.close()
    assert np.isfinite(x).all()
    raw.update(x.tobytes())
    x[:, mask] = 0
    np.testing.assert_array_equal(fingerprints(x, '<f4'), groups['hashes'][frame['group_id']])
    return dict(rows=n, unique_raw_rows=n, groups=len(np.unique(frame['group_id'])),
                class_counts={c: int(np.sum(frame['classes'] == i)) for i, c in enumerate(CLASSES)},
                raw_feature_sha256=raw.hexdigest(), masked_feature_sha256=hashlib.sha256(x.tobytes()).hexdigest(),
                all_selected_raw_rows_roles_classes_devices_and_fingerprints_verified=True)


def prepare():
    if OUT.exists(): raise FileExistsError('Existing readiness results preserved; use audit')
    parent = read_json(V30 / 'experiment_lock.json')
    base_path = next(Path(p) for p in parent['bindings'] if p.endswith('implementation_lock.json'))
    split_path = next(Path(p) for p in parent['bindings'] if p.endswith('split_manifest.json'))
    base = read_json(base_path); split = read_json(split_path)
    train = sorted(d for d, role in split['devices'].items() if role == 'train')
    assert train == sorted(parent['original_train_devices']) and len(train) == 5
    codes = sorted(split['devices']); records = parent['files']; files = {r['file_id']: r for r in records}
    assert len(records) == 45 and all(r['device_id'] in train for r in records)
    assert len({(r['device_id'], r['class_id']) for r in records}) == 45
    folds = [dict(s, source4_devices=[d for d in train if d not in s['evaluation_devices']])
             for s in parent['folds'] if s['inner']]
    assert len(folds) == 3
    bindings = {}; old_manifests = {}

    def bind(path, expected=None):
        path = Path(path); h = sha(path)
        if expected is not None: assert h == expected, str(path)
        bindings[str(path)] = h

    for folder in (V23, V30, V32):
        path = folder / 'REPORT_MANIFEST.json'; m = read_json(path)
        unsigned = {k: v for k, v in m.items() if k != 'sha256'}
        assert digest(unsigned) == m['sha256']
        for rel, h in m['files'].items(): assert sha(ROOT / rel) == h, rel
        bind(path); old_manifests[folder.name] = dict(path=str(path), sha256=sha(path), files_verified=len(m['files']))
    for path in (base_path, split_path, V30 / 'experiment_lock.json', V23 / 'preparation_lock.json',
                 ROOT / 'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',
                 V32 / 'NEXT_EXPERIMENT_PLAN_TH.md', PROTOCOL): bind(path)
    index_path = ROOT / 'results/rf_inner_device_v4/train_device_features/index.json'
    bind(index_path); cache_index = {r['file_id']: r for r in read_json(index_path)}
    # Only the original train5 raw CSVs/caches are opened. No outer-held feature data.
    raw_checks = []
    for r in records:
        path = Path(base['data_root']) / r['source_file']; bind(path, r['sha256'])
        assert path.stat().st_size == r['bytes']
        ci = cache_index[r['file_id']]
        assert ci['source_file'] == r['source_file'] and ci['source_sha256'] == r['sha256']
        for name, h in ci['files'].items(): bind(Path(ci['folder']) / name, h)
        bind(Path(ci['folder']) / 'source_identity.json')
        raw_checks.append(dict(file_id=r['file_id'], device=r['device_id'], class_id=r['class_id'],
                               source_file=r['source_file'], sha256=r['sha256'], cache_files_verified=len(ci['files'])))
    assignments = {}
    for r in records:
        path = V23 / 'assignments' / f"file_{r['file_id']:03d}" / 'rows.npz'
        bind(path); assignments[r['file_id']] = load(path)
    bind(V23 / 'groups/groups.npz'); groups = load(V23 / 'groups/groups.npz')
    pools = {}; pool_table = []; class_counts = {}; quota_plan = []
    for device in train:
        for cls in CLASSES:
            r = next((r for r in records if r['device_id'] == device and r['class_id'] == cls), None)
            if r is None:
                pool_table.append(dict(device=device, class_id=cls, file_id=None, FIT_rows=0, FIT_groups=0, class_present=False)); continue
            a = assignments[r['file_id']]; pos = np.flatnonzero(a['role'] == 0)
            np.testing.assert_array_equal(pos, a['fit_positions'])
            assert np.all(groups['role'][a['group_id']] == a['role'])
            pools[device, cls] = (r, pos)
            pool_table.append(dict(device=device, class_id=cls, file_id=r['file_id'], FIT_rows=len(pos),
                                   FIT_groups=len(np.unique(a['group_id'][pos])), class_present=True))
    for spec in folds:
        name = spec['fold_id']; path = V30 / 'samples' / name / 'rows.npz'; bind(path)
        bind(path.parent / 'identity.json'); ctrl = load(path)
        class_counts[name] = {c: int(np.sum(ctrl['classes'] == i)) for i, c in enumerate(CLASSES)}
        for cls, total in class_counts[name].items():
            cap = {d: len(pools[d, cls][1]) for d in spec['source4_devices'] if (d, cls) in pools}
            quotas = equal_quotas(total, cap)
            for d, q in quotas.items():
                r, at = pools[d, cls]
                quota_plan.append(dict(fold_id=name, class_id=cls, device=d, file_id=r['file_id'],
                                       class_total_budget=total, participating_sources=len(cap), quota=q,
                                       FIT_pool_rows=len(at), FIT_pool_groups=len(np.unique(assignments[r['file_id']]['group_id'][at]))))
        for d in spec['source4_devices']:
            for filename in ('rows.npz', 'identity.json'): bind(V30 / 'cohorts' / d / 'CAL' / filename)
        held = spec['evaluation_devices'][0]
        for filename in ('rows.npz', 'identity.json'): bind(V30 / 'cohorts' / held / 'EVAL' / filename)
        refpath = V30 / 'models' / name / 'rf11/reference.json'; bind(refpath)
        ref = read_json(refpath); bind(ref['model_path'], ref['model_sha256'])
    for path in [*sorted(SOURCE.glob('*.py')), *sorted((ROOT / 'tests/experiments/rf_source_diversity_v33').glob('*.py')),
                 ROOT / 'src/experiments/rf_group_holdout_v24/sampling.py', ROOT / 'src/experiments/rf_coverage_v15/sampling.py',
                 ROOT / 'src/core/overlap.py', ROOT / 'configs/compat/runtime_layout.json']:
        bind(path)
    OUT.mkdir()
    lock = dict(version=33, stage='readiness_only', fit_authorized=False, new_models=0, new_predictions=0,
                original_train_devices=train, device_codes=codes, folds=folds, files=records, classes=CLASSES,
                mask_indices=parent['mask_indices'], active_columns=85, RF_parameters=parent['RF_parameters'],
                quota_plan=quota_plan, class_counts=class_counts, protocol_sha256=sha(PROTOCOL),
                sampling='V24 seeds/policy: uniform without replacement; minimal replacement only if U<=quota; otherwise uniform',
                quota_tie_rule='sorted device names, equal shares largest remainder; fail on insufficient capacity',
                slot_policy='same canonical target in every slot as V30; source device order then V24 chosen-position order',
                source2_control='unchanged V30 selected slots/models; future shared CAL4 versus original CAL2 practical control',
                future_gates=dict(device_FPR=.012, block_FPR=.02, per_class_recall_integer_allowance=.01,
                                  macro_attack_recall_drop=.001, present_type_macro_F1_drop=.01,
                                  mean_FPR_must_reduce=True, paired_group_bootstrap=2000),
                source_role_change='Danmini/Samsung become development source; no independent pilot confirmation claim',
                posthoc_development=True, outer_validation_or_test=False, dataset_modified=False,
                current_reference_changed=False, AE_modified=False, bindings=bindings, parent_manifests=old_manifests,
                runtime=dict(python=platform.python_version(), numpy=np.__version__))
    lock['sha256'] = digest(lock); write_json(OUT / 'preparation_lock.json', lock)
    for path in [*sorted(SOURCE.glob('*.py')), *sorted((ROOT / 'tests/experiments/rf_source_diversity_v33').glob('*.py')), PROTOCOL]:
        dst = OUT / 'source_snapshot' / path.relative_to(ROOT); dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(path, dst)
    save_table('raw_source_checks', raw_checks); save_table('FIT_pool_support', pool_table); save_table('quota_plan', quota_plan)
    selection_records = []; identities = []; readiness = []; units = {}; support = []; cal_support = []
    for spec in folds:
        name = spec['fold_id']; ctrl = load(V30 / 'samples' / name / 'rows.npz'); pieces = []
        for q in (q for q in quota_plan if q['fold_id'] == name):
            r, pool = pools[q['device'], q['class_id']]; a = assignments[r['file_id']]
            positions, record = select_fit(a['group_id'][pool], q['quota'], r['file_id'])
            pieces.append(frame_parts(r, a, pool[positions], codes))
            selection_records.append(dict(**q, policy=record['policy'], selected_patterns=record['new_patterns'],
                                          all_patterns_fit_in_budget=record['all_patterns_fit_in_budget'],
                                          replacements=record['replacements']))
        candidate = ordered_candidate(ctrl, pieces)
        for arm, frame, devices in [('source2', ctrl, spec['fit_devices']), ('source4', candidate, spec['source4_devices'])]:
            identity = inspect_frame(frame, devices, assignments, groups, files, codes, cache_index, lock['mask_indices'])
            if arm == 'source2':
                old = read_json(V30 / 'samples' / name / 'identity.json')
                assert identity['raw_feature_sha256'] == old['raw_feature_sha256']
            folder = OUT / 'samples' / name / arm; folder.mkdir(parents=True)
            np.savez_compressed(folder / 'rows.npz', **frame)
            write_json(folder / 'identity.json', dict(fold_id=name, arm=arm, **identity))
            for p in folder.iterdir(): units[str(p.relative_to(OUT))] = sha(p)
            identities.append(dict(fold_id=name, arm=arm, **identity))
        held = spec['evaluation_devices'][0]; evaluation = load(V30 / 'cohorts' / held / 'EVAL/rows.npz')
        assert np.all(groups['role'][evaluation['group_id']] == 2)
        min_cal = 10**9; cal_groups = []
        for device in spec['source4_devices']:
            cal = load(V30 / 'cohorts' / device / 'CAL/rows.npz')
            assert np.all(cal['classes'] == 0) and np.all(groups['role'][cal['group_id']] == 1)
            assert set(codes[int(x)] for x in np.unique(cal['devices'])) == {device}
            assert held != device
            cal_groups.append(cal['group_id'])
            for b in range(5):
                n = int(np.sum(cal['blocks'] == b)); assert n >= 1000; min_cal = min(n, min_cal)
                cal_support.append(dict(fold_id=name, device=device, block=b, rows=n, meets_min1000=True))
        allcal = np.concatenate(cal_groups)
        for frame in (ctrl, candidate):
            assert not np.intersect1d(frame['group_id'], allcal).size
            assert not np.intersect1d(frame['group_id'], evaluation['group_id']).size
        assert not np.intersect1d(allcal, evaluation['group_id']).size
        for i, cls in enumerate(CLASSES):
            sel = evaluation['classes'] == i
            support.append(dict(fold_id=name, held_device=held, class_id=cls, rows=int(sel.sum()),
                                groups=len(np.unique(evaluation['group_id'][sel])), class_present=bool(sel.any())))
        readiness.append(dict(fold_id=name, held_device=held, source2_devices=spec['fit_devices'],
                              source4_devices=spec['source4_devices'], FIT_rows_each=len(ctrl['classes']),
                              benign_rows_each=int(np.sum(ctrl['classes'] == 0)), classes_each=11,
                              source2_groups=len(np.unique(ctrl['group_id'])), source4_groups=len(np.unique(candidate['group_id'])),
                              exact_target_vector_equal=True, CAL_sources=4, CAL_blocks=20,
                              minimum_CAL_block_rows=min_cal, FIT_CAL_EVAL_group_overlap=0,
                              technical_readiness_passed=True))
        print(json.dumps(dict(status='fold_readiness_checked', **readiness[-1])), flush=True)
    save_table('selection_summary', selection_records); save_table('sample_identities', identities)
    save_table('readiness', readiness); save_table('CAL_block_support', cal_support); save_table('EVAL_support', support)
    targets = {}
    for cls in ('gafgyt_tcp', 'gafgyt_udp', 'mirai_udpplain'):
        subset = [r for r in support if r['class_id'] == cls]
        targets[cls] = dict(rows=sum(r['rows'] for r in subset), groups_by_device={r['held_device']: r['groups'] for r in subset},
                            devices_with_at_least20_rows=sum(r['rows'] >= 20 for r in subset))
    assert all(x['devices_with_at_least20_rows'] >= 2 for x in targets.values())
    frozen = dict(preparation_sha256=lock['sha256'], units=units, before_any_fit=True, new_models=0, new_predictions=0)
    frozen['sha256'] = digest(frozen); write_json(OUT / 'all_selected_rows_frozen.json', frozen)
    # All read-only sources, parent models and CSV/cache identities must stay intact.
    for p, h in bindings.items(): assert sha(p) == h, p
    finding = dict(status='ready_for_step2_training_implementation', readiness_passed=True,
                   source2_and_source4_samples_frozen=6, matched_target_vectors=3, CAL_block_constraints_checked=60,
                   source_CSVs_verified=45, source_feature_cache_files_verified=135,
                   target_support=targets, all_11_classes_every_FIT=True, minimum_CAL_block_rows=min(r['minimum_CAL_block_rows'] for r in readiness),
                   new_models=0, new_predictions=0, new_cutoffs=0, new_model_metrics=0,
                   fit_authorized_in_this_stage=False, outer_validation_or_test=False,
                   dataset_modified=False, current_reference_changed=False, AE_modified=False,
                   caveats=['Ennio/Samsung have no Mirai files; no synthetic class/source support',
                            'TCP/UDP held EVAL contains few independent input groups',
                            'Source4 changes source composition and the selected subset under the prespecified coverage policy',
                            'Readiness is not evidence of improved FPR/Recall or production readiness'])
    write_json(OUT / 'findings.json', finding)
    write_json(OUT / 'workflow_status.json', dict(status='readiness_computed_awaiting_audit', new_models=0, new_predictions=0))
    print(json.dumps(finding), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('command', choices=['prepare']); parser.parse_args()
    prepare()
