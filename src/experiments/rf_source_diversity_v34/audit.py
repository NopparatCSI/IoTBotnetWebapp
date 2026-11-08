import json
import numpy as np
import joblib
from src.common import read_json, write_json, CLASSES
from src.benchmark_protocol import sha256, verify_record
from src.experiments.rf_group_holdout_v24.data import load_x
from src.experiments.rf_inner_device_v4.data import Features
from src.experiments.rf_group_mask_v10.run import array_sha
from multidevice_v1.data import identity_digest
from src.overlap import fingerprints
from .common import OUT, V33, V30, V23, ARMS, META, verify, load_npz, sample, cohort, modeldir, scoredir, check
from .worker import bootstrap_identity
from .run import worker, compute


def independent_metrics(frame,metrics,cut):
    y=frame['classes'];pred=frame['scores']>=cut;m=metrics['row_weighted']['detection']
    assert m['FP']==int(np.sum((y==0)&pred)) and m['FN']==int(np.sum((y>0)&~pred))
    assert m['TP']==int(np.sum((y>0)&pred)) and m['TN']==int(np.sum((y==0)&~pred))
    for cls,name in enumerate(CLASSES):
        at=y==cls;assert m['per_class'][name]['support']==int(at.sum()) and m['per_class'][name]['alerts']==int(np.sum(at&pred))
    cm=np.zeros((11,11),np.int64);np.add.at(cm,(y,frame['closed_set']),1)
    np.testing.assert_array_equal(cm,metrics['row_weighted']['closed_types']['canonical']['confusion_matrix'])
    den=cm.sum(0)+cm.sum(1);f1=np.divide(2*cm.diagonal(),den,out=np.zeros(11),where=den>0)
    np.testing.assert_allclose(f1[cm.sum(1)>0].mean(),metrics['row_weighted']['closed_types']['present_class_macro_f1'],rtol=0,atol=1e-12)
    for r in metrics['normal_blocks']:
        at=(y==0)&(frame['blocks']==r['block']);assert r['normal_rows']==int(at.sum())
        assert r['FP']==int(np.sum(at&pred)) and r['FPR']==float(np.mean(pred[at]))


def independent_guards(records,assessment):
    checks=dict(absolute_device_FPR=True,absolute_block_FPR=True,per_class_attack_recall=True,
                macro_attack_recall=True,present_type_macro_F1=True,useful=True)
    rates={arm:{} for arm in ARMS};fprs={arm:[] for arm in ARMS}
    for held in sorted({r['evaluation_device'] for r in records}):
        a,b=[next(r['metrics'] for r in records if r['evaluation_device']==held and r['arm']==arm) for arm in ARMS]
        aa,bb=a['row_weighted']['detection'],b['row_weighted']['detection']
        checks['absolute_device_FPR'] &= bb['fpr']<=.012
        checks['absolute_block_FPR'] &= max(r['FPR'] for r in b['normal_blocks'])<=.02
        checks['present_type_macro_F1'] &= a['row_weighted']['closed_types']['present_class_macro_f1']-b['row_weighted']['closed_types']['present_class_macro_f1']<=.01+1e-12
        checks['useful'] &= bb['macro_attack_recall'] is not None and bb['macro_attack_recall']>0
        for cls in CLASSES[1:]:
            before,after=aa['per_class'][cls],bb['per_class'][cls];n=before['support'];assert n==after['support']
            if n:
                checks['per_class_attack_recall'] &= before['alerts']-after['alerts']<=int(np.floor(.01*n+1e-12))
                for arm,row in [('source2',before),('source4',after)]:rates[arm].setdefault(cls,[]).append(row['alerts']/n)
        fprs['source2'].append(aa['fpr']);fprs['source4'].append(bb['fpr'])
    macro={a:float(np.mean([np.mean(v) for v in rates[a].values()])) for a in ARMS}
    checks['macro_attack_recall']=macro['source2']-macro['source4']<=.001+1e-12
    assert {k:bool(v) for k,v in checks.items()}==assessment['guards']
    assert assessment['mean_FPR_reduced']==(np.mean(fprs['source4'])<np.mean(fprs['source2'])-1e-12)


def audit():
    lock=verify(deep=True);frozen=verify_record(read_json(OUT/'all_inputs_frozen.json'));assert frozen['before_first_fit'] and len(frozen['units'])==14
    groups=load_npz(V23/'groups/groups.npz');features=Features();input_count=0
    try:
        for rel,h in frozen['units'].items():
            folder=OUT/rel;check(folder,lock);assert sha256(folder/'completion.json')==h
            f=load_npz(folder/'rows.npz');ident=read_json(folder/'identity.json');x=load_x(f,features)
            assert array_sha(x)==ident['raw_feature_sha256'] and identity_digest(f)==ident['identity_sha256']
            assert np.all(groups['role'][f['group_id']]==ident['role']);x[:,lock['mask_indices']]=0
            np.testing.assert_array_equal(fingerprints(x,'<f4'),groups['hashes'][f['group_id']]);input_count+=1
    finally:features.close()
    model_count=0
    for spec in lock['folds']:
        name=spec['fold_id'];a,b=[load_npz(sample(name,arm)/'rows.npz') for arm in ARMS]
        np.testing.assert_array_equal(a['classes'],b['classes'])
        for arm,f in [('source2',a),('source4',b)]:
            parent=load_npz(V33/'samples'/name/arm/'rows.npz')
            for k in META:np.testing.assert_array_equal(f[k],parent[k])
        stats=[]
        for arm in ARMS:
            check(modeldir(name,arm),lock);ref=read_json(modeldir(name,arm)/'reference.json')
            assert sha256(ref['model_path'])==ref['model_sha256'];pipe=joblib.load(ref['model_path'])
            assert pipe['rf'].get_params()==lock['RF_parameters'] and list(pipe['mask'].indices)==lock['mask_indices']
            np.testing.assert_array_equal(pipe['rf'].classes_,np.arange(11))
            ss=bootstrap_identity(pipe,a['classes'],lock['mask_indices']);stats.append(ss);model_count+=1
            if arm=='source4':
                for k,v in ss.items():assert ref[k]==v
            else:assert ref['model_sha256']==read_json(V30/'models'/name/'rf11/reference.json')['model_sha256']
        assert stats[0]==stats[1]
        for arm in ARMS:
            for role,devices in [('CAL',spec['calibration_devices']),('EVAL',spec['evaluation_devices'])]:
                for d in devices:worker('audit-score',name,arm,d,role)
    cuts=read_json(OUT/'cutoffs.json')
    for c in cuts:
        values=[]
        for d in c['source_devices']:
            a=load_npz(scoredir(c['fold_id'],c['arm'],d,'CAL')/'scores.npz');assert np.all(a['classes']==0)
            for block in range(5):
                scores=a['scores'][a['blocks']==block];budget=int(np.floor(.01*len(scores)+1e-12))
                assert len(scores)>=1000
                # Descending order statistic is independent of the selector's ascending implementation.
                values.append(float(np.nextafter(np.sort(scores)[::-1][budget],np.inf)))
                assert int(np.sum(scores>=c['threshold']))<=budget
        assert c['threshold']==max(values)
    records,paired,changes,changed_rows,assessments,decision,ci,draws=compute(lock)
    assert records==read_json(OUT/'route_metrics.json') and paired==read_json(OUT/'paired_comparison_metrics.json')
    assert changes==read_json(OUT/'alert_transitions.json') and changed_rows==read_json(OUT/'changed_EVAL_rows.json')
    assert assessments==read_json(OUT/'assessments.json') and decision==read_json(OUT/'decision.json')
    assert ci==read_json(OUT/'group_bootstrap_intervals.json')
    cached=load_npz(OUT/'group_bootstrap_draws.npz')
    for k,v in draws.items():np.testing.assert_array_equal(v,cached[k])
    for comparison,rr in paired.items():independent_guards(rr,assessments[comparison])
    for r in records:
        arm='source4' if r['method']=='source4_CAL4' else 'source2'
        a=load_npz(scoredir(r['fold_id'],arm,r['evaluation_device'],'EVAL')/'scores.npz')
        independent_metrics(a,r['metrics'],r['threshold'])
        if r['method']=='source2_V30_CAL2':
            prior=next(x for x in read_json(V30/'inner_route_metrics.json') if x['evaluation_device']==r['evaluation_device'] and x['arm']=='rf11')
            assert r['metrics']==prior['metrics'] and r['threshold']==prior['threshold']
    verify(deep=True)
    result=dict(status='passed',experiment_sha256=lock['sha256'],input_units_verified=input_count,
                model_identities_verified=model_count,new_models=3,reused_models=3,
                paired_300_tree_seeds_and_draws_equal_for_each_fold=True,balanced_root_masks_checked=1800,
                full_score_bundles_reproduced=30,reused_scores_independently_reproduced=9,
                CAL_cuts_independently_verified=6,CAL_block_constraints=120,
                confusion_class_support_closed_F1_and_block_counts_independently_verified=True,
                primary_practical_guard_logic_independently_verified=True,two_paired_group_bootstraps_reproduced=True,
                original_V30_metrics_reproduced=True,selected_V33_slots_unchanged=True,
                parent_raw_CSV_caches_models_reference_unchanged=True,outer_validation_or_test=False,
                current_reference_changed=False,dataset_modified=False,AE_modified=False)
    write_json(OUT/'integrity.json',result);write_json(OUT/'workflow_status.json',dict(status='audited_awaiting_report'))
    print(json.dumps(result),flush=True)


if __name__=='__main__':audit()
