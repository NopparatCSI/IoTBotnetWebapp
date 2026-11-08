import numpy as np
from src.experiments.rf_coverage_v15.sampling import replace_redundant_rows

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_scan')

def choose_rows(hashes,original_positions,file_id,cap=10000):
    """One file from fit3 only. No held data, scores, labels or metrics accepted."""
    if not isinstance(cap,int) or cap<1 or not isinstance(file_id,(int,np.integer)) or file_id<0:raise ValueError('Valid cap/file ID required')
    budget=min(cap,len(hashes))
    chosen,record=replace_redundant_rows(hashes,original_positions,[44,int(file_id),22],budget=budget)
    ordered=np.asarray(original_positions,dtype=np.int64).copy();slots={int(p):i for i,p in enumerate(original_positions)}
    for before,after in zip(record['removed_positions'],record['added_positions']):ordered[slots[int(before)]]=after
    np.testing.assert_array_equal(np.sort(ordered),np.sort(chosen))
    assert record['missing_patterns']==len(record['added_positions'])==len(record['removed_positions'])
    assert int(np.sum(ordered!=np.asarray(original_positions)))==record['missing_patterns']
    return ordered,dict(record,policy='minimum replacements to cover all masked85 patterns in own fit-source file',retained_original_slots_unchanged=True)

def readiness(rows):
    """Legacy support gates only; never relax a gate or alter sampling from held counts."""
    required=('gafgyt_tcp','gafgyt_udp','mirai_udpplain');views={}
    for space in ('raw','effective'):
        targets={}
        for cls in required:
            rr=[r for r in rows if r['space']==space and r['class_id']==cls];bydevice={r['device']:r['rows'] for r in rr}
            if len(bydevice)!=len(rr):raise ValueError('Each held device counted once per class/space')
            targets[cls]=dict(source_rows_no_rotation_repeat=sum(bydevice.values()),held_devices_support20=sum(n>=20 for n in bydevice.values()),device_rows=bydevice,passes=sum(n>=20 for n in bydevice.values())>=2)
        views[space]=dict(targets=targets,passes=all(r['passes'] for r in targets.values()))
    passed=all(v['passes'] for v in views.values())
    return dict(status='novelty_support_sufficient_for_later_protocol_review' if passed else 'insufficient_genuine_novelty_support',views=views,minimum_rows_per_device=20,minimum_devices_per_target=2,ready_for_novelty_validation=passed,fit_authorized=False,new_models=0,policy_changed_from_held_counts=False)
