import gc,json,hashlib
import numpy as np
import joblib
from src.common import read_json,write_json,CLASSES
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_group_holdout_v24.data import load_x
from rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from .common import OUT,V30,V31,ARMS,META,verify,verify_manifest,dataset_unchanged,load_npz,sample,cohort,modeldir,scoredir,oldscore,check
from .run import worker,compute


def audit():
    lock=verify(deep=True);verify_manifest(V31/'REPORT_MANIFEST.json');f=verify_record(read_json(OUT/'all_inputs_weights_frozen.json'));assert f['before_first_fit'] and len(f['units'])==9
    for rel,h in f['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    for d in lock['source_devices']:
        for role in ('CAL','EVAL'):
            a=load_npz(cohort(d,role)/'rows.npz');b=load_npz(V30/'cohorts'/d/role/'rows.npz')
            for k in META:np.testing.assert_array_equal(a[k],b[k])
    models=trees=reproduced=0
    for spec in lock['folds']:
        name=spec['fold_id'];f=load_npz(sample(name)/'rows.npz');parent=load_npz(V30/'samples'/name/'rows.npz')
        for k in META:np.testing.assert_array_equal(f[k],parent[k])
        ww=load_npz(sample(name)/'weights.npz');y=f['classes'];counts=np.bincount(y,minlength=11);expected=np.empty(len(y),float)
        for cls in range(11):expected[y==cls]=float(len(y)/(11*int(counts[cls])))
        np.testing.assert_array_equal(ww['sample_weight'],expected);np.testing.assert_array_equal(ww['class_counts'],counts);np.testing.assert_array_equal(ww['canonical_classes'],y);np.testing.assert_array_equal(ww['binary_classes'],(y>0).astype(np.uint8));x=load_x(f);ident=read_json(sample(name)/'identity.json');assert array_sha(x)==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256'] and array_sha(expected)==ident['weight_sha256'];del x;gc.collect();seeds=[];hashes=[];benign_roots=[]
        for arm in ARMS:
            check(modeldir(name,arm),lock);ref=read_json(modeldir(name,arm)/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256'] and ref['weight_sha256']==array_sha(expected);pipe=joblib.load(ref['model_path']);rf=pipe['rf'];assert rf.get_params()==lock['RF_parameters'] and rf.class_weight is None and list(pipe['mask'].indices)==lock['mask_indices'];np.testing.assert_array_equal(rf.classes_,np.arange(11) if arm=='rf11' else np.arange(2));ss=np.array([t.random_state for t in rf.estimators_],np.int64);h=hashlib.sha256();roots=[]
            for tree in rf.estimators_:
                draws=np.random.RandomState(tree.random_state).randint(0,len(y),len(y),dtype=np.int32);h.update(draws.astype('<i8').tobytes());multiplicity=np.bincount(draws,minlength=len(y));target=y if arm=='rf11' else (y>0).astype(int);mass=np.bincount(target,weights=multiplicity*expected,minlength=11 if arm=='rf11' else 2);mass/=mass.sum();root=tree.tree_.value[0,0];root=root/root.sum();np.testing.assert_allclose(root,mass,rtol=1e-8,atol=1e-9);roots.append(float(root[0]));assert not np.isin(tree.tree_.feature,lock['mask_indices']).any();trees+=1
            assert h.hexdigest()==ref['bootstrap_draws_sha256'] and array_sha(ss)==ref['tree_random_states_sha256'];seeds.append(ss);hashes.append(h.hexdigest());benign_roots.append(roots);models+=1;del pipe,rf;gc.collect()
            for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
                for dev in devices:worker('audit-score',name,arm,dev,role);reproduced+=1
        np.testing.assert_array_equal(seeds[0],seeds[1]);assert hashes[0]==hashes[1];np.testing.assert_allclose(benign_roots[0],benign_roots[1],rtol=0,atol=1e-10)
    for marker in ('all_models_scores_frozen.json','all_cutoffs_frozen.json','all_decisions_frozen.json'):assert verify_record(read_json(OUT/marker))['experiment_sha256']==lock['sha256']
    f=read_json(OUT/'all_models_scores_frozen.json');assert f['before_cutoffs'] and f['paired_weights_seeds_and_bootstrap_draws_equal']
    for rel,h in f['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    f=read_json(OUT/'all_cutoffs_frozen.json');assert f['before_EVAL_metrics'] and f['CAL_only'] and f['cutoffs_sha256']==sha256(OUT/'cutoffs.json')
    for rel,h in read_json(OUT/'all_decisions_frozen.json')['files'].items():assert sha256(OUT/rel)==h
    cuts=read_json(OUT/'cutoffs.json');assert len(cuts)==6
    for c in cuts:
        spec=next(f for f in lock['folds'] if f['fold_id']==c['fold_id']);assert sorted(spec['calibration_devices'])==c['source_devices'] and c['evaluation_device'] not in c['source_devices'];limits=[]
        for d in c['source_devices']:
            a=load_npz(scoredir(c['fold_id'],c['arm'],d,'CAL')/'scores.npz');assert np.all(a['classes']==0)
            for block in range(5):
                v=a['scores'][a['blocks']==block];n=len(v);budget=int(np.floor(.01*n+1e-12));assert n>=1000;limits.append(float(np.nextafter(sorted(v.tolist())[n-budget-1],np.inf)));fp=int(np.sum(v>=c['threshold']));assert fp<=budget;r=next(x for x in c['blocks'] if x['device']==d and x['block']==block);assert r['rows']==n and r['FP']==fp and r['FP_budget']==budget
        assert c['threshold']==max(limits)
    records,paired,changes,assessments,decision,ci,draws=compute(lock)
    for name,actual in [('route_metrics.json',records),('paired_comparison_metrics.json',paired),('alert_transitions.json',changes),('assessments.json',assessments),('decision.json',decision),('group_bootstrap_intervals.json',ci)]:assert read_json(OUT/name)==actual,name
    saved=load_npz(OUT/'group_bootstrap_draws.npz')
    for k,v in draws.items():np.testing.assert_array_equal(saved[k],v)
    for r in records:
        arm='rf11' if r['method'].startswith('rf11') else 'binary';path=(scoredir(r['fold_id'],arm,r['evaluation_device'],'EVAL')/'scores.npz') if r['method'].endswith('fixed') else oldscore(r['fold_id'],arm,r['evaluation_device'],'EVAL');a=load_npz(path);pred=a['scores']>=r['threshold']
        for weighting,at in [('row_weighted',np.arange(len(pred))),('pattern_weighted',np.unique(a['group_id'],return_index=True)[1])]:
            m=r['metrics'][weighting]['detection'];yy=a['classes'][at];pp=pred[at];assert m['FP']==int(np.sum((yy==0)&pp)) and m['FN']==int(np.sum((yy>0)&~pp))
            for cls,c in enumerate(CLASSES):sel=yy==cls;assert m['per_class'][c]['support']==int(sel.sum()) and m['per_class'][c]['alerts']==int(np.sum(sel&pp))
        if r['method'].endswith('V30'):
            old=next(x for x in read_json(V30/'inner_route_metrics.json') if x['evaluation_device']==r['evaluation_device'] and x['arm']==arm);assert r['metrics']==old['metrics'] and r['threshold']==old['threshold']
    for r in read_json(OUT/'previous_413_FP_and_ACK_cases.json'):
        a=load_npz(scoredir(r['fold_id'],'binary',r['device'],'EVAL')/'scores.npz');at=np.flatnonzero((a['file_id']==r['file_id'])&(a['row_index']==r['raw_row_id_0based']));assert len(at)==1;i=int(at[0]);assert r['binary_fixed_score']==float(a['scores'][i]) and r['binary_fixed_alert']==bool(a['scores'][i]>=r['binary_fixed_cutoff'])
    assert not (OUT/'models/confirmation').exists();verify(deep=True);dataset_unchanged();verify_manifest(V31/'REPORT_MANIFEST.json');result=dict(status='passed',experiment_sha256=lock['sha256'],new_models_verified=models,weighted_bootstrap_roots_and_masks_verified=trees,full_score_bundles_reproduced=reproduced,input_units_verified=9,FIT_only_canonical_weights_and_sha_independently_reproduced=True,same_weight_vector_for_both_arms=True,class_weight_none_verified=True,paired_300_tree_seeds_bootstrap_draws_and_root_benign_mass_verified=True,global_weights_not_per_bootstrap_balancing=True,all_parent_selected_slots_cohorts_and_raw_feature_identities_verified=True,six_CAL_cutoffs_independently_verified=True,primary_and_practical_guard_logic_reproduced=True,V30_old_RF11_binary_metrics_reproduced=True,independent_confusion_and_class_counts_verified=True,all_metrics_transitions_and_two_group_bootstraps_reproduced=True,previous_413_FP_and_ACK_cases_verified=True,parent_models_scores_caches_dataset_current_reference_unchanged=True,confirmation_run=False,outer_validation_or_test=False);write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
