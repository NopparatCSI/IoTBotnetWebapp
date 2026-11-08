from time import perf_counter
START=perf_counter()
import argparse,gc,json
import numpy as np,joblib
from sklearn.base import clone
from src.common import read_json,write_json
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from rf_pattern_v3.train import score
from src.experiments.rf_learning_curve_v16.run import inputs,load_fit
from src.experiments.rf_learning_curve_v16.resources import peak_rss_bytes
from .common import OUT,V16,FAMILY,FIELDS,JOB,verify,seal,check,control_reference,reference,score_path
from .weights import benign_weights

def fit(fid,lock):
    folder=OUT/'models'/fid
    if (folder/'completion.json').exists():check(folder,lock);return
    if folder.exists():raise FileExistsError('Incomplete weighted model preserved')
    frozen=verify_record(read_json(OUT/'all_weights_frozen.json'));assert frozen['all_before_first_fit'] and frozen['experiment_sha256']==lock['sha256'];check(OUT/'weights'/fid,lock);wident=read_json(OUT/'weights'/fid/'identity.json');assert sha256(V16/'samples'/fid/'rows_10000.npz')==wident['parent_rows_sha256']
    inv,m=inputs();features=Features()
    try:
        frame=load_fit(fid,10000,features,m,inv);assert identity_digest(frame)==wident['parent_fit_identity_sha256'] and array_sha(frame['x'])==wident['parent_raw_X_sha256'];w=np.load(OUT/'weights'/fid/'weights.npy',allow_pickle=False);np.testing.assert_array_equal(w,benign_weights(frame['classes']));before_w=array_sha(w);assert before_w==wident['weights_array_sha256']
        oldref=control_reference(fid,10000);assert sha256(oldref['model_path'])==oldref['model_sha256'];old=joblib.load(oldref['model_path']);params=old.named_steps['rf'].get_params();pipe=clone(old).set_params(rf__n_jobs=2);del old;gc.collect();folder.mkdir(parents=True)
        print(json.dumps(dict(status='fit_started',fit_id=fid,rows=len(w),benign_weight=2)),flush=True);start=perf_counter();pipe.fit(frame['x'],frame['classes'],rf__sample_weight=w);seconds=perf_counter()-start;pipe.named_steps['rf'].n_jobs=1
        assert pipe.named_steps['rf'].get_params()==params and array_sha(frame['x'])==wident['parent_raw_X_sha256'] and array_sha(w)==before_w
        path=folder/'model.joblib';joblib.dump(pipe,path,compress=3);restored=joblib.load(path);probe=frame['x'][np.linspace(0,len(w)-1,min(500,len(w)),dtype=int)];np.testing.assert_array_equal(pipe.predict_proba(probe),restored.predict_proba(probe));altered=probe.copy();altered[:,lock['mask_indices']]=123456;np.testing.assert_array_equal(pipe.predict_proba(probe),pipe.predict_proba(altered))
        record=dict(fit_id=fid,family=FAMILY,fit_devices=wident['fit_devices'],fit_rows=len(w),fit_identity_sha256=identity_digest(frame),raw_training_x_sha256=wident['parent_raw_X_sha256'],model_path=str(path),model_sha256=sha256(path),model_bytes=path.stat().st_size,RF_parameters=params,fit_seconds=seconds,fit_worker_seconds=perf_counter()-START,fit_worker_peak_RSS_bytes=peak_rss_bytes(),resource_scope='Fresh worker through imports/input/fit/serialization/roundtrip; fit_seconds is Pipeline.fit only',sample_weight_spec=dict(benign=2.,attack=1.),weights_array_sha256=before_w,weight_completion_sha256=sha256(OUT/'weights'/fid/'completion.json'),all_weights_frozen_sha256=sha256(OUT/'all_weights_frozen.json'),control_model_path=oldref['model_path'],control_model_sha256=oldref['model_sha256'],rows_labels_order_parameters_unchanged=True,roundtrip_and_mask_invariance=True)
        write_json(folder/'reference.json',record);seal(folder,lock);print(json.dumps(dict(status='model_ready',fit_id=fid,fit_seconds=seconds,peak_RSS_MiB=record['fit_worker_peak_RSS_bytes']/2**20)),flush=True)
    finally:features.close()

def predict(fid,device,lock,audit=False):
    folder=OUT/('score_audits' if audit else 'scores')/fid/device
    if (folder/'completion.json').exists():check(folder,lock);return
    if folder.exists():raise FileExistsError('Incomplete weighted scores preserved')
    folder.mkdir(parents=True);ref=reference(fid);assert sha256(ref['model_path'])==ref['model_sha256'];pipe=joblib.load(ref['model_path']);inv,m=inputs();features=Features()
    try:
        frame=features.full_device(JOB,device,inv);before=array_sha(frame['x']);ident=read_json(V16/'cohorts'/fid/device/'identity.json');assert before==ident['raw_feature_sha256'] and identity_digest(frame)==ident['identity_sha256']
        with np.load(score_path(fid,device,'mask_n10000'),allow_pickle=False) as old:
            for name in FIELDS:np.testing.assert_array_equal(frame[name],old[name])
        start=perf_counter();values,types=score(pipe,frame['x'],'multiclass');seconds=perf_counter()-start;assert array_sha(frame['x'])==before;profile=dict(worker_seconds=perf_counter()-START,worker_peak_RSS_bytes=peak_rss_bytes())
        if audit:
            with np.load(score_path(fid,device,FAMILY),allow_pickle=False) as a:
                np.testing.assert_array_equal(values,a['scores']);np.testing.assert_array_equal(types['closed_set'],a['closed_set'])
                for name in FIELDS:np.testing.assert_array_equal(frame[name],a[name])
        else:np.savez_compressed(folder/'scores.npz',**{name:frame[name] for name in FIELDS},scores=values,closed_set=types['closed_set'])
        record=dict(fit_id=fid,device=device,rows=len(values),model_sha256=ref['model_sha256'],raw_feature_sha256=before,score_seconds=seconds,score_rows_per_second=len(values)/seconds,**profile,resource_scope='Fresh worker through imports/model/input/pipeline scoring; peak captured before serialization or reference comparison',full_score_reproduced=audit,original_role='train');write_json(folder/'performance.json',record);seal(folder,lock);print(json.dumps(dict(status='score_audited' if audit else 'scores_ready',fit_id=fid,device=device,rows=len(values),score_seconds=seconds)),flush=True)
    finally:features.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('fit','score','audit-score'));p.add_argument('fit_id');p.add_argument('device',nargs='?');a=p.parse_args();lock=verify()
    if a.command=='fit':fit(a.fit_id,lock)
    else:assert a.device;predict(a.fit_id,a.device,lock,a.command=='audit-score')
