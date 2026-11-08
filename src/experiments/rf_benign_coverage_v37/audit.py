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
from src.diagnostics.feature_coverage_v20.methods import nearest
from src.experiments.rf_source_diversity_v34.audit import independent_metrics,independent_guards
from .common import OUT,V36,V34,V33,V30,V23,V35,META,verify,load_npz,sample,modeldir,scorepath,check,save
from .worker import bootstrap_identity
from .run import worker,compute
from .methods import geometry,farthest_order


def audit():
    lock=verify(deep=True);frozen=verify_record(read_json(OUT/'all_inputs_frozen.json'));selection=verify_record(read_json(OUT/'all_benign_selections_frozen.json'))
    assert selection['before_CAL_EVAL_feature_access'] and frozen['selections_frozen_sha256']==sha256(OUT/'all_benign_selections_frozen.json')
    assert len(frozen['units'])==11 and len(selection['source_units'])==5
    features=Features();groups=load_npz(V23/'groups/groups.npz');active=np.array([i for i in range(115) if i not in lock['mask_indices']]);ranked={};greedy_checks=0
    try:
        for rel,h in selection['source_units'].items():
            folder=OUT/rel;check(folder,lock);assert sha256(folder/'completion.json')==h
            f=load_npz(folder/'pool_rows.npz');a=load_npz(folder/'geometry_and_order.npz');ident=read_json(folder/'identity.json')
            x=load_x(f,features);assert array_sha(x)==ident['raw_feature_sha256'] and np.all(f['classes']==0) and np.all(groups['role'][f['group_id']]==0)
            masked=x.copy();masked[:,lock['mask_indices']]=0;np.testing.assert_array_equal(fingerprints(masked,'<f4'),groups['hashes'][f['group_id']])
            unique,first,z=geometry(x,f['group_id'],active)
            for name,actual in [('group_ids',unique),('representative_positions',first),('z',z)]:np.testing.assert_array_equal(a[name],actual)
            np.testing.assert_array_equal(a['order'],farthest_order(z,ident['max_quota']))
            selected=np.zeros(len(z),bool);distance=np.full(len(z),np.inf)
            for i,at in enumerate(a['order']):
                if i==0:
                    center=np.sum((z-.5)**2,axis=1);assert abs(center[at]-center.min())<1e-12
                else:assert abs(distance[at]-distance[~selected].max())<1e-12
                assert not selected[at];selected[at]=True;distance=np.minimum(distance,np.sum((z-z[at])**2,axis=1));greedy_checks+=1
            ranked[ident['device']]=(f,first,a['order'],z,unique)
        for rel,h in frozen['units'].items():
            folder=OUT/rel;check(folder,lock);assert sha256(folder/'completion.json')==h
            f=load_npz(folder/'rows.npz');ident=read_json(folder/'identity.json');x=load_x(f,features)
            assert array_sha(x)==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256']
            assert np.all(groups['role'][f['group_id']]==ident['role']);x[:,lock['mask_indices']]=0
            np.testing.assert_array_equal(fingerprints(x,'<f4'),groups['hashes'][f['group_id']])
    finally:features.close()
    codes=read_json(V33/'preparation_lock.json')['device_codes']
    for spec in lock['folds']:
        name=spec['fold_id'];f=load_npz(sample(name)/'rows.npz');old=load_npz(V36/'samples'/name/'rows.npz');normal=old['classes']==0
        for k in META:np.testing.assert_array_equal(f[k][~normal],old[k][~normal])
        np.testing.assert_array_equal(f['classes'],old['classes'])
        for d in spec['fit_devices']:
            slots=np.flatnonzero(normal&(old['devices']==codes.index(d)));pool,first,order,z,unique=ranked[d];chosen=first[order[:len(slots)]]
            for k in META:np.testing.assert_array_equal(f[k][slots],pool[k][chosen])
            assert len(np.unique(f['group_id'][slots]))==len(slots)
            before=np.searchsorted(unique,old['group_id'][slots]);_,od=nearest(z.astype(np.float32),z[before].astype(np.float32));_,nd=nearest(z.astype(np.float32),z[order[:len(slots)]].astype(np.float32))
            rr=next(r for r in read_json(OUT/'FIT_geometry_coverage.json') if r['fold_id']==name and r['device']==d)
            for key,v in [('old_max_radius',od.max()),('new_max_radius',nd.max()),('old_mean_pattern_distance',od.mean()),('new_mean_pattern_distance',nd.mean()),('old_q95_pattern_distance',np.quantile(od,.95)),('new_q95_pattern_distance',np.quantile(nd,.95))]:assert abs(rr[key]-float(v))<1e-12
        check(modeldir(name),lock);ref=read_json(modeldir(name)/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256']
        pipe=joblib.load(ref['model_path']);assert pipe['rf'].get_params()==lock['RF_parameters'] and list(pipe['mask'].indices)==lock['mask_indices']
        stats=bootstrap_identity(pipe,f['classes'],lock['mask_indices']);oldref=read_json(V30/'models'/name/'rf11/reference.json')
        assert sha256(oldref['model_path'])==oldref['model_sha256'];assert stats==bootstrap_identity(joblib.load(oldref['model_path']),f['classes'],lock['mask_indices'])
        for k,v in stats.items():assert ref[k]==v
        for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
            for d in devices:worker('audit-score',name,'coverage',d,role)
    sf=verify_record(read_json(OUT/'all_models_scores_frozen.json'));assert len(sf['reused_scores'])==45
    for p,h in sf['reused_scores'].items():assert sha256(p)==h,p
    for c in read_json(OUT/'cutoffs.json'):
        limits=[]
        for d in c['source_devices']:
            a=load_npz(scorepath(c['fold_id'],'coverage',d,'CAL'));assert np.all(a['classes']==0)
            for b in range(5):
                v=a['scores'][a['blocks']==b];budget=int(np.floor(.01*len(v)+1e-12));assert len(v)>=1000
                limits.append(float(np.nextafter(np.sort(v)[::-1][budget],np.inf)));assert int(np.sum(v>=c['threshold']))<=budget
        assert c['threshold']==max(limits)
    records,paired,changes,changed_rows,assessments,decision,ci,draws=compute(lock)
    for n,v in [('route_metrics',records),('paired_comparison_metrics',paired),('alert_transitions',changes),('changed_EVAL_rows',changed_rows),('assessments',assessments),('decision',decision),('group_bootstrap_intervals',ci)]:assert v==read_json(OUT/(n+'.json')),n
    olddraws=load_npz(OUT/'group_bootstrap_draws.npz')
    for k,v in draws.items():np.testing.assert_array_equal(v,olddraws[k])
    for comparison,rr in paired.items():independent_guards([dict(r,arm='source2' if r['arm']=='control' else 'source4') for r in rr],assessments[comparison])
    for r in records:
        arm='coverage' if r['method']=='coverage_CAL4' else 'hybrid' if r['method']=='hybrid_CAL4' else 'source4_context' if r['method']=='source4_CAL4' else 'source2'
        independent_metrics(load_npz(scorepath(r['fold_id'],arm,r['evaluation_device'],'EVAL')),r['metrics'],r['threshold'])
        if arm!='coverage':
            prior=next(x for x in read_json(V36/'route_metrics.json') if x['fold_id']==r['fold_id'] and x['method']==r['method'])
            assert r['metrics']==prior['metrics'] and r['threshold']==prior['threshold']
    cases=[]
    for r in read_json(V35/'Ennio_FP226_features.json')+[r for r in read_json(V35/'attack_cases.json') if r['cohort']=='lost_attack']:
        a=load_npz(scorepath(r['fold_id'],'coverage',r['device'],'EVAL'));at=np.flatnonzero((a['file_id']==r['file_id'])&(a['row_index']==r['raw_row_id_0based']));assert len(at)==1;i=int(at[0])
        cut=next(c['threshold'] for c in read_json(OUT/'cutoffs.json') if c['fold_id']==r['fold_id'])
        cases.append(dict(cohort=r['cohort'],device=r['device'],class_id=r['class_id'],file_id=r['file_id'],raw_row_id_0based=r['raw_row_id_0based'],coverage_score=float(a['scores'][i]),coverage_cut=cut,coverage_alert=bool(a['scores'][i]>=cut),coverage_closed=int(a['closed_set'][i])))
    save('previous_226FP_13lost_cases',cases);verify(deep=True)
    result=dict(status='passed',experiment_sha256=lock['sha256'],input_units_verified=11,independent_source_FIT_rankings=5,
        greedy_farthest_steps_independently_verified=greedy_checks,exact_attack_slots_and_source_quotas_preserved=True,
        selections_frozen_before_CAL_EVAL_features=True,paired_300_tree_seeds_bootstrap_verified=True,balanced_roots_masks_checked=1800,
        new_models=3,new_full_score_bundles_reproduced=15,reused_score_bundles_SHA_verified=45,
        CAL_cuts_independently_verified=3,CAL_block_constraints=60,independent_metrics_and_three_guard_sets=True,
        three_group_bootstraps_reproduced=True,old_V36_A_C_practical_metrics_reproduced=True,secondary_cases_tracked=239,
        parent_CSV_caches_models_scores_cutoffs_reference_unchanged=True,current_reference_changed=False,dataset_modified=False,AE_modified=False,outer_validation_or_test=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
