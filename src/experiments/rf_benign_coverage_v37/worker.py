import argparse, hashlib, json
from time import perf_counter
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from src.common import read_json, write_json
from src.benchmark_protocol import sha256, verify_record
from src.experiments.rf_group_mask_v10.pipeline import MaskMIH
from src.experiments.rf_group_holdout_v24.data import load_x
from src.experiments.rf_learning_curve_v16.resources import peak_rss_bytes
from src.experiments.rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from src.experiments.rf_binary_inner_v30.methods import outputs
from .common import OUT, V30, V34, verify, fold, sample, cohort, modeldir, scoredir, load_npz, seal, check


def bootstrap_identity(pipe, labels, mask):
    seeds=np.array([t.random_state for t in pipe['rf'].estimators_],np.int64);h=hashlib.sha256()
    for tree in pipe['rf'].estimators_:
        draws=np.random.RandomState(tree.random_state).randint(0,len(labels),len(labels))
        h.update(draws.astype('<i8').tobytes())
        # With balanced_subsample, every represented class has equal root mass.
        counts=np.bincount(labels[draws],minlength=11); represented=counts>0
        root=tree.tree_.value[0,0]; actual=root/root.sum()
        expected=represented.astype(float)/represented.sum()
        np.testing.assert_allclose(actual,expected,rtol=1e-8,atol=1e-8)
        assert not np.isin(tree.tree_.feature,mask).any()
    return dict(tree_random_states_sha256=array_sha(seeds),bootstrap_draws_sha256=h.hexdigest(),
                balanced_bootstrap_roots_and_mask_checked=len(seeds))


def fit(name,lock):
    spec=fold(lock,name);dst=modeldir(name)
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Partial model preserved')
    frozen=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert frozen['before_first_fit'] and frozen['experiment_sha256']==lock['sha256']
    check(sample(name),lock);f=load_npz(sample(name)/'rows.npz');ident=read_json(sample(name)/'identity.json')
    x=load_x(f);before=array_sha(x);assert before==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256']
    pipe=Pipeline([('mask',MaskMIH(tuple(lock['mask_indices']))),('rf',RandomForestClassifier(**dict(lock['RF_parameters'],n_jobs=2)))])
    dst.mkdir(parents=True);print(json.dumps(dict(status='fit_started',fold=name,rows=len(x),sources=4)),flush=True)
    start=perf_counter();pipe.fit(x,f['classes']);seconds=perf_counter()-start;pipe['rf'].n_jobs=1
    assert pipe['rf'].get_params()==lock['RF_parameters'] and array_sha(x)==before
    stats=bootstrap_identity(pipe,f['classes'],lock['mask_indices'])
    oldref=read_json(V30/'models'/name/'rf11/reference.json');assert sha256(oldref['model_path'])==oldref['model_sha256']
    old=joblib.load(oldref['model_path']);oldstats=bootstrap_identity(old,f['classes'],lock['mask_indices'])
    assert stats==oldstats
    # Exact target slots imply the same canonical targets in every bootstrap draw.
    oldf=load_npz(V34/'samples'/name/'source2/rows.npz');np.testing.assert_array_equal(f['classes'],oldf['classes'])
    path=dst/'model.joblib';joblib.dump(pipe,path,compress=3);restored=joblib.load(path)
    probe=x[np.linspace(0,len(x)-1,300,dtype=int)];pp=pipe.predict_proba(probe)
    np.testing.assert_array_equal(pp,restored.predict_proba(probe));changed=probe.copy();changed[:,lock['mask_indices']]=123456
    np.testing.assert_array_equal(pp,pipe.predict_proba(changed))
    ref=dict(fold_id=name,arm='coverage',fit_devices=spec['fit_devices'],attack_fit_devices=spec['source2_devices'],fit_rows=len(x),benign_rows=int(np.sum(f['classes']==0)),
             training_classes=pipe['rf'].classes_.tolist(),canonical_class_counts=ident['class_counts'],
             model_path=str(path),model_sha256=sha256(path),model_bytes=path.stat().st_size,
             fit_identity_sha256=ident['identity_sha256'],raw_training_x_sha256=before,RF_parameters=lock['RF_parameters'],
             mask_indices=lock['mask_indices'],fit_seconds=seconds,worker_peak_RSS_bytes=peak_rss_bytes(),
             paired_V30_model_sha256=oldref['model_sha256'],paired_bootstrap_and_target_identity_equal=True,
             all_inputs_frozen_sha256=sha256(OUT/'all_inputs_frozen.json'),roundtrip_and_mask_invariance=True,
             extra_sample_weight=False,**stats)
    write_json(dst/'reference.json',ref);seal(dst,lock)
    print(json.dumps(dict(status='model_ready',fold=name,fit_seconds=seconds,paired_bootstrap_equal=True)),flush=True)


def score(name,arm,device,role,lock,audit=False):
    spec=fold(lock,name);assert role in ('CAL','EVAL') and device in spec['calibration_devices' if role=='CAL' else 'evaluation_devices']
    dst=scoredir(name,device,role,audit)
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Partial scores preserved')
    check(modeldir(name),lock);check(cohort(device,role),lock)
    ref=read_json(modeldir(name)/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256']
    pipe=joblib.load(ref['model_path']);f=load_npz(cohort(device,role)/'rows.npz');ident=read_json(cohort(device,role)/'identity.json')
    x=load_x(f);before=array_sha(x);assert before==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256']
    parts={};start=perf_counter()
    for at in range(0,len(x),5000):
        r=outputs(pipe.predict_proba(x[at:at+5000]),pipe['rf'].classes_,'rf11')
        for k,v in r.items():parts.setdefault(k,[]).append(v)
    result=dict(f,**{k:np.concatenate(v) for k,v in parts.items()});assert array_sha(x)==before
    if audit:
        old=load_npz(scoredir(name,device,role)/'scores.npz');assert set(old)==set(result)
        for k,v in result.items():np.testing.assert_array_equal(v,old[k])
    dst.mkdir(parents=True)
    if not audit:np.savez_compressed(dst/'scores.npz',**result)
    write_json(dst/'performance.json',dict(fold_id=name,arm=arm,device=device,role=role,rows=len(x),
               model_sha256=ref['model_sha256'],raw_feature_sha256=before,score_seconds=perf_counter()-start,
               worker_peak_RSS_bytes=peak_rss_bytes(),full_score_reproduced=audit));seal(dst,lock)
    print(json.dumps(dict(status='score_reproduced' if audit else 'scores_ready',fold=name,arm=arm,device=device,role=role,rows=len(x))),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('fit','score','audit-score'));p.add_argument('fold');p.add_argument('arm',choices=('coverage',));p.add_argument('device',nargs='?');p.add_argument('role',nargs='?',choices=('CAL','EVAL'))
    a=p.parse_args();lock=verify()
    if a.command=='fit':assert a.arm=='coverage';fit(a.fold,lock)
    else:score(a.fold,a.arm,a.device,a.role,lock,a.command=='audit-score')
