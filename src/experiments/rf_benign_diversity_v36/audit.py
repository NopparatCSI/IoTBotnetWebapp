import json
import numpy as np
import joblib
from src.common import read_json,write_json
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_group_holdout_v24.data import load_x
from src.experiments.rf_inner_device_v4.data import Features
from src.experiments.rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from src.overlap import fingerprints
from src.experiments.rf_source_diversity_v34.audit import independent_metrics,independent_guards
from .common import OUT,V34,V33,V30,V23,V35,META,verify,load_npz,sample,modeldir,scorepath,check,scoredir,save
from .worker import bootstrap_identity
from .run import worker,compute


def audit():
    lock=verify(deep=True);frozen=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert frozen['before_first_fit'] and len(frozen['units'])==11
    features=Features();groups=load_npz(V23/'groups/groups.npz')
    try:
        for rel,h in frozen['units'].items():
            folder=OUT/rel;check(folder,lock);assert sha256(folder/'completion.json')==h
            f=load_npz(folder/'rows.npz');ident=read_json(folder/'identity.json');x=load_x(f,features)
            assert array_sha(x)==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256']
            assert np.all(groups['role'][f['group_id']]==ident['role']);x[:,lock['mask_indices']]=0
            np.testing.assert_array_equal(fingerprints(x,'<f4'),groups['hashes'][f['group_id']])
    finally:features.close()
    for spec in lock['folds']:
        name=spec['fold_id'];f=load_npz(sample(name)/'rows.npz');a,b=[load_npz(V33/'samples'/name/arm/'rows.npz') for arm in ('source2','source4')]
        normal=a['classes']==0
        for k in META:np.testing.assert_array_equal(f[k][normal],b[k][normal]);np.testing.assert_array_equal(f[k][~normal],a[k][~normal])
        np.testing.assert_array_equal(f['classes'],a['classes']);check(modeldir(name),lock);ref=read_json(modeldir(name)/'reference.json')
        assert sha256(ref['model_path'])==ref['model_sha256'];pipe=joblib.load(ref['model_path'])
        assert pipe['rf'].get_params()==lock['RF_parameters'] and list(pipe['mask'].indices)==lock['mask_indices']
        stats=bootstrap_identity(pipe,f['classes'],lock['mask_indices'])
        oldref=read_json(V30/'models'/name/'rf11/reference.json');assert sha256(oldref['model_path'])==oldref['model_sha256']
        oldpipe=joblib.load(oldref['model_path']);assert stats==bootstrap_identity(oldpipe,f['classes'],lock['mask_indices'])
        for k,v in stats.items():assert ref[k]==v
        for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
            for d in devices:worker('audit-score',name,'hybrid',d,role)
    scored=verify_record(read_json(OUT/'all_models_scores_frozen.json'))
    assert len(scored['reused_scores'])==30
    for p,h in scored['reused_scores'].items():assert sha256(p)==h,p
    assert read_json(V34/'integrity.json')['full_score_bundles_reproduced']==30
    for c in read_json(OUT/'cutoffs.json'):
        candidates=[]
        for d in c['source_devices']:
            a=load_npz(scorepath(c['fold_id'],'hybrid',d,'CAL'));assert np.all(a['classes']==0)
            for block in range(5):
                values=a['scores'][a['blocks']==block];budget=int(np.floor(.01*len(values)+1e-12));assert len(values)>=1000
                candidates.append(float(np.nextafter(np.sort(values)[::-1][budget],np.inf)))
                assert int(np.sum(values>=c['threshold']))<=budget
        assert max(candidates)==c['threshold']
    records,paired,changes,changed_rows,assessments,decision,ci,draws=compute(lock)
    for name,value in [('route_metrics',records),('paired_comparison_metrics',paired),('alert_transitions',changes),('changed_EVAL_rows',changed_rows),('assessments',assessments),('decision',decision),('group_bootstrap_intervals',ci)]:assert value==read_json(OUT/(name+'.json')),name
    olddraws=load_npz(OUT/'group_bootstrap_draws.npz')
    for k,v in draws.items():np.testing.assert_array_equal(v,olddraws[k])
    for comparison,rr in paired.items():independent_guards([dict(r,arm='source4' if r['arm']=='hybrid' else r['arm']) for r in rr],assessments[comparison])
    for r in records:
        arm='hybrid' if r['method']=='hybrid_CAL4' else 'source4_context' if r['method']=='source4_CAL4' else 'source2'
        a=load_npz(scorepath(r['fold_id'],arm,r['evaluation_device'],'EVAL'));independent_metrics(a,r['metrics'],r['threshold'])
        if arm!='hybrid':
            old=next(x for x in read_json(V34/'route_metrics.json') if x['method']==r['method'] and x['fold_id']==r['fold_id'])
            assert old['metrics']==r['metrics'] and old['threshold']==r['threshold']
    # Secondary case tracking uses the frozen primary/practical cut, never selection.
    cases=[]
    for r in read_json(V35/'Ennio_FP226_features.json')+[r for r in read_json(V35/'attack_cases.json') if r['cohort']=='lost_attack']:
        a=load_npz(scorepath(r['fold_id'],'hybrid',r['device'],'EVAL'));at=np.flatnonzero((a['file_id']==r['file_id'])&(a['row_index']==r['raw_row_id_0based']));assert len(at)==1;i=int(at[0])
        c=next(c['threshold'] for c in read_json(OUT/'cutoffs.json') if c['fold_id']==r['fold_id'])
        cases.append(dict(cohort=r['cohort'],device=r['device'],class_id=r['class_id'],file_id=r['file_id'],raw_row_id_0based=r['raw_row_id_0based'],hybrid_score=float(a['scores'][i]),hybrid_cut=c,hybrid_alert=bool(a['scores'][i]>=c),hybrid_closed=int(a['closed_set'][i])))
    save('previous_226FP_13lost_cases',cases);verify(deep=True)
    result=dict(status='passed',experiment_sha256=lock['sha256'],input_units_verified=11,new_models=3,paired_old_models=3,
                attack_slots_exactly_source2_and_benign_exactly_source4=True,paired_300_tree_seeds_bootstrap_equal=True,
                balanced_roots_masks_checked=1800,new_full_score_bundles_reproduced=15,reused_score_bundles_SHA_verified=30,
                reused_scores_parent_full_predictions_previously_verified=30,CAL_cuts_independently_verified=3,CAL_block_constraints=60,
                independent_confusion_class_F1_block_metrics_and_guards=True,two_group_bootstraps_reproduced=True,
                old_A_C_practical_metrics_reproduced=True,secondary_239_previous_cases_tracked=True,
                parent_CSV_caches_models_scores_cutoffs_reference_unchanged=True,current_reference_changed=False,
                dataset_modified=False,AE_modified=False,outer_validation_or_test=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
