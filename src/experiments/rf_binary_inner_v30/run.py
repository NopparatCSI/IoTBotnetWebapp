import argparse,json,os,subprocess,sys
import numpy as np
from threadpoolctl import threadpool_limits
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_multisource_cal_v25.calibration import select
from src.experiments.rf_multisource_cal_v25.common import cal_score,eval_score
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap
from src.experiments.rf_class_confidence_v27.scoring import transitions
from .common import ROOT,OUT,V25,ARMS,META,prepare,verify,fold,sample,cohort,modeldir,scoredir,load_npz,check,save
from .data import freeze_inputs
from .methods import assess


def worker(*args):
    env=dict(os.environ,OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',LOKY_MAX_CPU_COUNT='2')
    subprocess.run([sys.executable,'-m','src.experiments.rf_binary_inner_v30.worker',*map(str,args)],cwd=ROOT,env=env,check=True)


def score_units(lock,inner):
    units={};specs=[f for f in lock['folds'] if f['inner']==inner]
    for spec in specs:
        name=spec['fold_id']
        for arm in ARMS if inner else ('binary',):
            worker('fit',name,arm);dst=modeldir(name,arm);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
            for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
                for dev in devices:
                    worker('score',name,arm,dev,role);dst=scoredir(name,arm,dev,role);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
    stage='inner' if inner else 'confirmation';r=dict(experiment_sha256=lock['sha256'],units=units,before_cutoffs=True,new_models=6 if inner else 1,new_score_bundles=18 if inner else 7);r['sha256']=digest(r);write_json(OUT/(stage+'_all_models_scores_frozen.json'),r)


def scores(lock,spec,arm,dev,role):
    if spec['inner'] or arm=='binary':return load_npz(scoredir(spec['fold_id'],arm,dev,role)/'scores.npz')
    p25=read_json(V25/'experiment_lock.json');return load_npz(cal_score(dev,p25) if role=='CAL' else eval_score(dev))


def cutoffs(lock,inner):
    stage='inner' if inner else 'confirmation';marker=verify_record(read_json(OUT/(stage+'_all_models_scores_frozen.json')));assert marker['before_cutoffs'];cuts=[]
    for spec in lock['folds']:
        if spec['inner']!=inner:continue
        for held in spec['evaluation_devices']:
            names=spec['calibration_devices'] if inner else lock['confirmation_source_sets'][held]
            assert held not in names and len(names)==(2 if inner else 4)
            for arm in ARMS:
                data={}
                for name in names:
                    a=scores(lock,spec,arm,name,'CAL');data[name]=dict(role='calibration',scores=a['scores'],blocks=a['blocks'],classes=a['classes'])
                c=select(data,held,names)['block_max'];cuts.append(dict(c,fold_id=spec['fold_id'],arm=arm,evaluation_device=held))
    write_json(OUT/(stage+'_cutoffs.json'),cuts);r=dict(experiment_sha256=lock['sha256'],before_EVAL_metrics=True,CAL_only=True,cutoffs_sha256=sha256(OUT/(stage+'_cutoffs.json')),cutoffs=len(cuts));r['sha256']=digest(r);write_json(OUT/(stage+'_all_cutoffs_frozen.json'),r);print(json.dumps(dict(status='cutoffs_frozen',stage=stage,cuts=[dict(fold=c['fold_id'],arm=c['arm'],held=c['evaluation_device'],cut=c['threshold']) for c in cuts])),flush=True)


def compute(lock,inner):
    stage='inner' if inner else 'confirmation';cuts=read_json(OUT/(stage+'_cutoffs.json'));records=[];changes=[];bundles=[]
    for spec in lock['folds']:
        if spec['inner']!=inner:continue
        for held in spec['evaluation_devices']:
            a=scores(lock,spec,'rf11',held,'EVAL');b=scores(lock,spec,'binary',held,'EVAL')
            for k in META:np.testing.assert_array_equal(a[k],b[k])
            cs={arm:next(c['threshold'] for c in cuts if c['arm']==arm and c['evaluation_device']==held) for arm in ARMS};base=a['scores']>=cs['rf11']
            for arm,data in [('rf11',a),('binary',b)]:
                m=summarize(a,data['scores'],a['closed_set'],a['candidate_class'],cs[arm]);records.append(dict(fold_id=spec['fold_id'],evaluation_device=held,arm=arm,fit_devices=spec['fit_devices'],source_devices=spec['calibration_devices'] if inner else lock['confirmation_source_sets'][held],threshold=cs[arm],metrics=m,class_naming_model='paired source-only RF11'))
                changes.extend(dict(fold_id=spec['fold_id'],device=held,arm=arm,**r) for r in transitions(a['classes'],base,data['scores']>=cs[arm]))
            bundles.append(dict(device=held,frame=a,scores=[a['scores'],b['scores']],cutoffs=[cs['rf11'],cs['binary']]))
    with threadpool_limits(limits=2):ci,draws=bootstrap(bundles,lock['bootstrap_replicates'])
    for r in ci:r['delta_binary_minus_RF11']=r.pop('delta_coverage_minus_uniform')
    return records,changes,assess(records,inner),ci,draws


def evaluate(lock,inner):
    stage='inner' if inner else 'confirmation';f=verify_record(read_json(OUT/(stage+'_all_cutoffs_frozen.json')));assert f['before_EVAL_metrics'] and f['cutoffs_sha256']==sha256(OUT/(stage+'_cutoffs.json'))
    records,changes,decision,ci,draws=compute(lock,inner)
    if not inner:
        for r in records:
            if r['arm']=='rf11':
                prior=next(x for x in read_json(V25/'route_metrics.json') if x['policy']=='block_max' and x['evaluation_device']==r['evaluation_device']);assert r['threshold']==prior['threshold'] and r['metrics']==prior['metrics']
    write_json(OUT/(stage+'_route_metrics.json'),records);save(stage+'_alert_transitions',changes);write_json(OUT/(stage+'_decision.json'),decision);save(stage+'_group_bootstrap_intervals',ci);np.savez_compressed(OUT/(stage+'_group_bootstrap_draws.npz'),**draws)
    names=[stage+n for n in ('_route_metrics.json','_alert_transitions.json','_decision.json','_group_bootstrap_intervals.json','_group_bootstrap_draws.npz')];r=dict(experiment_sha256=lock['sha256'],files={n:sha256(OUT/n) for n in names});r['sha256']=digest(r);write_json(OUT/(stage+'_all_decisions_frozen.json'),r);print(json.dumps(dict(status='evaluated',stage=stage,decision=decision)),flush=True)


def run():
    lock=verify(deep=True)
    if (OUT/'run_complete.json').exists():raise FileExistsError('Completed binary experiment preserved')
    if not (OUT/'all_inputs_frozen.json').exists():freeze_inputs(lock)
    else:
        r=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert r['before_first_fit']
        for rel,h in r['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    write_json(OUT/'workflow_status.json',dict(status='running',stage='inner_fit_and_score'));score_units(lock,True);cutoffs(lock,True);evaluate(lock,True)
    passed=read_json(OUT/'inner_decision.json')['primary_passed']
    if passed:
        write_json(OUT/'workflow_status.json',dict(status='running',stage='conditional_confirmation'));score_units(lock,False);cutoffs(lock,False);evaluate(lock,False)
    else:write_json(OUT/'confirmation_skipped.json',dict(reason='Predeclared inner source selection did not pass',no_confirmation_fit=True,no_confirmation_prediction=True,inner_decision_sha256=sha256(OUT/'inner_decision.json')))
    write_json(OUT/'run_complete.json',dict(status='computed_awaiting_audit',inner_passed=passed,confirmation_run=passed,new_models=7 if passed else 6,new_score_bundles=25 if passed else 18,current_reference_changed=False));write_json(OUT/'workflow_status.json',dict(status='computed_awaiting_audit'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
