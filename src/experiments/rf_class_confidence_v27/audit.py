import json
import numpy as np
from src.common import read_json,write_json
from src.benchmark_protocol import sha256,verify_record
from src.experiments.rf_multisource_cal_v25.calibration import select
from .common import OUT,V25,V23,METHODS,META,verify,load_npz,check,original_path,derived_folder,dataset_unchanged
from .run import compute

def audit():
    lock=verify(deep=True);frozen=verify_record(read_json(OUT/'all_derived_scores_frozen.json'));assert frozen['before_thresholds'] and len(frozen['units'])==7
    g=load_npz(V23/'groups/groups.npz');rows=0
    for role,devices in [('CAL',lock['train_devices']),('EVAL',sorted(lock['source_sets']))]:
        for device in devices:
            folder=derived_folder(role,device);check(folder,lock);old=load_npz(original_path(role,device));a=load_npz(folder/'scores.npz')
            for k,v in old.items():np.testing.assert_array_equal(a[k],v)
            expected=dict(attack_sum=old['scores'],max_attack=old['candidate_score'],benign_margin=np.array([max(float(x)-(1-float(y)),0) for x,y in zip(old['candidate_score'],old['scores'])]),attack_confidence=np.multiply(old['candidate_score'],old['class_margin']))
            for m,v in expected.items():np.testing.assert_array_equal(a[m],v)
            assert np.all(g['role'][a['group_id']]==(1 if role=='CAL' else 2))
            if role=='CAL':assert np.all(a['classes']==0)
            rows+=len(a['classes'])
    cuts=read_json(OUT/'cutoffs.json');assert len(cuts)==8
    for route in lock['routes']:
        held=route['evaluation_device'];sources=sorted(set(lock['train_devices'])-{held});assert sources==lock['source_sets'][held] and len(sources)==4
        for method in METHODS:
            data={}
            for name in sources:
                a=load_npz(derived_folder('CAL',name)/'scores.npz');data[name]=dict(role='calibration',scores=a[method],blocks=a['blocks'],classes=a['classes'])
            expected=select(data,held,sources)['block_max'];expected.update(method=method,evaluation_device=held)
            assert expected==next(c for c in cuts if c['method']==method and c['evaluation_device']==held)
            assert expected['all_source_blocks_within_1pct'] and len(expected['blocks'])==20
    records,changes,decision,ci,draws=compute(lock)
    assert records==read_json(OUT/'route_metrics.json') and changes==read_json(OUT/'alert_transitions.json') and decision==read_json(OUT/'decision.json') and ci==read_json(OUT/'group_bootstrap_intervals.json')
    original=load_npz(OUT/'group_bootstrap_draws.npz')
    for k,v in draws.items():np.testing.assert_array_equal(v,original[k])
    for device in lock['source_sets']:
        own=[r for r in records if r['evaluation_device']==device];b=next(r for r in own if r['method']=='attack_sum')
        prior=next(r for r in read_json(V25/'route_metrics.json') if r['evaluation_device']==device and r['policy']=='block_max')
        assert b['metrics']==prior['metrics'] and b['threshold']==prior['threshold']
        for r in own:
            for w in ('row_weighted','pattern_weighted'):assert b['metrics'][w]['closed_types']==r['metrics'][w]['closed_types']
            t=[x for x in changes if x['device']==device and x['method']==r['method']]
            a=r['metrics']['row_weighted']['detection'];base=b['metrics']['row_weighted']['detection']
            assert a['FP']==base['FP']-t[0]['old_alerts_removed']+t[0]['new_alerts_added']
            assert a['FN']==base['FN']+sum(x['old_alerts_removed']-x['new_alerts_added'] for x in t[1:])
    assert sha256(lock['model']['model_path'])==lock['model']['model_sha256']
    verify(deep=True);dataset_unchanged()
    result=dict(status='passed',experiment_sha256=lock['sha256'],new_models=0,new_model_predictions=0,retained_model_unchanged=True,derived_score_bundles_verified=7,derived_rows_verified=rows,score_formulas_independently_verified=True,all_metadata_and_global_roles_verified=True,held_devices_excluded_from_CAL=True,CAL_cutoffs_reproduced=8,source_blocks_per_cutoff=20,baseline_V25_metrics_reproduced=True,closed_type_predictions_unchanged=True,all_alert_transitions_reproduced=True,metrics_decisions_bootstrap_reproduced=True,parent_models_scores_cache_dataset_reference_unchanged=True)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

if __name__=='__main__':audit()
