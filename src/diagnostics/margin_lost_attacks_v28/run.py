import argparse, csv, json, gc
from pathlib import Path
import numpy as np
import joblib
from src.common import read_json, write_json, write_csv, CLASSES, ROOT
from src.overlap import fingerprints
from src.benchmark_protocol import sha256
from src.experiments.rf_group_holdout_v24.data import load_x, append, joined
from src.experiments.rf_learning_curve_v16.run import inputs
from src.diagnostics.feature_coverage_v20.methods import percentile_basis, percentile_transform, nearest
from rf_inner_device_v4.data import Features
from .common import OUT, V27, V25, V24, V23, META, prepare, verify, save, load_npz, derived_folder, assignments, cal_score
from .methods import lost_mask, control_position, probability_facts, first_per_group


def subset(f, at): return {k:v[at] for k,v in f.items()}


def queries(lock):
    cuts={(r['evaluation_device'],r['method']):r['threshold'] for r in read_json(V27/'cutoffs.json')}
    parts=[];ids=[];support=[]
    for device in sorted(lock['source_sets']):
        f=load_npz(derived_folder('EVAL',device)/'scores.npz');old=cuts[device,'attack_sum'];margin=cuts[device,'benign_margin']
        lost=lost_mask(f,old,margin);used=set()
        for cls in np.unique(f['classes']):
            if cls==0:continue
            at=f['classes']==cls;a=f['attack_sum']>=old;b=f['benign_margin']>=margin
            support.append(dict(device=device,class_id=CLASSES[cls],support=int(at.sum()),patterns=int(len(np.unique(f['group_id'][at]))),old_TP=int(np.sum(at&a)),old_FN=int(np.sum(at&~a)),margin_TP=int(np.sum(at&b)),margin_FN=int(np.sum(at&~b)),lost_old_TP=int(np.sum(at&a&~b)),recovered_old_FN=int(np.sum(at&~a&b))))
        for pos in np.flatnonzero(lost):
            control,same=control_position(f,int(pos),old,margin,used);used.add(control);case_id=f'case_{len(ids)//2+1:02d}'
            for kind,at in [('lost_attack',int(pos)),('retained_TP_control',control)]:
                parts.append(subset(f,np.array([at])))
                ids.append(dict(case_id=case_id,cohort=kind,device=device,class_id=CLASSES[int(f['classes'][at])],file_id=int(f['file_id'][at]),raw_row_id_0based=int(f['row_index'][at]),CSV_line_1based=int(f['row_index'][at])+2,group_id=int(f['group_id'][at]),block=int(f['blocks'][at]),same_block_control=same,old_cutoff=old,margin_cutoff=margin))
    q={k:np.concatenate([f[k] for f in parts]) for k in parts[0]}
    assert len(q['classes'])==12 and sum(r['lost_old_TP'] for r in support)==6 and sum(r['old_FN'] for r in support)==16
    return q,ids,support


def full_class(lock,cls):
    _,manifest=inputs();parts={k:[] for k in META}
    for r in lock['files']:
        if r['device_id'] in lock['fit_devices'] and r['class_id']==CLASSES[cls]:
            a=load_npz(assignments(r['file_id'])/'rows.npz');append(parts,r,a,np.flatnonzero(a['role']==0),sorted(manifest['devices']))
    return joined(parts)


def check_frame(f,x,role,lock,groups):
    assert np.isfinite(x).all() and np.all(groups['role'][f['group_id']]==role)
    masked=x.copy();masked[:,lock['mask_indices']]=0
    np.testing.assert_array_equal(fingerprints(masked,'<f4'),groups['hashes'][f['group_id']])


def references(lock,fit):
    yield 'selected_FIT_benign',None,subset(fit,fit['classes']==0),0
    yield 'selected_FIT_any_attack',None,subset(fit,fit['classes']>0),0
    for cls in sorted(set(map(int,queries(lock)[0]['classes']))):
        yield 'selected_FIT_same_class',cls,subset(fit,fit['classes']==cls),0
        yield 'full_FIT_same_class',cls,full_class(lock,cls),0
    p25=read_json(V25/'experiment_lock.json')
    for device,sources in sorted(lock['source_sets'].items()):
        assert device not in sources and len(sources)==4
        parts=[load_npz(cal_score(d,p25)) for d in sources]
        assert all(np.all(f['classes']==0) for f in parts)
        yield 'source_CAL_benign',device,{k:np.concatenate([p[k] for p in parts]) for k in META},1


def analyze(lock,brute=False):
    q,ids,support=queries(lock);groups=load_npz(V23/'groups/groups.npz');fit=load_npz(V24/'samples/coverage10k/rows.npz')
    active=np.array([i for i in range(115) if i not in lock['mask_indices']]);assert len(active)==85
    feat=Features()
    try:
        x=load_x(q,feat);fx=load_x(fit,feat);check_frame(q,x,2,lock,groups);check_frame(fit,fx,0,lock,groups)
        assert not np.intersect1d(q['group_id'],fit['group_id']).size
        basis=percentile_basis(fx,active);qx=percentile_transform(x,active,basis);del fx
        pipe=joblib.load(lock['model']['model_path']);assert list(pipe['rf'].classes_)==list(range(11));pipe['rf'].n_jobs=1
        p=pipe.predict_proba(x)
        np.testing.assert_allclose(1-p[:,0],q['attack_sum'],rtol=0,atol=2e-15)
        np.testing.assert_allclose(p[:,1:].max(axis=1),q['candidate_score'],rtol=0,atol=2e-15)
        np.testing.assert_array_equal(np.argmax(p,axis=1),q['closed_set'])
        ap=np.sort(p[:,1:],axis=1);np.testing.assert_allclose(ap[:,-1]-ap[:,-2],q['class_margin'],rtol=0,atol=2e-15)
        if brute:
            masked=pipe['mask'].transform(x)
            mean=sum(tree.predict_proba(masked) for tree in pipe['rf'].estimators_)/len(pipe['rf'].estimators_)
            np.testing.assert_allclose(mean,p,rtol=0,atol=2e-15)
        prows=[]
        for i,identity in enumerate(ids):
            r=dict(identity,**probability_facts(p[i],int(q['classes'][i])))
            for name in ('top_attack_class','closed_set'):r[name]=CLASSES[r[name]]
            r['top_three_classes']=[CLASSES[c] for c in r['top_three_classes']]
            r.update({'P_'+c:float(p[i,j]) for j,c in enumerate(CLASSES)})
            prows.append(r)
        dist=[];refinfo=[];profiles=[];nearest_feature_rows=[];checks=0
        chosen=set(map(int,fit['group_id']))
        for name,selector,f,role in references(lock,fit):
            rx=load_x(f,feat);check_frame(f,rx,role,lock,groups)
            at=first_per_group(f['group_id']);assert not np.intersect1d(q['group_id'],f['group_id']).size
            rr=percentile_transform(rx[at],active,basis)
            qi=np.arange(len(ids)) if selector is None else np.flatnonzero(q['classes']==selector) if isinstance(selector,int) else np.array([i for i,r in enumerate(ids) if r['device']==selector])
            ii,dd=nearest(qx[qi],rr);selected=at[ii]
            key=name+(':'+str(selector) if selector is not None else '')
            refinfo.append(dict(reference=key,rows=len(f['classes']),groups=len(at),role=role,files=sorted(map(int,np.unique(f['file_id'])))))
            if brute:
                for k,i in enumerate(qi):
                    # Independent float64 brute-force minimum; equal-distance ties may share a location.
                    direct=np.sqrt(np.mean((rr.astype(float)-qx[i].astype(float))**2,axis=1))
                    assert abs(float(direct.min())-float(dd[k]))<1e-6
                    checks+=1
            lo=rx[:,active].min(axis=0);hi=rx[:,active].max(axis=0)
            profile_reference=name in ('selected_FIT_benign','selected_FIT_same_class','source_CAL_benign')
            sorted_columns=[np.sort(rx[:,j]) for j in active] if profile_reference else []
            for k,i in enumerate(qi):
                n=int(selected[k]);dist.append(dict(query_index=int(i),case_id=ids[i]['case_id'],cohort=ids[i]['cohort'],reference=name,reference_selector=selector,distance=float(dd[k]),nearest_group_id=int(f['group_id'][n]),nearest_file_id=int(f['file_id'][n]),nearest_raw_row_id_0based=int(f['row_index'][n]),nearest_class=CLASSES[int(f['classes'][n])],nearest_pattern_in_selected_FIT=bool(int(f['group_id'][n]) in chosen),outside_reference_minmax_features=int(np.sum((x[i,active]<lo)|(x[i,active]>hi)))))
                nr=dict(query_index=int(i),case_id=ids[i]['case_id'],cohort=ids[i]['cohort'],reference=name,nearest_file_id=int(f['file_id'][n]),nearest_raw_row_id_0based=int(f['row_index'][n]))
                nr.update({n:float(v) for n,v in zip(lock['feature_names'],rx[n])});nearest_feature_rows.append(nr)
                if profile_reference:
                    for k2,j in enumerate(active):
                        v=x[i,j];pool=sorted_columns[k2];rank=(np.searchsorted(pool,v,'left')+np.searchsorted(pool,v,'right'))/(2*len(pool))
                        profiles.append(dict(query_index=int(i),case_id=ids[i]['case_id'],cohort=ids[i]['cohort'],reference=name,feature_index=int(j),feature=lock['feature_names'][j],query_value=float(v),FIT_basis_percentile=float(qx[i,k2]),reference_percentile=float(rank),reference_min=float(lo[k2]),reference_max=float(hi[k2]),outside_minmax=bool(v<lo[k2] or v>hi[k2]),nearest_value=float(rx[n,j])))
            print(json.dumps(dict(status='reference_checked' if brute else 'reference_compared',reference=key,rows=len(rx),patterns=len(at))),flush=True)
            del rx,rr;gc.collect()
        for i in range(len(ids)):
            rows={r['reference']:r for r in dist if r['query_index']==i}
            assert rows['full_FIT_same_class']['distance']<=rows['selected_FIT_same_class']['distance']+1e-6
        return dict(q=q,x=x,probabilities=p,ids=ids,support=support,probability_rows=prows,nearest_rows=dist,reference_inventory=refinfo,feature_profiles=profiles,nearest_features=nearest_feature_rows,brute_checks=checks)
    finally:feat.close()


def export_original(lock,ids):
    inv={r['file_id']:r for r in lock['files']};_,manifest=inputs()
    # The original audited root, not any cache, provides the string-valued examples.
    root=Path(read_json(ROOT/'results/multidevice_preparation_v1/implementation_lock.json')['data_root'])
    rows=[]
    for fid in sorted({r['file_id'] for r in ids if r['cohort']=='lost_attack'}):
        wanted={r['raw_row_id_0based']:r for r in ids if r['cohort']=='lost_attack' and r['file_id']==fid};record=inv[fid];path=root/record['source_file']
        with path.open(encoding='utf-8-sig',newline='') as stream:
            reader=csv.reader(stream);header=next(reader);assert header==lock['feature_names']
            for raw,values in enumerate(reader):
                if raw in wanted:rows.append(dict(wanted[raw],source_file=record['source_file'],**dict(zip(header,values))))
                if raw>=max(wanted):break
    assert len(rows)==6;return sorted(rows,key=lambda r:r['case_id'])


def run():
    lock=verify(deep=True)
    if (OUT/'analysis_complete.json').exists():raise FileExistsError('Completed diagnostic preserved')
    a=analyze(lock)
    np.savez_compressed(OUT/'queries.npz',**a['q'],x=a['x'],probabilities=a['probabilities'])
    for name in ('ids','support','probability_rows','nearest_rows','reference_inventory','feature_profiles','nearest_features'):save(name,a[name])
    original=export_original(lock,a['ids']);write_json(OUT/'lost6_original_CSV_values.json',original);write_csv(OUT/'lost6_original_CSV_values.csv',original)
    write_json(OUT/'analysis_complete.json',dict(status='computed',diagnostic_sha256=lock['sha256'],lost_attacks=6,controls=6,new_models=0,diagnostic_prediction_rows=12,new_thresholds=0))
    verify(deep=True);print(json.dumps(dict(status='computed',lost_attacks=6,controls=6)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args()
    prepare() if a.command=='prepare' else run()
