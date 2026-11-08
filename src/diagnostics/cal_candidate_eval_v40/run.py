"""Freeze inputs, evaluate immutable cuts once, then independently audit."""
from pathlib import Path
import argparse,ast,csv,json
from src.diagnostics.cal_group_bootstrap_v39.storage import read_json,read_record,write_json,sha256,runtime
from .inputs import ROOT,BASE,CAL,specification,load_frames,require
from .schema import CLASSES,COMPARISONS

SOURCE=ROOT/'src/diagnostics/cal_candidate_eval_v40';TESTS=ROOT/'tests/experiments/cal_candidate_eval_v40'
OUT=BASE/'stage_B_EVAL_001';REV=BASE/'revisions/stage_B_EVAL_001'
PROTOCOL=ROOT/'docs/protocols/CAL_CANDIDATE_EVAL_V40_PROTOCOL_TH.md'

def source_safety():
    for p in SOURCE.glob('*.py'):
        for n in ast.walk(ast.parse(p.read_text(encoding='utf-8'))):
            if isinstance(n,ast.Call):
                name=n.func.attr if isinstance(n.func,ast.Attribute) else n.func.id if isinstance(n.func,ast.Name) else ''
                require(name not in {'fit','predict','predict_proba','decision_function','calibrate','solve_block','nextafter','multinomial','default_rng','bootstrap'},'Training/calibration/RNG call forbidden in evaluation')

def prepare():
    if OUT.exists():raise FileExistsError('Existing evaluation preserved')
    source_safety();folds,units,inputs,cal_manifest=specification()
    sources=[*sorted(SOURCE.glob('*.py')),*sorted(TESTS.glob('*.py')),SOURCE/'README.md',PROTOCOL]
    for name in ('src/experiments/rf_group_holdout_v24/metrics.py','src/experiments/rf_source_diversity_v34/methods.py',
                 'src/experiments/rf_benign_coverage_v37/methods.py','src/experiments/rf_inner_device_v4/methods.py',
                 'src/diagnostics/measurements_v1/metrics.py','src/core/multiclass.py','src/core/common.py'):
        sources.append(ROOT/name)
    bindings={p.relative_to(ROOT).as_posix():sha256(p) for p in sources}
    OUT.mkdir()
    for p in sources:
        dst=OUT/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb') as f:f.write(p.read_bytes())
    data=(CAL/'candidate_CAL_cutoffs.json').read_bytes()
    with (OUT/'frozen_candidate_CAL_cutoffs.json').open('xb') as f:f.write(data)
    lock=write_json(OUT/'evaluation_lock.json',dict(status='locked_before_EVAL_arrays_and_metrics',date_local='2026-10-29',version=40,
        source_bindings=bindings,input_bindings=inputs,folds=folds,score_units=units,runtime=runtime(),
        cutoff_manifest_sha256=sha256(CAL/'CAL_CUTOFF_MANIFEST.json'),cutoff_manifest_canonical_digest=cal_manifest['sha256'],
        candidate_cut_file_sha256=sha256(OUT/'frozen_candidate_CAL_cutoffs.json'),
        comparisons=COMPARISONS,point_metrics_only=True,new_draws=0,new_models=0,new_predictions=0,
        EVAL_authorized_for_metrics_only=True,select_or_tune_cut_from_EVAL=False,reference_changed=False,outer4_opened=False),sealed=True)
    print(json.dumps(dict(status='prepared_before_EVAL_metrics',score_bundles=len(units),sha256=lock['sha256'])))

def verify():
    lock=read_record(OUT/'evaluation_lock.json');require(lock['runtime']==runtime(),'Runtime changed')
    for name,h in {**lock['source_bindings'],**lock['input_bindings']}.items():require(sha256(ROOT/name)==h,'Frozen evaluation input/source changed: '+name)
    require(sha256(OUT/'frozen_candidate_CAL_cutoffs.json')==lock['candidate_cut_file_sha256']==sha256(CAL/'candidate_CAL_cutoffs.json'),'Candidate cuts changed')
    require(sha256(CAL/'CAL_CUTOFF_MANIFEST.json')==lock['cutoff_manifest_sha256'],'CAL cutoff manifest changed')
    source_safety();return lock

def thresholds(lock):
    frozen=read_json(OUT/'frozen_candidate_CAL_cutoffs.json');v37=read_json(ROOT/'results/rf_benign_coverage_v37/cutoffs.json')
    v36=read_json(ROOT/'results/rf_benign_diversity_v36/cutoffs.json');v34=read_json(ROOT/'results/rf_source_diversity_v34/cutoffs.json');v30=read_json(ROOT/'results/rf_binary_inner_v30/inner_cutoffs.json')
    result={}
    for f in lock['folds']:
        name=f['fold_id']
        def get(rows,arm):return next(r['threshold'] for r in rows if r['fold_id']==name and r['arm']==arm)
        result[name]=dict(candidate40=next(c['cut'] for c in frozen if c['fold_id']==name),coverage_CAL4=get(v37,'coverage'),
            hybrid_CAL4=get(v36,'hybrid'),source2_CAL4=get(v34,'source2'),source2_V30_CAL2=get(v30,'rf11'))
    return result

def save_csv(name,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    if not fields:fields=['fold_id','device','class_id','event'] if name.startswith('within_model') else ['comparison','device','class_id','support','before','after']
    with (OUT/name).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def evaluate():
    from .methods import metrics,validate_pair,decisions,within_model_changes
    lock=verify()
    if (OUT/'evaluation_computed.json').exists() or (OUT/'route_metrics.json').exists():raise FileExistsError('Existing metrics preserved; no EVAL-driven retry')
    cuts=thresholds(lock);frames,loaded=load_frames(lock);old=read_json(ROOT/'results/rf_benign_coverage_v37/route_metrics.json')
    routes=[];changes=[];reproduced=0
    arms={'candidate40':'coverage','coverage_CAL4':'coverage','hybrid_CAL4':'hybrid','source2_CAL4':'source2','source2_V30_CAL2':'source2'}
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0]
        for arm in ('source2','hybrid'):validate_pair(frames[name,'coverage'],frames[name,arm])
        for method,arm in arms.items():
            cutoff=cuts[name][method];result=metrics(frames[name,arm],cutoff)
            if method!='candidate40':
                prior=next(r for r in old if r['fold_id']==name and r['method']==method)
                require(result==prior['metrics'] and cutoff==prior['threshold'],'Frozen control/context metrics not reproduced')
                reproduced+=1
            routes.append(dict(fold_id=name,evaluation_device=held,method=method,score_arm=arm,threshold=cutoff,metrics=result,class_naming_model='own_RF11'))
        a=next(r for r in routes if r['fold_id']==name and r['method']=='coverage_CAL4')['metrics']
        b=next(r for r in routes if r['fold_id']==name and r['method']=='candidate40')['metrics']
        for weighting in ('row_weighted','pattern_weighted'):require(a[weighting]['closed_types']==b[weighting]['closed_types'],'Fixed class head changed')
        changes.extend(within_model_changes(frames[name,'coverage'],cuts[name]['coverage_CAL4'],cuts[name]['candidate40'],name,held))
    require(reproduced==12,'Expected all 12 control/context routes')
    paired,assessments,decision=decisions(routes)
    write_json(OUT/'route_metrics.json',routes);write_json(OUT/'paired_comparison_metrics.json',paired)
    write_json(OUT/'assessments.json',assessments);write_json(OUT/'decision.json',decision)
    write_json(OUT/'within_model_changed_rows.json',changes);save_csv('within_model_changed_rows.csv',changes)
    failures=[dict(comparison=k,**r) for k,a in assessments.items() for r in a['class_guard_failures']]
    write_json(OUT/'class_guard_failures.json',failures);save_csv('class_guard_failures.csv',failures)
    write_json(OUT/'input_access.json',dict(loaded_npz_paths=loaded,unique_EVAL_score_bundles=9,new_predictions=0,outer4_opened=False))
    verify()
    names=('route_metrics.json','paired_comparison_metrics.json','assessments.json','decision.json','within_model_changed_rows.json',
           'within_model_changed_rows.csv','class_guard_failures.json','class_guard_failures.csv','input_access.json')
    r=write_json(OUT/'evaluation_computed.json',dict(status='computed_awaiting_independent_audit',evaluation_digest=lock['sha256'],
        control_context_routes_reproduced=12,candidate_routes=3,fixed_CAL_manifest_sha256=lock['cutoff_manifest_sha256'],
        files={n:sha256(OUT/n) for n in names},new_models=0,new_predictions=0,new_draws=0),sealed=True)
    print(json.dumps(dict(status=r['status'],assessments={k:a['passed'] for k,a in assessments.items()})))

def audit():
    from .audit import audit_metrics,audit_assessment
    lock=verify()
    if (OUT/'completion.json').exists():raise FileExistsError('Completed evaluation preserved')
    computed=read_record(OUT/'evaluation_computed.json');require(computed['evaluation_digest']==lock['sha256'],'Evaluation digest differs')
    for name,h in computed['files'].items():require(sha256(OUT/name)==h,'Evaluation result changed: '+name)
    frames,_=load_frames(lock);routes=read_json(OUT/'route_metrics.json')
    for r in routes:audit_metrics(frames[r['fold_id'],r['score_arm']],r['threshold'],r['metrics'])
    paired=read_json(OUT/'paired_comparison_metrics.json');assessments=read_json(OUT/'assessments.json')
    for name in COMPARISONS:audit_assessment(paired[name],assessments[name])
    decision=read_json(OUT/'decision.json');passed=all(a['passed'] for a in assessments.values())
    require(decision['candidate_eligible_for_multiseed_validation']==passed and not decision['new_method_promoted'] and not decision['production_ready'],'Qualification/disposition differs')
    changes=read_json(OUT/'within_model_changed_rows.json')
    for spec in lock['folds']:
        name=spec['fold_id'];a=next(r for r in routes if r['fold_id']==name and r['method']=='coverage_CAL4')['metrics']['row_weighted']['detection']
        b=next(r for r in routes if r['fold_id']==name and r['method']=='candidate40')['metrics']['row_weighted']['detection'];selected=[r for r in changes if r['fold_id']==name]
        require(sum(r['event']=='FP_removed' for r in selected)==a['FP']-b['FP'] and sum(r['event']=='TP_lost' for r in selected)==b['FN']-a['FN'],'Fixed-score transition counts differ')
    verify()
    files={p.relative_to(OUT).as_posix():sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
    mf=write_json(OUT/'REPORT_MANIFEST.json',dict(status='audited_fixed_cut_EVAL',evaluation_digest=lock['sha256'],files=files),sealed=True)
    done=write_json(OUT/'completion.json',dict(status='completed_audited_no_auto_promote',evaluation_digest=lock['sha256'],report_manifest_digest=mf['sha256'],
        routes_audited=15,row_pattern_confusion_pairs_audited=30,normal_block_rates_audited=75,comparisons_audited=3,
        passed_all_comparisons=passed,thresholds_changed_after_EVAL=False,new_models=0,new_predictions=0,new_draws=0,
        reference_changed=False,outer4_opened=False),sealed=True)
    print(json.dumps(dict(status=done['status'],passed_all_comparisons=passed,comparisons={k:a['passed'] for k,a in assessments.items()})))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','evaluate','audit','verify'));a=p.parse_args()
    prepare() if a.command=='prepare' else evaluate() if a.command=='evaluate' else audit() if a.command=='audit' else print(json.dumps(dict(status='passed',sha256=verify()['sha256'])))
