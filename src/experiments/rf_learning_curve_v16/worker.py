from time import perf_counter
START=perf_counter()
import argparse,json,gc
import numpy as np,joblib
from sklearn.base import clone
from src.common import read_json,write_json
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_pattern_v3.train import score
from rf_group_mask_v10.run import array_sha
from .common import OUT,PARENT,FIELDS,FAMILIES,JOB,verify,seal,check,reference,score_path
from .run import inputs,load_fit
from .resources import peak_rss_bytes

def fit(fid,cap,lock):
    folder=OUT/'models'/fid/str(cap)
    if (folder/'completion.json').exists():check(folder,lock);return
    if folder.exists():raise FileExistsError('Incomplete model preserved')
    frozen=verify_record(read_json(OUT/'all_samples_frozen.json'));assert frozen['all_before_first_fit'] and frozen['experiment_sha256']==lock['sha256'];check(OUT/'samples'/fid,lock)
    inv,m=inputs();features=Features()
    try:
        frame=load_fit(fid,cap,features,m,inv);ident=next(r for r in read_json(OUT/'samples'/fid/'identities.json') if r['cap']==cap);assert identity_digest(frame)==ident['fit_identity_sha256'] and array_sha(frame['x'])==ident['raw_training_x_sha256']
        oldref=reference(fid,2000);assert sha256(oldref['model_path'])==oldref['model_sha256'];old=joblib.load(oldref['model_path']);params=old.named_steps['rf'].get_params();pipe=clone(old).set_params(rf__n_jobs=2);del old;gc.collect()
        folder.mkdir(parents=True);print(json.dumps(dict(status='fit_started',fit_id=fid,cap=cap,rows=len(frame['classes']))),flush=True);start=perf_counter();pipe.fit(frame['x'],frame['classes']);seconds=perf_counter()-start;pipe.named_steps['rf'].n_jobs=1
        assert pipe.named_steps['rf'].get_params()==params and array_sha(frame['x'])==ident['raw_training_x_sha256']
        path=folder/'model.joblib';joblib.dump(pipe,path,compress=3);restored=joblib.load(path);probe=frame['x'][np.linspace(0,len(frame['x'])-1,min(500,len(frame['x'])),dtype=int)]
        np.testing.assert_array_equal(pipe.predict_proba(probe),restored.predict_proba(probe));altered=probe.copy();altered[:,lock['mask_indices']]=123456;np.testing.assert_array_equal(pipe.predict_proba(probe),pipe.predict_proba(altered))
        record=dict(fit_id=fid,cap=cap,family=FAMILIES[cap],fit_rows=len(frame['classes']),fit_devices=ident['fit_devices'],fit_identity_sha256=identity_digest(frame),raw_training_x_sha256=ident['raw_training_x_sha256'],model_path=str(path),model_sha256=sha256(path),model_bytes=path.stat().st_size,RF_parameters=params,no_extra_sample_weights=True,fit_seconds=seconds,fit_worker_seconds=perf_counter()-START,fit_worker_peak_RSS_bytes=peak_rss_bytes(),resource_scope='Fresh worker lifetime through model serialization/roundtrip, includes imports/input and all copies; fit_seconds is Pipeline.fit only',sample_completion_sha256=sha256(OUT/'samples'/fid/'completion.json'),all_samples_frozen_sha256=sha256(OUT/'all_samples_frozen.json'),control_model_path=oldref['model_path'],control_model_sha256=oldref['model_sha256'],roundtrip_and_mask_invariance=True)
        write_json(folder/'reference.json',record);seal(folder,lock);print(json.dumps(dict(status='model_ready',fit_id=fid,cap=cap,fit_seconds=seconds,peak_RSS_MiB=record['fit_worker_peak_RSS_bytes']/2**20)),flush=True)
    finally:features.close()

def predict(fid,cap,device,lock,audit=False):
    folder=(OUT/'score_audits' if audit else OUT/('control_benchmarks' if cap==2000 else 'scores'))/fid/str(cap)/device
    if (folder/'completion.json').exists():check(folder,lock);return
    if folder.exists():raise FileExistsError('Incomplete score unit preserved')
    folder.mkdir(parents=True);ref=reference(fid,cap);assert sha256(ref['model_path'])==ref['model_sha256'];pipe=joblib.load(ref['model_path']);inv,m=inputs();features=Features()
    try:
        frame=features.full_device(JOB,device,inv);before=array_sha(frame['x']);identity=read_json(OUT/'cohorts'/fid/device/'identity.json');assert before==identity['raw_feature_sha256'] and identity_digest(frame)==identity['identity_sha256']
        start=perf_counter();values,types=score(pipe,frame['x'],'multiclass');seconds=perf_counter()-start;assert array_sha(frame['x'])==before
        profile=dict(worker_seconds=perf_counter()-START,worker_peak_RSS_bytes=peak_rss_bytes())
        original=score_path(fid,device,FAMILIES[cap])
        if cap==2000 or audit:
            with np.load(original,allow_pickle=False) as a:
                np.testing.assert_array_equal(values,a['scores']);np.testing.assert_array_equal(types['closed_set'],a['closed_set'])
                for n in FIELDS:np.testing.assert_array_equal(frame[n],a[n])
        else:np.savez_compressed(folder/'scores.npz',**{n:frame[n] for n in FIELDS},scores=values,closed_set=types['closed_set'])
        meta=dict(fit_id=fid,cap=cap,device=device,rows=len(values),model_sha256=ref['model_sha256'],raw_feature_sha256=before,score_seconds=seconds,score_rows_per_second=len(values)/seconds,**profile,resource_scope='Fresh worker lifetime through full-device input load and Pipeline predict_proba in 5000-row chunks; peak measured before score serialization/reference comparison; score_seconds is pipeline scoring only',original_role='train',audit_reproduced=audit or cap==2000,reference_score_path=str(original) if audit or cap==2000 else None)
        write_json(folder/'performance.json',meta);seal(folder,lock);print(json.dumps(dict(status='score_audited' if audit else 'scores_ready',fit_id=fid,cap=cap,device=device,rows=len(values),score_seconds=seconds)),flush=True)
    finally:features.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('fit','score','audit-score'));p.add_argument('fit_id');p.add_argument('cap',type=int,choices=(2000,5000,10000));p.add_argument('device',nargs='?');args=p.parse_args();lock=verify()
    if args.command=='fit':assert args.cap>2000;fit(args.fit_id,args.cap,lock)
    else:assert args.device is not None;predict(args.fit_id,args.cap,args.device,lock,args.command=='audit-score')
