import json
import numpy as np
from src.common import read_json,write_json,CLASSES
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_pattern_v3.common import check
from .common import OUT,V27,V25,V23,METHODS,verify,load_npz,folder,prior_folder,dataset_unchanged
from .run import compute


def audit():
    lock=verify(deep=True);frozen=verify_record(read_json(OUT/'all_derived_scores_frozen.json'));assert frozen['before_thresholds'] and len(frozen['units'])==7;groups=load_npz(V23/'groups/groups.npz');total=0
    for role,devices in [('CAL',lock['train_devices']),('EVAL',sorted(lock['source_sets']))]:
        for device in devices:
            f=folder(role,device);check(f,lock);old=load_npz(prior_folder(role,device)/'scores.npz');a=load_npz(f/'scores.npz')
            for k,v in old.items():np.testing.assert_array_equal(a[k],v)
            expected=np.array([float(top)-(1-float(s)) for top,s in zip(old['candidate_score'],old['attack_sum'])]);np.testing.assert_array_equal(expected,a['signed_margin']);np.testing.assert_array_equal(np.maximum(expected,0),old['benign_margin'])
            assert np.all(groups['role'][a['group_id']]==(1 if role=='CAL' else 2));total+=len(expected)
            if role=='CAL':assert np.all(a['classes']==0)
    cuts=read_json(OUT/'cutoffs.json');assert len(cuts)==4
    for c in cuts:
        held=c['evaluation_device'];names=sorted(set(lock['train_devices'])-{held});assert names==c['source_devices']==lock['source_sets'][held] and len(names)==4
        limits=[]
        for name in names:
            a=load_npz(folder('CAL',name)/'scores.npz')
            for block in range(5):
                v=a[c['method']][a['blocks']==block];n=len(v);budget=int(np.floor(.01*n+1e-12));assert n>=1000
                boundary=float(sorted(v.tolist())[n-budget-1]);limits.append(float(np.nextafter(boundary,np.inf)))
                fp=int(sum(float(x)>=c['threshold'] for x in v));assert fp<=budget
                r=next(r for r in c['blocks'] if r['device']==name and r['block']==block);assert r['rows']==n and r['FP']==fp and r['FP_budget']==budget
        assert c['threshold']==max(limits)
    records,changes,decision,ci,draws=compute(lock)
    for name,actual in [('route_metrics.json',records),('alert_transitions.json',changes),('decision.json',decision),('group_bootstrap_intervals.json',ci)]:assert read_json(OUT/name)==actual,name
    stored=load_npz(OUT/'group_bootstrap_draws.npz')
    for k,v in draws.items():np.testing.assert_array_equal(v,stored[k])
    for r in records:
        a=load_npz(folder('EVAL',r['evaluation_device'])/'scores.npz');alert=a[r['method']]>=r['threshold'];normal=a['classes']==0
        for weighting,at in [('row_weighted',np.arange(len(normal))),('pattern_weighted',np.unique(a['group_id'],return_index=True)[1])]:
            m=r['metrics'][weighting]['detection'];yy=normal[at];pp=alert[at];assert m['FP']==int(np.sum(yy&pp)) and m['FN']==int(np.sum(~yy&~pp))
            for i,cls in enumerate(CLASSES):
                sel=a['classes'][at]==i;d=m['per_class'][cls];assert d['support']==int(sel.sum()) and d['alerts']==int(np.sum(sel&pp))
        if r['method']=='attack_sum':
            prev=next(x for x in read_json(V25/'route_metrics.json') if x['policy']=='block_max' and x['evaluation_device']==r['evaluation_device']);assert r['threshold']==prev['threshold'] and r['metrics']==prev['metrics']
        for b in r['metrics']['normal_blocks']:
            sel=normal&(a['blocks']==b['block']);assert b['FP']==int(np.sum(sel&alert)) and b['normal_rows']==int(sel.sum())
    for c in read_json(OUT/'previous_six_lost_cases.json'):
        a=load_npz(folder('EVAL',c['device'])/'scores.npz');i=int(np.flatnonzero((a['file_id']==c['file_id'])&(a['row_index']==c['raw_row_id_0based']))[0]);assert c['signed_score']==float(a['signed_margin'][i]) and c['signed_alert']==bool(a['signed_margin'][i]>=c['signed_cutoff'])
    verify(deep=True);dataset_unchanged()
    result=dict(status='passed',experiment_sha256=lock['sha256'],new_models=0,new_model_predictions=0,derived_bundles_verified=7,derived_rows_verified=total,signed_formula_independently_reproduced=True,clipped_margin_V27_reproduced=True,metadata_and_global_roles_verified=True,cutoffs_independent_order_statistics_verified=4,CAL_blocks_per_cutoff=20,negative_cutoffs_supported=True,held_devices_excluded_from_CAL=True,baseline_V25_reproduced=True,all_metrics_transitions_decision_bootstrap_reproduced=True,independent_confusion_and_class_counts_verified=True,previous_six_lost_cases_verified=True,parent_models_scores_caches_dataset_reference_unchanged=True)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
