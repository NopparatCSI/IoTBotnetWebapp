import argparse,gc,json,subprocess,sys
import numpy as np
from src.common import CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from multidevice_v1.data import identity_digest
from rf_group_mask_v10.run import array_sha
from rf_inner_device_v4.methods import calibration_cutoff
from src.experiments.rf_coverage_v15.run import measures
from measurements_v1.metrics import measured
from .common import ROOT,OUT,V16,FAMILY,FAMILIES,FIELDS,JOB,prepare,verify,check,seal,score_path
from .weights import benign_weights

def freeze_weights(lock):
    marker=OUT/'all_weights_frozen.json'
    if marker.exists():
        frozen=verify_record(read_json(marker));assert frozen['experiment_sha256']==lock['sha256']
        for fid,h in frozen['units'].items():check(OUT/'weights'/fid,lock);assert sha256(OUT/'weights'/fid/'completion.json')==h
        return
    assert not (OUT/'models').exists();units={}
    for definition in lock['fitsets']:
        fid=definition['fit_id'];folder=OUT/'weights'/fid
        if folder.exists():raise FileExistsError('Incomplete weight preparation preserved')
        check(V16/'samples'/fid,read_json(V16/'experiment_lock.json'))
        source=V16/'samples'/fid/'rows_10000.npz'
        with np.load(source,allow_pickle=False) as a:frame={name:a[name] for name in ('classes','devices','file_id','row_index')}
        ident=next(r for r in read_json(V16/'samples'/fid/'identities.json') if r['cap']==10000);assert identity_digest(frame)==ident['fit_identity_sha256'] and np.unique(frame['classes']).tolist()==list(range(11))
        w=benign_weights(frame['classes']);assert int(np.sum(frame['classes']==0))==39339;folder.mkdir(parents=True);np.save(folder/'weights.npy',w)
        record=dict(fit_id=fid,fit_devices=definition['fit_devices'],rows=len(w),benign_rows=int(np.sum(w==2)),attack_rows=int(np.sum(w==1)),weights_array_sha256=array_sha(w),parent_rows_path=str(source),parent_rows_sha256=sha256(source),parent_sample_seal_sha256=sha256(V16/'samples'/fid/'completion.json'),parent_fit_identity_sha256=ident['fit_identity_sha256'],parent_raw_X_sha256=ident['raw_training_x_sha256'],class_counts={cls:int(np.sum(frame['classes']==i)) for i,cls in enumerate(CLASSES)},weighted_raw_total=float(w.sum()),sample_weight_spec=dict(benign=2.,attack=1.),data_rows_labels_order_changed=False)
        write_json(folder/'identity.json',record);seal(folder,lock);units[fid]=sha256(folder/'completion.json');print(json.dumps(dict(status='weights_frozen',fit_id=fid,rows=len(w),benign_rows=record['benign_rows'])),flush=True)
    frozen=dict(experiment_sha256=lock['sha256'],units=units,all_before_first_fit=True,formula='2 if training label==0 else 1',no_held_errors_or_sampling_used=True);frozen['sha256']=digest(frozen);write_json(marker,frozen)

def evaluate(lock):
    from .methods import select
    records=[r for r in read_json(V16/'route_metrics.json') if r['family'] in ('baseline','mask_mih','mask_n10000')];assert len(records)==60
    for route in lock['routes']:
        fid=route['fit_id'];held=route['evaluation_device'];caldevice=route['calibration_device']
        with np.load(score_path(fid,caldevice,FAMILY),allow_pickle=False) as cal:
            normal=cal['classes']==0;cut,groups=calibration_cutoff(cal['scores'][normal],cal['blocks'][normal])
        with np.load(score_path(fid,held,FAMILY),allow_pickle=False) as a,np.load(V16/'cohorts'/fid/held/'masks.npz',allow_pickle=False) as masks:
            frame={n:a[n] for n in FIELDS};values=a['scores'];closed=a['closed_set'];mm={name:measures(frame,values,cut,closed,masks[prefix+'_unmatched'],masks[prefix+'_common']) for name,prefix in [('fixed','fixed_raw'),('joint_raw','joint_raw'),('joint_effective','joint_effective')]}
            actual={space:{group:measured(a['classes'],values>=cut,masks[f'c10000_{space}_{group}']) for group in ('unmatched','common')} for space in ('raw','effective')}
        records.append(dict(JOB,**route,arm='multiclass',family=FAMILY,cap=10000,benign_sample_weight=2.,threshold=cut,calibration_groups=groups,metrics=mm['fixed'],joint_raw_metrics=mm['joint_raw'],joint_effective_metrics=mm['joint_effective'],actual_input_diagnostics=actual,score_path=str(score_path(fid,held,FAMILY))))
    assert len(records)==80;write_json(OUT/'route_metrics.json',records);decision=select(records);write_json(OUT/'decisions.json',decision);frozen=dict(experiment_sha256=lock['sha256'],route_metrics_sha256=sha256(OUT/'route_metrics.json'),decisions_sha256=sha256(OUT/'decisions.json'),new_models=10,new_scores=20);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen);return decision

def worker(*args):subprocess.run([sys.executable,'-m','src.experiments.rf_benign_weight_v18.worker',*map(str,args)],cwd=ROOT,check=True)

def run():
    lock=verify(deep=True)
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed experiment preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='weight_freeze'));freeze_weights(lock);write_json(OUT/'workflow_status.json',dict(status='running',stage='training_and_scores'))
    try:
        units={}
        for definition in lock['fitsets']:
            fid=definition['fit_id'];worker('fit',fid);units[str((OUT/'models'/fid).relative_to(OUT))]=sha256(OUT/'models'/fid/'completion.json')
            for device in definition['excluded_devices']:worker('score',fid,device);units[str((OUT/'scores'/fid/device).relative_to(OUT))]=sha256(OUT/'scores'/fid/device/'completion.json')
        frozen=dict(experiment_sha256=lock['sha256'],units=units,new_models=10,new_scores=20,before_candidate_cutoffs=True);frozen['sha256']=digest(frozen);write_json(OUT/'all_models_scores_frozen.json',frozen)
        decision=evaluate(lock);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',awaiting_audit=True));print(json.dumps(dict(status='trial_complete',preferred=decision['preferred_research_family'],qualified=decision['selected_qualified_family'])),flush=True)
    except Exception as e:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(e).__name__,message=str(e)));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
