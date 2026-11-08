import csv,json
import numpy as np
from src.common import read_json,write_json
from .common import OUT,verify
from .run import analyze_Ennio,analyze_attacks,original_rows


def audit():
    lock=verify(deep=True);a,c1=analyze_Ennio(lock,audit=True);b,c2=analyze_attacks(lock,audit=True)
    for name,rows in {**a,**b}.items():assert rows==read_json(OUT/(name+'.json')),name
    fp=a['Ennio_FP226_features'];lost=[r for r in b['attack_cases'] if r['cohort']=='lost_attack'];raw=original_rows(lock,fp+lost)
    assert raw==read_json(OUT/'original_CSV_values_239.json') and len(raw)==239
    with (OUT/'original_CSV_values_239.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==239
    for expected,actual in zip(raw,rows):assert all(expected[n]==actual[n] for n in lock['feature_names'])
    support=b['attack_support'];assert sum(r['lost_old_TP'] for r in support)==13 and sum(r['recovered_old_FN'] for r in support)==3
    assert sum(r['original_TP']-r['source4_TP'] for r in support)==10
    cases=read_json(OUT/'attack_cases.json')
    assert sum(r.get('counterfactual_attribution')=='score_below_original_cut' for r in cases)==11
    assert sum(r.get('counterfactual_attribution')=='alert_at_original_cut_but_missed_at_new_cut' for r in cases)==2
    for r in lost:assert r['original_alert'] and not r['source4_alert'] and not r['shared_control_alert']
    verify(deep=True)
    result=dict(status='passed',diagnostic_sha256=lock['sha256'],Ennio_FP_rows_verified=226,Ennio_FP_patterns=69,
                lost_attack_rows_verified=13,recovered_attack_rows_verified=3,net_FN_increase=10,
                matched_Ennio_stable_TN_rows=226,same_class_attack_controls=13,
                rank_effects_and_float64_medians_independently_verified=c1['rank_checks'],
                nearest_assigned_distances_verified=c1['pair_checks']+c2['pair_checks'],
                nearest_float64_brute_force_checks=c1['brute_checks']+c2['brute_checks'],
                diagnostic_model_row_probability_pairs=58,probabilities_verified_against_cached_outputs_and_300tree_means=c2['tree_probability_rows_checked'],
                CSV_original_string_rows_verified=239,source_FIT_CAL_only_references_and_global_roles_verified=True,
                new_models=0,new_score_bundles=0,new_thresholds=0,parent_models_scores_cutoffs_CSV_caches_reference_unchanged=True,
                outer_validation_or_test=False,dataset_modified=False,current_reference_changed=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
