import json
import numpy as np
from src.common import read_json,write_json,digest,CLASSES
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x,append,joined
from src.experiments.rf_learning_curve_v16.run import inputs
from src.experiments.pattern_holdout_v23.common import assignments
from src.overlap import fingerprints
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from .common import OUT,V24,V23,META,load_npz,seal,cohort,sample,save


def build_cohort(lock,device,role):
    _,m=inputs();code=1 if role=='CAL' else 2;parts={k:[] for k in META}
    for r in lock['files']:
        if r['device_id']!=device or (code==1 and r['class_id']!='benign'):continue
        a=load_npz(assignments(r['file_id'])/'rows.npz');append(parts,r,a,np.flatnonzero(a['role']==code),sorted(m['devices']))
    return joined(parts)


def freeze_inputs(lock):
    if (OUT/'all_inputs_frozen.json').exists():raise FileExistsError('Inputs already frozen')
    parent=load_npz(V24/'samples/coverage10k/rows.npz');_,m=inputs();codes=sorted(m['devices']);groups=load_npz(V23/'groups/groups.npz');features=Features();units={};support=[];readiness=[];frames={}
    def persist(folder,f,role):
        if folder.exists():raise FileExistsError('Partial input preserved')
        x=load_x(f,features);assert np.all(groups['role'][f['group_id']]==role)
        masked=x.copy();masked[:,lock['mask_indices']]=0;np.testing.assert_array_equal(fingerprints(masked,'<f4'),groups['hashes'][f['group_id']])
        folder.mkdir(parents=True);np.savez_compressed(folder/'rows.npz',**f);write_json(folder/'identity.json',dict(rows=len(x),groups=len(np.unique(f['group_id'])),identity_sha256=identity_digest(f),raw_feature_sha256=array_sha(x),role=role,class_counts={c:int(np.sum(f['classes']==i)) for i,c in enumerate(CLASSES)}));seal(folder,lock);units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json')
    try:
        for device in lock['original_train_devices']:
            for role in ('CAL','EVAL'):
                f=build_cohort(lock,device,role);frames[device,role]=f;persist(cohort(device,role),f,1 if role=='CAL' else 2)
                for i,c in enumerate(CLASSES):
                    sel=f['classes']==i;support.append(dict(device=device,role=role,class_id=c,rows=int(sel.sum()),groups=len(np.unique(f['group_id'][sel]))))
        for spec in lock['folds']:
            f={k:v[np.isin(parent['devices'],[codes.index(d) for d in spec['fit_devices']])] for k,v in parent.items()};persist(sample(spec['fold_id']),f,0)
            observed=set(map(int,np.unique(f['classes'])));assert 0 in observed and any(x>0 for x in observed)
            assert set(codes[int(x)] for x in np.unique(f['devices']))==set(spec['fit_devices'])
            minimum=min(int(np.sum(frames[d,'CAL']['blocks']==b)) for d in spec['calibration_devices'] for b in range(5));assert minimum>=1000
            for d in spec['evaluation_devices']:
                assert d not in spec['fit_devices'];assert not np.intersect1d(f['group_id'],frames[d,'EVAL']['group_id']).size
                assert all(not np.intersect1d(frames[s,'CAL']['group_id'],frames[d,'EVAL']['group_id']).size for s in spec['calibration_devices'])
            readiness.append(dict(fold_id=spec['fold_id'],inner=spec['inner'],fit_devices=spec['fit_devices'],evaluation_devices=spec['evaluation_devices'],fit_rows=len(f['classes']),benign_rows=int(np.sum(f['classes']==0)),observed_RF11_classes=[CLASSES[i] for i in sorted(observed)],absent_RF11_classes=[c for i,c in enumerate(CLASSES) if i not in observed],minimum_CAL_block_rows=minimum,group_overlap_FIT_CAL_EVAL=0))
    finally:features.close()
    save('cohort_support',support);save('readiness',readiness);r=dict(experiment_sha256=lock['sha256'],units=units,before_first_fit=True,sample_bundles=4,cohort_bundles=10,confirmation_inference_deferred_until_inner_pass=True);r['sha256']=digest(r);write_json(OUT/'all_inputs_frozen.json',r);print(json.dumps(dict(status='inputs_frozen',readiness=readiness)),flush=True)
