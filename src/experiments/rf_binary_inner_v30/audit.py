import json,gc
import numpy as np
import joblib
from src.common import read_json,write_json,CLASSES
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_learning_curve_v16.run import inputs
from src.experiments.rf_group_holdout_v24.data import load_x
from rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from .common import OUT,V24,V29,ARMS,META,verify,load_npz,sample,cohort,modeldir,scoredir,check,dataset_unchanged,verify_manifest
from .data import build_cohort
from .run import worker,compute,scores
from .methods import targets


def audit():
    lock=verify(deep=True);verify_manifest(V29/'REPORT_MANIFEST.json');frozen=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert frozen['before_first_fit'] and len(frozen['units'])==14
    for rel,h in frozen['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    parent=load_npz(V24/'samples/coverage10k/rows.npz');_,m=inputs();codes=sorted(m['devices'])
    for d in lock['original_train_devices']:
        for role in ('CAL','EVAL'):
            expected=build_cohort(lock,d,role);saved=load_npz(cohort(d,role)/'rows.npz')
            for k in META:np.testing.assert_array_equal(expected[k],saved[k])
    for spec in lock['folds']:
        f=load_npz(sample(spec['fold_id'])/'rows.npz');sel=np.isin(parent['devices'],[codes.index(d) for d in spec['fit_devices']])
        for k in META:np.testing.assert_array_equal(f[k],parent[k][sel])
        x=load_x(f);ident=read_json(sample(spec['fold_id'])/'identity.json');assert array_sha(x)==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256'];del x;gc.collect()
    run=read_json(OUT/'run_complete.json');stages=[True,False] if run['confirmation_run'] else [True];trees=models=scored=0
    assert run['confirmation_run']==read_json(OUT/'inner_decision.json')['primary_passed']
    if not run['confirmation_run']:
        assert not (OUT/'models/confirmation').exists() and not (OUT/'scores/confirmation').exists();assert read_json(OUT/'confirmation_skipped.json')['no_confirmation_fit']
    for inner in stages:
        stage='inner' if inner else 'confirmation'
        for marker in ('_all_models_scores_frozen.json','_all_cutoffs_frozen.json','_all_decisions_frozen.json'):assert verify_record(read_json(OUT/(stage+marker)))['experiment_sha256']==lock['sha256']
        ms=read_json(OUT/(stage+'_all_models_scores_frozen.json'));assert ms['before_cutoffs']
        for rel,h in ms['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
        for rel,h in read_json(OUT/(stage+'_all_decisions_frozen.json'))['files'].items():assert sha256(OUT/rel)==h
        cf=read_json(OUT/(stage+'_all_cutoffs_frozen.json'));assert cf['before_EVAL_metrics'] and cf['CAL_only'] and cf['cutoffs_sha256']==sha256(OUT/(stage+'_cutoffs.json'))
        for spec in lock['folds']:
            if spec['inner']!=inner:continue
            name=spec['fold_id'];f=load_npz(sample(name)/'rows.npz')
            for arm in ARMS if inner else ('binary',):
                ref=read_json(modeldir(name,arm)/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256'] and ref['fit_devices']==spec['fit_devices'];pipe=joblib.load(ref['model_path']);rf=pipe['rf'];assert rf.get_params()==lock['RF_parameters'] and list(pipe['mask'].indices)==lock['mask_indices'] and rf.n_features_in_==115
                np.testing.assert_array_equal(rf.classes_,np.unique(targets(f['classes'],arm)))
                for t in rf.estimators_:
                    root=t.tree_.value[0,0];np.testing.assert_allclose(root/root.sum(),np.repeat(1/len(root),len(root)),rtol=1e-8,atol=1e-8);assert not np.isin(t.tree_.feature,lock['mask_indices']).any();trees+=1
                models+=1;del rf,pipe;gc.collect()
                for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
                    for d in devices:worker('audit-score',name,arm,d,role);scored+=1
        cuts=read_json(OUT/(stage+'_cutoffs.json'))
        for c in cuts:
            spec=next(f for f in lock['folds'] if f['fold_id']==c['fold_id']);held=c['evaluation_device'];expected=spec['calibration_devices'] if inner else lock['confirmation_source_sets'][held];assert c['source_devices']==sorted(expected) and held not in expected and len(expected)==(2 if inner else 4);limits=[]
            for d in expected:
                a=scores(lock,spec,c['arm'],d,'CAL');assert np.all(a['classes']==0)
                for block in range(5):
                    v=a['scores'][a['blocks']==block];n=len(v);budget=int(np.floor(.01*n+1e-12));assert n>=1000;limits.append(float(np.nextafter(sorted(v.tolist())[n-budget-1],np.inf)));fp=int(np.sum(v>=c['threshold']));assert fp<=budget
                    b=next(b for b in c['blocks'] if b['device']==d and b['block']==block);assert b['FP']==fp and b['rows']==n and b['FP_budget']==budget
            assert c['threshold']==max(limits)
        records,changes,decision,ci,draws=compute(lock,inner)
        for name,actual in [('_route_metrics.json',records),('_alert_transitions.json',changes),('_decision.json',decision),('_group_bootstrap_intervals.json',ci)]:assert read_json(OUT/(stage+name))==actual,name
        old=load_npz(OUT/(stage+'_group_bootstrap_draws.npz'))
        for k,v in draws.items():np.testing.assert_array_equal(old[k],v)
        for r in records:
            spec=next(f for f in lock['folds'] if f['fold_id']==r['fold_id']);a=scores(lock,spec,r['arm'],r['evaluation_device'],'EVAL');pred=a['scores']>=r['threshold']
            for weighting,at in [('row_weighted',np.arange(len(pred))),('pattern_weighted',np.unique(a['group_id'],return_index=True)[1])]:
                metrics=r['metrics'][weighting]['detection'];yy=a['classes'][at];pp=pred[at];assert metrics['FP']==int(np.sum((yy==0)&pp)) and metrics['FN']==int(np.sum((yy>0)&~pp))
                for i,c in enumerate(CLASSES):
                    sel=yy==i;assert metrics['per_class'][c]['support']==int(sel.sum()) and metrics['per_class'][c]['alerts']==int(np.sum(sel&pp))
    verify(deep=True);dataset_unchanged();verify_manifest(V29/'REPORT_MANIFEST.json')
    result=dict(status='passed',experiment_sha256=lock['sha256'],new_models_verified=models,trees_weighted_root_and_masks_verified=trees,full_score_bundles_reproduced=scored,input_units_verified=14,exact_parent_selected_slots_and_all_cohorts_reconstructed=True,training_identity_and_raw_feature_hashes_verified=True,CAL_source_exclusion_and_independent_integer_cutoffs_verified=True,independent_confusion_and_per_class_counts_verified=True,metrics_transitions_decisions_group_bootstrap_reproduced=True,confirmation_run=run['confirmation_run'],confirmation_skip_respected=not run['confirmation_run'],parent_models_scores_caches_dataset_current_reference_unchanged=True,outer_validation_or_test=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
