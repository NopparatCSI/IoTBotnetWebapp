import argparse,json,shutil
from pathlib import Path
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from measurements_4_6_v1.run import verify_manifest
from rf_multical_v5.common import dataset_unchanged
from rf_group_mask_v10.common import OUT as V10,PARENT as V6,verify as verify10
from score_shift_v8.methods import aligned
from .methods import analyze,POLICIES,TARGETS,budget_floor

OUT=ROOT/'results/rf11_transfer_v11';PROTOCOL=ROOT/'RF11_TRANSFER_V11_PROTOCOL_TH.md'
META=('fit_id','family','calibration_device','evaluation_device')
FOCUS=(('Danmini_Doorbell','Samsung_SNH_1011_N_Webcam'),('Danmini_Doorbell','SimpleHome_XCS7_1003_WHT_Security_Camera'),('SimpleHome_XCS7_1003_WHT_Security_Camera','Danmini_Doorbell'),('SimpleHome_XCS7_1003_WHT_Security_Camera','Ecobee_Thermostat'))

def selected():return [r for r in read_json(V10/'route_metrics.json') if r['arm']=='multiclass']
def paths(r):
    root=(V10 if r['family']=='mask_mih' else V6)/'scores'/r['fit_id']/f"multiclass_{r['family']}"
    return root/r['calibration_device']/'scores.npz',root/r['evaluation_device']/'scores.npz'
def load(p):
    with np.load(p,allow_pickle=False) as a:return {k:a[k] for k in a.files}
def counterpart(rs,r,family):return next(q for q in rs if q['family']==family and all(q[k]==r[k] for k in ('fit_id','calibration_device','evaluation_device')))

def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing diagnostics')
    verify10()
    for p in (V10/'REPORT_MANIFEST.json',V6/'REPORT_MANIFEST.json'):verify_manifest(p);print('Verified prior manifest: '+str(p),flush=True)
    dataset_unchanged();rs=selected();assert len(rs)==40
    sources=[*sorted((ROOT/'rf11_transfer_v11').glob('*.py')),*sorted((ROOT/'tests_rf11_transfer_v11').glob('*.py')),PROTOCOL]
    inputs={str(p):sha256(p) for r in rs for p in paths(r)};assert len(inputs)==40
    for p in (V10/'route_metrics.json',V10/'REPORT_MANIFEST.json',V6/'REPORT_MANIFEST.json'):inputs[str(p)]=sha256(p)
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(fold='fold_04',seed=44,arm='multiclass',cases=40,unique_score_bundles=40,focus=list(FOCUS),bindings={str(p):sha256(p) for p in sources},inputs=inputs,
        post_hoc_development=True,new_fit=False,new_inference=False,outer_test=False,deployable_threshold_selected=False)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));verify10()
    for p,h in {**lock['bindings'],**lock['inputs']}.items():assert sha256(p)==h,p
    return lock

def analyze_all():
    verify();rs=selected();cases=[];summary=[];counts=[];classes=[];rank=[];constraints=[];curves=[]
    for r in rs:
        meta={k:r[k] for k in META};c,e=map(load,paths(r));b=counterpart(rs,r,'baseline');bc,be=map(load,paths(b));candidate=counterpart(rs,r,'mask_mih');_,ep=paths(candidate);projected=load(ep)
        aligned(c,bc);aligned(e,be);aligned(e,projected);effective=projected['effective_common_unmatched']
        a=analyze(c,e,effective,r['threshold'],b['metrics']);a.update(meta);cases.append(a)
        summary.append(dict(meta,focus=(r['calibration_device'],r['evaluation_device']) in FOCUS,source_threshold=a['source_threshold'],target_1pct_threshold=a['target_1pct_threshold'],target_gate_floor=a['target_gate_floor'],joint_floor=a['joint_floor'],recall_ceiling=a['recall_ceiling'],target_only_feasible=a['target_only_count_constraints_feasible'],joint_feasible=a['source_and_target_count_constraints_feasible'],KS=a['benign_KS']['distance']))
        for p in a['policies']:
            pmeta=dict(meta,policy=p['policy'],threshold=p['threshold'])
            for group in ('source_blocks','target_blocks'):counts.extend(dict(pmeta,group=group,**z) for z in p[group])
            for group,m in p['metrics'].items():
                for cls,v in m['per_class'].items():classes.append(dict(pmeta,subgroup=group,class_id=cls,support=v['support'],alerts=v['alerts'],recall=v['alert_rate']))
            if p['policy']=='source':assert p['metrics']['overall']['FP']==r['metrics']['overall']['FP'] and p['metrics']['overall']['FN']==r['metrics']['overall']['FN']
        for q in a['ranking']:rank.append(dict(meta,**q))
        for q in a['constraints']:constraints.append(dict(meta,**q))
        # Plot quantile axis only; all diagnostic counts use exact unsampled scores.
        for label,v in [('source benign',c['scores'][c['classes']==0]),('target benign',e['scores'][e['classes']==0]),('common TCP',e['scores'][e['common_unmatched']&(e['classes']==4)]),('common UDP',e['scores'][e['common_unmatched']&(e['classes']==5)])]:
            v=np.sort(v);axis=np.unique(v)
            if len(axis)>2200:axis=axis[np.unique(np.linspace(0,len(axis)-1,2200).astype(int))]
            curves.append(dict(meta,group=label,scores=axis.tolist(),CDF=(np.searchsorted(v,axis,'right')/len(v)).tolist()))
        print(json.dumps(dict(status='diagnosed',**meta,joint_feasible=a['source_and_target_count_constraints_feasible'])),flush=True)
    write_json(OUT/'case_diagnostics.json',cases);write_json(OUT/'plot_curves.json',curves)
    for name,rows in [('threshold_bounds',summary),('block_counts',counts),('class_metrics',classes),('ranking_metrics',rank),('recall_constraints',constraints)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)

def audit():
    lock=verify();from sklearn.metrics import roc_auc_score
    from scipy.stats import ks_2samp
    rs=selected();cases=read_json(OUT/'case_diagnostics.json');bs=read_json(OUT/'threshold_bounds.json');savedc=read_json(OUT/'class_metrics.json');ranking=read_json(OUT/'ranking_metrics.json');cal_checks=metric_checks=auc_checks=bound_checks=0
    cindex={tuple(z[k] for k in META)+(z['policy'],z['subgroup'],z['class_id']):z for z in savedc}
    rindex={tuple(z[k] for k in META)+(z['subgroup'],z['class_id']):z for z in ranking}
    for a,r in zip(cases,rs):
        assert all(a[k]==r[k] for k in META);c,e=map(load,paths(r));_,ep=paths(counterpart(rs,r,'mask_mih'));effective=load(ep)['effective_common_unmatched'];_,bp=paths(counterpart(rs,r,'baseline'));be=load(bp);aligned(e,be)
        cs=c['scores'][c['classes']==0];cb=c['blocks'][c['classes']==0];ts=e['scores'][e['classes']==0];tb=e['blocks'][e['classes']==0]
        source_floors=[]
        for block in range(5):
            v=np.sort(cs[cb==block]);n=len(v);source_floors.append(float(np.nextafter(v[n-int(np.floor(.01*n+1e-12))-1],np.inf)));assert np.sum(v>=r['threshold'])<=int(np.floor(.01*n+1e-12));cal_checks+=1
        assert max(source_floors)==a['source_threshold']==r['threshold']
        assert abs(ks_2samp(cs,ts,method='asymp').statistic-a['benign_KS']['distance'])<1e-12
        # Independent minimality: each predecessor violates at least one budget.
        target_ok=lambda t:np.sum(ts>=t)<=int(np.floor(.012*len(ts)+1e-12)) and all(np.sum(ts[tb==i]>=t)<=int(np.floor(.02*np.sum(tb==i)+1e-12)) for i in range(5))
        source_ok=lambda t:all(np.sum(cs[cb==i]>=t)<=int(np.floor(.01*np.sum(cb==i)+1e-12)) for i in range(5))
        assert target_ok(a['target_gate_floor']) and not target_ok(np.nextafter(a['target_gate_floor'],-np.inf));assert source_ok(a['source_threshold']) and not source_ok(np.nextafter(a['source_threshold'],-np.inf));assert source_ok(a['joint_floor']) and target_ok(a['joint_floor']);bound_checks+=3
        masks={'overall':np.ones(len(e['scores']),bool),'unmatched':~e['matched'],'common_unmatched':e['common_unmatched'],'effective_common_unmatched':effective}
        ceiling_ok=lambda t:all(int(np.sum(e['scores'][masks[q['subgroup']]&(e['classes']==CLASSES.index(q['class_id']))]>=t))>=q['minimum_alerts'] for q in a['constraints'])
        assert ceiling_ok(a['recall_ceiling']) and not ceiling_ok(np.nextafter(a['recall_ceiling'],np.inf));bound_checks+=1
        assert (a['target_gate_floor']<=a['recall_ceiling'])==a['target_only_count_constraints_feasible']==ceiling_ok(a['target_gate_floor'])
        assert (a['joint_floor']<=a['recall_ceiling'])==a['source_and_target_count_constraints_feasible']==ceiling_ok(a['joint_floor']);bound_checks+=2
        baseline=counterpart(rs,r,'baseline')['metrics']
        for q in a['constraints']:
            sel=masks[q['subgroup']]&(e['classes']==CLASSES.index(q['class_id']));n=int(sel.sum());b=baseline[q['subgroup']]['per_class'][q['class_id']]
            assert n==q['support']==b['support'] and q['minimum_alerts']==max(0,b['alerts']-int(np.floor(.01*n+1e-12)))
            if q['ceiling'] is not None:assert int(np.sum(e['scores'][sel]>=q['ceiling']))>=q['minimum_alerts'] and int(np.sum(e['scores'][sel]>=np.nextafter(q['ceiling'],np.inf)))<q['minimum_alerts']
        flat=next(q for q in bs if all(q[k]==r[k] for k in META));assert flat['joint_feasible']==a['source_and_target_count_constraints_feasible'] and flat['target_only_feasible']==a['target_only_count_constraints_feasible']
        for p in a['policies']:
            pred=e['scores']>=p['threshold']
            for group,mask in masks.items():
                for idx,cls in enumerate(CLASSES):
                    sel=mask&(e['classes']==idx);m=p['metrics'][group]['per_class'][cls];assert int(sel.sum())==m['support'] and int(np.sum(sel&pred))==m['alerts'];metric_checks+=1
                    flat=cindex[tuple(r[k] for k in META)+(p['policy'],group,cls)];assert flat['support']==m['support'] and flat['alerts']==m['alerts'] and flat['recall']==m['alert_rate']
            if p['policy']=='source':assert p['metrics']['overall']['FP']==r['metrics']['overall']['FP'] and p['metrics']['overall']['FN']==r['metrics']['overall']['FN']
            for group,v,blocks in [('source_blocks',cs,cb),('target_blocks',ts,tb)]:
                for row in p[group]:assert row['FP']==int(np.sum(v[blocks==row['block']]>=p['threshold'])) and row['normal_rows']==int(np.sum(blocks==row['block']))
        for q in a['ranking']:
            pos=masks[q['subgroup']]&(e['classes']==CLASSES.index(q['class_id']));normal=e['classes']==0;assert int(pos.sum())==q['support']
            if q['support']:
                actual=roc_auc_score(np.r_[np.zeros(normal.sum()),np.ones(pos.sum())],np.r_[e['scores'][normal],e['scores'][pos]]);assert abs(actual-q['AUC'])<1e-12;auc_checks+=1
            else:assert q['AUC'] is None
            flat=rindex[tuple(r[k] for k in META)+(q['subgroup'],q['class_id'])];assert flat['support']==q['support'] and flat['AUC']==q['AUC']
    for parent in (V10/'REPORT_MANIFEST.json',V6/'REPORT_MANIFEST.json'):verify_manifest(parent)
    dataset_unchanged();verify();result=dict(status='passed',cases=40,unique_score_bundles=40,source_budget_blocks=cal_checks,independent_class_counts=metric_checks,AUC_sklearn_checks=auc_checks,KS_scipy_checks=40,boundary_and_feasibility_checks=bound_checks,source_cutoffs_reproduced=40,parent_results_models_unchanged=True,supplied25_extracted89_unchanged=True,new_fit=False,new_inference=False,outer_test=False,deployable_threshold_selected=False,topic_resolved=False,diagnostic_sha256=lock['sha256']);write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');v=read_json(OUT/'visual_review.json');assert a['status']==v['status']=='passed' and v['figures_reviewed']==3
    for name,h in v['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'REPORT_MANIFEST.json').exists():raise FileExistsError('Preserve finalized report')
    write_json(OUT/'completion.json',dict(status='complete_verified_RF11_transfer_diagnostics',cases=40,diagnostic_sha256=lock['sha256'],new_fit=False,new_inference=False,outer_test=False,topic_resolved=False,deployable_threshold_selected=False))
    m=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file()},sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'rf11_transfer_v11').glob('*.py'))},checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/rf11_transfer_v11_checks').glob('*.log')) if p.name!='finalize.log'});m['sha256']=digest(m);write_json(OUT/'REPORT_MANIFEST.json',m);verify_manifest(OUT/'REPORT_MANIFEST.json');print(json.dumps(dict(status='complete_verified',sha256=m['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','analyze','audit','finalize'));args=p.parse_args();{'prepare':prepare,'analyze':analyze_all,'audit':audit,'finalize':finalize}[args.command]()
