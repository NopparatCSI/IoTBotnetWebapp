import argparse, json, os, shutil, subprocess, sys
import numpy as np
from threadpoolctl import threadpool_limits
from src.common import read_json, write_json, digest, CLASSES
from src.benchmark_protocol import sha256, verify_record
from src.experiments.rf_multisource_cal_v25.calibration import select
from src.experiments.rf_group_holdout_v24.metrics import summarize, bootstrap
from src.experiments.rf_class_confidence_v27.scoring import transitions
from .common import ROOT, OUT, V30, ARMS, META, prepare, verify, sample, cohort, modeldir, scoredir, oldscore, load_npz, seal, check, save
from .data import freeze_inputs
from .methods import assess, combine, validate_pair


def worker(*args):
    env=dict(os.environ,OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',LOKY_MAX_CPU_COUNT='2')
    subprocess.run([sys.executable,'-m','src.experiments.rf_source_diversity_v34.worker',*map(str,args)],cwd=ROOT,env=env,check=True)


def reference_control(spec,lock):
    name=spec['fold_id'];dst=modeldir(name,'source2')
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Partial control reference preserved')
    old=read_json(V30/'models'/name/'rf11/reference.json')
    assert sha256(old['model_path'])==old['model_sha256'] and old['RF_parameters']==lock['RF_parameters']
    assert old['fit_devices']==spec['source2_devices']
    assert old['raw_training_x_sha256']==read_json(sample(name,'source2')/'identity.json')['raw_feature_sha256']
    dst.mkdir(parents=True);write_json(dst/'reference.json',dict(old,arm='source2',reused_V30=True));seal(dst,lock)


def reuse_score(spec,device,role,lock):
    name=spec['fold_id'];dst=scoredir(name,'source2',device,role)
    if (dst/'completion.json').exists():check(dst,lock);return
    if dst.exists():raise FileExistsError('Partial reused score preserved')
    source=oldscore(name,device,role);old=load_npz(source);frame=load_npz(cohort(device,role)/'rows.npz')
    validate_pair(old,frame);ref=read_json(modeldir(name,'source2')/'reference.json')
    dst.mkdir(parents=True);shutil.copyfile(source,dst/'scores.npz')
    write_json(dst/'reuse.json',dict(source_path=str(source),source_sha256=sha256(source),
               model_sha256=ref['model_sha256'],cohort_identity_sha256=sha256(cohort(device,role)/'identity.json'),
               no_new_prediction=True));seal(dst,lock)


def fit_score(lock):
    units={};new_scores=reused=0
    for spec in lock['folds']:
        name=spec['fold_id'];reference_control(spec,lock);worker('fit',name,'source4')
        for arm in ARMS:
            dst=modeldir(name,arm);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
            for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
                for device in devices:
                    can_reuse=arm=='source2' and (role=='EVAL' or device in spec['original_calibration_devices'])
                    if can_reuse:reuse_score(spec,device,role,lock);reused+=1
                    else:worker('score',name,arm,device,role);new_scores+=1
                    dst=scoredir(name,arm,device,role);check(dst,lock);units[str(dst.relative_to(OUT))]=sha256(dst/'completion.json')
    assert new_scores==21 and reused==9
    r=dict(experiment_sha256=lock['sha256'],units=units,before_cutoffs=True,new_models=3,new_score_bundles=21,
           reused_score_bundles=9,total_score_bundles=30,source2_models_reused=3)
    r['sha256']=digest(r);write_json(OUT/'all_models_scores_frozen.json',r)


def cutoffs(lock):
    frozen=verify_record(read_json(OUT/'all_models_scores_frozen.json'));assert frozen['before_cutoffs'];cuts=[]
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0];sources=spec['calibration_devices']
        assert len(sources)==4 and held not in sources
        for arm in ARMS:
            data={}
            for d in sources:
                a=load_npz(scoredir(name,arm,d,'CAL')/'scores.npz')
                data[d]=dict(role='calibration',scores=a['scores'],blocks=a['blocks'],classes=a['classes'])
            c=select(data,held,sources)['block_max'];cuts.append(dict(c,fold_id=name,arm=arm,evaluation_device=held))
    write_json(OUT/'cutoffs.json',cuts)
    r=dict(experiment_sha256=lock['sha256'],before_EVAL_metrics=True,CAL_only=True,source4_shared_for_both_arms=True,
           cutoffs=6,source_block_constraints=120,cutoffs_sha256=sha256(OUT/'cutoffs.json'))
    r['sha256']=digest(r);write_json(OUT/'all_cutoffs_frozen.json',r)
    print(json.dumps(dict(status='cutoffs_frozen',cutoffs=[dict(fold=c['fold_id'],arm=c['arm'],cut=c['threshold']) for c in cuts])),flush=True)


def compute(lock):
    cuts=read_json(OUT/'cutoffs.json');oldcuts=read_json(V30/'inner_cutoffs.json')
    records=[];paired={'primary':[],'practical':[]};bundles={'primary':[],'practical':[]};changes=[];changed_rows=[]
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0]
        a=load_npz(scoredir(name,'source2',held,'EVAL')/'scores.npz');b=load_npz(scoredir(name,'source4',held,'EVAL')/'scores.npz');validate_pair(a,b)
        cs={arm:next(c['threshold'] for c in cuts if c['fold_id']==name and c['arm']==arm) for arm in ARMS}
        original=next(c['threshold'] for c in oldcuts if c['fold_id']==name and c['arm']=='rf11')
        methods=[('source2_CAL4',a,cs['source2']),('source4_CAL4',b,cs['source4']),('source2_V30_CAL2',a,original)]
        for method,f,cut in methods:
            m=summarize(f,f['scores'],f['closed_set'],f['candidate_class'],cut)
            records.append(dict(fold_id=name,evaluation_device=held,method=method,threshold=cut,
                                fit_devices=spec['fit_devices'] if method=='source4_CAL4' else spec['source2_devices'],
                                metrics=m,class_naming_model='own_RF11'))
        for comparison,cut in [('primary',cs['source2']),('practical',original)]:
            for arm,f,threshold in [('source2',a,cut),('source4',b,cs['source4'])]:
                m=summarize(f,f['scores'],f['closed_set'],f['candidate_class'],threshold)
                paired[comparison].append(dict(fold_id=name,evaluation_device=held,arm=arm,threshold=threshold,metrics=m))
            before=a['scores']>=cut;after=b['scores']>=cs['source4']
            changes.extend(dict(comparison=comparison,fold_id=name,device=held,**r) for r in transitions(a['classes'],before,after))
            for i in np.flatnonzero(before!=after):
                changed_rows.append(dict(comparison=comparison,fold_id=name,device=held,class_id=CLASSES[int(a['classes'][i])],
                                         file_id=int(a['file_id'][i]),raw_row_id_0based=int(a['row_index'][i]),group_id=int(a['group_id'][i]),
                                         source2_score=float(a['scores'][i]),source4_score=float(b['scores'][i]),
                                         source2_cutoff=cut,source4_cutoff=cs['source4'],before_alert=bool(before[i]),after_alert=bool(after[i])))
            bundles[comparison].append(dict(device=held,frame=a,scores=[a['scores'],b['scores']],cutoffs=[cut,cs['source4']]))
    assessments={c:assess(rr) for c,rr in paired.items()};ci=[];draws={}
    with threadpool_limits(limits=2):
        for comparison,bb in bundles.items():
            rr,dd=bootstrap(bb,lock['bootstrap_replicates'])
            for r in rr:r.update(comparison=comparison,delta_candidate_minus_control=r.pop('delta_coverage_minus_uniform'))
            ci.extend(rr);draws.update({comparison+'__'+k:v for k,v in dd.items()})
    return records,paired,changes,changed_rows,assessments,combine(assessments['primary'],assessments['practical']),ci,draws


def evaluate(lock):
    frozen=verify_record(read_json(OUT/'all_cutoffs_frozen.json'));assert frozen['before_EVAL_metrics']
    assert frozen['cutoffs_sha256']==sha256(OUT/'cutoffs.json')
    records,paired,changes,changed_rows,assessments,decision,ci,draws=compute(lock)
    for r in records:
        if r['method']=='source2_V30_CAL2':
            old=next(x for x in read_json(V30/'inner_route_metrics.json') if x['evaluation_device']==r['evaluation_device'] and x['arm']=='rf11')
            assert r['metrics']==old['metrics'] and r['threshold']==old['threshold']
    write_json(OUT/'route_metrics.json',records);write_json(OUT/'paired_comparison_metrics.json',paired)
    save('alert_transitions',changes);save('changed_EVAL_rows',changed_rows);write_json(OUT/'assessments.json',assessments)
    write_json(OUT/'decision.json',decision);save('group_bootstrap_intervals',ci);np.savez_compressed(OUT/'group_bootstrap_draws.npz',**draws)
    names=('route_metrics.json','paired_comparison_metrics.json','alert_transitions.json','changed_EVAL_rows.json',
           'assessments.json','decision.json','group_bootstrap_intervals.json','group_bootstrap_draws.npz')
    r=dict(experiment_sha256=lock['sha256'],files={n:sha256(OUT/n) for n in names});r['sha256']=digest(r)
    write_json(OUT/'all_decisions_frozen.json',r)
    print(json.dumps(dict(status='evaluated',decision=decision,assessments=assessments)),flush=True)


def run():
    lock=verify(deep=True)
    if (OUT/'run_complete.json').exists():raise FileExistsError('Completed diversity experiment preserved')
    if not (OUT/'all_inputs_frozen.json').exists():freeze_inputs(lock)
    else:
        frozen=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert frozen['before_first_fit']
        for rel,h in frozen['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    write_json(OUT/'workflow_status.json',dict(status='running',stage='fit_and_score'))
    fit_score(lock);cutoffs(lock);evaluate(lock)
    write_json(OUT/'run_complete.json',dict(status='computed_awaiting_audit',new_models=3,new_score_bundles=21,reused_score_bundles=9,
               current_reference_changed=False,confirmation_run=False))
    write_json(OUT/'workflow_status.json',dict(status='computed_awaiting_audit'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args()
    prepare() if a.command=='prepare' else run()
