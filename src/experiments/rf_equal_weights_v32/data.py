import json
import numpy as np
from src.common import read_json,write_json,digest,CLASSES
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from src.overlap import fingerprints
from .common import OUT,V30,V23,META,load_npz,sample,cohort,seal,save
from .methods import fixed_weights,targets


def freeze_inputs(lock):
    g=load_npz(V23/'groups/groups.npz');features=Features();units={};readiness=[]
    def persist(dst,f,role,weights=None):
        if dst.exists():raise FileExistsError('Partial input preserved')
        x=load_x(f,features);masked=x.copy();masked[:,lock['mask_indices']]=0;np.testing.assert_array_equal(fingerprints(masked,'<f4'),g['hashes'][f['group_id']]);assert np.all(g['role'][f['group_id']]==role);dst.mkdir(parents=True);np.savez_compressed(dst/'rows.npz',**f)
        ident=dict(rows=len(f['classes']),groups=len(np.unique(f['group_id'])),role=role,identity_sha256=identity_digest(f),raw_feature_sha256=array_sha(x))
        if weights is not None:
            w,counts=weights;np.savez_compressed(dst/'weights.npz',sample_weight=w,canonical_classes=f['classes'],binary_classes=targets(f['classes'],'binary'),class_counts=counts)
            mass=np.bincount(f['classes'].astype(int),weights=w,minlength=11);np.testing.assert_allclose(mass,np.repeat(len(w)/11,11),rtol=1e-10,atol=1e-8);ident.update(weight_sha256=array_sha(w),weight_dtype=str(w.dtype),weight_rows=len(w),class_counts=counts.tolist(),global_weight_mass=mass.tolist(),global_benign_fraction=float(mass[0]/mass.sum()))
        write_json(dst/'identity.json',ident);seal(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json');return ident
    try:
        cohorts={}
        for d in lock['source_devices']:
            for role in ('CAL','EVAL'):
                f=load_npz(V30/'cohorts'/d/role/'rows.npz');cohorts[d,role]=f;persist(cohort(d,role),f,1 if role=='CAL' else 2)
        for spec in lock['folds']:
            name=spec['fold_id'];f=load_npz(V30/'samples'/name/'rows.npz');w,c=fixed_weights(f['classes']);ident=persist(sample(name),f,0,(w,c));held=spec['evaluation_devices'][0]
            for d in spec['calibration_devices']:
                assert d!=held and not np.intersect1d(f['group_id'],cohorts[d,'CAL']['group_id']).size
                assert all(np.sum(cohorts[d,'CAL']['blocks']==b)>=1000 for b in range(5))
            assert not np.intersect1d(f['group_id'],cohorts[held,'EVAL']['group_id']).size
            readiness.append(dict(fold_id=name,held_device=held,fit_devices=spec['fit_devices'],fit_rows=len(w),benign_rows=int(c[0]),class_counts=c.tolist(),weight_sha256=ident['weight_sha256'],global_weight_mass=ident['global_weight_mass'],global_benign_fraction=ident['global_benign_fraction'],class_weight=None))
    finally:features.close()
    save('weight_readiness',readiness);r=dict(experiment_sha256=lock['sha256'],units=units,before_first_fit=True,samples=3,cohorts=6,weights_FIT_only=True,identical_weight_vector_for_both_arms=True);r['sha256']=digest(r);write_json(OUT/'all_inputs_weights_frozen.json',r);print(json.dumps(dict(status='inputs_weights_frozen',folds=readiness)),flush=True)
