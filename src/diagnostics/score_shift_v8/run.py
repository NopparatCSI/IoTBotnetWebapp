import argparse,shutil,json
from pathlib import Path
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from measurements_4_6_v1.run import verify_manifest
from rf_multical_v5.common import dataset_unchanged
from .methods import aligned,analyze,transitions,counts

OUT=ROOT/'results/score_shift_v8'; V7=ROOT/'results/rf_leaf_v7'; V6=ROOT/'results/rf_rotation_v6'
PROTOCOL=ROOT/'SCORE_SHIFT_V8_PROTOCOL_TH.md'
META=('fit_id','arm','family','calibration_device','evaluation_device')

def selected():
    return [r for r in read_json(V7/'route_metrics.json') if r['evaluation_device']=='Ennio_Doorbell' and r['calibration_device'] in ('Danmini_Doorbell','Ecobee_Thermostat')]

def paths(r):
    base=(V6 if r['family'] in ('baseline','weighted') else V7)/'scores'/r['fit_id']/f"{r['arm']}_{r['family']}"
    return base/r['calibration_device']/'scores.npz',base/r['evaluation_device']/'scores.npz'

def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing diagnostic outputs')
    sources=[*sorted((ROOT/'score_shift_v8').glob('*.py')),*sorted((ROOT/'tests_score_shift_v8').glob('*.py')),PROTOCOL]
    manifests=[V6/'REPORT_MANIFEST.json',V7/'REPORT_MANIFEST.json']
    for p in manifests:
        verify_manifest(p);print('Verified prior manifest: '+str(p),flush=True)
    dataset_unchanged(); print('Dataset supplied25/extracted89 verified',flush=True)
    rs=selected();assert len(rs)==16
    inputs={str(p):sha256(p) for r in rs for p in paths(r)}
    inputs[str(V7/'route_metrics.json')]=sha256(V7/'route_metrics.json')
    for p in manifests:inputs[str(p)]=sha256(p)
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(post_hoc_development=True,fold='fold_04',seed=44,cases=16,score_bundles=32,
        bindings={str(p):sha256(p) for p in sources},inputs=inputs,
        outer_test=False,new_fit=False,new_inference=False,deployable_selection=False)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'))
    for p,h in {**lock['bindings'],**lock['inputs']}.items():assert sha256(p)==h,p
    return lock

def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}

def analyze_all():
    verify();rs=selected();results=[];summary=[];classes=[];blocks=[];paired=[];examples=[];curves=[]
    for r in rs:
        meta={k:r[k] for k in META};c,e=map(load,paths(r));baseline=next(q for q in rs if q['family']=='baseline' and all(q[k]==r[k] for k in ('fit_id','arm','calibration_device','evaluation_device')))
        bc,be=map(load,paths(baseline));aligned(c,bc);aligned(e,be)
        assert not set(r['fit_devices'])&{r['calibration_device'],r['evaluation_device']}
        a=analyze(c,e,r['threshold']);assert a['target_source']['FP']==r['metrics']['overall']['FP'] and a['target_source']['FN']==r['metrics']['overall']['FN']
        results.append(dict(meta,**a))
        summary.append(dict(meta,source_cutoff=a['source_cutoff'],oracle_cutoff=a['target_benign_oracle_cutoff'],
            source_benign_rows=a['source_benign']['rows'],target_benign_rows=a['target_benign']['rows'],
            source_benign_median=a['source_benign']['quantiles']['0.5'],target_benign_median=a['target_benign']['quantiles']['0.5'],
            source_benign_q99=a['source_benign']['quantiles']['0.99'],target_benign_q99=a['target_benign']['quantiles']['0.99'],
            KS=a['benign_KS']['distance'],source_FPR=sum(b['FP'] for b in a['source_blocks'])/a['source_benign']['rows'],
            target_FPR=a['target_source']['FPR'],target_FP=a['target_source']['FP'],target_FN=a['target_source']['FN'],
            target_oracle_FPR=a['target_oracle']['FPR'],target_oracle_FP=a['target_oracle']['FP'],target_oracle_FN=a['target_oracle']['FN'],
            target_worst_block_FPR=max(b['FPR'] for b in a['target_blocks_source']),
            target_worst_block_oracle_FPR=max(b['FPR'] for b in a['target_blocks_oracle'])))
        for q in a['common_classes']:
            classes.append(dict(meta,**{k:v for k,v in q.items() if k!='distribution'},class_name=CLASSES[q['class_index']]))
        for group in ('source_blocks','target_blocks_source','target_blocks_oracle'):
            blocks.extend(dict(meta,group=group,**b) for b in a[group])
        normal=e['classes']==0;old=be['scores']>=baseline['threshold'];new=e['scores']>=r['threshold']
        groups=transitions(normal,old,new)
        fixed=counts(e['classes'],e['scores'],baseline['threshold'])
        for name,mask in groups.items():
            delta=e['scores'][mask]-be['scores'][mask]
            paired.append(dict(meta,group=name,rows=int(mask.sum()),baseline_cutoff=baseline['threshold'],candidate_cutoff=r['threshold'],
                mean_score_delta=float(delta.mean()) if len(delta) else None,score_increased=int(np.sum(delta>0)),score_decreased=int(np.sum(delta<0)),
                candidate_FPR_at_baseline_cutoff=fixed['FPR']))
            if r['family']!='baseline' and name in ('new_FP','rescued_FP'):
                indices=np.flatnonzero(mask);order=np.lexsort((e['row_index'][indices],e['file_id'][indices],-abs(delta)))[:10]
                for i in indices[order]:examples.append(dict(meta,group=name,file_id=int(e['file_id'][i]),row_index=int(e['row_index'][i]),valid_rank_block=int(e['blocks'][i]),baseline_score=float(be['scores'][i]),candidate_score=float(e['scores'][i]),baseline_cutoff=baseline['threshold'],candidate_cutoff=r['threshold']))
        for label,values in [('source benign',c['scores'][c['classes']==0]),('Ennio benign',e['scores'][normal]),('common TCP',e['scores'][e['common_unmatched']&(e['classes']==4)]),('common UDP',e['scores'][e['common_unmatched']&(e['classes']==5)])]:
            values=np.sort(values);axis=np.unique(values)
            if len(axis)>2500:axis=axis[np.unique(np.linspace(0,len(axis)-1,2500).astype(int))]
            curves.append(dict(meta,group=label,scores=axis.tolist(),CDF=(np.searchsorted(values,axis,side='right')/len(values)).tolist()))
        print(json.dumps(dict(status='analyzed',**meta)),flush=True)
    write_json(OUT/'case_diagnostics.json',results);write_json(OUT/'plot_curves.json',curves)
    for name,rows in [('score_summary',summary),('common_TCP_UDP',classes),('block_counts',blocks),('paired_FP',paired),('FP_examples',examples)]:
        write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    # Map file_id to an unchanged inventory record for auditable examples. Indices are zero-based source row positions.
    inv=read_json(ROOT/'results/multidevice_preparation_v1/implementation_lock.json')['inventory']
    write_json(OUT/'example_source_files.json',[q for q in inv if q['file_id'] in {e['file_id'] for e in examples}])

def audit():
    lock=verify();from sklearn.metrics import roc_auc_score
    from scipy.stats import ks_2samp
    data=read_json(OUT/'case_diagnostics.json');rs=selected();checks=0
    summary=read_json(OUT/'score_summary.json');class_rows=read_json(OUT/'common_TCP_UDP.json');pair_rows=read_json(OUT/'paired_FP.json')
    for a,r in zip(data,rs):
        c,e=map(load,paths(r));meta={k:r[k] for k in META};s=c['scores'][c['classes']==0];n=e['classes']==0;v=e['scores'][n]
        assert all(a[k]==r[k] for k in META)
        expected=[]
        for b in range(5):
            x=np.sort(s[c['blocks'][c['classes']==0]==b]);expected.append(float(np.nextafter(x[len(x)-int(np.floor(.01*len(x)+1e-12))-1],np.inf)))
        assert max(expected)==r['threshold']==a['source_cutoff']
        for group,values,bs,t in [('source_blocks',s,c['blocks'][c['classes']==0],r['threshold']),('target_blocks_source',v,e['blocks'][n],r['threshold']),('target_blocks_oracle',v,e['blocks'][n],a['target_benign_oracle_cutoff'])]:
            for row in a[group]:
                mask=bs==row['block'];fp=int(np.sum(values[mask]>=t));assert row['normal_rows']==int(mask.sum()) and row['FP']==fp and row['FPR']==fp/mask.sum()
                if group!='target_blocks_source':assert fp<=int(np.floor(.01*mask.sum()+1e-12))
                checks+=1
        assert abs(ks_2samp(s,v,method='asymp').statistic-a['benign_KS']['distance'])<1e-12
        for q in a['common_classes']:
            values=e['scores'][e['common_unmatched']&(e['classes']==q['class_index'])];assert len(values)==q['support']
            auc=roc_auc_score(np.r_[np.zeros(len(v)),np.ones(len(values))],np.r_[v,values]);assert abs(auc-q['AUC'])<1e-12
            assert q['source_alerts']==int(np.sum(values>=r['threshold'])) and q['oracle_alerts']==int(np.sum(values>=a['target_benign_oracle_cutoff']))
            cr=next(z for z in class_rows if all(z[k]==r[k] for k in META) and z['class_index']==q['class_index']);assert all(cr[k]==q[k] for k in q if k!='distribution')
        for name,t in [('target_source',r['threshold']),('target_oracle',a['target_benign_oracle_cutoff'])]:assert a[name]==counts(e['classes'],e['scores'],t)
        sr=next(z for z in summary if all(z[k]==r[k] for k in META));assert sr['target_FP']==a['target_source']['FP'] and sr['target_oracle_FN']==a['target_oracle']['FN']
        b=next(q for q in rs if q['family']=='baseline' and all(q[k]==r[k] for k in ('fit_id','arm','calibration_device','evaluation_device')));bc,be=map(load,paths(b));aligned(c,bc);aligned(e,be)
        groups=transitions(n,be['scores']>=b['threshold'],e['scores']>=r['threshold']);np.testing.assert_array_equal(sum(v.astype(int) for v in groups.values()),n.astype(int))
        for name,mask in groups.items():assert next(z for z in pair_rows if all(z[k]==r[k] for k in META) and z['group']==name)['rows']==int(mask.sum())
    for p in (V6/'REPORT_MANIFEST.json',V7/'REPORT_MANIFEST.json'):verify_manifest(p);print('Parent unchanged: '+str(p),flush=True)
    dataset_unchanged();verify()
    result=dict(status='passed',cases=16,score_bundles=32,block_recounts=checks,AUC_sklearn_checks=32,KS_scipy_checks=16,paired_cohort_identity_checks=32,
        source_cutoffs_reproduced=16,source_and_oracle_budget_blocks_passed=160,prior_results_models_unchanged=True,supplied25_extracted89_unchanged=True,
        outer_test=False,new_fit=False,new_inference=False,topic_resolved=False,diagnostic_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');v=read_json(OUT/'visual_review.json');assert a['status']==v['status']=='passed' and v['figures_reviewed']==3
    for p,h in v['figures'].items():assert sha256(OUT/p)==h
    if (OUT/'REPORT_MANIFEST.json').exists():raise FileExistsError('Preserve finalized diagnostics')
    write_json(OUT/'completion.json',dict(status='complete_verified_score_diagnostics',cases=16,topic_resolved=False,diagnostic_sha256=lock['sha256'],outer_test=False,new_fit=False,new_inference=False))
    m=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file()},sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'score_shift_v8').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/score_shift_v8_checks').glob('*.log')) if p.name!='finalize.log'})
    m['sha256']=digest(m);write_json(OUT/'REPORT_MANIFEST.json',m);verify_manifest(OUT/'REPORT_MANIFEST.json');print(json.dumps(dict(status='complete_verified',sha256=m['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','analyze','audit','finalize'));a=p.parse_args()
    {'prepare':prepare,'analyze':analyze_all,'audit':audit,'finalize':finalize}[a.command]()
