import csv,json
import numpy as np
from scipy.stats import mannwhitneyu
from src.common import read_json,write_json
from src.benchmark_protocol import sha256
from src.diagnostics.feature_coverage_v20.methods import percentile_basis,percentile_transform,nearest,envelope,outside
from .common import OUT,V23,verify,load_npz,check,dataset_unchanged
from .run import build_frames,subset,summary_rows
from .methods import unique_positions,quantiles,matched_tn,row_runs

def audit():
    lock=verify(deep=True);check(OUT/'cohorts',lock)
    ev,groups,calparts,refs=build_frames(lock);g=load_npz(V23/'groups/groups.npz')
    saved=load_npz(OUT/'cohorts/samsung_benign.npz')
    for k,v in ev.items():
        if k!='x':np.testing.assert_array_equal(saved[k],v)
    for k,v in groups.items():np.testing.assert_array_equal(saved['mask_'+k],v)
    assert groups['FP'].sum()==397 and groups['TN_all'].sum()==20400 and groups['resolved_FP'].sum()==322
    assert not np.any(groups['FP']&groups['TN_all']) and np.all(groups['FP']|groups['TN_all'])
    assert np.all(groups['FP_closed_benign']|groups['FP_closed_attack']==groups['FP'])
    assert groups['FP_closed_benign'].sum()==322 and groups['FP_closed_attack'].sum()==75
    assert len(np.unique(ev['group_id'][groups['FP']]))==227
    for b in range(5):assert np.sum(groups['TN_block_matched']&(ev['blocks']==b))==np.sum(groups['FP']&(ev['blocks']==b))
    cohorts,summaries,types=summary_rows(lock,ev,groups,calparts,refs)
    assert summaries==read_json(OUT/'cohort_summary.json') and types==read_json(OUT/'class_outputs.json')
    fp=subset(ev,groups['FP']);rawcsv=list(csv.DictReader((OUT/'FP397_features.csv').open(encoding='utf-8-sig')))
    assert len(rawcsv)==397
    for i,r in enumerate(rawcsv):
        assert int(r['raw_row_id_0based'])==fp['row_index'][i] and int(r['CSV_line_1based'])==fp['row_index'][i]+2 and int(r['global_group_id'])==fp['group_id'][i]
        np.testing.assert_array_equal([float(r[n]) for n in lock['feature_schema']],fp['x'][i].astype(float))
        assert float(r['attack_score'])==fp['scores'][i] and float(r['threshold'])==lock['threshold']
    assert read_json(OUT/'FP_raw_consecutive_runs.json')==row_runs(fp['row_index'])
    for r in read_json(OUT/'FP_patterns.json'):
        s=fp['group_id']==r['group_id'];assert r['rows']==int(s.sum()) and r['raw_row_ids']==fp['row_index'][s].tolist() and r['hash85']==g['hashes'][r['group_id']].tobytes().hex()
    active=np.array([i for i in range(115) if i not in lock['mask_indices']]);basis=percentile_basis(refs['selected_FIT_benign']['x'],active)
    for r in read_json(OUT/'feature_profiles.json'):
        left,right=r['comparison'].split('_vs_');a=cohorts[left];b=cohorts[right]
        if r['weighting']=='patterns':a=subset(a,unique_positions(a['group_id']));b=subset(b,unique_positions(b['group_id']))
        j=r['feature_index'];aa=a['x'][:,j];bb=b['x'][:,j];auc=mannwhitneyu(aa,bb,method='asymptotic').statistic/(len(aa)*len(bb))
        assert abs((2*auc-1)-r['signed_rank_biserial'])<1e-12
        assert float(np.median(aa))==r['group_median'] and float(np.median(bb))==r['control_median']
        assert len(aa)==r['group_rows'] and len(bb)==r['control_rows'] and j in active
    for r in read_json(OUT/'envelope_summary.json'):
        f=cohorts[r['cohort']];at=np.arange(len(f['classes'])) if r['weighting']=='rows' else unique_positions(f['group_id']);o=outside(f['x'],active,envelope(refs[r['reference']]['x'],active))
        assert r['outside_minmax_rows']==int(np.sum(o['minmax'][at]>0)) and r['outside_q01_q99_rows']==int(np.sum(o['q01_q99'][at]>0))
    a=load_npz(OUT/'nearest_arrays.npz');qpos=np.flatnonzero(groups['FP']|groups['TN_block_matched']|groups['resolved_FP']);uq,first,inverse=np.unique(ev['group_id'][qpos],return_index=True,return_inverse=True)
    for actual,expected in [(a['query_positions'],qpos),(a['query_groups'],uq),(a['unique_first'],first),(a['inverse'],inverse)]:np.testing.assert_array_equal(actual,expected)
    q=percentile_transform(ev['x'][qpos[first]],active,basis);nearest_checks=0
    for label,ref in refs.items():
        at=unique_positions(ref['group_id']);r=percentile_transform(ref['x'][at],active,basis);ii,dd=nearest(q,r)
        np.testing.assert_array_equal(at[ii],a[label+'__index']);np.testing.assert_allclose(dd,a[label+'__distance'],rtol=1e-7,atol=1e-7)
        for k in np.unique(np.linspace(0,len(q)-1,min(8,len(q)),dtype=int)):
            brute=np.sqrt(np.sum((r.astype(float)-q[k])**2,axis=1)/85.)
            assert abs(float(brute.min())-float(dd[k]))<1e-6
        nearest_checks+=len(q)
        print(json.dumps(dict(status='nearest_reproduced',reference=label,groups=len(q))),flush=True)
    assert np.all(a['full_FIT_benign__distance']<=a['selected_FIT_benign__distance']+1e-7)
    for r in read_json(OUT/'nearest_rows.json'):
        p=r['query_position'];k=int(np.searchsorted(uq,ev['group_id'][p]));label=r['reference'];n=int(a[label+'__index'][k]);f=refs[label]
        assert r['query_group_id']==int(ev['group_id'][p]) and r['nearest_group_id']==int(f['group_id'][n]) and r['nearest_file_id']==int(f['file_id'][n]) and r['nearest_raw_row_id']==int(f['row_index'][n]) and r['distance']==float(a[label+'__distance'][k])
    verify(deep=True);dataset_unchanged()
    result=dict(status='passed',diagnostic_sha256=lock['sha256'],FP397_raw_feature_export_verified=True,FP_groups=227,FP_closed_benign=322,FP_closed_attack=75,all_cohort_masks_summaries_and_class_outputs_reproduced=True,matched_TN_blocks_verified=True,profiles_independent_rank_biserial_and_medians_verified=True,envelopes_verified=True,nearest_unique_queries_reproduced=nearest_checks,nearest_brute_force_checks_per_reference=8,reference_sets=5,parent_models_scores_caches_and_reference_unchanged=True,new_models=0,new_predictions=0,new_threshold=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

if __name__=='__main__':audit()
