import argparse,json,shutil,csv,gc
from pathlib import Path
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from measurements_4_6_v1.run import verify_manifest
from multidevice_v1.data import identity_digest
from rf_inner_device_v4.data import Features
from rf_inner_device_v4.common import BASE,INPUTS,key
from rf_multical_v5.common import dataset_unchanged
from score_shift_v8.run import selected,paths,load,V6,V7
from .methods import cohort,feature_profiles,contrasts,masks,envelope,prefix,auc_greater

OUT=ROOT/'results/feature_diagnostics_v9';V8=ROOT/'results/score_shift_v8';V4=ROOT/'results/rf_inner_device_v4'
PROTOCOL=ROOT/'FEATURE_DIAGNOSTICS_V9_PROTOCOL_TH.md';JOB=dict(fold_id='fold_04',seed=44)
META=('fit_id','arm','family','calibration_device','evaluation_device')
COMPARISONS=[('FP','TN'),('TCP_FN','FP'),('UDP_FN','FP'),('TCP_FN','TN'),('UDP_FN','TN'),('TCP_all','FP'),('UDP_all','FP'),('TCP_all','TN'),('UDP_all','TN'),('new_FP','both_correct'),('new_FP','rescued_FP')]

def context():
    base=read_json(BASE/'implementation_lock.json');m=read_json(INPUTS/key(JOB)/'split_manifest.json')
    return base,m,read_json(BASE/'feature_schema.json')['feature_names']

def relevant_files():
    base,_,_=context();devices=set(d for r in selected() for d in r['fit_devices']+[r['calibration_device']])|{'Ennio_Doorbell'}
    return [r for r in base['inventory'] if (r['class_id']=='benign' and r['device_id'] in devices) or (r['device_id']=='Ennio_Doorbell' and r['class_id'] in ('gafgyt_tcp','gafgyt_udp'))]

def prepare():
    if OUT.exists():raise FileExistsError('Preserve prior diagnostics')
    parents=[V4/'REPORT_MANIFEST.json',V6/'REPORT_MANIFEST.json',V7/'REPORT_MANIFEST.json',V8/'REPORT_MANIFEST.json']
    for p in parents:verify_manifest(p);print('Verified prior manifest: '+str(p),flush=True)
    dataset_unchanged();base,m,names=context();assert len(names)==115
    files=relevant_files();assert len(files)==7
    cache=read_json(V4/'train_device_features/index.json');inputs={str(p):sha256(p) for p in parents}
    for r in files:
        assert m['devices'][r['device_id']]=='train'
        entry=next(q for q in cache if q['file_id']==r['file_id']);assert entry['source_sha256']==r['sha256']
        for name,h in entry['files'].items():
            p=Path(entry['folder'])/name;assert sha256(p)==h;inputs[str(p)]=h
    inputs.update(read_json(V8/'diagnostic_lock.json')['inputs'])
    for p in [BASE/'implementation_lock.json',BASE/'feature_schema.json',BASE/'rows'/JOB['fold_id']/'seed_44/row_manifest.npz',INPUTS/key(JOB)/'split_manifest.json',V4/'train_device_features/index.json',*(V6/'models'/fid/'fit_identity.json' for fid in ('fit_05','fit_08'))]:inputs[str(p)]=sha256(p)
    sources=[*sorted((ROOT/'feature_diagnostics_v9').glob('*.py')),*sorted((ROOT/'tests_feature_diagnostics_v9').glob('*.py')),PROTOCOL]
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(post_hoc_development=True,cases=16,fold='fold_04',seed=44,feature_count=115,feature_cache_files=7,
        bindings={str(p):sha256(p) for p in sources},inputs=inputs,source_files=files,comparisons=COMPARISONS,
        outer_test=False,new_fit=False,new_inference=False,dataset_modified=False)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'))
    for p,h in {**lock['bindings'],**lock['inputs']}.items():assert sha256(p)==h,p
    return lock

def actual_train(m,inventory):
    bysource={r['source_file']:r for r in inventory};parts={n:[] for n in ('classes','devices','file_id','row_index')}
    with np.load(BASE/'rows'/JOB['fold_id']/'seed_44/row_manifest.npz',allow_pickle=False) as rows:
        for e in sorted((e for e in m['entries'] if e['role']=='train' and e['use']=='rf_train'),key=lambda e:e['source_file']):
            idx=rows[e['rows_key']];n=len(idx);parts['row_index'].append(idx)
            parts['file_id'].append(np.full(n,bysource[e['source_file']]['file_id'],np.uint16));parts['classes'].append(np.full(n,CLASSES.index(e['class_id']),np.uint8));parts['devices'].append(np.full(n,sorted(m['devices']).index(e['device_id']),np.uint8))
    frame={k:np.concatenate(v) for k,v in parts.items()}
    expected=read_json(V6/'models/fit_08/fit_identity.json')['outer_identity_sha256'];assert identity_digest(frame)==expected
    return frame

class Access:
    def __init__(self):
        self.base,self.manifest,self.names=context();self.inventory={r['file_id']:r for r in self.base['inventory']};self.features=Features();self.used={}
    def get(self,frame):
        x=np.empty((len(frame['file_id']),115),np.float32);hashes=np.empty(len(x),dtype='V16')
        for fid in np.unique(frame['file_id']):
            fid=int(fid);sel=frame['file_id']==fid;r=self.inventory[fid];rows=frame['row_index'][sel]
            assert self.manifest['devices'][r['device_id']]=='train'
            a=self.features.arrays_for(self.manifest,r['source_file'],fid);at=np.searchsorted(a['rows'],rows)
            assert np.all(at<len(a['rows'])) and np.array_equal(a['rows'][at],rows)
            x[sel]=a['x'][at];hashes[sel]=a['hash32'][at]
            self.used.setdefault(fid,[]).append(np.unique(rows))
        return x,hashes
    def close(self):self.features.close()

def sub(frame,mask):return {k:v[mask] for k,v in frame.items()}

def references(access,train,r):
    refs=[];definitions=[];pooled=[]
    fitid=read_json(V6/'models'/r['fit_id']/'fit_identity.json');devs=sorted(access.manifest['devices']);sel=np.isin(train['devices'],[devs.index(d) for d in r['fit_devices']])
    assert identity_digest(sub(train,sel))==fitid['fit_identity_sha256']
    for d in r['fit_devices']:
        f=sub(train,(train['classes']==0)&(train['devices']==devs.index(d)));x,h=access.get(f);g=cohort(x,h);refs.append(g);pooled.append(g)
        definitions.append(dict(group='fit_benign:'+d,device=d,rows=len(x),identity_sha256=identity_digest(f),cohort=g))
    return refs,definitions

def analyze_all():
    lock=verify();access=Access();train=actual_train(access.manifest,list(access.inventory.values()));rs=selected();profile_rows=[];contrast_rows=[];cohort_rows=[];overlap_rows=[];type_rows=[];examples=[];reference_rows=[];fitrefs={};plot_profiles=[]
    try:
        for r in rs:
            meta={k:r[k] for k in META};fid=r['fit_id']
            if fid not in fitrefs:
                refs,definitions=references(access,train,r);env=envelope(refs);fitrefs[fid]=env
                for q in definitions:
                    for row in feature_profiles(q['cohort'],access.names):reference_rows.append(dict(fit_id=fid,group=q['group'],**row))
                    cohort_rows.append(dict(fit_id=fid,arm='reference',family='reference',calibration_device=r['calibration_device'],evaluation_device='Ennio_Doorbell',group=q['group'],rows=q['rows'],unique_patterns=q['cohort']['unique_patterns'],identity_sha256=q['identity_sha256'],small_group=q['rows']<20))
                cp,_=paths(r);c=load(cp);cf=sub(c,c['classes']==0);cx,ch=access.get(cf);cg=cohort(cx,ch)
                for row in feature_profiles(cg,access.names,env):reference_rows.append(dict(fit_id=fid,group='source_benign',**row))
            _,ep=paths(r);e=load(ep)
            baseline=next(q for q in rs if q['family']=='baseline' and q['fit_id']==fid and q['arm']==r['arm']);_,bp=paths(baseline);be=load(bp)
            for k in ('classes','devices','file_id','row_index','blocks','matched','common_unmatched'):np.testing.assert_array_equal(e[k],be[k])
            wanted=(e['classes']==0)|(e['common_unmatched']&np.isin(e['classes'],[4,5]));bscore=be['scores'][wanted];e=sub(e,wanted);x,h=access.get(e);ms=masks(e,r['threshold'],bscore,baseline['threshold']);groups={g:cohort(x[mask],h[mask]) for g,mask in ms.items()}
            assert len(x)==39289 and len(groups['TCP_all']['x'])==89 and len(groups['UDP_all']['x'])==100
            for group,g in groups.items():
                mask=ms[group];identity=identity_digest(sub(e,mask));cohort_rows.append(dict(meta,group=group,rows=g['rows'],unique_patterns=g['unique_patterns'],identity_sha256=identity,small_group=g['rows']<20))
                for row in feature_profiles(g,access.names,fitrefs[fid]):profile_rows.append(dict(meta,group=group,**row))
                if r['arm']=='multiclass':
                    for label in range(11):type_rows.append(dict(meta,group=group,argmax_class=CLASSES[label],rows=int(np.sum(e['closed_set'][mask]==label))))
                if group in ('FP','TN','TCP_FN','UDP_FN','new_FP','rescued_FP'):
                    ids=np.flatnonzero(mask);sgn=-1 if group in ('FP','new_FP') else 1;order=np.lexsort((e['row_index'][ids],e['file_id'][ids],sgn*e['scores'][ids]))[:5]
                    for pos in ids[order]:examples.append(dict(meta,group=group,file_id=int(e['file_id'][pos]),source_file=access.inventory[int(e['file_id'][pos])]['source_file'],row_index=int(e['row_index'][pos]),score=float(e['scores'][pos]),threshold=r['threshold'],features={n:float(v) for n,v in zip(access.names,x[pos])}))
            for a,b in COMPARISONS:
                for row in contrasts(groups[a],groups[b],access.names):contrast_rows.append(dict(meta,contrast=a+'_vs_'+b,**row))
            # Exact 115-feature equality with benign Ennio, including label-conflict candidates.
            for a in ('TCP_all','TCP_FN','UDP_all','UDP_FN'):
                for b in ('benign_all','FP','TN'):
                    matches=np.isin(groups[a]['hashes'],groups[b]['hashes']);overlap_rows.append(dict(meta,group=a,reference=b,rows=groups[a]['rows'],matching_rows=int(matches.sum()),unique_matching_patterns=len(np.unique(groups[a]['hashes'][matches]))))
            print(json.dumps(dict(status='features_analyzed',**meta,FP=groups['FP']['rows'],TN=groups['TN']['rows'],TCP_FN=groups['TCP_FN']['rows'],UDP_FN=groups['UDP_FN']['rows'])),flush=True)
            del groups,x,h,e,be;gc.collect()
        used=[]
        for fid,parts in access.used.items():
            rows=np.unique(np.concatenate(parts));sample=rows[np.unique(np.linspace(0,len(rows)-1,min(8,len(rows))).astype(int))]
            used.append(dict(file_id=fid,source_file=access.inventory[fid]['source_file'],selected_unique_rows=len(rows),raw_crosscheck_rows=sample.tolist()))
        write_json(OUT/'feature_access.json',used)
    finally:access.close()
    for name,rows in [('feature_profiles',profile_rows),('feature_contrasts',contrast_rows),('cohort_counts',cohort_rows),('reference_profiles',reference_rows),('within_Ennio_equality',overlap_rows),('RF11_argmax',type_rows)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    write_json(OUT/'row_examples.json',examples)
    ranked=[]
    for name in access.names:
        rr=[r for r in contrast_rows if r['feature']==name and r['contrast']=='FP_vs_TN' and r['family']=='baseline']
        ranked.append(dict(feature=name,prefix=prefix(name),mean_abs_delta=float(np.mean([abs(r['cliff_delta']) for r in rr])),mean_unique_abs_delta=float(np.mean([abs(r['unique_cliff_delta']) for r in rr]))))
    ranked.sort(key=lambda r:(-r['mean_abs_delta'],r['feature']));write_json(OUT/'baseline_feature_ranking.json',ranked);write_csv(OUT/'baseline_feature_ranking.csv',ranked)
    group_rows=[]
    for r in rs:
        meta={k:r[k] for k in META}
        for contrast in [a+'_vs_'+b for a,b in COMPARISONS]:
            rr=[q for q in contrast_rows if q['contrast']==contrast and all(q[k]==r[k] for k in META)]
            for pre in ('MI_dir','H','HH','HH_jit','HpHp'):
                rows=[q for q in rr if q['prefix']==pre];valid=[q for q in rows if q['cliff_delta'] is not None]
                group_rows.append(dict(meta,contrast=contrast,prefix=pre,feature_count=len(rows),A_rows=rows[0]['A_rows'],B_rows=rows[0]['B_rows'],small_group=rows[0]['small_group'],mean_abs_delta=float(np.mean([abs(q['cliff_delta']) for q in valid])) if valid else None,mean_unique_abs_delta=float(np.mean([abs(q['unique_cliff_delta']) for q in valid])) if valid else None))
    write_json(OUT/'prefix_contrasts.json',group_rows);write_csv(OUT/'prefix_contrasts.csv',group_rows)
    print(json.dumps(dict(status='analysis_complete',profile_rows=len(profile_rows),contrasts=len(contrast_rows),examples=len(examples))),flush=True)

def audit():
    lock=verify();from scipy.stats import ks_2samp
    from sklearn.metrics import roc_auc_score
    a=Access();rs=selected();counts=read_json(OUT/'cohort_counts.json');profiles=read_json(OUT/'feature_profiles.json');contrasts_saved=read_json(OUT/'feature_contrasts.json');overlap=read_json(OUT/'within_Ennio_equality.json');old=read_json(V8/'score_summary.json');oldc=read_json(V8/'common_TCP_UDP.json');auc_checks=ks_checks=quantile_checks=0
    try:
        train=actual_train(a.manifest,list(a.inventory.values()))
        for fid in ('fit_05','fit_08'):references(a,train,next(r for r in rs if r['fit_id']==fid))
        for r in rs:
            _,ep=paths(r);e=load(ep);b=next(q for q in rs if q['family']=='baseline' and q['fit_id']==r['fit_id'] and q['arm']==r['arm']);_,bp=paths(b);be=load(bp)
            sel=(e['classes']==0)|(e['common_unmatched']&np.isin(e['classes'],[4,5]));bs=be['scores'][sel];e=sub(e,sel);x,h=a.get(e);ms=masks(e,r['threshold'],bs,b['threshold'])
            record=lambda q:all(q[k]==r[k] for k in META)
            for g,mask in ms.items():
                row=next(q for q in counts if record(q) and q['group']==g);assert row['rows']==int(mask.sum()) and row['unique_patterns']==len(np.unique(h[mask])) and row['identity_sha256']==identity_digest(sub(e,mask))
                pr=[q for q in profiles if record(q) and q['group']==g];assert len(pr)==115
                for j in (0,14,29,64,79,114):
                    q=next(z for z in pr if z['feature']==a.names[j]);values=x[mask,j]
                    assert q['rows']==len(values)
                    if len(values):assert q['median']==float(np.quantile(values,.5)) and q['q99']==float(np.quantile(values,.99)) and q['zero_fraction']==float(np.mean(values==0));quantile_checks+=1
                    else:assert q['median'] is None
            sr=next(q for q in old if record(q));assert int(ms['FP'].sum())==sr['target_FP']
            for label,idx in [('TCP',4),('UDP',5)]:
                cr=next(q for q in oldc if record(q) and q['class_index']==idx);assert int(ms[label+'_FN'].sum())==cr['support']-cr['source_alerts']
            for ag,bg in COMPARISONS:
                rr=[q for q in contrasts_saved if record(q) and q['contrast']==ag+'_vs_'+bg]
                chosen=sorted((q for q in rr if q['cliff_delta'] is not None),key=lambda q:-abs(q['cliff_delta']))[:3]
                for q in chosen:
                    j=a.names.index(q['feature']);av=x[ms[ag],j];bv=x[ms[bg],j]
                    au=roc_auc_score(np.r_[np.ones(len(av)),np.zeros(len(bv))],np.r_[av,bv]);assert abs(2*au-1-q['cliff_delta'])<1e-12;auc_checks+=1
                    assert abs(ks_2samp(av,bv,method='asymp').statistic-q['KS'])<1e-12;ks_checks+=1
                    ia=np.unique(h[ms[ag]],return_index=True)[1];ib=np.unique(h[ms[bg]],return_index=True)[1];u=roc_auc_score(np.r_[np.ones(len(ia)),np.zeros(len(ib))],np.r_[av[ia],bv[ib]]);assert abs(2*u-1-q['unique_cliff_delta'])<1e-12
            for q in (z for z in overlap if record(z)):
                hit=np.isin(h[ms[q['group']]],h[ms[q['reference']]]);assert int(hit.sum())==q['matching_rows']
            del e,be,x,h;gc.collect()
        raw_checks=0
        for entry in read_json(OUT/'feature_access.json'):
            fid=entry['file_id'];rows=np.array(entry['raw_crosscheck_rows'],np.int64);frame=dict(file_id=np.full(len(rows),fid,np.uint16),row_index=rows);cx,ch=a.get(frame);r=a.inventory[fid];expected=dict(zip(rows,cx));seen=0
            with (Path(a.base['data_root'])/r['source_file']).open(encoding='utf-8-sig',newline='') as f:
                reader=csv.reader(f);assert next(reader)==a.names
                for i,row in enumerate(reader):
                    if i in expected:np.testing.assert_array_equal(np.array(row,dtype=np.float64).astype(np.float32),expected[i]);seen+=1;raw_checks+=1
                    if i>=rows[-1]:break
            assert seen==len(rows)
        for p in (V4/'REPORT_MANIFEST.json',V6/'REPORT_MANIFEST.json',V7/'REPORT_MANIFEST.json',V8/'REPORT_MANIFEST.json'):verify_manifest(p);print('Prior unchanged: '+str(p),flush=True)
        dataset_unchanged();verify()
    finally:a.close()
    result=dict(status='passed',cases=16,features=115,fit_identities_checked=2,cohort_counts_reproduced=True,source_raw_CSV_row_checks=raw_checks,selected_quantile_checks=quantile_checks,sklearn_AUC_checks=auc_checks,unique_AUC_checks=auc_checks,scipy_KS_checks=ks_checks,feature_cache_files_verified=7,prior_V4_V6_V7_V8_unchanged=True,supplied25_extracted89_unchanged=True,new_fit=False,new_inference=False,outer_test=False,topic_resolved=False,diagnostic_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');v=read_json(OUT/'visual_review.json');assert a['status']==v['status']=='passed' and v['figures_reviewed']==3
    for name,h in v['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'REPORT_MANIFEST.json').exists():raise FileExistsError('Preserve finalized report')
    write_json(OUT/'completion.json',dict(status='complete_verified_feature_diagnostics',diagnostic_sha256=lock['sha256'],cases=16,features=115,new_fit=False,new_inference=False,outer_test=False,topic_resolved=False))
    manifest=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file()},sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'feature_diagnostics_v9').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/feature_diagnostics_v9_checks').glob('*.log')) if p.name!='finalize.log'})
    manifest['sha256']=digest(manifest);write_json(OUT/'REPORT_MANIFEST.json',manifest);verify_manifest(OUT/'REPORT_MANIFEST.json');print(json.dumps(dict(status='complete_verified',sha256=manifest['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','analyze','audit','finalize'));args=p.parse_args();{'prepare':prepare,'analyze':analyze_all,'audit':audit,'finalize':finalize}[args.command]()
