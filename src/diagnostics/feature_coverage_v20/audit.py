import gc,json
import numpy as np,joblib
from scipy.spatial.distance import cdist
from scipy.stats import ks_2samp,mannwhitneyu
from src.common import CLASSES,read_json,write_json
from src.benchmark_protocol import sha256
from src.experiments.rf_learning_curve_v16.run import inputs,load_fit
from rf_inner_device_v4.data import Features
from src.experiments.rf_coverage_v15.run import Hashes
from .main import ROOT,OUT,V19,V18,V16,FOCUS,CLASSES_USED,verify,verify_manifest,dataset_unchanged,array_sha,identity_digest,full_class,target,group_masks,control_reference,route,hash_x
from .methods import percentile_basis,percentile_transform,spaced

def audit():
    lock=verify();inventory,m=inputs();features=Features();hashes=Hashes(features,m,inventory);active=np.array([j for j in range(115) if j not in lock['masked_indices']]);coverage_rows=read_json(OUT/'coverage_summary.json');profiles=read_json(OUT/'feature_profiles.json');distances=read_json(OUT/'nearest_rows.json');usage=read_json(OUT/'RF_feature_usage.json');ni=nh=nc=npf=nd=nb=0
    try:
        for fid,device in FOCUS:
            folder=OUT/'cases'/fid;case=read_json(folder/'case.json');fit=load_fit(fid,10000,features,m,inventory);ref=control_reference(fid,10000);assert identity_digest(fit)==ref['fit_identity_sha256'] and array_sha(fit['x'])==ref['raw_training_x_sha256'];basis=percentile_basis(fit['x'],active);frame=target(fid,device,features,m,inventory)
            with np.load(folder/'target_rows.npz',allow_pickle=False) as a:saved={k:a[k] for k in a.files}
            for k in frame:np.testing.assert_array_equal(frame[k],saved[k]);ni+=1
            assert array_sha(frame['x'])==case['target_raw_X_sha256'];tr,te=hashes.frame(frame);raw,eff=hash_x(frame['x'],lock['masked_indices']);np.testing.assert_array_equal(tr,raw);np.testing.assert_array_equal(te,eff);nh+=len(tr)
            groups=group_masks(frame,case['source_threshold'],case['diagnostic_oracle_threshold'],route(fid,'mask_mih')['threshold']);qidx=np.unique(np.concatenate([spaced(v,256) for v in groups.values()]));np.testing.assert_array_equal(qidx,saved['distance_query_indices']);query_percentile=percentile_transform(frame['x'][qidx],active,basis)
            # Independent formula counts ties without relying on searchsorted.
            for pos in np.unique(np.linspace(0,len(qidx)-1,min(5,len(qidx))).astype(int)):
                for k,j in enumerate(active):
                    x=frame['x'][qidx[pos],j];actual=(np.sum(fit['x'][:,j]<x)+.5*np.sum(fit['x'][:,j]==x))/len(fit['x']);assert abs(actual-query_percentile[pos,k])<1e-7;nb+=1
            sr,se=hashes.frame(fit);selected_b=se[fit['classes']==0];selected_a=se[fit['classes']!=0];np.testing.assert_array_equal(saved['coverage_selected_benign_effective'],np.isin(te,np.unique(selected_b)));np.testing.assert_array_equal(saved['coverage_selected_attack_effective'],np.isin(te,np.unique(selected_a)))
            def audit_nearest(label,pool):
                nonlocal nd,nb
                rows=[r for r in distances if r['fit_id']==fid and r['reference']==label]
                if not rows:return
                ri=np.array([r['nearest_position_in_pool'] for r in rows]);qi=np.array([r['query_position'] for r in rows]);assert (ri>=0).all() and (ri<len(pool['classes'])).all()
                for r,i,q in zip(rows,ri,qi):
                    for k in ('classes','devices','file_id','row_index'):assert int(pool[k][i])==r['nearest_'+k] and int(frame[k][q])==r['query_'+k]
                    assert sorted(m['devices'])[int(pool['devices'][i])] in lock['fit_devices'][fid]
                q=percentile_transform(frame['x'][qi],active,basis).astype(float);n=percentile_transform(pool['x'][ri],active,basis).astype(float);actual=np.sqrt(np.mean((q-n)**2,axis=1));np.testing.assert_allclose(actual,[r['distance'] for r in rows],rtol=3e-5,atol=2e-7);nd+=len(rows)
                _,ef=hashes.frame(pool);_,unique=np.unique(ef,return_index=True);reference=percentile_transform(pool['x'][unique],active,basis);at=np.unique(np.linspace(0,len(rows)-1,min(4,len(rows))).astype(int));independent=cdist(q[at],reference)/np.sqrt(85)
                np.testing.assert_allclose(np.min(independent,axis=1),[rows[i]['distance'] for i in at],rtol=3e-5,atol=2e-7);nb+=len(at)
                assert all(r['reference_unique_patterns']==len(unique) and r['reference_rows']==len(pool['classes']) for r in rows)
            _,u=np.unique(selected_a,return_index=True);at=np.flatnonzero(fit['classes']!=0)[u];audit_nearest('selected_attack',{k:fit[k][at] for k in ('classes','devices','file_id','row_index','x')})
            for cls in CLASSES_USED:
                sel=fit['classes']==cls;selected={k:fit[k][sel] for k in ('classes','devices','file_id','row_index','x')};full=full_class(lock['fit_devices'][fid],cls,features,m,inventory);fr,fe=hashes.frame(full);ar,ae=hash_x(full['x'],lock['masked_indices']);np.testing.assert_array_equal(ar,fr);np.testing.assert_array_equal(ae,fe);nh+=len(fr)
                idx=frame['classes']==cls;np.testing.assert_array_equal(saved['coverage_same_selected_raw'][idx],np.isin(tr[idx],np.unique(sr[sel])));np.testing.assert_array_equal(saved['coverage_same_selected_effective'][idx],np.isin(te[idx],np.unique(se[sel])));np.testing.assert_array_equal(saved['coverage_same_full_raw'][idx],np.isin(tr[idx],np.unique(fr)));np.testing.assert_array_equal(saved['coverage_same_full_effective'][idx],np.isin(te[idx],np.unique(fe)))
                if cls==0:np.testing.assert_array_equal(saved['coverage_full_benign_effective'],np.isin(te,np.unique(fe)))
                with np.load(folder/('envelopes_'+CLASSES[cls]+'.npz'),allow_pickle=False) as env:
                    for label,pool in [('selected',selected),('full',full)]:
                        x=pool['x'][:,active];expected={'raw_min':np.min(x,axis=0),'raw_max':np.max(x,axis=0),'q01':np.quantile(x,.01,axis=0),'q99':np.quantile(x,.99,axis=0)}
                        for k,v in expected.items():np.testing.assert_array_equal(v,env[label+'_'+k])
                        q=frame['x'][idx][:,active];nmin=np.count_nonzero((q<expected['raw_min'])|(q>expected['raw_max']),axis=1);nq=np.count_nonzero((q<expected['q01'])|(q>expected['q99']),axis=1);np.testing.assert_array_equal(nmin,saved['coverage_outside_'+label+'_minmax'][idx]);np.testing.assert_array_equal(nq,saved['coverage_outside_'+label+'_q01_q99'][idx]);nc+=int(idx.sum())*2
                for r in [r for r in read_json(OUT/'training_inventory.json') if r['fit_id']==fid and r['class_id']==CLASSES[cls]]:
                    sm=selected['file_id']==r['file_id'];fm=full['file_id']==r['file_id'];assert int(sm.sum())==r['selected_rows'] and int(fm.sum())==r['full_rows'];assert r['device'] in lock['fit_devices'][fid] and r['device'] not in {device,'Danmini_Doorbell'} and r['outer_role']=='train';sp=np.unique(se[sel][sm]);fp=np.unique(fe[fm]);assert len(sp)==r['selected_unique_effective'] and len(fp)==r['full_unique_effective'] and int(np.sum(~np.isin(fp,sp)))==r['unselected_available_effective_patterns'];nc+=1
                relevant=[r for r in profiles if r['fit_id']==fid and (r['group'].startswith('benign') or r['group'] in ('added_FP_2k_to_10k','oracle_persistent_FP'))==bool(cls==0) and (cls==0 or r['group'].startswith(CLASSES[cls]+'__'))]
                for r in relevant:
                    j=r['feature_index'];ga=groups[r['group']];gb=groups[r['control']];a=frame['x'][ga,j];b=frame['x'][gb,j];assert len(a)==r['group_n'] and len(b)==r['control_n'];assert float(np.median(a))==r['group_raw_median'] and float(np.median(b))==r['control_raw_median'] and float(np.mean(a==0))==r['group_zero_fraction'] and float(np.mean(b==0))==r['control_zero_fraction'];assert float(np.median(selected['x'][:,j]))==r['selected_same_class_median'] and float(np.median(full['x'][:,j]))==r['full_same_class_median'];u=mannwhitneyu(a,b,method='asymptotic').statistic;assert abs(abs(2*u/(len(a)*len(b))-1)-r['univariate_abs_rank_biserial'])<1e-12 and abs(ks_2samp(a,b,method='asymp').statistic-r['KS'])<1e-12;assert r['small_group']==(min(len(a),len(b))<20) and (r['rank'] is None)==r['small_group'];npf+=1
                audit_nearest('selected_'+CLASSES[cls],selected);audit_nearest('full_'+CLASSES[cls],full);del selected,full,fr,fe,ar,ae;gc.collect()
            for group,mask in groups.items():
                np.testing.assert_array_equal(mask,saved['group_'+group]);r=next(r for r in coverage_rows if r['fit_id']==fid and r['group']==group);assert r['rows']==int(mask.sum()) and r['distance_sample_n']==len(spaced(mask,256));nc+=1
                for k in (k.removeprefix('coverage_') for k in saved if k.startswith('coverage_')):
                    expected=int(np.count_nonzero(saved['coverage_'+k][mask]));assert expected==r[k+'_rows'];fraction=float(expected/mask.sum()) if mask.any() else None;assert fraction==r[k+'_fraction'];nc+=1
            for cls in CLASSES_USED:
                sm={r['query_position']:r['distance'] for r in distances if r['fit_id']==fid and r['reference']=='selected_'+CLASSES[cls]};fm={r['query_position']:r['distance'] for r in distances if r['fit_id']==fid and r['reference']=='full_'+CLASSES[cls]};assert set(sm)==set(fm)
                for q,v in sm.items():assert fm[q]<=v+2e-7;nb+=1
            model=joblib.load(ref['model_path']);rf=model.named_steps['rf'];split=np.zeros(115,int)
            for tree in rf.estimators_:used=tree.tree_.feature[tree.tree_.feature>=0];assert not np.isin(used,lock['masked_indices']).any();split+=np.bincount(used,minlength=115)
            for r in [r for r in usage if r['fit_id']==fid]:assert split[r['feature_index']]==r['split_nodes'] and float(rf.feature_importances_[r['feature_index']])==r['impurity_importance'];nc+=1
            assert sha256(ref['model_path'])==ref['model_sha256'];print(json.dumps(dict(status='case_audited',fit_id=fid,feature_profiles_checked=npf,nearest_distances_checked=nd)),flush=True);del model,rf,fit,frame,saved,basis,query_percentile,sr,se;gc.collect()
    finally:features.close()
    for folder in (V19,V18,V16):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();verify();result=dict(status='passed',cases=2,metadata_arrays_checked=ni,raw_and_effective_feature_hash_rows_checked=nh,direct_coverage_range_inventory_model_checks=nc,feature_profiles_directly_checked=npf,nearest_distances_and_train_provenance_checked=nd,independent_percentile_nearest_and_subset_checks=nb,all_references_fit3_only=True,source_models_cache_dataset_unchanged=True,new_models=0,new_model_inference=False,new_threshold=False,diagnostic_sha256=lock['sha256']);write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

if __name__=='__main__':audit()
