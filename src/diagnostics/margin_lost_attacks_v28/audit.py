import csv, json
import numpy as np
from src.common import read_json, write_json, CLASSES
from .common import OUT,V27,V23,verify,verify_manifest,dataset_unchanged,load_npz
from .run import analyze, export_original


def audit():
    lock=verify(deep=True);verify_manifest(V27/'REPORT_MANIFEST.json')
    a=analyze(lock,brute=True);saved=load_npz(OUT/'queries.npz')
    for k,v in a['q'].items():np.testing.assert_array_equal(saved[k],v)
    np.testing.assert_array_equal(saved['x'],a['x']);np.testing.assert_allclose(saved['probabilities'],a['probabilities'],rtol=0,atol=2e-15)
    for name in ('ids','support','probability_rows','nearest_rows','reference_inventory','feature_profiles','nearest_features'):
        assert read_json(OUT/(name+'.json'))==a[name],name
    original=export_original(lock,a['ids']);assert read_json(OUT/'lost6_original_CSV_values.json')==original
    with (OUT/'lost6_original_CSV_values.csv').open(encoding='utf-8-sig',newline='') as stream:csvrows=list(csv.DictReader(stream))
    assert len(csvrows)==6
    for row in original:
        i=next(i for i,r in enumerate(a['ids']) if r['case_id']==row['case_id'] and r['cohort']=='lost_attack')
        np.testing.assert_array_equal(np.array([row[n] for n in lock['feature_names']],dtype=np.float32),a['x'][i])
        c=next(r for r in csvrows if r['case_id']==row['case_id'])
        assert all(c[n]==row[n] for n in lock['feature_names'])
    # Verify the set of lost rows against independently recorded V27 transition rows.
    old={(r['device'],r['file_id'],r['raw_row_id_0based']) for r in read_json(V27/'alert_change_rows.json') if r['method']=='benign_margin' and r['change']=='attack_lost_TP'}
    new={(r['device'],r['file_id'],r['raw_row_id_0based']) for r in a['ids'] if r['cohort']=='lost_attack'}
    assert old==new and len(old)==6
    p=a['probabilities'];attack=p[:,1:]
    for i,r in enumerate(a['ids']):
        before=1-p[i,0]>=r['old_cutoff'];after=max(float(attack[i].max()-(1-a['q']['attack_sum'][i])),0.)>=r['margin_cutoff']
        assert before and after==(r['cohort']=='retained_TP_control')
        if r['cohort']=='lost_attack':assert p[i,0]>attack[i].max() and p[i,0]-attack[i].max()>1e-3
    assert len({r['group_id'] for r in a['ids'] if r['cohort']=='lost_attack'})==6
    # Source data and all protected parent/cache/model bytes must remain unchanged.
    verify(deep=True);dataset_unchanged();verify_manifest(V27/'REPORT_MANIFEST.json')
    result=dict(status='passed',diagnostic_sha256=lock['sha256'],lost_rows_verified=6,lost_unique_patterns=6,controls_verified=6,
                full_probability_rows_reproduced=12,individual_tree_probability_mean_verified=True,
                nearest_float64_brute_force_checks=a['brute_checks'],all85feature_hashes_and_global_roles_verified=True,
                original_six_CSV_strings_and_float32_features_verified=True,reference_and_query_group_disjoint=True,
                parent_scores_cutoffs_models_caches_and_dataset_unchanged=True,new_models=0,new_thresholds=0,
                current_reference_changed=False,outer_validation_or_test=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
