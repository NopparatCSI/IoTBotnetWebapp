import argparse,json,os,subprocess,sys
import numpy as np
from threadpoolctl import threadpool_limits
from src.common import read_json,write_json,digest,CLASSES
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_multisource_cal_v25.calibration import select
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap
from src.experiments.rf_source_diversity_v34.methods import validate_pair
from src.experiments.rf_class_confidence_v27.scoring import transitions
from .common import ROOT,OUT,V36,V34,V30,prepare,verify,load_npz,modeldir,scoredir,scorepath,seal,check,save
from .data import freeze_inputs
from .methods import assess,combine


def worker(*args):
    env=dict(os.environ,OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',LOKY_MAX_CPU_COUNT='2')
    subprocess.run([sys.executable,'-m','src.experiments.rf_benign_coverage_v37.worker',*map(str,args)],cwd=ROOT,env=env,check=True)


def fit_score(lock):
    units={};reused={}
    for spec in lock['folds']:
        name=spec['fold_id'];worker('fit',name,'coverage');dst=modeldir(name);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
        for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
            for d in devices:
                worker('score',name,'coverage',d,role);dst=scoredir(name,d,role);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
                new=load_npz(dst/'scores.npz')
                for arm in ('source2','hybrid','source4_context'):
                    p=scorepath(name,arm,d,role);validate_pair(new,load_npz(p));reused[str(p)]=sha256(p)
    assert len(reused)==45
    r=dict(experiment_sha256=lock['sha256'],units=units,reused_scores=reused,before_cutoffs=True,new_models=3,new_score_bundles=15,reused_score_bundles=45)
    r['sha256']=digest(r);write_json(OUT/'all_models_scores_frozen.json',r)


def cutoffs(lock):
    scores=verify_record(read_json(OUT/'all_models_scores_frozen.json'));assert scores['before_cutoffs'];cuts=[]
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0];sources=spec['calibration_devices'];data={}
        for d in sources:
            a=load_npz(scorepath(name,'coverage',d,'CAL'));data[d]=dict(role='calibration',scores=a['scores'],classes=a['classes'],blocks=a['blocks'])
        c=select(data,held,sources)['block_max'];cuts.append(dict(c,fold_id=name,arm='coverage',evaluation_device=held))
    write_json(OUT/'cutoffs.json',cuts)
    r=dict(experiment_sha256=lock['sha256'],before_EVAL_metrics=True,CAL_only=True,new_cutoffs=3,block_constraints=60,cutoffs_sha256=sha256(OUT/'cutoffs.json'))
    r['sha256']=digest(r);write_json(OUT/'all_cutoffs_frozen.json',r)
    print(json.dumps(dict(status='cutoffs_frozen',cuts=[dict(fold=c['fold_id'],cut=c['threshold']) for c in cuts])),flush=True)


def compute(lock):
    cuts=read_json(OUT/'cutoffs.json');oldcuts=read_json(V34/'cutoffs.json');v36cuts=read_json(V36/'cutoffs.json');practicalcuts=read_json(V30/'inner_cutoffs.json')
    records=[];paired={n:[] for n in ('primary','anchor','practical')};bundles={n:[] for n in paired};changes=[];changed_rows=[]
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0]
        data={arm:load_npz(scorepath(name,arm,held,'EVAL')) for arm in ('source2','hybrid','coverage','source4_context')}
        for f in data.values():validate_pair(f,data['coverage'])
        cut=lambda rows,arm:next(c['threshold'] for c in rows if c['fold_id']==name and c['arm']==arm)
        cs=dict(source2=cut(oldcuts,'source2'),hybrid=cut(v36cuts,'hybrid'),coverage=cut(cuts,'coverage'),source4_context=cut(oldcuts,'source4'),original=cut(practicalcuts,'rf11'))
        for method,arm in [('source2_CAL4','source2'),('hybrid_CAL4','hybrid'),('coverage_CAL4','coverage'),('source4_CAL4','source4_context'),('source2_V30_CAL2','source2')]:
            f=data[arm];threshold=cs['original'] if method=='source2_V30_CAL2' else cs[arm]
            metrics=summarize(f,f['scores'],f['closed_set'],f['candidate_class'],threshold)
            records.append(dict(fold_id=name,evaluation_device=held,method=method,threshold=threshold,metrics=metrics,class_naming_model='own_RF11'))
        for comparison,baseline,threshold in [('primary','hybrid',cs['hybrid']),('anchor','source2',cs['source2']),('practical','source2',cs['original'])]:
            for arm,f,c in [('control',data[baseline],threshold),('coverage',data['coverage'],cs['coverage'])]:
                paired[comparison].append(dict(fold_id=name,evaluation_device=held,arm=arm,threshold=c,metrics=summarize(f,f['scores'],f['closed_set'],f['candidate_class'],c)))
            old=data[baseline];new=data['coverage'];before=old['scores']>=threshold;after=new['scores']>=cs['coverage']
            changes.extend(dict(comparison=comparison,fold_id=name,device=held,**r) for r in transitions(old['classes'],before,after))
            for i in np.flatnonzero(before!=after):
                changed_rows.append(dict(comparison=comparison,fold_id=name,device=held,class_id=CLASSES[int(old['classes'][i])],file_id=int(old['file_id'][i]),
                    raw_row_id_0based=int(old['row_index'][i]),group_id=int(old['group_id'][i]),control_score=float(old['scores'][i]),coverage_score=float(new['scores'][i]),
                    control_cut=threshold,coverage_cut=cs['coverage'],before_alert=bool(before[i]),after_alert=bool(after[i])))
            bundles[comparison].append(dict(device=held,frame=old,scores=[old['scores'],new['scores']],cutoffs=[threshold,cs['coverage']]))
    assessments={name:assess(rr) for name,rr in paired.items()};decision=combine(assessments);ci=[];draws={}
    with threadpool_limits(limits=2):
        for comparison,bb in bundles.items():
            rr,dd=bootstrap(bb,lock['bootstrap_replicates'])
            for r in rr:r.update(comparison=comparison,delta_candidate_minus_control=r.pop('delta_coverage_minus_uniform'))
            ci.extend(rr);draws.update({comparison+'__'+k:v for k,v in dd.items()})
    return records,paired,changes,changed_rows,assessments,decision,ci,draws


def evaluate(lock):
    f=verify_record(read_json(OUT/'all_cutoffs_frozen.json'));assert f['before_EVAL_metrics'] and f['cutoffs_sha256']==sha256(OUT/'cutoffs.json')
    records,paired,changes,changed_rows,assessments,decision,ci,draws=compute(lock)
    for r in records:
        if r['method']!='coverage_CAL4':
            old=next(x for x in read_json(V36/'route_metrics.json') if x['method']==r['method'] and x['fold_id']==r['fold_id'])
            assert r['metrics']==old['metrics'] and r['threshold']==old['threshold']
    write_json(OUT/'route_metrics.json',records);write_json(OUT/'paired_comparison_metrics.json',paired);save('alert_transitions',changes);save('changed_EVAL_rows',changed_rows)
    write_json(OUT/'assessments.json',assessments);write_json(OUT/'decision.json',decision);save('group_bootstrap_intervals',ci);np.savez_compressed(OUT/'group_bootstrap_draws.npz',**draws)
    names=('route_metrics.json','paired_comparison_metrics.json','alert_transitions.json','changed_EVAL_rows.json','assessments.json','decision.json','group_bootstrap_intervals.json','group_bootstrap_draws.npz')
    sealrec=dict(experiment_sha256=lock['sha256'],files={n:sha256(OUT/n) for n in names});sealrec['sha256']=digest(sealrec);write_json(OUT/'all_decisions_frozen.json',sealrec)
    print(json.dumps(dict(status='evaluated',decision=decision,assessments=assessments)),flush=True)


def run():
    lock=verify(deep=True)
    if (OUT/'run_complete.json').exists():raise FileExistsError('Completed experiment preserved')
    if not (OUT/'all_inputs_frozen.json').exists():freeze_inputs(lock)
    else:
        f=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert f['before_first_fit']
        for rel,h in f['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    fit_score(lock);cutoffs(lock);evaluate(lock)
    write_json(OUT/'run_complete.json',dict(status='computed_awaiting_audit',new_models=3,new_scores=15,reused_scores=45,current_reference_changed=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
