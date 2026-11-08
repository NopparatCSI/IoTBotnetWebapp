import json
import numpy as np
from src.common import read_json,write_json,digest,CLASSES
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x,append,joined
from src.experiments.rf_inner_device_v4.data import Features
from src.experiments.rf_group_mask_v10.run import array_sha
from src.experiments.pattern_holdout_v23.common import assignments
from src.diagnostics.feature_coverage_v20.methods import nearest
from multidevice_v1.data import identity_digest
from src.overlap import fingerprints
from .common import OUT,V36,V34,V33,V23,META,load_npz,sample,cohort,seal,save
from .methods import geometry,farthest_order


def source_pool(lock,device,codes):
    record=next(r for r in lock['files'] if r['device_id']==device and r['class_id']=='benign')
    a=load_npz(assignments(record['file_id'])/'rows.npz');at=np.flatnonzero(a['role']==0);parts={k:[] for k in META}
    append(parts,record,a,at,codes);return joined(parts)


def freeze_inputs(lock):
    if (OUT/'all_inputs_frozen.json').exists():raise FileExistsError('Inputs already frozen')
    g=load_npz(V23/'groups/groups.npz');features=Features();units={};source_units={};readiness=[];coverage=[]
    codes=read_json(V33/'preparation_lock.json')['device_codes'];active=np.array([i for i in range(115) if i not in lock['mask_indices']])
    old={s['fold_id']:load_npz(V36/'samples'/s['fold_id']/'rows.npz') for s in lock['folds']}
    quotas={d:set() for d in lock['original_train_devices']}
    for spec in lock['folds']:
        f=old[spec['fold_id']]
        for d in spec['fit_devices']:quotas[d].add(int(np.sum((f['classes']==0)&(f['devices']==codes.index(d)))))
    ranked={}
    def checked(f,role):
        x=load_x(f,features);raw=array_sha(x);masked=x.copy();masked[:,lock['mask_indices']]=0
        assert np.all(g['role'][f['group_id']]==role);np.testing.assert_array_equal(fingerprints(masked,'<f4'),g['hashes'][f['group_id']]);return x,raw
    def persist(dst,f,role):
        if dst.exists():raise FileExistsError('Partial input preserved')
        x,raw=checked(f,role);dst.mkdir(parents=True);np.savez_compressed(dst/'rows.npz',**f)
        identity=dict(rows=len(x),groups=len(np.unique(f['group_id'])),identity_sha256=identity_digest(f),raw_feature_sha256=raw,role=role,
            class_counts={c:int(np.sum(f['classes']==i)) for i,c in enumerate(CLASSES)})
        write_json(dst/'identity.json',identity);seal(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json');return identity
    try:
        # Source-only FIT ranking is computed and frozen before any CAL/EVAL X access.
        for d in lock['original_train_devices']:
            f=source_pool(lock,d,codes);x,raw=checked(f,0);unique,first,z=geometry(x,f['group_id'],active)
            order=farthest_order(z,max(quotas[d]));folder=OUT/'benign_selection'/d
            if folder.exists():raise FileExistsError('Partial selector preserved')
            folder.mkdir(parents=True);np.savez_compressed(folder/'pool_rows.npz',**f)
            np.savez_compressed(folder/'geometry_and_order.npz',group_ids=unique,representative_positions=first,z=z,order=order)
            write_json(folder/'identity.json',dict(device=d,FIT_rows=len(x),FIT_patterns=len(unique),raw_feature_sha256=raw,geometry_sha256=array_sha(z),
                max_quota=max(quotas[d]),quotas=sorted(quotas[d]),only_FIT_benign=True,other_source_basis_not_used=True))
            seal(folder,lock);source_units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json');ranked[d]=(f,unique,first,z,order)
            print(json.dumps(dict(status='source_FIT_ranking_frozen',device=d,pool_rows=len(x),patterns=len(unique),quota=max(quotas[d]))),flush=True)
        for spec in lock['folds']:
            name=spec['fold_id'];before=old[name];f={k:v.copy() for k,v in before.items()};normal=before['classes']==0
            for d in spec['fit_devices']:
                slots=np.flatnonzero(normal&(before['devices']==codes.index(d)));pool,unique,first,z,order=ranked[d];n=len(slots);chosen=first[order[:n]]
                for k in META:f[k][slots]=pool[k][chosen]
                old_groups=before['group_id'][slots];ix=np.searchsorted(unique,old_groups);np.testing.assert_array_equal(unique[ix],old_groups)
                _,old_distance=nearest(z.astype(np.float32),z[ix].astype(np.float32));_,new_distance=nearest(z.astype(np.float32),z[order[:n]].astype(np.float32))
                coverage.append(dict(fold_id=name,device=d,quota=n,FIT_rows=len(pool['classes']),FIT_patterns=len(unique),old_selected_patterns=len(np.unique(old_groups)),new_selected_patterns=len(np.unique(f['group_id'][slots])),
                    old_max_radius=float(old_distance.max()),new_max_radius=float(new_distance.max()),old_mean_pattern_distance=float(old_distance.mean()),new_mean_pattern_distance=float(new_distance.mean()),
                    old_q95_pattern_distance=float(np.quantile(old_distance,.95)),new_q95_pattern_distance=float(np.quantile(new_distance,.95)),geometry_source_FIT_only=True))
            for k in META:np.testing.assert_array_equal(f[k][~normal],before[k][~normal])
            np.testing.assert_array_equal(f['classes'],before['classes']);assert int(normal.sum())==5198
            assert len(np.unique(np.rec.fromarrays([f['file_id'],f['row_index']])))==len(f['classes'])
            persist(sample(name),f,0)
            readiness.append(dict(fold_id=name,held_device=spec['evaluation_devices'][0],rows=len(f['classes']),benign_rows=5198,
                exact_attack_slots_preserved=True,exact_target_vector_preserved=True,source_quotas_unchanged=True,benign_patterns=len(np.unique(f['group_id'][normal]))))
        frozen=dict(experiment_sha256=lock['sha256'],source_units=source_units,sample_units=dict(units),
                    before_CAL_EVAL_feature_access=True,before_first_fit=True,source_bases_independent=True)
        frozen['sha256']=digest(frozen);write_json(OUT/'all_benign_selections_frozen.json',frozen)
        save('FIT_geometry_coverage',coverage)
        frames={}
        for d in lock['original_train_devices']:
            for role in (('CAL','EVAL') if d in {s['evaluation_devices'][0] for s in lock['folds']} else ('CAL',)):
                f=load_npz(V34/'cohorts'/d/role/'rows.npz');frames[d,role]=f;ident=persist(cohort(d,role),f,1 if role=='CAL' else 2)
                assert ident['raw_feature_sha256']==read_json(V34/'cohorts'/d/role/'identity.json')['raw_feature_sha256']
        for spec in lock['folds']:
            f=load_npz(sample(spec['fold_id'])/'rows.npz');held=spec['evaluation_devices'][0]
            assert held not in spec['fit_devices'] and not np.intersect1d(f['group_id'],frames[held,'EVAL']['group_id']).size
            for d in spec['calibration_devices']:
                assert not np.intersect1d(f['group_id'],frames[d,'CAL']['group_id']).size
                assert all(np.sum(frames[d,'CAL']['blocks']==b)>=1000 for b in range(5))
        save('readiness',readiness);rec=dict(experiment_sha256=lock['sha256'],units=units,before_first_fit=True,samples=3,cohorts=8,
            selections_frozen_sha256=sha256(OUT/'all_benign_selections_frozen.json'))
        rec['sha256']=digest(rec);write_json(OUT/'all_inputs_frozen.json',rec)
    finally:features.close()
    print('{"status":"inputs_frozen","samples":3,"cohorts":8,"selector_sources":5}',flush=True)
