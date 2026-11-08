import numpy as np
from src.common import read_json,write_json,digest,CLASSES
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x
from src.experiments.rf_inner_device_v4.data import Features
from src.experiments.rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from src.overlap import fingerprints
from .common import OUT,V33,V34,V23,META,load_npz,sample,cohort,seal,save
from .methods import hybrid_rows


def freeze_inputs(lock):
    if (OUT/'all_inputs_frozen.json').exists():raise FileExistsError('Inputs already frozen')
    g=load_npz(V23/'groups/groups.npz');features=Features();units={};records=[]
    def persist(dst,f,role):
        if dst.exists():raise FileExistsError('Partial inputs preserved')
        x=load_x(f,features);raw=array_sha(x);x[:,lock['mask_indices']]=0
        np.testing.assert_array_equal(fingerprints(x,'<f4'),g['hashes'][f['group_id']]);assert np.all(g['role'][f['group_id']]==role)
        dst.mkdir(parents=True);np.savez_compressed(dst/'rows.npz',**f)
        identity=dict(rows=len(x),groups=len(np.unique(f['group_id'])),identity_sha256=identity_digest(f),raw_feature_sha256=raw,role=role,
                      class_counts={c:int(np.sum(f['classes']==i)) for i,c in enumerate(CLASSES)})
        write_json(dst/'identity.json',identity);seal(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json');return identity
    try:
        frames={}
        for d in lock['original_train_devices']:
            for role in (('CAL','EVAL') if d in {s['evaluation_devices'][0] for s in lock['folds']} else ('CAL',)):
                f=load_npz(V34/'cohorts'/d/role/'rows.npz');frames[d,role]=f;identity=persist(cohort(d,role),f,1 if role=='CAL' else 2)
                assert identity['raw_feature_sha256']==read_json(V34/'cohorts'/d/role/'identity.json')['raw_feature_sha256']
        codes=read_json(V33/'preparation_lock.json')['device_codes']
        for spec in lock['folds']:
            name=spec['fold_id'];a,b=[load_npz(V33/'samples'/name/arm/'rows.npz') for arm in ('source2','source4')]
            f=hybrid_rows(a,b);normal=a['classes']==0
            for k in META:np.testing.assert_array_equal(f[k][~normal],a[k][~normal]);np.testing.assert_array_equal(f[k][normal],b[k][normal])
            assert len(np.unique(np.rec.fromarrays([f['file_id'],f['row_index']])))==len(f['classes'])
            assert set(codes[int(d)] for d in np.unique(f['devices'][normal]))==set(spec['fit_devices'])
            assert set(codes[int(d)] for d in np.unique(f['devices'][~normal]))==set(spec['source2_devices'])
            held=spec['evaluation_devices'][0];assert not np.intersect1d(f['group_id'],frames[held,'EVAL']['group_id']).size
            for d in spec['calibration_devices']:
                assert d!=held and not np.intersect1d(f['group_id'],frames[d,'CAL']['group_id']).size
                assert all(np.sum(frames[d,'CAL']['blocks']==block)>=1000 for block in range(5))
            ident=persist(sample(name),f,0)
            assert ident['class_counts']==read_json(V34/'samples'/name/'source2/identity.json')['class_counts']
            records.append(dict(fold_id=name,held_device=held,rows=len(f['classes']),benign_rows=int(normal.sum()),
                                benign_sources=spec['fit_devices'],attack_sources=spec['source2_devices'],
                                exact_attack_slots_preserved=True,exact_source4_benign_slots_used=True,FIT_CAL_EVAL_group_overlap=0))
    finally:features.close()
    save('readiness',records);r=dict(experiment_sha256=lock['sha256'],units=units,before_first_fit=True,samples=3,cohorts=8)
    r['sha256']=digest(r);write_json(OUT/'all_inputs_frozen.json',r);print('{"status":"inputs_frozen","samples":3,"cohorts":8}',flush=True)
