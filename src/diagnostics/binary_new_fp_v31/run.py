import argparse,csv,json,gc
from pathlib import Path
import numpy as np
import joblib
from src.common import ROOT,CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x,append,joined
from src.experiments.rf_learning_curve_v16.run import inputs
from src.experiments.pattern_holdout_v23.common import assignments
from src.diagnostics.feature_coverage_v20.methods import percentile_basis,percentile_transform,nearest,envelope,outside
from src.overlap import fingerprints
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.run import array_sha
from .common import OUT,V30,V23,META,prepare,verify,load_npz,sample,scoredir,save
from .methods import masks,matched,unique_positions,quantiles,rank_effect,reference_guard


def subset(f,at):return {k:v[at] for k,v in f.items()}


def merge(name,device,role):
    a=load_npz(scoredir(name,'rf11',device,role)/'scores.npz');b=load_npz(scoredir(name,'binary',device,role)/'scores.npz')
    for k in META:np.testing.assert_array_equal(a[k],b[k])
    return dict(**{k:v for k,v in a.items() if k!='scores'},RF11_score=a['scores'],binary_score=b['scores'])


def full_benign(lock,spec):
    _,m=inputs();parts={k:[] for k in META}
    for r in lock['files']:
        if r['device_id'] not in spec['fit_devices'] or r['class_id']!='benign':continue
        a=load_npz(assignments(r['file_id'])/'rows.npz');append(parts,r,a,np.flatnonzero(a['role']==0),sorted(m['devices']))
    return joined(parts)


def build(lock,spec,features):
    name=spec['fold_id'];dev=spec['evaluation_devices'][0];cuts={c['arm']:c['threshold'] for c in read_json(V30/'inner_cutoffs.json') if c['fold_id']==name}
    all_ev=merge(name,dev,'EVAL');all_masks=masks(all_ev['classes'],all_ev['RF11_score'],all_ev['binary_score'],cuts['rf11'],cuts['binary'])
    ev=subset(all_ev,(all_ev['classes']==0)|all_masks['lost_attack']);ev['x']=load_x(ev,features);groups=masks(ev['classes'],ev['RF11_score'],ev['binary_score'],cuts['rf11'],cuts['binary']);groups['TN_block_matched']=matched(groups['new_FP'],groups['stable_TN'],ev['blocks'],int(name[-2:]))
    parts=[merge(name,d,'CAL') for d in spec['calibration_devices']];cal={k:np.concatenate([p[k] for p in parts]) for k in parts[0]};assert np.all(cal['classes']==0);cal['x']=load_x(cal,features)
    fit=load_npz(sample(name)/'rows.npz');benign=subset(fit,fit['classes']==0);benign['x']=load_x(benign,features);full=full_benign(lock,spec);full['x']=load_x(full,features);attack=subset(fit,fit['classes']>0);attack['x']=load_x(attack,features)
    refs=dict(selected_FIT_benign=benign,full_FIT_benign=full,CAL_all=cal,CAL_binary_tail=subset(cal,cal['binary_score']>=cuts['binary']),selected_FIT_attack=attack)
    return ev,groups,refs,cuts


def profile(a,b,active,names,refs,basis):
    ap=percentile_transform(a['x'],active,basis);bp=percentile_transform(b['x'],active,basis);rows=[]
    for k,j in enumerate(active):
        aa=a['x'][:,j];bb=b['x'][:,j];qa=quantiles(aa);qb=quantiles(bb);effect=rank_effect(aa,bb)
        rows.append(dict(feature_index=int(j),feature=names[j],new_rows=len(aa),control_rows=len(bb),new_median=qa['median'],control_median=qb['median'],new_q25=qa['q25'],new_q75=qa['q75'],control_q25=qb['q25'],control_q75=qb['q75'],new_zero_fraction=float(np.mean(aa==0)),control_zero_fraction=float(np.mean(bb==0)),signed_rank_biserial=effect,abs_rank_biserial=abs(effect),new_FIT_percentile_median=quantiles(ap[:,k])['median'],control_FIT_percentile_median=quantiles(bp[:,k])['median'],selected_FIT_benign_median=quantiles(refs['selected_FIT_benign']['x'][:,j])['median'],full_FIT_benign_median=quantiles(refs['full_FIT_benign']['x'][:,j])['median'],CAL_median=quantiles(refs['CAL_all']['x'][:,j])['median'],small_group=min(len(aa),len(bb))<20,association_only=True))
    for rank,i in enumerate(sorted(range(len(rows)),key=lambda i:(-rows[i]['abs_rank_biserial'],rows[i]['feature_index'])),1):rows[i]['rank']=None if rows[i]['small_group'] else rank
    return rows


def analyze_fold(lock,spec,audit=False):
    name=spec['fold_id'];device=spec['evaluation_devices'][0];features=Features();active=np.array([i for i in range(115) if i not in lock['mask_indices']]);g=load_npz(V23/'groups/groups.npz');assert len(active)==85
    try:
        ev,groups,refs,cuts=build(lock,spec,features)
        assert int(groups['new_FP'].sum())==lock['expected_new_FP'][name] and int(groups['resolved_FP'].sum())==lock['expected_resolved_FP'][name]
        assert np.all(g['role'][ev['group_id']]==2)
        for label,f in [('held_EVAL',ev),*refs.items()]:
            masked=f['x'].copy();masked[:,lock['mask_indices']]=0;np.testing.assert_array_equal(fingerprints(masked,'<f4'),g['hashes'][f['group_id']]);del masked
            if label!='held_EVAL':reference_guard(ev['group_id'],f['group_id'],g['role'],1 if label.startswith('CAL') else 0)
        assert np.isin(refs['selected_FIT_benign']['group_id'],refs['full_FIT_benign']['group_id']).all()
        for b in range(5):assert int(np.sum(groups['TN_block_matched']&(ev['blocks']==b)))==int(np.sum(groups['new_FP']&(ev['blocks']==b)))
        cohorts={n:subset(ev,m) for n,m in groups.items()};cohorts.update({n:refs[n] for n in ('CAL_all','CAL_binary_tail')});tables={};summary=[];types=[]
        for label,f in cohorts.items():
            for weighting,at in [('rows',np.arange(len(f['classes']))),('patterns',unique_positions(f['group_id']))]:
                q=subset(f,at);n=len(at);summary.append(dict(fold_id=name,device=device,cohort=label,weighting=weighting,rows=n,groups=len(np.unique(f['group_id'])),RF11_score=quantiles(q['RF11_score']),binary_score=quantiles(q['binary_score']),RF11_distance_from_cut=quantiles(q['RF11_score']-cuts['rf11']),binary_distance_from_cut=quantiles(q['binary_score']-cuts['binary']),binary_alert_rows=int(np.sum(q['binary_score']>=cuts['binary'])),RF11_alert_rows=int(np.sum(q['RF11_score']>=cuts['rf11'])),RF11_closed_benign_rows=int(np.sum(q['closed_set']==0))))
                for i,c in enumerate(CLASSES):types.append(dict(fold_id=name,device=device,cohort=label,weighting=weighting,class_id=c,RF11_closed_rows=int(np.sum(q['closed_set']==i)),RF11_candidate_rows=int(np.sum(q['candidate_class']==i))))
        tables['cohort_summary']=summary;tables['RF11_class_outputs']=types
        blockrows=[]
        for b in range(5):
            sel=(ev['classes']==0)&(ev['blocks']==b);n=int(sel.sum());old=ev['RF11_score']>=cuts['rf11'];new=ev['binary_score']>=cuts['binary']
            blockrows.append(dict(fold_id=name,device=device,block=b,normal_rows=n,RF11_FP=int(np.sum(sel&old)),binary_FP=int(np.sum(sel&new)),RF11_FPR=float(np.sum(sel&old)/n),binary_FPR=float(np.sum(sel&new)/n),new_FP=int(np.sum(sel&groups['new_FP'])),new_FP_patterns=len(np.unique(ev['group_id'][sel&groups['new_FP']])),persistent_FP=int(np.sum(sel&groups['persistent_FP'])),resolved_FP=int(np.sum(sel&groups['resolved_FP']))))
        tables['block_summary']=blockrows;basis=percentile_basis(refs['selected_FIT_benign']['x'],active);profiles=[];profile_checks=0
        for control in ('stable_TN','TN_block_matched','CAL_all','CAL_binary_tail','persistent_FP'):
            for weighting in ('rows','patterns'):
                a=cohorts['new_FP'];b=cohorts[control]
                if weighting=='patterns':a=subset(a,unique_positions(a['group_id']));b=subset(b,unique_positions(b['group_id']))
                if not len(b['classes']):continue
                rr=profile(a,b,active,lock['feature_names'],refs,basis)
                if audit:
                    from scipy.stats import mannwhitneyu
                    for r in rr:
                        aa=a['x'][:,r['feature_index']].astype(float);bb=b['x'][:,r['feature_index']].astype(float);expected=2*mannwhitneyu(aa,bb,method='asymptotic').statistic/(len(aa)*len(bb))-1
                        assert abs(expected-r['signed_rank_biserial'])<1e-12 and float(np.quantile(aa,.5))==r['new_median'] and float(np.quantile(bb,.5))==r['control_median'];profile_checks+=1
                profiles.extend(dict(fold_id=name,device=device,comparison='new_FP_vs_'+control,weighting=weighting,**r) for r in rr)
        tables['feature_profiles']=profiles;envrows=[]
        for label in ('selected_FIT_benign','full_FIT_benign','CAL_all'):
            env=envelope(refs[label]['x'],active)
            for cohort in groups:
                f=cohorts[cohort]
                if not len(f['classes']):continue
                o=outside(f['x'],active,env)
                for weighting,at in [('rows',np.arange(len(f['classes']))),('patterns',unique_positions(f['group_id']))]:
                    envrows.append(dict(fold_id=name,device=device,reference=label,cohort=cohort,weighting=weighting,rows=len(at),outside_minmax_rows=int(np.sum(o['minmax'][at]>0)),outside_minmax_fraction=float(np.mean(o['minmax'][at]>0)),outside_features_median=quantiles(o['minmax'][at])['median'],outside_q01_q99_rows=int(np.sum(o['q01_q99'][at]>0)),outside_q01_q99_fraction=float(np.mean(o['q01_q99'][at]>0))))
        tables['envelope_summary']=envrows
        qp=np.flatnonzero(groups['new_FP']|groups['TN_block_matched']|groups['resolved_FP']|groups['lost_attack']);uq,first,inverse=np.unique(ev['group_id'][qp],return_index=True,return_inverse=True);qx=percentile_transform(ev['x'][qp[first]],active,basis);darrays={};nearest_rows=[];nearfeatures=[];refinfo=[];brute_checks=0;pair_checks=0
        selected_benign_groups=set(map(int,refs['selected_FIT_benign']['group_id']))
        for label,ref in refs.items():
            at=unique_positions(ref['group_id']);refinfo.append(dict(fold_id=name,reference=label,rows=len(ref['classes']),groups=len(at),raw_x_sha256=array_sha(ref['x'])))
            if not len(at):continue
            rx=percentile_transform(ref['x'][at],active,basis);ii,dd=nearest(qx,rx);selected=at[ii];darrays[label+'__index']=selected;darrays[label+'__distance']=dd
            if audit:
                assigned=np.sqrt(np.mean((rx[ii].astype(float)-qx.astype(float))**2,axis=1));np.testing.assert_allclose(assigned,dd,rtol=0,atol=1e-6);pair_checks+=len(uq)
                for i in np.unique(np.linspace(0,len(uq)-1,min(8,len(uq)),dtype=int)):
                    direct=np.sqrt(np.mean((rx.astype(float)-qx[i].astype(float))**2,axis=1));assert abs(float(direct.min())-float(dd[i]))<1e-6;brute_checks+=1
            for k,pos in enumerate(qp):
                n=int(selected[inverse[k]]);dist=float(dd[inverse[k]]);equal=bool(np.array_equal(ev['x'][pos,active],ref['x'][n,active]))
                for cohort in ('new_FP','TN_block_matched','resolved_FP','lost_attack'):
                    if not groups[cohort][pos]:continue
                    nearest_rows.append(dict(fold_id=name,device=device,cohort=cohort,query_position=int(pos),query_file_id=int(ev['file_id'][pos]),query_raw_row_id=int(ev['row_index'][pos]),query_group_id=int(ev['group_id'][pos]),reference=label,distance=dist,nearest_group_id=int(ref['group_id'][n]),nearest_file_id=int(ref['file_id'][n]),nearest_raw_row_id=int(ref['row_index'][n]),nearest_class=CLASSES[int(ref['classes'][n])],raw_active85_equal=equal,nearest_pattern_in_selected_FIT_benign=bool(int(ref['group_id'][n]) in selected_benign_groups)))
                    if cohort in ('new_FP','lost_attack'):
                        row=dict(fold_id=name,cohort=cohort,query_file_id=int(ev['file_id'][pos]),query_raw_row_id=int(ev['row_index'][pos]),reference=label,nearest_file_id=int(ref['file_id'][n]),nearest_raw_row_id=int(ref['row_index'][n]));row.update({n:float(v) for n,v in zip(lock['feature_names'],ref['x'][n])});nearfeatures.append(row)
            print(json.dumps(dict(status='nearest_checked' if audit else 'nearest_done',fold=name,reference=label,query_patterns=len(uq),reference_patterns=len(at))),flush=True)
        assert np.all(darrays['full_FIT_benign__distance']<=darrays['selected_FIT_benign__distance']+1e-7)
        tables['nearest_rows']=nearest_rows;tables['nearest_reference_features']=nearfeatures;tables['reference_inventory']=refinfo
        ds=[]
        for label in refs:
            for cohort in ('new_FP','TN_block_matched','resolved_FP','lost_attack'):
                rr=[r for r in nearest_rows if r['reference']==label and r['cohort']==cohort]
                for weighting in ('rows','patterns'):
                    use=rr if weighting=='rows' else list({r['query_group_id']:r for r in rr}.values());ds.append(dict(fold_id=name,device=device,reference=label,cohort=cohort,weighting=weighting,**quantiles([r['distance'] for r in use])))
        tables['distance_summary']=ds
        patterns=[]
        for gid in np.unique(ev['group_id'][groups['new_FP']]):
            at=np.flatnonzero(groups['new_FP']&(ev['group_id']==gid));i=int(at[0]);assert np.all(ev['binary_score'][at]==ev['binary_score'][i]);patterns.append(dict(fold_id=name,device=device,group_id=int(gid),hash85=g['hashes'][gid].tobytes().hex(),rows=len(at),RF11_score=float(ev['RF11_score'][i]),binary_score=float(ev['binary_score'][i]),blocks=sorted(map(int,np.unique(ev['blocks'][at]))),raw_row_ids=list(map(int,ev['row_index'][at]))))
        tables['new_FP_patterns']=patterns;examples=[]
        for i in np.flatnonzero(groups['new_FP']|groups['lost_attack']):
            row=dict(fold_id=name,device=device,cohort='new_FP' if groups['new_FP'][i] else 'lost_attack',class_id=CLASSES[int(ev['classes'][i])],file_id=int(ev['file_id'][i]),raw_row_id_0based=int(ev['row_index'][i]),CSV_line_1based=int(ev['row_index'][i])+2,group_id=int(ev['group_id'][i]),block=int(ev['blocks'][i]),RF11_score=float(ev['RF11_score'][i]),binary_score=float(ev['binary_score'][i]),RF11_cutoff=cuts['rf11'],binary_cutoff=cuts['binary'],RF11_closed_set=CLASSES[int(ev['closed_set'][i])],RF11_candidate=CLASSES[int(ev['candidate_class'][i])]);row.update({n:float(v) for n,v in zip(lock['feature_names'],ev['x'][i])});examples.append(row)
        tables['query_examples']=examples;usage=[]
        for arm in ('rf11','binary'):
            ref=read_json(V30/'models'/name/arm/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256'];pipe=joblib.load(ref['model_path']);rf=pipe['rf'];nodes=np.zeros(115,np.int64)
            roots=[]
            for t in rf.estimators_:
                root=t.tree_.value[0,0];roots.append(float(root[0]/root.sum()));v=t.tree_.feature;nodes+=np.bincount(v[v>=0],minlength=115)
            for j,n in enumerate(lock['feature_names']):usage.append(dict(fold_id=name,arm=arm,feature_index=j,feature=n,masked=j in lock['mask_indices'],split_nodes=int(nodes[j]),impurity_importance=float(rf.feature_importances_[j]),mean_weighted_root_benign_fraction=float(np.mean(roots)),local_causal_explanation=False))
            del pipe,rf
        tables['RF_feature_usage']=usage
        identities={label:dict(rows=len(f['classes']),groups=len(np.unique(f['group_id'])),raw_x_sha256=array_sha(f['x'])) for label,f in [('held_EVAL_normal_and_lostACK',ev),*refs.items()]}
        arrays=dict(query_positions=qp,query_groups=uq,unique_first=first,inverse=inverse,**darrays)
        return dict(tables=tables,arrays=arrays,frame={**ev,**{'mask_'+k:v for k,v in groups.items()}},identities=identities,profile_checks=profile_checks,brute_checks=brute_checks,pair_checks=pair_checks)
    finally:features.close();gc.collect()


def original_rows(lock,examples):
    inventory={r['file_id']:r for r in lock['files']};root=Path(read_json(ROOT/'results/multidevice_preparation_v1/implementation_lock.json')['data_root']);rows=[]
    for fid in sorted({r['file_id'] for r in examples}):
        wanted={r['raw_row_id_0based']:r for r in examples if r['file_id']==fid};record=inventory[fid];path=root/record['source_file']
        with path.open(encoding='utf-8-sig',newline='') as stream:
            reader=csv.reader(stream);header=next(reader);assert header==lock['feature_names']
            for raw,values in enumerate(reader):
                if raw in wanted:
                    r=wanted[raw];row={k:r[k] for k in ('fold_id','device','cohort','class_id','file_id','raw_row_id_0based','CSV_line_1based','group_id','block','RF11_score','binary_score','RF11_cutoff','binary_cutoff')};row['source_file']=record['source_file'];row.update(dict(zip(header,values)));rows.append(row)
                if raw>=max(wanted):break
    assert len(rows)==len(examples);return sorted(rows,key=lambda r:(r['fold_id'],r['file_id'],r['raw_row_id_0based']))


def run():
    lock=verify(deep=True)
    if (OUT/'analysis_complete.json').exists():raise FileExistsError('Completed diagnostic preserved')
    examples=[]
    for spec in sorted(lock['folds'],key=lambda s:{'inner_01':0,'inner_02':1,'inner_00':2}[s['fold_id']]):
        a=analyze_fold(lock,spec);dst=OUT/'folds'/spec['fold_id'];dst.mkdir(parents=True)
        for name,rows in a['tables'].items():save(str(dst.relative_to(OUT)/name),rows)
        np.savez_compressed(dst/'held_normal_and_lostACK.npz',**a['frame']);np.savez_compressed(dst/'nearest_arrays.npz',**a['arrays']);write_json(dst/'identities.json',a['identities']);examples.extend(a['tables']['query_examples']);print(json.dumps(dict(status='fold_diagnosed',fold=spec['fold_id'])),flush=True)
    fp=[r for r in examples if r['cohort']=='new_FP'];ack=[r for r in examples if r['cohort']=='lost_attack'];assert len(fp)==413 and len(ack)==1;save('new_FP413_features',fp);save('lost_ACK_features',ack);raw=original_rows(lock,examples);save('new_FP413_original_CSV_values',[r for r in raw if r['cohort']=='new_FP']);save('lost_ACK_original_CSV_values',[r for r in raw if r['cohort']=='lost_attack']);verify(deep=True);write_json(OUT/'analysis_complete.json',dict(status='computed_awaiting_audit',diagnostic_sha256=lock['sha256'],new_FP_rows=413,lost_ACK_rows=1,new_models=0,new_model_predictions=0,new_thresholds=0));print(json.dumps(dict(status='diagnostic_computed',new_FP=413)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
