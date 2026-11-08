import argparse,json,os,subprocess,sys
import numpy as np
from threadpoolctl import threadpool_limits
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_multisource_cal_v25.calibration import select
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap
from src.experiments.rf_class_confidence_v27.scoring import transitions
from .common import ROOT,OUT,V30,V31,ARMS,META,prepare,verify,modeldir,scoredir,oldscore,load_npz,check,save
from .data import freeze_inputs
from .methods import assess,combine


def worker(*args):
    env=dict(os.environ,OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',LOKY_MAX_CPU_COUNT='2');subprocess.run([sys.executable,'-m','src.experiments.rf_equal_weights_v32.worker',*map(str,args)],cwd=ROOT,env=env,check=True)


def fit_score(lock):
    units={}
    for spec in lock['folds']:
        name=spec['fold_id']
        for arm in ARMS:
            worker('fit',name,arm);dst=modeldir(name,arm);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
            for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
                for dev in devices:
                    worker('score',name,arm,dev,role);dst=scoredir(name,arm,dev,role);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
        a,b=[read_json(modeldir(name,arm)/'reference.json') for arm in ARMS]
        for key in ('weight_sha256','fit_identity_sha256','raw_training_x_sha256','tree_random_states_sha256','bootstrap_draws_sha256'):assert a[key]==b[key],(name,key)
    r=dict(experiment_sha256=lock['sha256'],units=units,before_cutoffs=True,new_models=6,new_score_bundles=18,paired_weights_seeds_and_bootstrap_draws_equal=True);r['sha256']=digest(r);write_json(OUT/'all_models_scores_frozen.json',r)


def cutoffs(lock):
    frozen=verify_record(read_json(OUT/'all_models_scores_frozen.json'));assert frozen['before_cutoffs'];cuts=[]
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0];sources=spec['calibration_devices'];assert held not in sources and len(sources)==2
        for arm in ARMS:
            data={}
            for d in sources:
                a=load_npz(scoredir(name,arm,d,'CAL')/'scores.npz');data[d]=dict(role='calibration',scores=a['scores'],blocks=a['blocks'],classes=a['classes'])
            c=select(data,held,sources)['block_max'];cuts.append(dict(c,fold_id=name,arm=arm,evaluation_device=held))
    write_json(OUT/'cutoffs.json',cuts);r=dict(experiment_sha256=lock['sha256'],before_EVAL_metrics=True,CAL_only=True,cutoffs=6,cutoffs_sha256=sha256(OUT/'cutoffs.json'));r['sha256']=digest(r);write_json(OUT/'all_cutoffs_frozen.json',r);print(json.dumps(dict(status='cutoffs_frozen',cuts=[dict(fold=c['fold_id'],arm=c['arm'],cut=c['threshold']) for c in cuts])),flush=True)


def compute(lock):
    cuts=read_json(OUT/'cutoffs.json');oldcuts=read_json(V30/'inner_cutoffs.json');records=[];changes=[];pairs={'primary':[],'practical':[]};comparison_records={'primary':[],'practical':[]}
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0];data={'rf11_fixed':load_npz(scoredir(name,'rf11',held,'EVAL')/'scores.npz'),'binary_fixed':load_npz(scoredir(name,'binary',held,'EVAL')/'scores.npz'),'rf11_V30':load_npz(oldscore(name,'rf11',held,'EVAL')),'binary_V30':load_npz(oldscore(name,'binary',held,'EVAL'))}
        for f in data.values():
            for k in META:np.testing.assert_array_equal(f[k],data['rf11_fixed'][k])
        cs={m:next(c['threshold'] for c in (cuts if m.endswith('fixed') else oldcuts) if c['fold_id']==name and c['arm']==('rf11' if m.startswith('rf11') else 'binary')) for m in data}
        for method,f in data.items():
            head=data['rf11_fixed'] if method.endswith('fixed') else data['rf11_V30'];m=summarize(f,f['scores'],head['closed_set'],head['candidate_class'],cs[method]);records.append(dict(fold_id=name,evaluation_device=held,method=method,threshold=cs[method],fit_devices=spec['fit_devices'],metrics=m,class_naming_model='RF11_fixed' if method.endswith('fixed') else 'RF11_V30'))
        for comparison,baseline,headname in [('primary','rf11_fixed','rf11_fixed'),('practical','rf11_V30','rf11_V30')]:
            head=data[headname];old=data[baseline];candidate=data['binary_fixed'];before=old['scores']>=cs[baseline]
            for arm,f,cut in [('rf11',old,cs[baseline]),('binary',candidate,cs['binary_fixed'])]:
                m=summarize(f,f['scores'],head['closed_set'],head['candidate_class'],cut);comparison_records[comparison].append(dict(fold_id=name,evaluation_device=held,arm=arm,threshold=cut,metrics=m,class_naming_model=headname))
            changes.extend(dict(comparison=comparison,fold_id=name,device=held,**r) for r in transitions(old['classes'],before,candidate['scores']>=cs['binary_fixed']))
            pairs[comparison].append(dict(device=held,frame=old,scores=[old['scores'],candidate['scores']],cutoffs=[cs[baseline],cs['binary_fixed']]))
    assessments={c:assess(rr,inner=True) for c,rr in comparison_records.items()};ci=[];draws={}
    with threadpool_limits(limits=2):
        for c,bundles in pairs.items():
            rr,dd=bootstrap(bundles,lock['bootstrap_replicates'])
            for r in rr:r.update(comparison=c,delta_candidate_minus_control=r.pop('delta_coverage_minus_uniform'))
            ci.extend(rr);draws.update({c+'__'+k:v for k,v in dd.items()})
    return records,comparison_records,changes,assessments,combine(assessments['primary'],assessments['practical']),ci,draws


def evaluate(lock):
    f=verify_record(read_json(OUT/'all_cutoffs_frozen.json'));assert f['before_EVAL_metrics'] and f['cutoffs_sha256']==sha256(OUT/'cutoffs.json');records,paired,changes,assessments,decision,ci,draws=compute(lock)
    for r in records:
        if r['method'].endswith('V30'):
            arm='rf11' if r['method'].startswith('rf11') else 'binary';old=next(x for x in read_json(V30/'inner_route_metrics.json') if x['evaluation_device']==r['evaluation_device'] and x['arm']==arm);assert r['metrics']==old['metrics'] and r['threshold']==old['threshold']
    write_json(OUT/'route_metrics.json',records);write_json(OUT/'paired_comparison_metrics.json',paired);save('alert_transitions',changes);write_json(OUT/'assessments.json',assessments);write_json(OUT/'decision.json',decision);save('group_bootstrap_intervals',ci);np.savez_compressed(OUT/'group_bootstrap_draws.npz',**draws)
    cases=[]
    for r in read_json(V31/'new_FP413_features.json')+read_json(V31/'lost_ACK_features.json'):
        a=load_npz(scoredir(r['fold_id'],'binary',r['device'],'EVAL')/'scores.npz');at=np.flatnonzero((a['file_id']==r['file_id'])&(a['row_index']==r['raw_row_id_0based']));assert len(at)==1;i=int(at[0]);cut=next(c['threshold'] for c in read_json(OUT/'cutoffs.json') if c['fold_id']==r['fold_id'] and c['arm']=='binary');cases.append(dict(fold_id=r['fold_id'],device=r['device'],cohort=r['cohort'],class_id=r['class_id'],file_id=r['file_id'],raw_row_id_0based=r['raw_row_id_0based'],CSV_line_1based=r['CSV_line_1based'],group_id=r['group_id'],binary_V30_score=r['binary_score'],binary_fixed_score=float(a['scores'][i]),binary_fixed_cutoff=cut,binary_fixed_alert=bool(a['scores'][i]>=cut)))
    save('previous_413_FP_and_ACK_cases',cases);names=('route_metrics.json','paired_comparison_metrics.json','alert_transitions.json','assessments.json','decision.json','group_bootstrap_intervals.json','group_bootstrap_draws.npz','previous_413_FP_and_ACK_cases.json');r=dict(experiment_sha256=lock['sha256'],files={n:sha256(OUT/n) for n in names});r['sha256']=digest(r);write_json(OUT/'all_decisions_frozen.json',r);print(json.dumps(dict(status='evaluated',decision=decision,assessments=assessments)),flush=True)


def run():
    lock=verify(deep=True)
    if (OUT/'run_complete.json').exists():raise FileExistsError('Completed experiment preserved')
    if not (OUT/'all_inputs_weights_frozen.json').exists():freeze_inputs(lock)
    else:
        f=verify_record(read_json(OUT/'all_inputs_weights_frozen.json'));assert f['before_first_fit']
        for rel,h in f['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    write_json(OUT/'workflow_status.json',dict(status='running',stage='fit_and_score'));fit_score(lock);cutoffs(lock);evaluate(lock);write_json(OUT/'run_complete.json',dict(status='computed_awaiting_audit',new_models=6,new_score_bundles=18,confirmation_run=False,current_reference_changed=False));write_json(OUT/'workflow_status.json',dict(status='computed_awaiting_audit'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
