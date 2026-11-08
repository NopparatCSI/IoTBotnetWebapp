import argparse,json,gc
import numpy as np
import joblib
from src.common import CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256
from src.overlap import fingerprints
from src.experiments.rf_group_holdout_v24.data import load_x,append,joined
from src.experiments.rf_learning_curve_v16.run import inputs
from src.diagnostics.feature_coverage_v20.methods import percentile_basis,percentile_transform,nearest,envelope,outside
from rf_group_mask_v10.run import array_sha
from .common import OUT,V25,V24,V23,DEVICE,verify,prepare,load_npz,assignments,cal_score,eval_score,save,seal
from .methods import masks,matched_tn,unique_positions,quantiles,feature_profiles,row_runs

META=('classes','devices','file_id','row_index','group_id','blocks')

def subset(frame,at):return {k:v[at] for k,v in frame.items()}

def build_frames(lock):
    score=load_npz(eval_score(DEVICE));ev=subset(score,score['classes']==0);ev['x']=load_x(ev)
    groups=masks(ev['scores'],ev['classes'],ev['closed_set'],lock['threshold'],lock['previous_threshold'])
    groups['TN_block_matched']=matched_tn(groups['FP'],groups['TN_all'],ev['blocks'])
    parent=read_json(V25/'experiment_lock.json');calparts={}
    for d in lock['source_devices']:
        f=load_npz(cal_score(d,parent));assert np.all(f['classes']==0)
        f['x']=load_x(f);calparts[d]=f
    cal={k:np.concatenate([f[k] for f in calparts.values()]) for k in next(iter(calparts.values()))}
    fit=load_npz(V24/'samples/coverage10k/rows.npz');selected=subset(fit,fit['classes']==0);selected['x']=load_x(selected)
    _,m=inputs();parts={k:[] for k in META}
    for r in lock['files']:
        if r['device_id'] not in lock['fit_devices'] or r['class_id']!='benign':continue
        a=load_npz(assignments(r['file_id'])/'rows.npz');append(parts,r,a,np.flatnonzero(a['role']==0),sorted(m['devices']))
    full=joined(parts);full['x']=load_x(full)
    attack=subset(fit,fit['classes']!=0);attack=subset(attack,unique_positions(attack['group_id']));attack['x']=load_x(attack)
    tail=subset(cal,cal['scores']>=lock['threshold'])
    refs=dict(selected_FIT_benign=selected,full_FIT_benign=full,CAL_all=cal,CAL_alert_tail=tail,selected_FIT_attack=attack)
    return ev,groups,calparts,refs

def summary_rows(lock,ev,groups,calparts,refs):
    cohorts={k:subset(ev,m) for k,m in groups.items()};cohorts.update({k:refs[k] for k in ('CAL_all','CAL_alert_tail')})
    cohorts.update({'CAL_'+d:f for d,f in calparts.items()})
    rows=[];types=[]
    for name,f in cohorts.items():
        for weighting,at in [('rows',np.arange(len(f['classes']))),('patterns',unique_positions(f['group_id']))]:
            q=subset(f,at);n=len(at)
            rows.append(dict(cohort=name,weighting=weighting,n=n,distinct_groups=len(np.unique(f['group_id'])),score=quantiles(q['scores']),P_benign=quantiles(1-q['scores']),top_attack_probability=quantiles(q['candidate_score']),attack_class_margin=quantiles(q['class_margin']),alert_rows=int(np.sum(q['scores']>=lock['threshold'])),closed_benign_rows=int(np.sum(q['closed_set']==0)),closed_benign_fraction=float(np.mean(q['closed_set']==0)) if n else None))
            for j in range(11):
                types.append(dict(cohort=name,weighting=weighting,class_id=CLASSES[j],candidate_count=int(np.sum(q['candidate_class']==j)),closed_set_count=int(np.sum(q['closed_set']==j))))
    return cohorts,rows,types

def run():
    lock=verify(deep=True)
    if (OUT/'analysis_complete.json').exists():raise FileExistsError('Completed diagnostic preserved')
    ev,groups,calparts,refs=build_frames(lock);g=load_npz(V23/'groups/groups.npz')
    assert len(ev['classes'])==20797 and groups['FP'].sum()==397 and groups['TN_all'].sum()==20400 and groups['resolved_FP'].sum()==322
    assert len(refs['selected_FIT_benign']['classes'])==7797 and len(refs['full_FIT_benign']['classes'])==14323 and len(refs['CAL_all']['classes'])==48528
    active=np.array([i for i in range(115) if i not in lock['mask_indices']]);assert len(active)==85 and 78 in active
    for name,f in [('Samsung_EVAL_benign',ev),*refs.items()]:
        x=f['x'].copy();x[:,lock['mask_indices']]=0
        np.testing.assert_array_equal(fingerprints(x,'<f4'),g['hashes'][f['group_id']]);del x
        assert np.all(g['role'][f['group_id']]==(2 if name=='Samsung_EVAL_benign' else 1 if name.startswith('CAL') else 0))
    assert np.isin(refs['selected_FIT_benign']['group_id'],refs['full_FIT_benign']['group_id']).all()
    folder=OUT/'cohorts';folder.mkdir()
    np.savez_compressed(folder/'samsung_benign.npz',**{k:v for k,v in ev.items() if k!='x'},**{'mask_'+k:v for k,v in groups.items()})
    identities={name:dict(rows=len(f['classes']),groups=len(np.unique(f['group_id'])),raw_x_sha256=array_sha(f['x'])) for name,f in [('Samsung_EVAL_benign',ev),*refs.items()]}
    write_json(folder/'identities.json',identities);seal(folder,lock)
    cohorts,summaries,types=summary_rows(lock,ev,groups,calparts,refs);save('cohort_summary',summaries);save('class_outputs',types)
    blockrows=[]
    for b in range(5):
        sel=ev['blocks']==b;n=int(sel.sum());fp=sel&groups['FP'];ids=ev['row_index'][sel]
        blockrows.append(dict(block=b,normal_rows=n,FP=int(fp.sum()),TN=int(np.sum(sel&groups['TN_all'])),FPR=float(fp.sum()/n),FP_groups=len(np.unique(ev['group_id'][fp])),FP_closed_benign=int(np.sum(fp&(ev['closed_set']==0))),resolved_FP=int(np.sum(sel&groups['resolved_FP'])),raw_row_min=int(ids.min()),raw_row_max=int(ids.max())))
    save('block_summary',blockrows);save('FP_raw_consecutive_runs',row_runs(ev['row_index'][groups['FP']]))
    fp=subset(ev,groups['FP']);pat=[]
    for gid in np.unique(fp['group_id']):
        at=np.flatnonzero(fp['group_id']==gid);i=int(at[0])
        for k in ('scores','closed_set','candidate_class','candidate_score','class_margin'):
            assert np.all(fp[k][at]==fp[k][i])
        pat.append(dict(group_id=int(gid),hash85=g['hashes'][gid].tobytes().hex(),rows=len(at),score=float(fp['scores'][i]),P_benign=float(1-fp['scores'][i]),closed_set=int(fp['closed_set'][i]),candidate_class=int(fp['candidate_class'][i]),candidate_score=float(fp['candidate_score'][i]),blocks=sorted(map(int,np.unique(fp['blocks'][at]))),raw_row_ids=fp['row_index'][at].tolist(),representative_CSV_line_1based=int(fp['row_index'][i])+2))
    save('FP_patterns',sorted(pat,key=lambda r:(-r['rows'],r['group_id'])))
    exported=[]
    for i in range(len(fp['classes'])):
        r=dict(file_id=int(fp['file_id'][i]),raw_row_id_0based=int(fp['row_index'][i]),CSV_line_1based=int(fp['row_index'][i])+2,global_group_id=int(fp['group_id'][i]),block=int(fp['blocks'][i]),attack_score=float(fp['scores'][i]),P_benign=float(1-fp['scores'][i]),threshold=lock['threshold'],closed_set=int(fp['closed_set'][i]),candidate_class=int(fp['candidate_class'][i]),top_attack_probability=float(fp['candidate_score'][i]),attack_class_margin=float(fp['class_margin'][i]))
        r.update({n:float(v) for n,v in zip(lock['feature_schema'],fp['x'][i])});exported.append(r)
    write_csv(OUT/'FP397_features.csv',exported);np.savez_compressed(OUT/'FP397.npz',**fp)
    basis=percentile_basis(refs['selected_FIT_benign']['x'],active);profiles=[]
    comparisons=[('FP','TN_all'),('FP','TN_block_matched'),('FP','CAL_all'),('FP','CAL_alert_tail'),('FP','resolved_FP'),('FP_closed_benign','TN_all'),('FP_closed_attack','TN_all')]
    for a,b in comparisons:
        for weighting in ('rows','patterns'):
            aa=cohorts[a];bb=cohorts[b]
            if weighting=='patterns':aa=subset(aa,unique_positions(aa['group_id']));bb=subset(bb,unique_positions(bb['group_id']))
            if not len(bb['classes']):continue
            pp=feature_profiles(aa['x'],bb['x'],active,lock['feature_schema'],refs['selected_FIT_benign']['x'],refs['full_FIT_benign']['x'],refs['CAL_all']['x'],basis)
            profiles.extend(dict(comparison=a+'_vs_'+b,weighting=weighting,**r) for r in pp)
        print(json.dumps(dict(status='features_compared',group=a,control=b)),flush=True)
    save('feature_profiles',profiles)
    envrows=[];envarrays={}
    for label in ('selected_FIT_benign','full_FIT_benign','CAL_all'):
        env=envelope(refs[label]['x'],active)
        for k,v in env.items():envarrays[label+'__'+k]=v
        for name in ('FP','TN_all','TN_block_matched','resolved_FP','FP_closed_benign','FP_closed_attack'):
            f=cohorts[name];o=outside(f['x'],active,env)
            for weighting,at in [('rows',np.arange(len(f['classes']))),('patterns',unique_positions(f['group_id']))]:
                envrows.append(dict(reference=label,cohort=name,weighting=weighting,n=len(at),outside_minmax_rows=int(np.sum(o['minmax'][at]>0)),outside_minmax_fraction=float(np.mean(o['minmax'][at]>0)),outside_minmax_features_median=float(np.median(o['minmax'][at])),outside_q01_q99_rows=int(np.sum(o['q01_q99'][at]>0)),outside_q01_q99_fraction=float(np.mean(o['q01_q99'][at]>0)),outside_q01_q99_features_median=float(np.median(o['q01_q99'][at]))))
    save('envelope_summary',envrows);np.savez_compressed(OUT/'reference_envelopes.npz',**envarrays)
    qpos=np.flatnonzero(groups['FP']|groups['TN_block_matched']|groups['resolved_FP']);q=ev['group_id'][qpos];uq,first,inverse=np.unique(q,return_index=True,return_inverse=True);ux=percentile_transform(ev['x'][qpos[first]],active,basis)
    distances=[];darrays={};dident=[];selected_groups=set(map(int,refs['selected_FIT_benign']['group_id']))
    for label,ref in refs.items():
        at=unique_positions(ref['group_id']);rx=percentile_transform(ref['x'][at],active,basis)
        ii,dd=nearest(ux,rx);nearest_at=at[ii];darrays[label+'__index']=nearest_at;darrays[label+'__distance']=dd
        dident.append(dict(reference=label,rows=len(ref['classes']),groups=len(at),raw_x_sha256=array_sha(ref['x']),unique_query_groups=len(uq)))
        for k,pos in enumerate(qpos):
            n=int(nearest_at[inverse[k]]);dist=float(dd[inverse[k]])
            for name in ('FP','TN_block_matched','resolved_FP'):
                if not groups[name][pos]:continue
                distances.append(dict(cohort=name,query_position=int(pos),query_group_id=int(ev['group_id'][pos]),query_raw_row_id=int(ev['row_index'][pos]),reference=label,distance=dist,nearest_group_id=int(ref['group_id'][n]),nearest_file_id=int(ref['file_id'][n]),nearest_raw_row_id=int(ref['row_index'][n]),nearest_class=int(ref['classes'][n]),nearest_in_selected_FIT_benign=bool(int(ref['group_id'][n]) in selected_groups)))
        print(json.dumps(dict(status='nearest_done',reference=label,query_groups=len(uq),reference_groups=len(at))),flush=True)
    save('nearest_rows',distances);save('distance_references',dident)
    np.savez_compressed(OUT/'nearest_arrays.npz',query_positions=qpos,query_groups=uq,unique_first=first,inverse=inverse,**darrays)
    dsummary=[]
    for label in refs:
        for name in ('FP','TN_block_matched','resolved_FP'):
            rr=[r for r in distances if r['reference']==label and r['cohort']==name]
            for weighting in ('rows','patterns'):
                use=rr if weighting=='rows' else list({r['query_group_id']:r for r in rr}.values())
                dsummary.append(dict(reference=label,cohort=name,weighting=weighting,**quantiles([r['distance'] for r in use])))
    save('distance_summary',dsummary)
    pipe=joblib.load(lock['model']['model_path']);rf=pipe['rf'];assert list(pipe['mask'].indices)==lock['mask_indices'] and rf.get_params()==lock['model']['RF_parameters']
    counts=np.zeros(115,np.int64)
    for tree in rf.estimators_:
        at=tree.tree_.feature;counts+=np.bincount(at[at>=0],minlength=115)
    assert not counts[lock['mask_indices']].any()
    save('RF_feature_usage',[dict(feature_index=i,feature=lock['feature_schema'][i],masked=i in lock['mask_indices'],split_nodes=int(counts[i]),impurity_importance=float(rf.feature_importances_[i]),local_causal_explanation=False) for i in range(115)])
    verify(deep=True);write_json(OUT/'analysis_complete.json',dict(diagnostic_sha256=lock['sha256'],FP_rows=397,FP_patterns=len(pat),new_models=0,new_predictions=0,new_threshold=False,model_unchanged=True))
    print(json.dumps(dict(status='diagnostic_computed',FP_rows=397,FP_patterns=len(pat))),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args()
    if a.command=='prepare':prepare()
    else:run()
