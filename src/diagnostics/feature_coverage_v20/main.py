import argparse,gc,json,shutil,os
from pathlib import Path
import numpy as np,joblib
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.overlap import fingerprints
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from src.experiments.rf_coverage_v15.run import Hashes
from src.experiments.rf_learning_curve_v16.run import inputs,load_fit
from src.experiments.rf_learning_curve_v16.common import BASE,INPUTS,JOB,key,HASH_ROOT,FIELDS
from src.experiments.rf_benign_weight_v18.common import V16,OUT as V18,control_reference,dataset_unchanged,verify_manifest
from src.diagnostics.score_threshold_v19.main import OUT as V19,verify as verify19,FOCUS
from .methods import spaced,percentile_basis,percentile_transform,nearest,envelope,outside,feature_profile

OUT=ROOT/'results/feature_coverage_v20';SOURCE=ROOT/'src/diagnostics/feature_coverage_v20';PROTOCOL=ROOT/'docs/protocols/FEATURE_COVERAGE_V20_PROTOCOL_TH.md'
CLASSES_USED=(0,4,5,7)

def save(name,rows):write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
def route(fid,family='mask_n10000'):
    return next(r for r in read_json(V18/'route_metrics.json') if r['fit_id']==fid and r['family']==family and r['calibration_device']=='Danmini_Doorbell')
def definition(fid):return next(d for d in read_json(V16/'experiment_lock.json')['fitsets'] if d['fit_id']==fid)
def source_record():return read_json(BASE/'implementation_lock.json')

def prepare():
    if OUT.exists():raise FileExistsError('Preserve previous feature diagnostic')
    verify19()
    for folder in (V19,V18,V16):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();inventory,m=inputs();used=set(d for fid,_ in FOCUS for d in definition(fid)['fit_devices']);cache=read_json(ROOT/'results/rf_inner_device_v4/train_device_features/index.json')
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/feature_coverage_v20').glob('*.py')),PROTOCOL,V19/'REPORT_MANIFEST.json',V19/'case_diagnostics.json',V19/'operating_groups.json',V19/'integrity.json',V18/'REPORT_MANIFEST.json',V18/'route_metrics.json',V16/'REPORT_MANIFEST.json',V16/'experiment_lock.json',BASE/'feature_schema.json',BASE/'implementation_lock.json',INPUTS/key(JOB)/'split_manifest.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'results/rf_inner_device_v4/train_device_features/index.json']
    for r in cache:
        inv=next(x for x in inventory if x['file_id']==r['file_id'])
        if inv['device_id'] not in used:continue
        folder=Path(r['folder']);files.extend([folder/'source_identity.json',HASH_ROOT/f"file_{r['file_id']:03d}.npz"])
        for name,h in r['files'].items():p=folder/name;assert sha256(p)==h;files.append(p)
    for fid,device in FOCUS:
        ref=control_reference(fid,10000);files.extend([Path(ref['model_path']),V16/'models'/fid/'10000/reference.json',V16/'samples'/fid/'rows_10000.npz',V16/'samples'/fid/'identities.json',V16/'cohorts'/fid/device/'masks.npz'])
        for family in ('mask_mih','mask_n10000'):files.append(Path(route(fid,family)['score_path']))
    OUT.mkdir()
    for p in files:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(runtime=runtime_versions(),focus=[list(x) for x in FOCUS],bindings={str(p):sha256(p) for p in files},fit_devices={fid:definition(fid)['fit_devices'] for fid,_ in FOCUS},masked_indices=read_json(V16/'experiment_lock.json')['mask_indices'],distance_query_max_per_group=256,distance_basis='empirical midrank percentile from actual selected10k fit3 all classes',distance='Euclidean / sqrt85; unique masked-input patterns per reference; descriptive only',feature_profile_minimum_reliable_group=20,full_reference_fit3_only=True,new_models=0,new_model_inference=False,new_threshold=False,outer_validation_or_test=False,dataset_modified=False,post_hoc_development=True)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'],cache_devices=sorted(used))),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    verify19();return lock

def selected_x(meta,features,m,inventory):
    info={r['file_id']:r for r in inventory};x=np.empty((len(meta['classes']),115),np.float32)
    for fid in np.unique(meta['file_id']):
        r=info[int(fid)];sel=meta['file_id']==fid;x[sel]=features.selected(m,r['source_file'],int(fid),meta['row_index'][sel],'train')
    return x

def full_class(fit_devices,cls,features,m,inventory):
    parts={k:[] for k in ('classes','devices','file_id','row_index','x')}
    for r in inventory:
        if r['device_id'] not in fit_devices or r['class_id']!=CLASSES[cls]:continue
        assert m['devices'][r['device_id']]=='train';a=features.arrays_for(m,r['source_file'],r['file_id']);n=len(a['rows'])
        parts['classes'].append(np.full(n,cls,np.uint8));parts['devices'].append(np.full(n,sorted(m['devices']).index(r['device_id']),np.uint8));parts['file_id'].append(np.full(n,r['file_id'],np.uint16));parts['row_index'].append(np.asarray(a['rows']));parts['x'].append(np.asarray(a['x']))
    return {k:np.concatenate(v) for k,v in parts.items()}

def hash_x(x,masked):
    raw=fingerprints(x,'<f4');z=x.copy();z[:,masked]=0;eff=fingerprints(z,'<f4');return raw,eff

def target(fid,device,features,m,inventory):
    with np.load(route(fid)['score_path'],allow_pickle=False) as a,np.load(route(fid,'mask_mih')['score_path'],allow_pickle=False) as old,np.load(V16/'cohorts'/fid/device/'masks.npz',allow_pickle=False) as masks:
        for k in FIELDS:np.testing.assert_array_equal(a[k],old[k])
        keep=(a['classes']==0)|(masks['joint_effective_common']&np.isin(a['classes'],CLASSES_USED[1:]))
        out={k:a[k][keep] for k in FIELDS};out.update(score=a['scores'][keep],score2k=old['scores'][keep],joint_effective_common=masks['joint_effective_common'][keep])
    out['x']=selected_x(out,features,m,inventory);return out

def group_masks(frame,source_cut,oracle_cut,old_cut):
    normal=frame['classes']==0;p=frame['score']>=source_cut;o=frame['score']>=oracle_cut;old=frame['score2k']>=old_cut
    groups=dict(benign_FP=normal&p,benign_TN=normal&~p,added_FP_2k_to_10k=normal&~old&p,oracle_persistent_FP=normal&o,oracle_resolved_FP=normal&p&~o)
    for cls in CLASSES_USED[1:]:
        sel=(frame['classes']==cls)&frame['joint_effective_common'];name=CLASSES[cls]
        groups.update({name+'__source_FN':sel&~p,name+'__oracle_lost_TP':sel&p&~o,name+'__oracle_TP':sel&o,name+'__at_risk':sel&~o})
    return groups

def metadata(frame,index,prefix=''):
    return {prefix+k:int(frame[k][index]) for k in ('classes','devices','file_id','row_index')}

def run():
    os.environ.setdefault('LOKY_MAX_CPU_COUNT','2');lock=verify()
    if (OUT/'analysis_complete.json').exists():raise FileExistsError('Completed analysis preserved')
    inventory,m=inputs();features=Features();hashes=Hashes(features,m,inventory);names=read_json(BASE/'feature_schema.json')['feature_names'];active=np.array([i for i in range(115) if i not in lock['masked_indices']]);assert len(active)==85
    coverage_rows=[];inventory_rows=[];profile_rows=[];dist_rows=[];dist_summaries=[];usage_rows=[];case_rows=[]
    try:
        for fid,device in FOCUS:
            folder=OUT/'cases'/fid;folder.mkdir(parents=True);fit=load_fit(fid,10000,features,m,inventory);ref=control_reference(fid,10000);assert identity_digest(fit)==ref['fit_identity_sha256'] and array_sha(fit['x'])==ref['raw_training_x_sha256'];fit_devices=lock['fit_devices'][fid];assert device not in fit_devices and 'Danmini_Doorbell' not in fit_devices
            sr,se=hashes.frame(fit);ar,ae=hash_x(fit['x'],lock['masked_indices']);np.testing.assert_array_equal(sr,ar);np.testing.assert_array_equal(se,ae)
            frame=target(fid,device,features,m,inventory);tr,te=hashes.frame(frame);ar,ae=hash_x(frame['x'],lock['masked_indices']);np.testing.assert_array_equal(tr,ar);np.testing.assert_array_equal(te,ae)
            a=next(a for a in read_json(V19/'case_diagnostics.json') if a['fit_id']==fid and a['family']=='mask_n10000');assert a['target_gate_floor']>=a['source_threshold'];groups=group_masks(frame,a['source_threshold'],a['target_gate_floor'],route(fid,'mask_mih')['threshold']);basis=percentile_basis(fit['x'],active);qidx=np.unique(np.concatenate([spaced(mask,256) for mask in groups.values()]));queries=percentile_transform(frame['x'][qidx],active,basis)
            coverage={k:np.zeros(len(tr),bool) for k in ('same_selected_raw','same_selected_effective','same_full_raw','same_full_effective','selected_benign_effective','full_benign_effective','selected_attack_effective')};coverage.update({k:np.zeros(len(tr),np.uint8) for k in ('outside_selected_minmax','outside_selected_q01_q99','outside_full_minmax','outside_full_q01_q99')})
            coverage['selected_attack_effective']=np.isin(te,np.unique(se[fit['classes']!=0]));benign_selected=np.isin(te,np.unique(se[fit['classes']==0]));coverage['selected_benign_effective']=benign_selected
            case=dict(fit_id=fid,evaluation_device=device,fit_devices=fit_devices,selected_rows=len(fit['classes']),selected_benign_rows=int(np.sum(fit['classes']==0)),target_rows=len(tr),target_raw_X_sha256=array_sha(frame['x']),distance_query_union_rows=len(qidx),source_threshold=a['source_threshold'],diagnostic_oracle_threshold=a['target_gate_floor'],group_counts={g:int(mask.sum()) for g,mask in groups.items()},new_model_inference=False)
            # All selected attack patterns are available as a descriptive alternative reference for benign queries.
            _,u=np.unique(se[fit['classes']!=0],return_index=True);at=np.flatnonzero(fit['classes']!=0)[u];attack_ref={k:fit[k][at] for k in ('classes','devices','file_id','row_index','x')}
            pools=[('selected_attack',attack_ref,np.flatnonzero(frame['classes'][qidx]==0))]
            def distances(label,pool,positions):
                if not len(positions):return
                raw,eff=hash_x(pool['x'],lock['masked_indices']);_,unique=np.unique(eff,return_index=True);reference_x=percentile_transform(pool['x'][unique],active,basis);ii,dd=nearest(queries[positions],reference_x)
                for pos,index,d in zip(positions,ii,dd):
                    qi=int(qidx[pos]);ri=int(unique[index]);dist_rows.append(dict(fit_id=fid,evaluation_device=device,query_position=qi,reference=label,distance=float(d),reference_rows=len(pool['classes']),reference_unique_patterns=len(unique),nearest_position_in_pool=ri,**metadata(frame,qi,'query_'),**metadata(pool,ri,'nearest_')))
                print(json.dumps(dict(status='distance_reference_done',fit_id=fid,reference=label,queries=len(positions),unique_patterns=len(unique))),flush=True)
            for label,pool,positions in pools:distances(label,pool,positions)
            del pools,attack_ref
            for cls in CLASSES_USED:
                sel=fit['classes']==cls;selected={k:fit[k][sel] for k in ('classes','devices','file_id','row_index','x')};full=full_class(fit_devices,cls,features,m,inventory);fr,fe=hashes.frame(full);ar,ae=hash_x(full['x'],lock['masked_indices']);np.testing.assert_array_equal(ar,fr);np.testing.assert_array_equal(ae,fe)
                for fileid in np.unique(full['file_id']):
                    fullmask=full['file_id']==fileid;small=selected['file_id']==fileid;r=next(r for r in inventory if r['file_id']==fileid);assert r['device_id'] in fit_devices
                    np.testing.assert_array_equal(full['row_index'][fullmask][np.searchsorted(full['row_index'][fullmask],selected['row_index'][small])],selected['row_index'][small]);sp=np.unique(se[sel][small]);fp=np.unique(fe[fullmask]);assert np.isin(sp,fp).all()
                    inventory_rows.append(dict(fit_id=fid,device=r['device_id'],file_id=int(fileid),class_id=CLASSES[cls],selected_rows=int(small.sum()),full_rows=int(fullmask.sum()),selected_unique_effective=len(sp),full_unique_effective=len(fp),unselected_available_effective_patterns=int(np.sum(~np.isin(fp,sp))),outer_role=m['devices'][r['device_id']],reference_role='fit3_only'))
                target_sel=frame['classes']==cls;coverage['same_selected_raw'][target_sel]=np.isin(tr[target_sel],np.unique(sr[sel]));coverage['same_selected_effective'][target_sel]=np.isin(te[target_sel],np.unique(se[sel]));coverage['same_full_raw'][target_sel]=np.isin(tr[target_sel],np.unique(fr));coverage['same_full_effective'][target_sel]=np.isin(te[target_sel],np.unique(fe))
                es=envelope(selected['x'],active);ef=envelope(full['x'],active)
                for label,env in [('selected',es),('full',ef)]:
                    counts=outside(frame['x'][target_sel],active,env);coverage['outside_'+label+'_minmax'][target_sel]=counts['minmax'];coverage['outside_'+label+'_q01_q99'][target_sel]=counts['q01_q99']
                np.savez_compressed(folder/('envelopes_'+CLASSES[cls]+'.npz'),**{'selected_'+k:v for k,v in es.items()},**{'full_'+k:v for k,v in ef.items()})
                positions=np.arange(len(qidx)) if cls==0 else np.flatnonzero(frame['classes'][qidx]==cls)
                if cls==0:
                    coverage['full_benign_effective']=np.isin(te,np.unique(fe));case['full_benign_rows']=len(full['classes']);case['selected_benign_unique_patterns']=len(np.unique(se[sel]));case['full_benign_unique_patterns']=len(np.unique(fe))
                distances('selected_'+CLASSES[cls],selected,positions);distances('full_'+CLASSES[cls],full,positions)
                comparisons=[('benign_FP','benign_TN'),('added_FP_2k_to_10k','benign_TN'),('oracle_persistent_FP','benign_TN')] if cls==0 else [(CLASSES[cls]+'__'+g,CLASSES[cls]+'__oracle_TP') for g in ('source_FN','oracle_lost_TP','at_risk')]
                for group,control in comparisons:
                    ga=groups[group];gb=groups[control]
                    if not ga.any() or not gb.any():continue
                    profiles=feature_profile(frame['x'][ga],frame['x'][gb],selected['x'],full['x'],active,names,basis)
                    order=sorted(profiles,key=lambda q:(-q['univariate_abs_rank_biserial'],q['feature_index']))
                    ranks={q['feature_index']:i+1 for i,q in enumerate(order)}
                    profile_rows.extend(dict(fit_id=fid,evaluation_device=device,group=group,control=control,rank=None if q['small_group'] else ranks[q['feature_index']],**q) for q in profiles)
                del full,selected,fr,fe,ar,ae;gc.collect()
            for group,mask in groups.items():
                n=int(mask.sum());q=spaced(mask,256);meta=dict(fit_id=fid,evaluation_device=device,group=group,rows=n,distance_sample_n=len(q));record=dict(meta)
                for k,v in coverage.items():record[k+'_rows']=int(np.sum(v[mask]>0));record[k+'_fraction']=float(np.mean(v[mask]>0)) if n else None
                coverage_rows.append(record)
                for reference in sorted({r['reference'] for r in dist_rows if r['fit_id']==fid}):
                    rr=[r for r in dist_rows if r['fit_id']==fid and r['reference']==reference and r['query_position'] in set(map(int,q))]
                    if rr:
                        d=np.array([r['distance'] for r in rr]);dist_summaries.append(dict(meta,reference=reference,sampled_rows=len(rr),median=float(np.median(d)),q10=float(np.quantile(d,.1)),q90=float(np.quantile(d,.9)),reference_rows=rr[0]['reference_rows'],reference_unique_patterns=rr[0]['reference_unique_patterns'],population_statistic=False))
            model=joblib.load(ref['model_path']);rf=model.named_steps['rf'];assert list(model.named_steps['mask'].indices)==lock['masked_indices'];splits=np.zeros(115,int)
            for tree in rf.estimators_:
                used=tree.tree_.feature[tree.tree_.feature>=0];assert not np.isin(used,lock['masked_indices']).any();splits+=np.bincount(used,minlength=115)
            usage_rows.extend(dict(fit_id=fid,feature_index=i,feature=names[i],masked=i in lock['masked_indices'],split_nodes=int(splits[i]),impurity_importance=float(rf.feature_importances_[i]),association_only=True) for i in range(115));del model,rf
            np.savez_compressed(folder/'target_rows.npz',**frame,**{'group_'+k:v for k,v in groups.items()},**{'coverage_'+k:v for k,v in coverage.items()},distance_query_indices=qidx)
            write_json(folder/'case.json',case);case_rows.append(case);print(json.dumps(dict(status='case_complete',fit_id=fid,group_counts=case['group_counts'])),flush=True);del fit,frame,basis,queries,coverage,sr,se;gc.collect()
        for name,rows in [('coverage_summary',coverage_rows),('training_inventory',inventory_rows),('feature_profiles',profile_rows),('nearest_rows',dist_rows),('distance_summary',dist_summaries),('RF_feature_usage',usage_rows),('case_summary',case_rows)]:save(name,rows)
        write_json(OUT/'analysis_complete.json',dict(diagnostic_sha256=lock['sha256'],cases=2,new_models=0,new_model_inference=False,new_threshold=False))
    finally:features.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();dict(prepare=prepare,run=run)[a.command]()
