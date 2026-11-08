import argparse,json,subprocess,sys
import numpy as np
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256
from rf_inner_device_v4.methods import calibration_cutoff
from src.experiments.rf_coverage_v15.run import measures
from .common import ROOT,OUT,V16,FAMILY,FAMILIES,FIELDS,JOB,prepare,verify
from .cohorts import prepare_cohorts
from .common import score_path

def evaluate(lock):
    from .methods import select
    old=[r for r in read_json(V16/'route_metrics.json') if r['family'] in FAMILIES];assert len(old)==60;records=[]
    for route in lock['routes']:
        fid=route['fit_id'];held=route['evaluation_device'];caldevice=route['calibration_device']
        with np.load(OUT/'cohorts'/fid/held/'masks.npz',allow_pickle=False) as masks:
            for family in FAMILIES:
                prior=next((r for r in old if r['family']==family and r['fit_id']==fid and r['evaluation_device']==held),None)
                if family==FAMILY:
                    with np.load(score_path(fid,caldevice,family),allow_pickle=False) as a:normal=a['classes']==0;cut,groups=calibration_cutoff(a['scores'][normal],a['blocks'][normal])
                else:cut=prior['threshold'];groups=prior['calibration_groups']
                with np.load(score_path(fid,held,family),allow_pickle=False) as a:
                    frame={k:a[k] for k in FIELDS};values=a['scores'];closed=a['closed_set'];mm={name:measures(frame,values,cut,closed,masks[prefix+'_unmatched'],masks[prefix+'_common']) for name,prefix in [('fixed','fixed_raw'),('joint_raw','joint_raw'),('joint84','joint_effective84'),('old85','joint_effective85')]}
                if prior is not None:assert mm['fixed']==prior['metrics'] and mm['joint_raw']==prior['joint_raw_metrics'] and mm['old85']==prior['joint_effective_metrics']
                records.append(dict(JOB,**route,arm='multiclass',family=family,cap=10000 if family in ('mask_n10000',FAMILY) else 2000,threshold=cut,calibration_groups=groups,metrics=mm['fixed'],joint_raw_metrics=mm['joint_raw'],joint_effective_metrics=mm['joint84'],old85_diagnostics=mm['old85'],effective_cohort_definition='New shared candidate84-input novelty; subset of control85/raw novelty',score_path=str(score_path(fid,held,family))))
    assert len(records)==80;write_json(OUT/'route_metrics.json',records);decision=select(records);write_json(OUT/'decisions.json',decision);frozen=dict(experiment_sha256=lock['sha256'],route_metrics_sha256=sha256(OUT/'route_metrics.json'),decisions_sha256=sha256(OUT/'decisions.json'),new_models=10,new_scores=20);frozen['sha256']=digest(frozen);write_json(OUT/'all_decisions_frozen.json',frozen);return decision

def worker(*args):subprocess.run([sys.executable,'-m','src.experiments.rf_jitter_ablation_v21.worker',*map(str,args)],cwd=ROOT,check=True)

def run():
    lock=verify(deep=True)
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed trial preserved')
    write_json(OUT/'workflow_status.json',dict(status='running',stage='cohorts84_before_fit'));prepare_cohorts(lock);write_json(OUT/'workflow_status.json',dict(status='running',stage='training_and_scores'))
    try:
        units={}
        for definition in lock['fitsets']:
            fid=definition['fit_id'];worker('fit',fid);units[str((OUT/'models'/fid).relative_to(OUT))]=sha256(OUT/'models'/fid/'completion.json')
            for device in definition['excluded_devices']:worker('score',fid,device);units[str((OUT/'scores'/fid/device).relative_to(OUT))]=sha256(OUT/'scores'/fid/device/'completion.json')
        frozen=dict(experiment_sha256=lock['sha256'],units=units,new_models=10,new_scores=20,before_candidate_cutoffs=True);frozen['sha256']=digest(frozen);write_json(OUT/'all_models_scores_frozen.json',frozen);decision=evaluate(lock);write_json(OUT/'workflow_status.json',dict(status='experiment_complete',awaiting_audit=True));print(json.dumps(dict(status='trial_complete',preferred=decision['preferred_research_family'],qualified=decision['selected_qualified_family'])),flush=True)
    except Exception as exc:write_json(OUT/'workflow_status.json',dict(status='failed',error=type(exc).__name__,message=str(exc)));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','cohorts'));a=p.parse_args()
    if a.command=='prepare':prepare()
    elif a.command=='cohorts':prepare_cohorts(verify(deep=True))
    else:run()
