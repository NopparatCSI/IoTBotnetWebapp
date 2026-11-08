import argparse,json
from time import perf_counter
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from src.common import read_json,write_json
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_group_mask_v10.pipeline import MaskMIH
from src.experiments.rf_group_holdout_v24.data import load_x
from src.experiments.rf_learning_curve_v16.resources import peak_rss_bytes
from rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from .common import OUT,ARMS,verify,fold,sample,cohort,modeldir,scoredir,load_npz,seal,check
from .methods import targets,outputs


def fit(name,arm,lock):
    spec=fold(lock,name);dst=modeldir(name,arm)
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Partial model preserved')
    frozen=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert frozen['before_first_fit'] and frozen['experiment_sha256']==lock['sha256']
    if not spec['inner']:assert arm=='binary' and read_json(OUT/'inner_decision.json')['primary_passed']
    check(sample(name),lock);f=load_npz(sample(name)/'rows.npz');ident=read_json(sample(name)/'identity.json');x=load_x(f);before=array_sha(x);assert before==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256']
    y=targets(f['classes'],arm);params=dict(lock['RF_parameters'],n_jobs=2);pipe=Pipeline([('mask',MaskMIH(tuple(lock['mask_indices']))),('rf',RandomForestClassifier(**params))]);dst.mkdir(parents=True)
    print(json.dumps(dict(status='fit_started',fold=name,arm=arm,rows=len(x),canonical_classes=len(np.unique(f['classes'])),training_classes=len(np.unique(y)))),flush=True)
    start=perf_counter();pipe.fit(x,y);seconds=perf_counter()-start;pipe['rf'].n_jobs=1
    assert pipe['rf'].get_params()==lock['RF_parameters'] and array_sha(x)==before
    for t in pipe['rf'].estimators_:
        root=t.tree_.value[0,0];np.testing.assert_allclose(root/root.sum(),np.repeat(1/len(root),len(root)),rtol=1e-8,atol=1e-8);assert not np.isin(t.tree_.feature,lock['mask_indices']).any()
    path=dst/'model.joblib';joblib.dump(pipe,path,compress=3);restored=joblib.load(path);probe=x[np.linspace(0,len(x)-1,min(300,len(x)),dtype=int)];pp=pipe.predict_proba(probe);np.testing.assert_array_equal(pp,restored.predict_proba(probe));changed=probe.copy();changed[:,lock['mask_indices']]=123456;np.testing.assert_array_equal(pp,pipe.predict_proba(changed))
    ref=dict(fold_id=name,arm=arm,fit_devices=spec['fit_devices'],fit_rows=len(x),benign_rows=int(np.sum(f['classes']==0)),training_classes=pipe['rf'].classes_.tolist(),canonical_class_counts=ident['class_counts'],model_path=str(path),model_sha256=sha256(path),model_bytes=path.stat().st_size,fit_identity_sha256=ident['identity_sha256'],raw_training_x_sha256=before,RF_parameters=lock['RF_parameters'],mask_indices=lock['mask_indices'],fit_seconds=seconds,worker_peak_RSS_bytes=peak_rss_bytes(),sample_completion_sha256=sha256(sample(name)/'completion.json'),all_inputs_frozen_sha256=sha256(OUT/'all_inputs_frozen.json'),balanced_root_mass_trees_checked=300,roundtrip_and_mask_invariance=True,extra_sample_weight=False)
    write_json(dst/'reference.json',ref);seal(dst,lock);print(json.dumps(dict(status='model_ready',fold=name,arm=arm,fit_seconds=seconds,model_MiB=ref['model_bytes']/2**20)),flush=True)


def score(name,arm,device,role,lock,audit=False):
    spec=fold(lock,name);assert role in ('CAL','EVAL') and device in spec['calibration_devices' if role=='CAL' else 'evaluation_devices']
    if not spec['inner']:assert read_json(OUT/'inner_decision.json')['primary_passed'] and arm=='binary'
    dst=scoredir(name,arm,device,role,audit)
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Partial score preserved')
    check(modeldir(name,arm),lock);check(cohort(device,role),lock);ref=read_json(modeldir(name,arm)/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256'];pipe=joblib.load(ref['model_path']);f=load_npz(cohort(device,role)/'rows.npz');ident=read_json(cohort(device,role)/'identity.json');x=load_x(f);before=array_sha(x);assert before==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256'];parts={};start=perf_counter()
    for at in range(0,len(x),5000):
        r=outputs(pipe.predict_proba(x[at:at+5000]),pipe['rf'].classes_,arm)
        for k,v in r.items():parts.setdefault(k,[]).append(v)
    result=dict(f,**{k:np.concatenate(v) for k,v in parts.items()});assert array_sha(x)==before
    if audit:
        old=load_npz(scoredir(name,arm,device,role)/'scores.npz');assert set(old)==set(result)
        for k,v in result.items():np.testing.assert_array_equal(v,old[k])
    dst.mkdir(parents=True)
    if not audit:np.savez_compressed(dst/'scores.npz',**result)
    write_json(dst/'performance.json',dict(fold_id=name,arm=arm,device=device,role=role,rows=len(x),model_sha256=ref['model_sha256'],cohort_completion_sha256=sha256(cohort(device,role)/'completion.json'),raw_feature_sha256=before,score_seconds=perf_counter()-start,worker_peak_RSS_bytes=peak_rss_bytes(),full_score_reproduced=audit,original_role='train'));seal(dst,lock);print(json.dumps(dict(status='score_reproduced' if audit else 'scores_ready',fold=name,arm=arm,device=device,role=role,rows=len(x))),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('fit','score','audit-score'));p.add_argument('fold');p.add_argument('arm',choices=ARMS);p.add_argument('device',nargs='?');p.add_argument('role',nargs='?',choices=('CAL','EVAL'));a=p.parse_args();lock=verify()
    fit(a.fold,a.arm,lock) if a.command=='fit' else score(a.fold,a.arm,a.device,a.role,lock,a.command=='audit-score')
