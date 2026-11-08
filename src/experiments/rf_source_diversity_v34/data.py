import numpy as np
from src.common import read_json, write_json, digest, CLASSES
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x
from src.experiments.rf_inner_device_v4.data import Features
from src.experiments.rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from src.overlap import fingerprints
from .common import OUT, V33, V30, V23, META, sample, cohort, load_npz, seal, save


def freeze_inputs(lock):
    if (OUT / 'all_inputs_frozen.json').exists(): raise FileExistsError('Inputs already frozen')
    groups = load_npz(V23 / 'groups/groups.npz'); features = Features(); units = {}; readiness = []
    def persist(dst, frame, role):
        if dst.exists(): raise FileExistsError('Partial input preserved')
        x = load_x(frame, features); masked = x.copy(); masked[:, lock['mask_indices']] = 0
        assert np.all(groups['role'][frame['group_id']] == role)
        np.testing.assert_array_equal(fingerprints(masked, '<f4'), groups['hashes'][frame['group_id']])
        ident = dict(rows=len(x), groups=len(np.unique(frame['group_id'])), role=role,
                     raw_feature_sha256=array_sha(x), identity_sha256=identity_digest(frame),
                     class_counts={c:int(np.sum(frame['classes']==i)) for i,c in enumerate(CLASSES)})
        dst.mkdir(parents=True); np.savez_compressed(dst / 'rows.npz', **frame)
        write_json(dst / 'identity.json', ident); seal(dst, lock)
        units[str(dst.relative_to(OUT))] = sha256(dst / 'completion.json'); return ident
    try:
        frames = {}
        for d in lock['original_train_devices']:
            roles = ('CAL', 'EVAL') if d in {s['evaluation_devices'][0] for s in lock['folds']} else ('CAL',)
            for role in roles:
                f = load_npz(V30 / 'cohorts' / d / role / 'rows.npz'); frames[d,role]=f
                ident = persist(cohort(d,role), f, 1 if role=='CAL' else 2)
                assert ident['raw_feature_sha256']==read_json(V30/'cohorts'/d/role/'identity.json')['raw_feature_sha256']
        for spec in lock['folds']:
            name=spec['fold_id']; held=spec['evaluation_devices'][0]; fits={}
            for arm in ('source2','source4'):
                f=load_npz(V33/'samples'/name/arm/'rows.npz'); fits[arm]=f
                ident=persist(sample(name,arm),f,0)
                assert ident['raw_feature_sha256']==read_json(V33/'samples'/name/arm/'identity.json')['raw_feature_sha256']
            np.testing.assert_array_equal(fits['source2']['classes'],fits['source4']['classes'])
            for arm,f in fits.items():
                expected=spec['source2_devices'] if arm=='source2' else spec['fit_devices']
                codes=read_json(V33/'preparation_lock.json')['device_codes']
                assert set(codes[int(v)] for v in np.unique(f['devices']))==set(expected)
                assert not np.intersect1d(f['group_id'],frames[held,'EVAL']['group_id']).size
                for d in spec['calibration_devices']:
                    assert d!=held and not np.intersect1d(f['group_id'],frames[d,'CAL']['group_id']).size
                    assert not np.intersect1d(frames[d,'CAL']['group_id'],frames[held,'EVAL']['group_id']).size
                    assert all(np.sum(frames[d,'CAL']['blocks']==b)>=1000 for b in range(5))
            readiness.append(dict(fold_id=name,held_device=held,rows_each=len(fits['source2']['classes']),
                                  source2_devices=spec['source2_devices'],source4_devices=spec['fit_devices'],
                                  benign_rows_each=int(np.sum(fits['source2']['classes']==0)),
                                  canonical_slots_equal=True,FIT_CAL_EVAL_group_overlap=0))
    finally: features.close()
    save('readiness',readiness)
    r=dict(experiment_sha256=lock['sha256'],units=units,before_first_fit=True,samples=6,cohorts=8)
    r['sha256']=digest(r);write_json(OUT/'all_inputs_frozen.json',r)
    print('{"status":"inputs_frozen","samples":6,"cohorts":8}',flush=True)
