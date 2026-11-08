import csv,json
import numpy as np
from src.common import read_json,write_json
from .common import OUT,V30,verify,verify_manifest,dataset_unchanged,load_npz
from .run import analyze_fold,original_rows
from .methods import locate


def audit():
    lock=verify(deep=True);verify_manifest(V30/'REPORT_MANIFEST.json');profile_checks=brute_checks=pair_checks=matched_rows=0;examples=[]
    for spec in lock['folds']:
        a=analyze_fold(lock,spec,audit=True);dst=OUT/'folds'/spec['fold_id']
        for name,rows in a['tables'].items():assert read_json(dst/(name+'.json'))==rows,(spec['fold_id'],name)
        assert read_json(dst/'identities.json')==a['identities']
        for name,actual in [('held_normal_and_lostACK.npz',a['frame']),('nearest_arrays.npz',a['arrays'])]:
            saved=load_npz(dst/name);assert set(saved)==set(actual)
            for k,v in actual.items():np.testing.assert_array_equal(saved[k],v)
        profile_checks+=a['profile_checks'];brute_checks+=a['brute_checks'];pair_checks+=a['pair_checks'];matched_rows+=int(a['frame']['mask_TN_block_matched'].sum());examples.extend(a['tables']['query_examples'])
        f=a['frame'];normal=f['classes']==0;partition=sum(f['mask_'+n].astype(int) for n in ('new_FP','persistent_FP','resolved_FP','stable_TN'));np.testing.assert_array_equal(partition,normal.astype(int));assert not np.any(f['mask_new_FP']&f['mask_TN_block_matched'])
        for r in a['tables']['query_examples']:
            i=locate(f,r['file_id'],r['raw_row_id_0based']);np.testing.assert_array_equal(np.array([r[n] for n in lock['feature_names']],np.float32),f['x'][i]);assert r['CSV_line_1based']==r['raw_row_id_0based']+2
    fp=[r for r in examples if r['cohort']=='new_FP'];ack=[r for r in examples if r['cohort']=='lost_attack'];assert len(fp)==matched_rows==413 and len(ack)==1 and ack[0]['class_id']=='mirai_ack'
    old={(r['fold_id'],r['file_id'],r['raw_row_id_0based']) for r in read_json(V30/'alert_change_rows.json') if r['change']=='benign_new_FP'};new={(r['fold_id'],r['file_id'],r['raw_row_id_0based']) for r in fp};assert old==new and len(old)==413
    raw=original_rows(lock,examples)
    for cohort,name in [('new_FP','new_FP413_original_CSV_values'),('lost_attack','lost_ACK_original_CSV_values')]:
        actual=[r for r in raw if r['cohort']==cohort];assert read_json(OUT/(name+'.json'))==actual
        with (OUT/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:csvrows=list(csv.DictReader(f))
        assert len(csvrows)==len(actual)
        for r,c in zip(actual,csvrows):
            assert all(r[n]==c[n] for n in lock['feature_names']);e=next(x for x in examples if x['file_id']==r['file_id'] and x['raw_row_id_0based']==r['raw_row_id_0based']);np.testing.assert_array_equal(np.array([r[n] for n in lock['feature_names']],np.float32),np.array([e[n] for n in lock['feature_names']],np.float32))
    verify(deep=True);dataset_unchanged();verify_manifest(V30/'REPORT_MANIFEST.json')
    result=dict(status='passed',diagnostic_sha256=lock['sha256'],new_FP_rows_verified=413,block_matched_stable_TN_verified=413,lost_ACK_rows_verified=1,feature_rank_effects_and_float64_medians_independently_verified=profile_checks,nearest_assigned_pair_distances_verified=pair_checks,nearest_float64_brute_force_checks=brute_checks,source_FIT_CAL_only_and_global_roles_hashes_verified=True,all_FIT_full_FIT_CAL_envelopes_and_nearest_references_reproduced=True,original_CSV_strings_414_and_float32_features_verified=True,V30_false_positive_row_identities_exact=True,parent_models_scores_cutoffs_caches_dataset_reference_unchanged=True,new_models=0,new_model_predictions=0,new_thresholds=0,outer_validation_or_test=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
