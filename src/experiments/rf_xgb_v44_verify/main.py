from pathlib import Path
import argparse,importlib.util,json,re
import numpy as np
from src.experiments.rf_xgb_v44_p3 import run as w
from src.experiments.rf_xgb_v44_p1.native import shared_weights
from src.experiments.rf_benign_density_coverage_v42_p3.audit import calibration_audit,metric_audit,guard_audit

BASE=w.BASE;ROOT=w.ROOT;OUT=w.OUT


def verify_data():
    lock=w.verify_lock();w.check_freeze(OUT,lock);assert w.cuts_ready(lock)
    p0=BASE/'P0_final_verify.py';spec=importlib.util.spec_from_file_location('v44_p0_independent',p0);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    p0_result=m.verify();assert p0_result==w.read(BASE/'P0_METADATA_INDEPENDENT_AUDIT.json')
    p2=w.read(BASE/'P2_inputs_001/completion.json');assert p2['execution_lock_sha256']==w.sha(BASE/'P2_execution_lock.json')
    for p,h in p2['files'].items():assert w.sha(BASE/'P2_inputs_001'/p)==h
    for s in lock['samples']:
        assert w.sha(ROOT/s['rows_path'])==s['rows_sha256'];assert w.sha(ROOT/s['weights_path'])==s['weights_file_sha256']
        f=w.load(ROOT/s['rows_path']);weights=np.load(ROOT/s['weights_path'],allow_pickle=False)
        assert w.array_sha(weights)==s['weights_array_sha256'];np.testing.assert_array_equal(weights,shared_weights(f['classes']))
        identity=w.read((ROOT/s['rows_path']).parent/'identity.json')
        assert identity['raw_feature_sha256']==s['raw_feature_sha256'] and identity['identity_sha256']==s['identity_sha256']
    p2access=w.read(BASE/'P2_inputs_001/input_access.json');assert p2access['FIT_feature_rows']==515594 and p2access['CAL_EVAL_feature_rows']==0
    cuts=w.read(OUT/'cutoffs.json');modelCAL=w.record(OUT/'all_models_CAL_scores_frozen.json');held=w.record(OUT/'all_EVAL_scores_frozen.json')
    assert modelCAL['new_models']==6 and modelCAL['new_CAL_scores']==24 and modelCAL['before_cutoffs']
    assert len(held['files'])==6 and held['before_EVAL_metrics'] and held['cut_freeze_sha256']==w.sha(OUT/'all_cutoffs_frozen.json')
    for group in (modelCAL['files'],held['files']):
        for rel,h in group.items():assert w.sha(OUT/rel)==h,rel
    training=[]
    for fold in lock['folds']:
        for arm in w.ARMS:
            folder=OUT/'models'/fold['fold_id']/arm;w.check_freeze(folder,lock);ref=w.read(folder/'reference.json')
            assert ref['model_sha256']==w.sha(folder/'model.joblib') and ref['all_classes']==list(range(11)) and ref['roundtrip_and_mask_invariance']
            sample=next(x for x in lock['samples'] if x['fold_id']==fold['fold_id'])
            assert ref['weights_sha256']==sample['weights_array_sha256'] and ref['raw_feature_sha256']==sample['raw_feature_sha256']
            if arm=='rf_fixed':assert ref['RF_parameters']==lock['RF_parameters'] and ref['weighted_roots_verified']==300
            else:
                assert ref['trees']==3300 and ref['boosting_rounds']==300 and ref['DMatrix_weight_parity'] and ref['native_roundtrip']
                config=w.read(folder/'native_config.json')['learner'];assert config['objective']['name']=='multi:softprob'
            values=[];blocks=[]
            for i,d in enumerate(sorted(fold['calibration_devices'])):
                scorefolder=OUT/'scores'/fold['fold_id']/arm/'CAL'/d;w.check_freeze(scorefolder,lock);f=w.load(scorefolder/'scores.npz')
                assert np.all(f['classes']==0);values.append(f['scores']);blocks.append(f['blocks'].astype(np.int64)+5*i)
                info=w.read(scorefolder/'identity.json');assert info['independent_all_rows_output_audit'] and info['full_probability_reproduced_twice']
                assert info['native_probability_dtype']==('float32' if arm=='xgb' else 'float64')
            c=next(r for r in cuts if r['fold_id']==fold['fold_id'] and r['arm']==arm);assert float(c['threshold']).hex()==c['threshold_hex']
            calibration_audit(np.concatenate(values),np.concatenate(blocks),c['threshold'],c['constraints'])
            training.append(dict(fold_id=fold['fold_id'],arm=arm,fit_seconds=ref['fit_seconds'],rows=ref['fit_rows']))
    routes=w.read(OUT/'route_metrics.json');assert len(routes)==15;facts=[]
    for r in routes:
        name=r['fold_id'];d=r['evaluation_device'];arm=r['method']
        if arm in w.ARMS:
            p=OUT/'scores'/name/arm/'EVAL'/d/'scores.npz';w.check_freeze(p.parent,lock)
            assert w.read(p.parent/'identity.json')['all_six_CAL_cuts_frozen_before_EVAL']
        else:
            label='B36' if arm=='historical36' else 'A';p=ROOT/next(x['path'] for x in lock['old_EVAL_scores'] if x['fold_id']==name and x['label']==label)
        f=w.load(p);metric_audit(f,f['scores'],f['closed_set'],f['candidate_class'],r['threshold'],r['metrics'])
        m=r['metrics']['row_weighted']['detection'];facts.append(dict(fold_id=name,device=d,method=arm,FP=m['FP'],FN=m['FN'],FPR=m['fpr'],cut=r['threshold'],worst_block_FPR=max(x['FPR'] for x in r['metrics']['normal_blocks'])))
    paired=w.read(OUT/'paired_comparison_metrics.json');assess=w.read(OUT/'assessments.json');decision=w.read(OUT/'decision.json')
    assert set(paired)==set(assess)==set(w.COMPARISONS)
    for name in w.COMPARISONS:
        assert guard_audit(paired[name],assess[name])==w.read(OUT/'independent_guard_audit.json')[name]
        assert decision['comparisons_passed'][name]==assess[name]['passed']
    assert decision['eligible_for_independent_confirmation']==all(r['passed'] for r in assess.values())
    assert not any(decision[k] for k in ('new_method_promoted','reference_changed','production_ready'))
    draws=w.load(OUT/'group_bootstrap_draws.npz');intervals=w.read(OUT/'group_bootstrap_intervals.json')
    classes=['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']
    for r in intervals:
        cls=classes.index(r['class_id']);values=draws[r['comparison']+f"__class_{cls}_"+r['weighting']]
        devices=sorted(x['evaluation_device'] for x in paired[r['comparison']] if x['arm']=='control' and x['metrics']['row_weighted']['detection']['per_class'][r['class_id']]['support']>0)
        col=0 if r['device']=='mean_present_devices' else devices.index(r['device'])+1;v=values[:,col];v=v[np.isfinite(v)]
        assert len(v)==r['valid_replicates'] and values.shape[0]==2000
        lo,hi=np.quantile(v,[.025,.975]).tolist() if len(v) else (None,None)
        assert (lo,hi)==(r['CI95_lower'],r['CI95_upper'])
    audit=w.read(OUT/'bootstrap_independent_audit.json');assert len(audit)==4 and all(r['draws_and_intervals_independently_reproduced'] for r in audit)
    old=w.read(OUT/'old_control_reproduction.json');assert len(old)==9 and all(r['exact_metrics'] for r in old)
    access=w.read(OUT/'input_access.json');assert not access['outer4_opened'] and access['CAL_only_cut_selection']
    held_events=[r for r in access['events'] if r['action']=='cohort_feature_rows_read' and r['role']=='EVAL']
    assert held_events and all(r['all_CAL_cuts_frozen'] and r['global_role']==2 for r in held_events)
    assert len([r for r in access['events'] if r['action']=='cohort_access_authorized' and r['role']=='EVAL'])==6
    assert w.read(ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json')['parent_version']==10
    tests={k:w.read(BASE/p)['tests_run'] for k,p in [('P0','P0_synthetic_test_record.json'),('P1','P1_implementation_001/synthetic_test_record.json'),('P3','P3_synthetic_test_record.json')]}
    protected=w.read(ROOT/'results/rf_benign_density_coverage_v42/preparation/protected_parent_files.json')['files']
    for item in protected:assert w.sha(ROOT/item['path'])==item['sha256'],item['path']
    handoff_files=0
    for rel,manifest in [('deliverables/rf36_webapp_handoff_2026-10-29_v1','HANDOFF_MANIFEST.json'),('deliverables/webapp_development_blueprint_2026-10-29_v1','BLUEPRINT_MANIFEST.json')]:
        for p,h in w.read(ROOT/rel/manifest)['files'].items():assert w.sha(ROOT/rel/p)==h;handoff_files+=1
    return dict(version=44,status='passed',tests=tests,new_models=6,source_CAL_score_bundles=24,source_CAL_cuts=6,CAL_constraints=120,
        EVAL_score_bundles=6,all_six_cuts_before_EVAL=True,independent_route_metrics=15,old_controls_reproduced=9,comparisons=4,
        bootstrap_interval_rows=len(intervals),bootstrap_replicates=2000,decision=decision,training=training,results=facts,reference_version=10,outer4_opened=False,
        protected_old_parent_files=len(protected),protected_old_models=6,WebApp_handoff_files_unchanged=handoff_files)


def verify(sealed=True):
    result=verify_data()
    if (BASE/'documentation_updates.json').exists():
        archives={}
        for item in w.read(BASE/'documentation_updates.json')['files']:
            p=ROOT/item['preserved_previous_edition'];assert w.sha(p)==item['before_sha256'];assert w.sha(ROOT/item['path'])==item['after_sha256'];archives[item['path']]=p
        for rel,h in w.read(ROOT/'results/paired_errors_v43/REPORT_MANIFEST.json')['files'].items():
            p=ROOT/rel
            if w.sha(p)!=h:p=archives.get(rel)
            assert p and w.sha(p)==h,rel
        result['v43_manifest_preserved']=True
    if sealed:
        manifest=w.read(BASE/'REPORT_MANIFEST.json')
        for rel,h in manifest['files'].items():assert w.sha(ROOT/rel)==h,rel
        assert w.read(BASE/'completion.json')['report_manifest_sha256']==w.sha(BASE/'REPORT_MANIFEST.json')
    links=0
    for p in BASE.glob('*.md'):
        s=p.read_text(encoding='utf-8');assert '\ufffd' not in s,p
        for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)',s):
            if target.startswith(('https://','http://','#')):continue
            path=Path(target) if re.match(r'^[A-Za-z]:/',target) else p.parent/target
            assert path.exists(),(p,target);links+=1
    result['local_links_checked']=links
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--unsealed',action='store_true');p.add_argument('--data-only',action='store_true');p.add_argument('--record',action='store_true');a=p.parse_args()
    r=verify_data() if a.data_only else verify(not a.unsealed)
    if a.record:w.put(BASE/('DATA_AUDIT.json' if a.data_only else 'VALIDATION_REPORT.json'),r)
    print(json.dumps(r,ensure_ascii=False,indent=2))
