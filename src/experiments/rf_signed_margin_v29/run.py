import argparse,json
import numpy as np
from threadpoolctl import threadpool_limits
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_pattern_v3.common import seal,check
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap
from src.experiments.rf_class_confidence_v27.scoring import transitions
from .common import OUT,V27,V25,V28,V23,METHODS,META,prepare,verify,load_npz,prior_folder,folder,save
from .scoring import transform,select,assess


def derive(lock):
    groups=load_npz(V23/'groups/groups.npz');units={};identities=[];profiles=[]
    for role,devices in [('CAL',lock['train_devices']),('EVAL',sorted(lock['source_sets']))]:
        for device in devices:
            src=prior_folder(role,device)/'scores.npz';old=load_npz(src);scores=transform(old)
            np.testing.assert_array_equal(np.maximum(scores['signed_margin'],0),old['benign_margin'])
            assert np.all(groups['role'][old['group_id']]==(1 if role=='CAL' else 2))
            if role=='CAL':assert np.all(old['classes']==0)
            f=folder(role,device)
            if f.exists():raise FileExistsError('Partial derived bundle preserved')
            f.mkdir(parents=True);np.savez_compressed(f/'scores.npz',**{k:v for k,v in old.items() if k not in scores},**scores)
            ident=dict(role=role,device=device,rows=len(old['classes']),source_path=str(src),source_sha256=sha256(src),model_sha256=lock['model']['model_sha256'],new_model_inference=False)
            write_json(f/'identity.json',ident);seal(f,lock);units[str(f.relative_to(OUT))]=sha256(f/'completion.json');identities.append(ident)
            if role=='CAL':
                for block in range(5):
                    v=scores['signed_margin'][old['blocks']==block]
                    profiles.append(dict(device=device,block=block,rows=len(v),negative=int(np.sum(v<0)),zero=int(np.sum(v==0)),positive=int(np.sum(v>0)),near_zero_nonzero=int(np.sum((np.abs(v)<=1e-12)&(v!=0))),min=float(v.min()),median=float(np.median(v)),q99=float(np.quantile(v,.99)),max=float(v.max())))
    save('derived_score_identity',identities);save('CAL_signed_distribution',profiles)
    r=dict(experiment_sha256=lock['sha256'],units=units,before_thresholds=True,new_models=0,new_model_predictions=0);r['sha256']=digest(r);write_json(OUT/'all_derived_scores_frozen.json',r)


def cutoffs(lock):
    marker=verify_record(read_json(OUT/'all_derived_scores_frozen.json'));assert marker['before_thresholds'];cuts=[]
    for route in lock['routes']:
        held=route['evaluation_device'];names=lock['source_sets'][held]
        for method in METHODS:
            sources={}
            for name in names:
                a=load_npz(folder('CAL',name)/'scores.npz');sources[name]=dict(role='calibration',scores=a[method],blocks=a['blocks'],classes=a['classes'])
            c=select(sources,held,names);c.update(method=method,evaluation_device=held);cuts.append(c)
    write_json(OUT/'cutoffs.json',cuts)
    r=dict(experiment_sha256=lock['sha256'],before_EVAL_metrics=True,CAL_only=True,prior_EVAL_results_known=True,cutoffs_sha256=sha256(OUT/'cutoffs.json'),cutoffs=4);r['sha256']=digest(r);write_json(OUT/'all_cutoffs_frozen.json',r)
    print(json.dumps(dict(status='cutoffs_frozen',cuts=[dict(held=c['evaluation_device'],method=c['method'],threshold=c['threshold']) for c in cuts])),flush=True)


def compute(lock):
    cuts=read_json(OUT/'cutoffs.json');records=[];changes=[];bundles=[]
    for route in lock['routes']:
        held=route['evaluation_device'];a=load_npz(folder('EVAL',held)/'scores.npz');cs={m:next(c['threshold'] for c in cuts if c['method']==m and c['evaluation_device']==held) for m in METHODS};base=a['attack_sum']>=cs['attack_sum']
        for method in METHODS:
            metrics=summarize(a,a[method],a['closed_set'],a['candidate_class'],cs[method]);records.append(dict(**route,method=method,threshold=cs[method],source_devices=lock['source_sets'][held],metrics=metrics))
            changes.extend(dict(device=held,method=method,**r) for r in transitions(a['classes'],base,a[method]>=cs[method]))
        bundles.append(dict(device=held,frame=a,scores=[a['attack_sum'],a['signed_margin']],cutoffs=[cs['attack_sum'],cs['signed_margin']]))
    with threadpool_limits(limits=2):ci,draws=bootstrap(bundles,lock['bootstrap_replicates'])
    for r in ci:r['delta_signed_minus_attack_sum']=r.pop('delta_coverage_minus_uniform')
    return records,changes,assess(records),ci,draws


def evaluate(lock):
    frozen=verify_record(read_json(OUT/'all_cutoffs_frozen.json'));assert frozen['before_EVAL_metrics'] and frozen['cutoffs_sha256']==sha256(OUT/'cutoffs.json')
    records,changes,decision,ci,draws=compute(lock)
    for r in records:
        if r['method']=='attack_sum':
            prior=next(x for x in read_json(V25/'route_metrics.json') if x['policy']=='block_max' and x['evaluation_device']==r['evaluation_device']);assert r['threshold']==prior['threshold'] and r['metrics']==prior['metrics']
    write_json(OUT/'route_metrics.json',records);save('alert_transitions',changes);write_json(OUT/'decision.json',decision);save('group_bootstrap_intervals',ci);np.savez_compressed(OUT/'group_bootstrap_draws.npz',**draws)
    cases=[]
    for r in read_json(V28/'ids.json'):
        if r['cohort']!='lost_attack':continue
        a=load_npz(folder('EVAL',r['device'])/'scores.npz');at=np.flatnonzero((a['file_id']==r['file_id'])&(a['row_index']==r['raw_row_id_0based']));assert len(at)==1;i=int(at[0]);cut=next(c['threshold'] for c in read_json(OUT/'cutoffs.json') if c['method']=='signed_margin' and c['evaluation_device']==r['device'])
        cases.append(dict(r,signed_score=float(a['signed_margin'][i]),signed_cutoff=cut,signed_alert=bool(a['signed_margin'][i]>=cut),clipped_margin_alert=False,old_attack_sum_alert=True))
    save('previous_six_lost_cases',cases)
    names=('route_metrics.json','alert_transitions.json','decision.json','group_bootstrap_intervals.json','group_bootstrap_draws.npz','previous_six_lost_cases.json');r=dict(experiment_sha256=lock['sha256'],files={n:sha256(OUT/n) for n in names});r['sha256']=digest(r);write_json(OUT/'all_decisions_frozen.json',r)
    print(json.dumps(dict(status='evaluated',decision=decision)),flush=True)


def run():
    lock=verify(deep=True)
    if (OUT/'all_decisions_frozen.json').exists():raise FileExistsError('Completed score trial preserved')
    derive(lock);cutoffs(lock);evaluate(lock)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
