from pathlib import Path
import argparse,gc,hashlib,json,time,platform,importlib.metadata
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits
from src.experiments.rf_xgb_v44_p1.native import NativeXGB11,shared_weights,native_params
from src.experiments.rf_xgb_v44_p1.contracts import Mask115,outputs,audit_outputs,authorize
from src.experiments.rf_benign_density_coverage_v42_p2.loader import sha,array_sha
from src.experiments.rf_benign_density_coverage_v42_p3.access import StageReader,identity
from src.experiments.rf_benign_density_coverage_v42.contracts import calibrate
from src.experiments.rf_benign_density_coverage_v42_p3.audit import calibration_audit,metric_audit,guard_audit
from src.experiments.rf_benign_density_coverage_v42_p3.bootstrap import bootstrap
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap as legacy_bootstrap
from src.experiments.rf_benign_coverage_v37.methods import assess

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/rf_xgb_v44';OUT=BASE/'P3_P5_001'
ARMS=('rf_fixed','xgb');COMPARISONS=('same_weights','historical36','anchor','practical')
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def save_record(p,x):x=dict(x);x['sha256']=digest(x);put(p,x);return x
def record(p):
    x=read(p);assert x['sha256']==digest({k:v for k,v in x.items() if k!='sha256'});return x
def freeze(folder,lock):return save_record(folder/'completion.json',dict(execution_lock_digest=lock['sha256'],files={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}))
def check_freeze(folder,lock):
    done=record(folder/'completion.json');assert done['execution_lock_digest']==lock['sha256']
    for rel,h in done['files'].items():assert sha(folder/rel)==h,rel
    return done


def cuts_ready(lock):
    path=OUT/'all_cutoffs_frozen.json'
    if not path.exists():return False
    proof=record(path)
    if proof['execution_lock_digest']!=lock['sha256'] or proof['cuts']!=6 or not proof['CAL_only'] or not proof['before_any_EVAL_access']:raise ValueError('Invalid six-cut freeze')
    assert proof['cutoffs_sha256']==sha(OUT/'cutoffs.json')
    assert proof['models_CAL_freeze_sha256']==sha(OUT/'all_models_CAL_scores_frozen.json')
    rows=read(OUT/'cutoffs.json')
    expected={(f['fold_id'],a) for f in lock['folds'] for a in ARMS}
    if len(rows)!=6 or {(r['fold_id'],r['arm']) for r in rows}!=expected:raise ValueError('All six distinct fold/arm cutoffs required')
    if any(not np.isfinite(r['threshold']) or not 0<=r['threshold']<=1 or len(r['constraints'])!=20 for r in rows):raise ValueError('Invalid cutoff or CAL constraints')
    return True


def prepare():
    if (BASE/'P3_execution_lock.json').exists() or OUT.exists():raise FileExistsError('Old run preserved')
    tests=read(BASE/'P3_synthetic_test_record.json');assert tests['successful']
    p2lock=read(BASE/'P2_execution_lock.json');p2done=read(BASE/'P2_inputs_001/completion.json')
    assert p2done['execution_lock_sha256']==sha(BASE/'P2_execution_lock.json')
    bindings={}
    for rel,h in {**p2lock['bindings'],**p2lock['helper_hashes'],**p2lock['metadata_input_bindings']}.items():
        assert sha(ROOT/rel)==h,rel;bindings[rel]=h
    for rel,h in p2done['files'].items():
        path=BASE/'P2_inputs_001'/rel;assert sha(path)==h;bindings[path.relative_to(ROOT).as_posix()]=h
    frozen=read(BASE/'P2_inputs_001/all_inputs_frozen.json')
    for key in ('manifest','cohort_bindings'):
        path=frozen[key+'_path'];assert sha(ROOT/path)==frozen[key+'_sha256'];bindings[path]=frozen[key+'_sha256']
    parent=read(ROOT/'results/rf_benign_density_coverage_v42/revisions/P3_P5_001/execution_lock.json');old=[]
    for item in parent['old_EVAL_scores']:
        if item['label'] not in ('A','B36'):continue
        rel=item['path'];h=parent['parent_bindings'][rel];assert sha(ROOT/rel)==h;bindings[rel]=h;old.append(item)
    helperfiles=['src/experiments/rf_benign_density_coverage_v42/contracts.py','src/experiments/rf_benign_density_coverage_v42_p3/audit.py',
        'src/experiments/rf_benign_density_coverage_v42_p3/bootstrap.py','src/experiments/rf_group_holdout_v24/metrics.py',
        'src/experiments/rf_benign_coverage_v37/methods.py','src/experiments/rf_source_diversity_v34/methods.py',
        'src/core/multiclass.py','src/experiments/rf_inner_device_v4/methods.py','src/measurements/metrics.py']
    for rel in helperfiles:
        if (ROOT/rel).exists():bindings[rel]=sha(ROOT/rel)
    for rel in ['results/rf_benign_density_coverage_v42/P3_P5_001/route_metrics.json','results/rf_xgb_v44/P3_synthetic_test_record.json',
                'results/rf_xgb_v44/P2_execution_lock.json','results/rf_xgb_v44/P2_inputs_001/completion.json']:
        bindings[rel]=sha(ROOT/rel)
    for folder in [Path(__file__).parent,ROOT/'tests/experiments/rf_xgb_v44_p3']:
        for path in folder.glob('*.py'):bindings[path.relative_to(ROOT).as_posix()]=sha(path)
    lock=dict(version=44,stage='P3_locked_before_training',bindings=bindings,folds=frozen['folds'],samples=frozen['samples'],
        runtime=p2lock['runtime'],RF_parameters=p2lock['RF_parameters'],xgb_parameters=native_params(),num_boost_round=300,
        old_EVAL_scores=old,new_models=6,new_CAL_score_bundles=24,new_EVAL_score_bundles=6,
        comparisons=list(COMPARISONS),CAL_only=True,all_six_cuts_before_any_EVAL=True,
        no_tuning_no_early_stopping=True,bootstrap_replicates=2000,reference_version=10,outer4_permitted=False,auto_promote=False)
    save_record(BASE/'P3_execution_lock.json',lock);print('{"stage":"v44_P3_locked_before_training"}',flush=True)


def verify_lock():
    lock=record(BASE/'P3_execution_lock.json')
    assert platform.python_version()==lock['runtime']['python']
    for n,v in lock['runtime']['base_versions'].items():assert importlib.metadata.version(n)==v
    assert importlib.metadata.version('xgboost')=='3.0.5'
    for rel,h in lock['bindings'].items():assert sha(ROOT/rel)==h,rel
    for rel,h in lock['runtime']['files'].items():assert sha(BASE/'runtime_preparation'/rel)==h
    return lock


def fit(fold,arm,reader,lock):
    item=next(x for x in lock['samples'] if x['fold_id']==fold['fold_id']);f=load(ROOT/item['rows_path'])
    x=reader.fit_features(f);w=np.load(ROOT/item['weights_path'],allow_pickle=False)
    assert array_sha(x)==item['raw_feature_sha256'] and identity(f)==item['identity_sha256'] and array_sha(w)==item['weights_array_sha256']
    np.testing.assert_array_equal(w,shared_weights(f['classes']))
    model=RandomForestClassifier(**lock['RF_parameters']) if arm=='rf_fixed' else NativeXGB11(n_estimators=300)
    pipe=Pipeline([('mask',Mask115()),('learner',model)]);dst=OUT/'models'/fold['fold_id']/arm;dst.mkdir(parents=True,exist_ok=False)
    print(json.dumps(dict(stage='fit_started',fold=fold['fold_id'],arm=arm,rows=len(x))),flush=True)
    start=time.perf_counter();pipe.fit(x,f['classes'],learner__sample_weight=w);seconds=time.perf_counter()-start
    assert array_sha(x)==item['raw_feature_sha256'] and np.array_equal(model.classes_,np.arange(11))
    if arm=='rf_fixed':
        for tree in model.estimators_:
            draws=np.random.RandomState(tree.random_state).randint(0,len(w),len(w));mass=np.bincount(f['classes'][draws],weights=w[draws],minlength=11)
            root=tree.tree_.value[0,0];np.testing.assert_allclose(root/root.sum(),mass/mass.sum(),rtol=1e-8,atol=1e-8)
            assert not np.isin(tree.tree_.feature,np.arange(30)).any()
        extra=dict(weighted_roots_verified=300,RF_parameters=model.get_params())
    else:
        assert model.booster_.num_boosted_rounds()==300 and model.weight_parity_verified_
        assert all(30<=int(key[1:])<115 for key in model.booster_.get_score())
        model.save_native(dst/'model.ubj');restored=NativeXGB11().load_native(dst/'model.ubj')
        probe=Mask115().transform(x[:300]);np.testing.assert_array_equal(model.predict_proba(probe),restored.predict_proba(probe))
        put(dst/'native_config.json',json.loads(model.booster_.save_config()));extra=dict(boosting_rounds=300,trees=len(model.booster_.get_dump()),native_roundtrip=True,DMatrix_weight_parity=True)
    joblib.dump(pipe,dst/'model.joblib',compress=3);restored=joblib.load(dst/'model.joblib')
    probe=x[np.linspace(0,len(x)-1,300,dtype=int)];p=pipe.predict_proba(probe);np.testing.assert_array_equal(p,restored.predict_proba(probe))
    changed=probe.copy();changed[:,:30]=123456;np.testing.assert_array_equal(p,pipe.predict_proba(changed));audit_outputs(p,model.classes_,outputs(p,model.classes_,arm))
    put(dst/'reference.json',dict(version=44,fold_id=fold['fold_id'],arm=arm,fit_rows=len(w),fit_seconds=seconds,model_sha256=sha(dst/'model.joblib'),
        raw_feature_sha256=array_sha(x),weights_sha256=array_sha(w),identity_sha256=identity(f),masked_features=list(range(30)),
        all_classes=list(map(int,model.classes_)),roundtrip_and_mask_invariance=True,**extra))
    freeze(dst,lock);del x,w,restored;gc.collect()
    print(json.dumps(dict(stage='model_trained_audited_frozen',fold=fold['fold_id'],arm=arm,fit_seconds=round(seconds,2))),flush=True);return pipe


def score(fold,arm,device,role,pipe,reader,lock):
    authorize(role,device,fold,cuts_ready(lock) if role=='EVAL' else False)
    f,x=reader.cohort(fold,device,role);before=array_sha(x);parts={};dtype=None
    for at in range(0,len(x),5000):
        values=x[at:at+5000];p=pipe.predict_proba(values);dtype=str(p.dtype);np.testing.assert_array_equal(p,pipe.predict_proba(values))
        result=outputs(p,pipe['learner'].classes_,arm);audit_outputs(p,pipe['learner'].classes_,result)
        for key,v in result.items():parts.setdefault(key,[]).append(v)
    assert array_sha(x)==before
    dst=OUT/'scores'/fold['fold_id']/arm/role/device;dst.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(dst/'scores.npz',**f,**{k:np.concatenate(v) for k,v in parts.items()})
    put(dst/'identity.json',dict(fold_id=fold['fold_id'],arm=arm,role=role,device=device,rows=len(x),raw_feature_sha256=before,
        native_probability_dtype=dtype,score_dtype='float64',full_probability_reproduced_twice=True,independent_all_rows_output_audit=True,
        all_six_CAL_cuts_frozen_before_EVAL=cuts_ready(lock) if role=='EVAL' else None))
    freeze(dst,lock);del x;gc.collect();print(json.dumps(dict(stage='score_frozen',fold=fold['fold_id'],arm=arm,role=role,device=device)),flush=True)


def calibrate_all(lock):
    rows=[];audits=[]
    for fold in lock['folds']:
        for arm in ARMS:
            values=[];blocks=[]
            for i,device in enumerate(sorted(fold['calibration_devices'])):
                f=load(OUT/'scores'/fold['fold_id']/arm/'CAL'/device/'scores.npz');assert np.all(f['classes']==0)
                values.append(f['scores']);blocks.append(f['blocks'].astype(np.int64)+5*i)
            values=np.concatenate(values);blocks=np.concatenate(blocks);cut,constraints=calibrate(values,blocks)
            calibration_audit(values,blocks,cut,constraints)
            rows.append(dict(fold_id=fold['fold_id'],arm=arm,threshold=cut,threshold_hex=float(cut).hex(),constraints=constraints,source_devices=sorted(fold['calibration_devices'])))
            audits.append(dict(fold_id=fold['fold_id'],arm=arm,constraints_verified=20))
    put(OUT/'cutoffs.json',rows);put(OUT/'CAL_independent_audit.json',audits)
    save_record(OUT/'all_cutoffs_frozen.json',dict(execution_lock_digest=lock['sha256'],cuts=6,CAL_only=True,before_any_EVAL_access=True,
        cutoffs_sha256=sha(OUT/'cutoffs.json'),models_CAL_freeze_sha256=sha(OUT/'all_models_CAL_scores_frozen.json')))


def evaluate(lock):
    assert cuts_ready(lock);cuts=read(OUT/'cutoffs.json');oldroutes=read(ROOT/'results/rf_benign_density_coverage_v42/P3_P5_001/route_metrics.json')
    paired={c:[] for c in COMPARISONS};bundles={c:[] for c in COMPARISONS};routes=[];audits=[];oldrepro=[]
    for fold in lock['folds']:
        name=fold['fold_id'];d=fold['evaluation_devices'][0];frames={};thresholds={}
        for arm in ARMS:
            frames[arm]=load(OUT/'scores'/name/arm/'EVAL'/d/'scores.npz');thresholds[arm]=next(x['threshold'] for x in cuts if x['fold_id']==name and x['arm']==arm)
        for label,key,method in [('historical36','B36','hybrid_CAL4'),('anchor','A','source2_CAL4'),('practical','A','source2_V30_CAL2')]:
            p=next(x['path'] for x in lock['old_EVAL_scores'] if x['fold_id']==name and x['label']==key)
            frames[label]=load(ROOT/p);thresholds[label]=next(x['threshold'] for x in oldroutes if x['fold_id']==name and x['method']==method)
        current=frames['xgb']
        for label,f in frames.items():
            for key in ('file_id','row_index','classes','devices','group_id','blocks'):np.testing.assert_array_equal(f[key],current[key])
            m=summarize(f,f['scores'],f['closed_set'],f['candidate_class'],thresholds[label])
            audits.append(dict(fold_id=name,method=label,**metric_audit(f,f['scores'],f['closed_set'],f['candidate_class'],thresholds[label],m)))
            routes.append(dict(fold_id=name,evaluation_device=d,method=label,threshold=thresholds[label],metrics=m))
            if label not in ARMS:
                method={'historical36':'hybrid_CAL4','anchor':'source2_CAL4','practical':'source2_V30_CAL2'}[label]
                assert m==next(x['metrics'] for x in oldroutes if x['fold_id']==name and x['method']==method);oldrepro.append(dict(fold_id=name,method=label,exact_metrics=True))
        for comparison in COMPARISONS:
            control='rf_fixed' if comparison=='same_weights' else comparison
            for arm,label in [('control',control),('coverage','xgb')]:
                r=next(x for x in routes if x['fold_id']==name and x['method']==label)
                paired[comparison].append(dict(fold_id=name,evaluation_device=d,arm=arm,threshold=r['threshold'],metrics=r['metrics']))
            bundles[comparison].append(dict(device=d,frame=current,scores=[frames[control]['scores'],current['scores']],cutoffs=[thresholds[control],thresholds['xgb']]))
    assessments={name:assess(rr) for name,rr in paired.items()};guards={name:guard_audit(paired[name],assessments[name]) for name in COMPARISONS}
    intervals=[];draws={};ba=[]
    with threadpool_limits(limits=2):
        for name,b in bundles.items():
            rows,dd=bootstrap(b,2000);old,od=legacy_bootstrap(b,2000);assert set(dd)==set(od)
            for key in dd:np.testing.assert_array_equal(dd[key],od[key])
            for r,s in zip(rows,old):
                for key in ('CI95_lower','CI95_upper','valid_replicates'):assert r[key]==s[key]
                assert r['delta_candidate_minus_control']==s['delta_coverage_minus_uniform'];r['comparison']=name
            intervals.extend(rows);draws.update({name+'__'+k:v for k,v in dd.items()});ba.append(dict(comparison=name,replicates=2000,draws_and_intervals_independently_reproduced=True))
    decision=dict(version=44,candidate='xgb',comparisons_passed={k:v['passed'] for k,v in assessments.items()},
        eligible_for_independent_confirmation=all(v['passed'] for v in assessments.values()),new_method_promoted=False,reference_changed=False,production_ready=False,posthoc_development=True)
    for name,value in [('route_metrics',routes),('paired_comparison_metrics',paired),('assessments',assessments),('decision',decision),('independent_metric_audit',audits),('independent_guard_audit',guards),('old_control_reproduction',oldrepro),('group_bootstrap_intervals',intervals),('bootstrap_independent_audit',ba)]:put(OUT/(name+'.json'),value)
    np.savez_compressed(OUT/'group_bootstrap_draws.npz',**draws);print(json.dumps(dict(stage='evaluation_audited',decision=decision)),flush=True)


def run():
    lock=verify_lock();OUT.mkdir(exist_ok=False);inputs=read(BASE/'P2_inputs_001/all_inputs_frozen.json')
    reader=StageReader(ROOT,read(ROOT/inputs['manifest_path']),read(ROOT/inputs['cohort_bindings_path']),lambda:cuts_ready(lock))
    try:
        reader.preflight_bytes()
        for fold in lock['folds']:
            for arm in ARMS:
                pipe=fit(fold,arm,reader,lock)
                for d in fold['calibration_devices']:score(fold,arm,d,'CAL',pipe,reader,lock)
                del pipe;gc.collect()
        save_record(OUT/'all_models_CAL_scores_frozen.json',dict(execution_lock_digest=lock['sha256'],new_models=6,new_CAL_scores=24,before_cutoffs=True,
            files={p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file()}))
        calibrate_all(lock)
        for fold in lock['folds']:
            for arm in ARMS:
                pipe=joblib.load(OUT/'models'/fold['fold_id']/arm/'model.joblib');score(fold,arm,fold['evaluation_devices'][0],'EVAL',pipe,reader,lock);del pipe;gc.collect()
        save_record(OUT/'all_EVAL_scores_frozen.json',dict(execution_lock_digest=lock['sha256'],before_EVAL_metrics=True,cut_freeze_sha256=sha(OUT/'all_cutoffs_frozen.json'),
            files={p.relative_to(OUT).as_posix():sha(p) for p in sorted((OUT/'scores').glob('*/*/EVAL/*/scores.npz'))}))
        evaluate(lock)
        put(OUT/'input_access.json',dict(events=reader.events,all_EVAL_after_six_CAL_cuts=True,outer4_opened=False,CAL_only_cut_selection=True))
        verify_lock();freeze(OUT,lock)
    except BaseException as exc:
        if not (OUT/'input_access.json').exists():put(OUT/'input_access.json',dict(events=reader.events,stopped=True))
        put(OUT/'error.json',dict(type=type(exc).__name__,message=str(exc),partial_outputs_preserved=True));raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);a=p.parse_args();{'prepare':prepare,'run':run}[a.stage]()
