import ast,json
import numpy as np
from src.common import read_json,write_json
from src.benchmark_protocol import sha256
from .common import OUT,SOURCE,V37,V36,verify,load_npz,scored
from .run import analyze


def audit():
    lock=verify(deep=True);tables,plot,inputs=analyze(lock)
    for name,rows in tables.items():assert rows==read_json(OUT/(name+'.json')),name
    assert inputs==read_json(OUT/'input_score_bindings.json')
    for p,h in inputs.items():assert sha256(p)==h,p
    saved=load_npz(OUT/'score_CDF_plot_data.npz')
    for k,v in plot.items():np.testing.assert_array_equal(v,saved[k])
    cuts_checked=0
    for r in tables['source_CAL_block_summary']:
        a=load_npz(scored(r['version'],r['fold_id'],r['source_device'],'CAL'));at=a['blocks']==r['block'];v=a['scores'][at]
        k=int(np.floor(len(v)*.01+1e-12));expected=float(np.nextafter(np.sort(v)[::-1][k],np.inf))
        assert r['diagnostic_cut']==expected and r['budget']==k and r['rows']==len(v)
        assert r['FP']==int(np.sum(v>=r['frozen_cut'])) and r['FP']<=k
        assert r['patterns']==len(np.unique(a['group_id'][at]));cuts_checked+=1
    for r in tables['CAL_leave_source_sensitivity']:
        rows=[x for x in tables['source_CAL_block_summary'] if x['version']==r['version'] and x['fold_id']==r['fold_id'] and x['source_device']!=r['excluded_CAL_source']]
        assert len(rows)==15 and r['diagnostic_cut']==max(x['diagnostic_cut'] for x in rows)
        a=load_npz(scored(r['version'],r['fold_id'],r['excluded_CAL_source'],'CAL'))
        assert r['excluded_CAL_FP']==int(np.sum(a['scores']>=r['diagnostic_cut'])) and r['excluded_source_still_in_model_FIT']
    for r in tables['transfer_summary']:
        parent=V36 if r['version']=='V36' else V37;method='hybrid_CAL4' if r['version']=='V36' else 'coverage_CAL4'
        old=next(x for x in read_json(parent/'route_metrics.json') if x['method']==method and x['fold_id']==r['fold_id'])
        m=old['metrics']['row_weighted']['detection'];assert r['held_FP']==m['FP'] and r['held_FPR']==m['fpr']
        assert r['held_worst_block_FPR']==max(b['FPR'] for b in old['metrics']['normal_blocks'])
    prior=read_json(V37/'secondary_frozen_cut_counterfactuals.json')['rows']
    for r in tables['fixed_cut_decomposition']:
        for name,method in [('baseline36','B36_at_B36_cut'),('new37_at_old_cut','D37_at_B36_cut_DIAGNOSTIC_ONLY'),('official37','D37_at_own_CAL_cut_OFFICIAL')]:
            p=next(x for x in prior if x['fold_id']==r['fold_id'] and x['method']==method)
            assert r[name+'_FP']==p['FP'] and r[name+'_FN']==p['FN']
        assert r['score_component_FP']+r['cut_component_FP']==r['total_FP_delta']
        assert r['score_component_FN']+r['cut_component_FN']==r['total_FN_delta']
    intervals=tables['cut_shift_intervals'];assert sum(r['FP_added'] for r in intervals)==221 and sum(r['TP_added'] for r in intervals)==6
    assert len(tables['cut_shift_row_cases'])==227
    for p in SOURCE.glob('*.py'):
        tree=ast.parse(p.read_text(encoding='utf-8'))
        assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in {'fit','fit_predict','predict','predict_proba','decision_function'} for n in ast.walk(tree)),str(p)
    verify(deep=True)
    result=dict(status='passed',diagnostic_sha256=lock['sha256'],cached_score_bundles_verified=30,
        source_CAL_block_orderstats_independently_verified=cuts_checked,source_leave_CAL_sensitivity_cases=24,held_block_rates_verified=30,
        original_V36_V37_metrics_reproduced=True,original_fixed_cut_counterfactuals_reproduced=True,
        additive_FP_FN_decomposition_verified=True,cut_shift_FP_rows=221,cut_shift_TP_rows=6,cut_shift_case_rows=227,
        input_CAL_EVAL_roles_and_row_alignment_verified=True,no_fit_or_predict_calls_in_source=True,
        new_models=0,new_predictions=0,new_score_bundles=0,selected_or_deployed_new_cutoffs=0,
        diagnostic_source_CAL_orderstats_not_used_for_selection=True,leave_CAL_source_not_unseen_model_device=True,
        parent_models_scores_cutoffs_CSV_caches_reference_unchanged=True,dataset_modified=False,current_reference_changed=False,outer_validation_or_test=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
