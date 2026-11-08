import argparse,csv,json,gc
from pathlib import Path
import numpy as np
import joblib
from src.common import ROOT,CLASSES,read_json,write_json
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x,append,joined
from src.experiments.rf_learning_curve_v16.run import inputs
from src.experiments.rf_inner_device_v4.data import Features
from src.experiments.rf_group_mask_v10.run import array_sha
from src.experiments.pattern_holdout_v23.common import assignments
from src.overlap import fingerprints
from src.diagnostics.binary_new_fp_v31.run import profile
from src.diagnostics.binary_new_fp_v31.methods import quantiles,unique_positions
from src.diagnostics.feature_coverage_v20.methods import percentile_basis,percentile_transform,nearest,envelope,outside
from .common import OUT,V34,V33,V30,V23,META,prepare,verify,load_npz,save
from .methods import partition,matched_controls,attack_control,loss_attribution


def subset(f,at):return {k:v[at] for k,v in f.items()}


def merged(spec,device,role):
    name=spec['fold_id'];a,b=[load_npz(V34/'scores'/name/arm/device/role/'scores.npz') for arm in ('source2','source4')]
    for k in META:np.testing.assert_array_equal(a[k],b[k])
    return dict(**{k:a[k] for k in META},**{'old_'+k:a[k] for k in a if k not in META},**{'new_'+k:b[k] for k in b if k not in META})


def cutoffs(spec):
    name=spec['fold_id'];cuts=read_json(V34/'cutoffs.json');old=read_json(V30/'inner_cutoffs.json')
    return dict(original=next(c['threshold'] for c in old if c['fold_id']==name and c['arm']=='rf11'),
                shared=next(c['threshold'] for c in cuts if c['fold_id']==name and c['arm']=='source2'),
                candidate=next(c['threshold'] for c in cuts if c['fold_id']==name and c['arm']=='source4'))


def full_fit(lock,devices,class_name):
    _,m=inputs();parts={k:[] for k in META}
    for r in lock['files']:
        if r['device_id'] in devices and r['class_id']==class_name:
            a=load_npz(assignments(r['file_id'])/'rows.npz');append(parts,r,a,np.flatnonzero(a['role']==0),sorted(m['devices']))
    return joined(parts)


def checked_x(f,features,lock,role):
    x=load_x(f,features);g=load_npz(V23/'groups/groups.npz');assert np.all(g['role'][f['group_id']]==role)
    masked=x.copy();masked[:,lock['mask_indices']]=0;np.testing.assert_array_equal(fingerprints(masked,'<f4'),g['hashes'][f['group_id']])
    return x


def references(lock,spec,features):
    out={}
    for arm in ('source2','source4'):
        f=load_npz(V34/'samples'/spec['fold_id']/arm/'rows.npz');f=subset(f,f['classes']==0)
        f['x']=checked_x(f,features,lock,0);out['selected_FIT_benign_'+arm]=f
        f=full_fit(lock,spec['source2_devices'] if arm=='source2' else spec['fit_devices'],'benign')
        f['x']=checked_x(f,features,lock,0);out['full_FIT_benign_'+arm]=f
    parts=[merged(spec,d,'CAL') for d in spec['calibration_devices']]
    cal={k:np.concatenate([f[k] for f in parts]) for k in parts[0]};cal['x']=checked_x(cal,features,lock,1)
    out['CAL_all']=cal;out['CAL_alert_tail']=subset(cal,cal['new_scores']>=cutoffs(spec)['candidate'])
    attack=load_npz(V34/'samples'/spec['fold_id']/'source4/rows.npz');attack=subset(attack,attack['classes']>0)
    attack['x']=checked_x(attack,features,lock,0);out['selected_FIT_attack']=attack
    # Profile helper names refer to the candidate source4 FIT basis.
    out['selected_FIT_benign']=out['selected_FIT_benign_source4'];out['full_FIT_benign']=out['full_FIT_benign_source4']
    return out


def distance_tables(query,labels,refs,active,basis,lock,audit=False):
    rows=[];stats=[];brute=assigned=0
    uq,first,inverse=np.unique(query['group_id'],return_index=True,return_inverse=True)
    qx=percentile_transform(query['x'][first],active,basis)
    for name,ref in refs.items():
        if name in ('selected_FIT_benign','full_FIT_benign') or not len(ref['classes']):continue
        assert not np.intersect1d(query['group_id'],ref['group_id']).size
        at=unique_positions(ref['group_id']);rx=percentile_transform(ref['x'][at],active,basis);ix,dist=nearest(qx,rx);chosen=at[ix]
        if audit:
            direct=np.sqrt(np.mean((qx.astype(float)-rx[ix].astype(float))**2,axis=1))
            np.testing.assert_allclose(direct,dist,rtol=0,atol=1e-6);assigned+=len(uq)
            for i in np.unique(np.linspace(0,len(uq)-1,min(8,len(uq)),dtype=int)):
                d=np.sqrt(np.mean((rx.astype(float)-qx[i].astype(float))**2,axis=1));assert abs(float(d.min())-float(dist[i]))<1e-6;brute+=1
        for i,label in enumerate(labels):
            j=int(chosen[inverse[i]])
            rows.append(dict(cohort=label,query_file_id=int(query['file_id'][i]),query_raw_row=int(query['row_index'][i]),query_group=int(query['group_id'][i]),
                             reference=name,distance=float(dist[inverse[i]]),reference_file_id=int(ref['file_id'][j]),reference_raw_row=int(ref['row_index'][j]),
                             reference_group=int(ref['group_id'][j]),reference_class=CLASSES[int(ref['classes'][j])],
                             raw_active85_equal=bool(np.array_equal(query['x'][i,active],ref['x'][j,active]))))
        for label in sorted(set(labels)):
            rr=[r for r in rows if r['reference']==name and r['cohort']==label]
            for weighting,use in [('rows',rr),('patterns',list({r['query_group']:r for r in rr}.values()))]:
                stats.append(dict(reference=name,cohort=label,weighting=weighting,**quantiles([r['distance'] for r in use])))
        print(json.dumps(dict(status='nearest_audited' if audit else 'nearest_computed',reference=name,queries=len(uq),reference_groups=len(at))),flush=True)
    return rows,stats,brute,assigned


def analyze_Ennio(lock,audit=False):
    spec=next(s for s in lock['folds'] if s['evaluation_devices']==['Ennio_Doorbell']);cuts=cutoffs(spec);features=Features()
    try:
        f=merged(spec,'Ennio_Doorbell','EVAL');f=subset(f,f['classes']==0);f['x']=checked_x(f,features,lock,2)
        masks=partition(f['classes'],f['old_scores'],f['new_scores'],cuts['original'],cuts['candidate'])
        assert int(masks['FP'].sum())==226 and len(np.unique(f['group_id'][masks['FP']]))==69
        masks['TN_block_matched']=matched_controls(masks['FP'],masks['stable_TN'],f['blocks'])
        cohorts={k:subset(f,m) for k,m in masks.items() if m.any()};refs=references(lock,spec,features)
        cohorts.update({k:refs[k] for k in ('CAL_all','CAL_alert_tail')})
        basis=percentile_basis(refs['selected_FIT_benign']['x'],np.array([i for i in range(115) if i not in lock['mask_indices']]))
        active=np.array([i for i in range(115) if i not in lock['mask_indices']]);profiles=[];checks=0
        for control in ('stable_TN','TN_block_matched','CAL_all','CAL_alert_tail'):
            if control not in cohorts or not len(cohorts[control]['classes']):continue
            for weighting in ('rows','patterns'):
                aa=cohorts['FP'];bb=cohorts[control]
                if weighting=='patterns':aa=subset(aa,unique_positions(aa['group_id']));bb=subset(bb,unique_positions(bb['group_id']))
                rr=profile(aa,bb,active,lock['feature_names'],refs,basis)
                if audit:
                    from scipy.stats import mannwhitneyu
                    for r in rr:
                        a=aa['x'][:,r['feature_index']].astype(float);b=bb['x'][:,r['feature_index']].astype(float)
                        effect=2*mannwhitneyu(a,b,method='asymptotic').statistic/(len(a)*len(b))-1
                        assert abs(effect-r['signed_rank_biserial'])<1e-12
                        assert float(np.quantile(a,.5))==r['new_median'] and float(np.quantile(b,.5))==r['control_median'];checks+=1
                profiles.extend(dict(comparison='FP_vs_'+control,weighting=weighting,**r) for r in rr)
        envelopes=[];per_feature=[]
        for label in ('selected_FIT_benign_source2','selected_FIT_benign_source4','full_FIT_benign_source4','CAL_all'):
            env=envelope(refs[label]['x'],active)
            for name in ('FP','TN_block_matched','stable_TN'):
                q=cohorts[name];o=outside(q['x'],active,env)
                for weighting,at in [('rows',np.arange(len(q['classes']))),('patterns',unique_positions(q['group_id']))]:
                    envelopes.append(dict(reference=label,cohort=name,weighting=weighting,rows=len(at),outside_minmax_rows=int(np.sum(o['minmax'][at]>0)),outside_q01q99_rows=int(np.sum(o['q01_q99'][at]>0))))
            for j,k in enumerate(active):
                aa=cohorts['FP']['x'][:,k];bb=cohorts['TN_block_matched']['x'][:,k]
                per_feature.append(dict(reference=label,feature=lock['feature_names'][k],feature_index=int(k),
                                        FP_outside_minmax=int(np.sum((aa<env['raw_min'][j])|(aa>env['raw_max'][j]))),
                                        TN_outside_minmax=int(np.sum((bb<env['raw_min'][j])|(bb>env['raw_max'][j])))))
        summary=[];types=[]
        for name,q in cohorts.items():
            for weighting,at in [('rows',np.arange(len(q['classes']))),('patterns',unique_positions(q['group_id']))]:
                qq=subset(q,at);summary.append(dict(cohort=name,weighting=weighting,rows=len(at),groups=len(np.unique(q['group_id'])),
                    old_score=quantiles(qq['old_scores']),new_score=quantiles(qq['new_scores']),new_margin_to_cut=quantiles(qq['new_scores']-cuts['candidate']),
                    old_CAL2_alerts=int(np.sum(qq['old_scores']>=cuts['original'])),old_CAL4_alerts=int(np.sum(qq['old_scores']>=cuts['shared'])),
                    new_alerts=int(np.sum(qq['new_scores']>=cuts['candidate'])),new_closed_benign=int(np.sum(qq['new_closed_set']==0))))
                for cls,c in enumerate(CLASSES):types.append(dict(cohort=name,weighting=weighting,class_id=c,closed_count=int(np.sum(qq['new_closed_set']==cls)),candidate_count=int(np.sum(qq['new_candidate_class']==cls))))
        for d in spec['calibration_devices']:
            q=merged(spec,d,'CAL');summary.append(dict(cohort='CAL_'+d,weighting='rows',rows=len(q['classes']),groups=len(np.unique(q['group_id'])),new_score=quantiles(q['new_scores']),new_alerts=int(np.sum(q['new_scores']>=cuts['candidate']))))
        qpos=np.flatnonzero(masks['FP']|masks['TN_block_matched']);query=subset(f,qpos);labels=['FP' if masks['FP'][p] else 'TN_block_matched' for p in qpos]
        dist,ds,brute,pairs=distance_tables(query,labels,refs,active,basis,lock,audit)
        blocks=[]
        for b in range(5):
            at=f['blocks']==b;fp=at&masks['FP'];blocks.append(dict(block=b,benign_rows=int(at.sum()),FP=int(fp.sum()),FP_patterns=len(np.unique(f['group_id'][fp])),
                closed_benign=int(np.sum(fp&(f['new_closed_set']==0))),matched_controls=int(np.sum(at&masks['TN_block_matched']))))
        examples=[]
        for i in np.flatnonzero(masks['FP']):
            row=dict(cohort='Ennio_FP',fold_id=spec['fold_id'],device='Ennio_Doorbell',class_id='benign',file_id=int(f['file_id'][i]),raw_row_id_0based=int(f['row_index'][i]),CSV_line_1based=int(f['row_index'][i])+2,
                group_id=int(f['group_id'][i]),block=int(f['blocks'][i]),source2_score=float(f['old_scores'][i]),source4_score=float(f['new_scores'][i]),source4_cut=cuts['candidate'],new_closed=CLASSES[int(f['new_closed_set'][i])],new_candidate=CLASSES[int(f['new_candidate_class'][i])])
            row.update({n:float(v) for n,v in zip(lock['feature_names'],f['x'][i])});examples.append(row)
        tables=dict(Ennio_cohort_summary=summary,Ennio_class_outputs=types,Ennio_feature_profiles=profiles,Ennio_envelopes=envelopes,Ennio_outside_features=per_feature,
                    Ennio_nearest_rows=dist,Ennio_distance_summary=ds,Ennio_block_summary=blocks,Ennio_FP226_features=examples)
        return tables,dict(rank_checks=checks,brute_checks=brute,pair_checks=pairs,Ennio_feature_sha256=array_sha(f['x']))
    finally:features.close();gc.collect()


def analyze_attacks(lock,audit=False):
    tables={k:[] for k in ('attack_support','attack_cases','attack_probabilities','attack_nearest_rows','attack_distance_summary','attack_reference_support','SimpleHome_closed_confusion_changes')}
    features=Features();brute=pairs=probability_pairs=tree_checks=0
    try:
        for spec in lock['folds']:
            name=spec['fold_id'];device=spec['evaluation_devices'][0];f=merged(spec,device,'EVAL');cuts=cutoffs(spec)
            masks=partition(f['classes'],f['old_scores'],f['new_scores'],cuts['original'],cuts['candidate'])
            old=f['old_scores']>=cuts['original'];shared=f['old_scores']>=cuts['shared'];new=f['new_scores']>=cuts['candidate']
            for cls,c in enumerate(CLASSES[1:],1):
                at=f['classes']==cls
                tables['attack_support'].append(dict(fold_id=name,device=device,class_id=c,support=int(at.sum()),groups=len(np.unique(f['group_id'][at])),
                    original_TP=int(np.sum(at&old)),shared_CAL4_TP=int(np.sum(at&shared)),source4_TP=int(np.sum(at&new)),
                    lost_old_TP=int(np.sum(at&masks['lost_attack'])),recovered_old_FN=int(np.sum(at&masks['recovered_attack'])),
                    lost_vs_shared_CAL4=int(np.sum(at&shared&~new)),recovered_vs_shared_CAL4=int(np.sum(at&~shared&new))))
            positions=[];labels=[];case_ids=[];used=set()
            for n,i in enumerate(np.flatnonzero(masks['lost_attack'])):
                control,same=attack_control(f,int(i),masks['retained_TP'],used);used.add(control)
                for label,pos in [('lost_attack',int(i)),('retained_TP_control',control)]:
                    positions.append(pos);labels.append(label);case_ids.append(dict(case_id=name+'_'+str(n+1),same_block_control=same))
            for i in np.flatnonzero(masks['recovered_attack']):positions.append(int(i));labels.append('recovered_attack');case_ids.append(dict(case_id=name+'_recovered_'+str(i),same_block_control=None))
            assert positions
            query=subset(f,np.array(positions));query['x']=checked_x(query,features,lock,2)
            for i,(pos,label,identity) in enumerate(zip(positions,labels,case_ids)):
                row=dict(identity,cohort=label,fold_id=name,device=device,class_id=CLASSES[int(f['classes'][pos])],file_id=int(f['file_id'][pos]),
                         raw_row_id_0based=int(f['row_index'][pos]),CSV_line_1based=int(f['row_index'][pos])+2,group_id=int(f['group_id'][pos]),block=int(f['blocks'][pos]),
                         source2_score=float(f['old_scores'][pos]),source4_score=float(f['new_scores'][pos]),
                         original_cut=cuts['original'],shared_control_cut=cuts['shared'],source4_cut=cuts['candidate'],
                         original_alert=bool(old[pos]),shared_control_alert=bool(shared[pos]),source4_alert=bool(new[pos]),
                         new_score_at_original_cut_alert=bool(f['new_scores'][pos]>=cuts['original']),
                         old_score_at_source4_cut_alert=bool(f['old_scores'][pos]>=cuts['candidate']),
                         old_closed=CLASSES[int(f['old_closed_set'][pos])],new_closed=CLASSES[int(f['new_closed_set'][pos])],
                         old_candidate=CLASSES[int(f['old_candidate_class'][pos])],new_candidate=CLASSES[int(f['new_candidate_class'][pos])])
                if label=='lost_attack':row['counterfactual_attribution']=loss_attribution(row['source4_score'],cuts['original'],cuts['candidate'])
                row.update({n:float(v) for n,v in zip(lock['feature_names'],query['x'][i])});tables['attack_cases'].append(row)
            for arm,prefix in [('source2','old'),('source4','new')]:
                ref=read_json(V34/'models'/name/arm/'reference.json');assert sha256(ref['model_path'])==ref['model_sha256']
                pipe=joblib.load(ref['model_path']);pipe['rf'].n_jobs=1;p=pipe.predict_proba(query['x'])
                np.testing.assert_allclose(1-p[:,0],query[prefix+'_scores'],rtol=0,atol=2e-15)
                np.testing.assert_array_equal(np.argmax(p,axis=1),query[prefix+'_closed_set'])
                np.testing.assert_array_equal(np.argmax(p[:,1:],axis=1)+1,query[prefix+'_candidate_class'])
                np.testing.assert_allclose(p[:,1:].max(1),query[prefix+'_candidate_score'],rtol=0,atol=2e-15)
                if audit:
                    masked=pipe['mask'].transform(query['x']);mean=sum(t.predict_proba(masked) for t in pipe['rf'].estimators_)/300
                    np.testing.assert_allclose(p,mean,rtol=0,atol=2e-15);tree_checks+=len(query['classes'])
                for i,label in enumerate(labels):
                    row=dict(case_ids[i],fold_id=name,device=device,cohort=label,arm=arm,file_id=int(query['file_id'][i]),raw_row_id_0based=int(query['row_index'][i]),
                             class_id=CLASSES[int(query['classes'][i])],P_true_class=float(p[i,int(query['classes'][i])]),P_benign=float(p[i,0]),
                             attack_score=float(1-p[i,0]),closed_set=CLASSES[int(np.argmax(p[i]))],top_attack_class=CLASSES[int(np.argmax(p[i,1:]))+1],
                             true_class_rank=int(1+np.sum(p[i]>p[i,int(query['classes'][i])])));row.update({'P_'+c:float(p[i,j]) for j,c in enumerate(CLASSES)})
                    tables['attack_probabilities'].append(row)
                probability_pairs+=len(query['classes'])
            refs=references(lock,spec,features);active=np.array([i for i in range(115) if i not in lock['mask_indices']]);basis=percentile_basis(refs['selected_FIT_benign']['x'],active)
            for cls in np.unique(query['classes']):
                at=np.flatnonzero(query['classes']==cls);q=subset(query,at);qlabels=[labels[i] for i in at]
                specific={}
                for arm in ('source2','source4'):
                    selected=load_npz(V34/'samples'/name/arm/'rows.npz');selected=subset(selected,selected['classes']==cls);selected['x']=checked_x(selected,features,lock,0)
                    specific['selected_same_class_'+arm]=selected
                full=full_fit(lock,spec['fit_devices'],CLASSES[int(cls)]);full['x']=checked_x(full,features,lock,0);specific['full_same_class_source4']=full
                for label,ff in specific.items():tables['attack_reference_support'].append(dict(fold_id=name,class_id=CLASSES[int(cls)],reference=label,rows=len(ff['classes']),groups=len(np.unique(ff['group_id']))))
                relevant={**{k:refs[k] for k in ('selected_FIT_benign_source2','selected_FIT_benign_source4','CAL_all')},**specific}
                rr,ss,bb,aa=distance_tables(q,qlabels,relevant,active,basis,lock,audit)
                tables['attack_nearest_rows'].extend(dict(fold_id=name,device=device,class_id=CLASSES[int(cls)],**r) for r in rr)
                tables['attack_distance_summary'].extend(dict(fold_id=name,device=device,class_id=CLASSES[int(cls)],**r) for r in ss)
                brute+=bb;pairs+=aa
            if device.startswith('SimpleHome'):
                for cls,true in enumerate(CLASSES):
                    at=f['classes']==cls
                    for before in range(11):
                        for after in range(11):
                            mask=at&(f['old_closed_set']==before)&(f['new_closed_set']==after)
                            if mask.any():tables['SimpleHome_closed_confusion_changes'].append(dict(true_class=true,old_class=CLASSES[before],new_class=CLASSES[after],rows=int(mask.sum()),patterns=len(np.unique(f['group_id'][mask])),old_correct=before==cls,new_correct=after==cls))
            print(json.dumps(dict(status='attacks_analyzed',fold=name,lost=int(masks['lost_attack'].sum()),recovered=int(masks['recovered_attack'].sum()))),flush=True)
        assert sum(r['cohort']=='lost_attack' for r in tables['attack_cases'])==13
        assert sum(r['cohort']=='recovered_attack' for r in tables['attack_cases'])==3 and probability_pairs==58
        return tables,dict(brute_checks=brute,pair_checks=pairs,diagnostic_model_row_probability_pairs=probability_pairs,tree_probability_rows_checked=tree_checks)
    finally:features.close();gc.collect()


def original_rows(lock,examples):
    inventory={r['file_id']:r for r in lock['files']};base=read_json(ROOT/'results/multidevice_preparation_v1/implementation_lock.json');out=[]
    for fid in sorted({r['file_id'] for r in examples}):
        r=inventory[fid];wanted={e['raw_row_id_0based']:e for e in examples if e['file_id']==fid}
        with (Path(base['data_root'])/r['source_file']).open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f);header=next(reader);assert header==lock['feature_names']
            for i,values in enumerate(reader):
                if i not in wanted:continue
                e=wanted[i];np.testing.assert_array_equal(np.array(values,np.float32),np.array([e[n] for n in header],np.float32))
                out.append(dict(cohort=e['cohort'],file_id=fid,raw_row_id_0based=i,CSV_line_1based=i+2,**dict(zip(header,values))))
    assert len(out)==len(examples);return out


def run():
    lock=verify(deep=True)
    if (OUT/'analysis_complete.json').exists():raise FileExistsError('Completed diagnostic preserved')
    a,checks1=analyze_Ennio(lock);b,checks2=analyze_attacks(lock)
    for name,rows in {**a,**b}.items():save(name,rows)
    queries=a['Ennio_FP226_features']+[r for r in b['attack_cases'] if r['cohort']=='lost_attack']
    save('original_CSV_values_239',original_rows(lock,queries));verify(deep=True)
    write_json(OUT/'analysis_complete.json',dict(status='computed_awaiting_audit',diagnostic_sha256=lock['sha256'],Ennio_FP_rows=226,lost_attack_rows=13,
               recovered_attack_rows=3,diagnostic_model_row_probability_pairs=58,new_models=0,new_score_bundles=0,new_thresholds=0))
    print(json.dumps(dict(status='computed_awaiting_audit',checks=[checks1,checks2])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
