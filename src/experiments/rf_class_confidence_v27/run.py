import argparse,json
import numpy as np
from threadpoolctl import threadpool_limits
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_multisource_cal_v25.calibration import select
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap
from .common import OUT,V25,V23,METHODS,META,prepare,verify,load_npz,seal,check,save,original_path,derived_folder
from .scoring import transform,transitions,assess

def derive(lock):
    g=load_npz(V23/'groups/groups.npz');units={};identities=[]
    for role,devices in [('CAL',lock['train_devices']),('EVAL',sorted(lock['source_sets']))]:
        for device in devices:
            src=original_path(role,device);old=load_npz(src);scores=transform(old)
            assert np.all(g['role'][old['group_id']]==(1 if role=='CAL' else 2))
            if role=='CAL':assert np.all(old['classes']==0)
            folder=derived_folder(role,device)
            if folder.exists():raise FileExistsError('Partial derived scores preserved')
            folder.mkdir(parents=True);np.savez_compressed(folder/'scores.npz',**old,**scores)
            identity=dict(role=role,device=device,rows=len(old['classes']),source_path=str(src),source_sha256=sha256(src),model_sha256=lock['model']['model_sha256'],new_model_inference=False)
            write_json(folder/'identity.json',identity);seal(folder,lock);units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json');identities.append(identity)
    save('derived_score_identity',identities)
    r=dict(experiment_sha256=lock['sha256'],units=units,before_thresholds=True,new_models=0,new_model_predictions=0)
    r['sha256']=digest(r);write_json(OUT/'all_derived_scores_frozen.json',r)

def cutoffs(lock):
    frozen=verify_record(read_json(OUT/'all_derived_scores_frozen.json'));assert frozen['before_thresholds']
    cuts=[]
    for route in lock['routes']:
        held=route['evaluation_device'];names=lock['source_sets'][held]
        assert held not in names and len(names)==4
        for method in METHODS:
            sources={}
            for name in names:
                a=load_npz(derived_folder('CAL',name)/'scores.npz');sources[name]=dict(role='calibration',scores=a[method],blocks=a['blocks'],classes=a['classes'])
            c=select(sources,held,names)['block_max'];c['method']=method;cuts.append(dict(c,evaluation_device=held))
    write_json(OUT/'cutoffs.json',cuts)
    r=dict(experiment_sha256=lock['sha256'],before_EVAL_metrics=True,prior_EVAL_results_known=True,CAL_only=True,cutoffs_sha256=sha256(OUT/'cutoffs.json'),cutoffs=8)
    r['sha256']=digest(r);write_json(OUT/'all_cutoffs_frozen.json',r)
    print(json.dumps(dict(status='cutoffs_frozen',cuts=[dict(held=c['evaluation_device'],method=c['method'],threshold=c['threshold']) for c in cuts])),flush=True)

def compute(lock):
    cuts=read_json(OUT/'cutoffs.json');records=[];changes=[];bundles={m:[] for m in METHODS[1:]}
    for route in lock['routes']:
        held=route['evaluation_device'];a=load_npz(derived_folder('EVAL',held)/'scores.npz')
        cs={m:next(c['threshold'] for c in cuts if c['method']==m and c['evaluation_device']==held) for m in METHODS}
        base=a['attack_sum']>=cs['attack_sum']
        for method in METHODS:
            metrics=summarize(a,a[method],a['closed_set'],a['candidate_class'],cs[method])
            records.append(dict(**route,method=method,threshold=cs[method],source_devices=lock['source_sets'][held],metrics=metrics))
            for r in transitions(a['classes'],base,a[method]>=cs[method]):changes.append(dict(device=held,method=method,**r))
            if method!='attack_sum':bundles[method].append(dict(device=held,frame=a,scores=[a['attack_sum'],a[method]],cutoffs=[cs['attack_sum'],cs[method]]))
    ci=[];draws={}
    with threadpool_limits(limits=2):
        for method,bb in bundles.items():
            rr,dd=bootstrap(bb,lock['bootstrap_replicates'])
            for r in rr:r['method']=method;r['delta_method_minus_attack_sum']=r.pop('delta_coverage_minus_uniform')
            ci.extend(rr);draws.update({method+'__'+k:v for k,v in dd.items()})
    return records,changes,assess(records),ci,draws

def evaluate(lock):
    frozen=verify_record(read_json(OUT/'all_cutoffs_frozen.json'));assert frozen['before_EVAL_metrics'] and sha256(OUT/'cutoffs.json')==frozen['cutoffs_sha256']
    records,changes,decision,ci,draws=compute(lock);old=read_json(V25/'route_metrics.json')
    for r in records:
        if r['method']=='attack_sum':
            prior=next(x for x in old if x['policy']=='block_max' and x['evaluation_device']==r['evaluation_device'])
            assert r['threshold']==prior['threshold'] and r['metrics']==prior['metrics']
    write_json(OUT/'route_metrics.json',records);save('alert_transitions',changes);write_json(OUT/'decision.json',decision);save('group_bootstrap_intervals',ci);np.savez_compressed(OUT/'group_bootstrap_draws.npz',**draws)
    names=('route_metrics.json','alert_transitions.json','decision.json','group_bootstrap_intervals.json','group_bootstrap_draws.npz')
    r=dict(experiment_sha256=lock['sha256'],files={n:sha256(OUT/n) for n in names});r['sha256']=digest(r);write_json(OUT/'all_decisions_frozen.json',r)
    print(json.dumps(dict(status='score_trial_evaluated',decision=decision)),flush=True)

def run():
    lock=verify(deep=True)
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed score trial preserved')
    write_json(OUT/'workflow_status.json',dict(status='running'))
    derive(lock);cutoffs(lock);evaluate(lock);write_json(OUT/'workflow_status.json',dict(status='complete_awaiting_audit',new_models=0,new_model_predictions=0))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args()
    if a.command=='prepare':prepare()
    else:run()
