from time import perf_counter
START = perf_counter()
import argparse
import gc
import json
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from src.common import read_json, write_json
from src.benchmark_protocol import sha256, verify_record
from src.multiclass import predict_class_probabilities
from src.experiments.rf_group_mask_v10.pipeline import MaskMIH
from src.experiments.rf_learning_curve_v16.resources import peak_rss_bytes
from multidevice_v1.data import identity_digest
from rf_group_mask_v10.run import array_sha
from .common import OUT, ARMS, META, verify, seal, check, load_npz, cohort, score_folder
from .data import load_x

def fit(arm, lock):
    folder = OUT / 'models' / arm
    if (folder / 'completion.json').exists():
        check(folder, lock); return
    if folder.exists():
        raise FileExistsError('Partial model preserved')
    frozen = verify_record(read_json(OUT / 'all_inputs_frozen.json'))
    assert frozen['before_first_fit'] and frozen['experiment_sha256'] == lock['sha256']
    sample = OUT / 'samples' / arm; check(sample, lock)
    frame = load_npz(sample / 'rows.npz'); ident = read_json(sample / 'identity.json')
    x = load_x(frame); before = array_sha(x)
    assert before == ident['raw_feature_sha256'] and identity_digest(frame) == ident['identity_sha256']
    params = dict(lock['RF_parameters']); params['n_jobs'] = 2
    pipe = Pipeline([('mask', MaskMIH(tuple(lock['mask_indices']))),
                     ('rf', RandomForestClassifier(**params))])
    folder.mkdir(parents=True)
    print(json.dumps(dict(status='fit_started', arm=arm, rows=len(x), active_columns=85)), flush=True)
    start = perf_counter(); pipe.fit(x, frame['classes']); seconds = perf_counter() - start
    pipe['rf'].n_jobs = 1
    assert pipe['rf'].get_params() == lock['RF_parameters'] and array_sha(x) == before
    assert np.array_equal(pipe['rf'].classes_, np.arange(11))
    for tree in pipe['rf'].estimators_:
        root = tree.tree_.value[0, 0]
        np.testing.assert_allclose(root/root.sum(), np.repeat(1/11, 11), rtol=1e-8, atol=1e-8)
        assert not np.isin(tree.tree_.feature, lock['mask_indices']).any()
    path = folder / 'model.joblib'; joblib.dump(pipe, path, compress=3)
    restored = joblib.load(path)
    probe = x[np.linspace(0, len(x)-1, min(500, len(x)), dtype=int)]
    np.testing.assert_array_equal(pipe.predict_proba(probe), restored.predict_proba(probe))
    changed = probe.copy(); changed[:, lock['mask_indices']] = 123456
    np.testing.assert_array_equal(pipe.predict_proba(probe), pipe.predict_proba(changed))
    record = dict(arm=arm, fit_id='fit_07', fit_devices=lock['definition']['fit_devices'],
                  fit_rows=len(x), benign_rows=int(np.sum(frame['classes'] == 0)),
                  fit_identity_sha256=ident['identity_sha256'], raw_training_x_sha256=before,
                  model_path=str(path), model_sha256=sha256(path), model_bytes=path.stat().st_size,
                  RF_parameters=lock['RF_parameters'], mask_indices=lock['mask_indices'],
                  active_columns=85, HH_jit_mean_active=True, extra_sample_weight=False,
                  fit_seconds=seconds, worker_seconds=perf_counter()-START,
                  worker_peak_RSS_bytes=peak_rss_bytes(),
                  sample_completion_sha256=sha256(sample / 'completion.json'),
                  all_inputs_frozen_sha256=sha256(OUT / 'all_inputs_frozen.json'),
                  roundtrip_and_mask_invariance=True, balanced_root_mass_trees_checked=300)
    write_json(folder / 'reference.json', record); seal(folder, lock)
    print(json.dumps(dict(status='model_ready', arm=arm, fit_seconds=seconds,
                         model_MiB=record['model_bytes']/2**20)), flush=True)

def predict(arm, device, role, lock, audit=False):
    folder = score_folder(arm, device, role, audit)
    if (folder / 'completion.json').exists():
        check(folder, lock); return
    if folder.exists():
        raise FileExistsError('Partial score unit preserved')
    assert device in lock['definition']['excluded_devices'] and role in ('calibration', 'evaluation')
    ref = read_json(OUT / 'models' / arm / 'reference.json')
    check(OUT / 'models' / arm, lock); check(cohort(device, role), lock)
    assert sha256(ref['model_path']) == ref['model_sha256']
    pipe = joblib.load(ref['model_path']); frame = load_npz(cohort(device, role) / 'rows.npz')
    ident = read_json(cohort(device, role) / 'identity.json'); x = load_x(frame)
    before = array_sha(x)
    assert before == ident['raw_feature_sha256'] and identity_digest(frame) == ident['identity_sha256']
    start = perf_counter(); probabilities, outputs = predict_class_probabilities(pipe, x, 5000)
    seconds = perf_counter() - start; del probabilities
    assert array_sha(x) == before
    result = dict(**frame, scores=outputs['attack_score'], closed_set=outputs['closed_set'],
                  candidate_class=outputs['candidate_class'], candidate_score=outputs['candidate_score'],
                  class_margin=outputs['class_margin'])
    if audit:
        old = load_npz(score_folder(arm, device, role) / 'scores.npz')
        assert set(old) == set(result)
        for k in old:
            np.testing.assert_array_equal(old[k], result[k])
    folder.mkdir(parents=True)
    if not audit:
        np.savez_compressed(folder / 'scores.npz', **result)
    write_json(folder / 'performance.json', dict(arm=arm, device=device, role=role, rows=len(x),
               model_sha256=ref['model_sha256'], cohort_completion_sha256=sha256(cohort(device, role) / 'completion.json'),
               score_seconds=seconds, worker_seconds=perf_counter()-START,
               worker_peak_RSS_bytes=peak_rss_bytes(), full_score_reproduced=audit,
               raw_feature_sha256=before, original_role='train'))
    seal(folder, lock)
    print(json.dumps(dict(status='score_reproduced' if audit else 'scores_ready',
                         arm=arm, device=device, role=role, rows=len(x))), flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('command', choices=('fit', 'score', 'audit-score'))
    p.add_argument('arm', choices=ARMS); p.add_argument('device', nargs='?')
    p.add_argument('role', nargs='?', choices=('calibration', 'evaluation'))
    a = p.parse_args(); lock = verify()
    if a.command == 'fit': fit(a.arm, lock)
    else:
        assert a.device and a.role
        predict(a.arm, a.device, a.role, lock, a.command == 'audit-score')
