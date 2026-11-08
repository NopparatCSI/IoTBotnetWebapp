from pathlib import Path
import argparse,json,hashlib,platform
import numpy as np

ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'results/rf_xgb_v44'
PROTOCOL=ROOT/'docs/protocols/RF_XGB_V44_PREPARATION_TH.md'
CLASSES=['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)


def weights(y):
    if y.ndim!=1 or y.dtype.kind not in 'iu' or np.any(y<0) or np.any(y>10):raise ValueError('11 integer canonical classes required')
    counts=np.bincount(y,minlength=11)
    if np.any(counts==0):raise ValueError('All 11 classes must occur before weighting')
    return (len(y)/(11.*counts))[y].astype(np.float64)


def split_report(f,d,min_dev_groups=20):
    dev=f['devices']==d;dg=np.unique(f['group_id'][dev]);train=(~dev)&(~np.isin(f['group_id'],dg))
    rows=[]
    for cls in range(11):
        a=train&(f['classes']==cls);b=dev&(f['classes']==cls)
        rows.append(dict(class_id=CLASSES[cls],train_rows=int(a.sum()),train_groups=int(len(np.unique(f['group_id'][a]))),
                         dev_rows=int(b.sum()),dev_groups=int(len(np.unique(f['group_id'][b])))))
    assert not np.intersect1d(f['group_id'][train],dg).size
    return dict(held_internal_device_code=int(d),removed_shared_group_rows=int((~dev).sum()-train.sum()),
        train_dev_group_overlap=0,class_support=rows,missing_train_classes=[x['class_id'] for x in rows if x['train_rows']==0],
        insufficient_dev_classes=[x['class_id'] for x in rows if x['dev_groups']<min_dev_groups],
        all11_device_holdout_feasible=all(x['train_rows']>0 and x['dev_groups']>=min_dev_groups for x in rows))


def prepare():
    if (OUT/'P0_metadata_lock.json').exists():raise FileExistsError('Existing preparation preserved')
    m=read(ROOT/'results/rf_benign_diversity_v36/REPORT_MANIFEST.json')['files']
    i=read(ROOT/'results/rf_benign_density_coverage_v42/revisions/P2_selection_001/input_manifest.json')
    bound={};samples=[]
    def bind(rel,expected=None):
        h=sha(ROOT/rel)
        if expected and expected!=h:raise ValueError('Parent SHA changed: '+rel)
        bound[rel]=h
    for fold in i['folds']:
        rel=f"results/rf_benign_diversity_v36/samples/{fold['fold_id']}/rows.npz";bind(rel,m[rel]);samples.append(dict(fold_id=fold['fold_id'],path=rel))
        rel=rel.replace('rows.npz','identity.json');bind(rel,m[rel])
    bind(i['groups_path'],i['entries'][i['groups_path']]['sha256'])
    for record in i['inventory']:
        rel=record['assignment_path'];bind(rel,i['entries'][rel]['sha256'])
    bind(PROTOCOL.relative_to(ROOT).as_posix())
    for rel in ['results/rf_benign_density_coverage_v42/revisions/P2_selection_001/input_manifest.json','results/rf_benign_diversity_v36/experiment_lock.json',
                'models/research_reference/CURRENT_RESEARCH_REFERENCE.json','results/paired_errors_v43/completion.json']:
        bind(rel)
    for folder in [Path(__file__).parent,ROOT/'tests/experiments/rf_xgb_v44']:
        for p in folder.glob('*.py'):bind(p.relative_to(ROOT).as_posix())
    tests=read(OUT/'P0_synthetic_test_record.json');assert tests['successful']
    put(OUT/'P0_metadata_lock.json',dict(version=44,stage='P0_metadata_only_before_array_access',bindings=bound,samples=samples,
        groups_path=i['groups_path'],device_codes=i['device_codes'],folds=i['folds'],inventory=i['inventory'],
        min_dev_groups_per_class=20,selection='fixed_configuration_no_tuning_no_early_stopping',
        numerical_features_CAL_EVAL_model_access_permitted=False,tests_sha256=sha(OUT/'P0_synthetic_test_record.json'),
        runtime=dict(python=platform.python_version(),numpy=np.__version__),latest_trained_model=42,reference_version=10))
    print('{"stage":"v44_P0_metadata_locked"}')


def run():
    lock=read(OUT/'P0_metadata_lock.json')
    for p,h in lock['bindings'].items():assert sha(ROOT/p)==h,p
    assert sha(OUT/'P0_synthetic_test_record.json')==lock['tests_sha256']
    target=OUT/'P0_metadata_001';target.mkdir(exist_ok=False);events=[]
    def load(rel,keys):
        if rel not in lock['bindings'] or sha(ROOT/rel)!=lock['bindings'][rel]:raise PermissionError('Unbound metadata')
        if rel.endswith('x.npy') or 'scores' in rel or 'cohorts' in rel:raise PermissionError('Only declared FIT identity/role metadata')
        with np.load(ROOT/rel,allow_pickle=False) as z:r={k:z[k] for k in keys}
        events.append(dict(path=rel,keys=list(keys),purpose='FIT_identity_or_role_metadata_only'));return r
    groups=load(lock['groups_path'],['role']);records={x['file_id']:x for x in lock['inventory']}
    summaries=[];splits=[];counts=[]
    for item in lock['samples']:
        f=load(item['path'],['file_id','row_index','classes','devices','group_id','blocks']);y=f['classes'];name=item['fold_id']
        spec=next(x for x in lock['folds'] if x['fold_id']==name)
        assert set(np.unique(y))==set(range(11)) and np.all(groups['role'][f['group_id']]==0)
        assert len(np.unique(np.rec.fromarrays([f['file_id'],f['row_index']])))==len(y)
        assert set(lock['device_codes'][int(d)] for d in np.unique(f['devices']))<=set(spec['fit_devices'])
        for fid in np.unique(f['file_id']):
            record=records[int(fid)];mask=f['file_id']==fid;a=load(record['assignment_path'],['row_index','group_id','role','block'])
            at=np.searchsorted(a['row_index'],f['row_index'][mask]);assert np.all(at<len(a['row_index']))
            assert np.array_equal(a['row_index'][at],f['row_index'][mask]) and np.array_equal(a['group_id'][at],f['group_id'][mask])
            assert np.array_equal(a['block'][at],f['blocks'][mask]) and np.all(a['role'][at]==0)
            assert np.all(y[mask]==record['class_index']) and np.all(f['devices'][mask]==lock['device_codes'].index(record['device_id']))
        w=weights(y);weight_rows=[]
        for cls in range(11):
            mask=y==cls;expected=len(y)/(11*int(mask.sum()))
            assert np.all(w[mask]==expected) and np.isclose(w[mask].sum(),len(y)/11,rtol=1e-14,atol=1e-8)
            weight_rows.append(dict(class_id=CLASSES[cls],rows=int(mask.sum()),per_row_weight=expected,mass=float(w[mask].sum())))
            for d in np.unique(f['devices']):
                at=mask&(f['devices']==d)
                counts.append(dict(fold_id=name,device=lock['device_codes'][int(d)],class_id=CLASSES[cls],rows=int(at.sum()),groups=int(len(np.unique(f['group_id'][at])))))
        for d in np.unique(f['devices']):
            row=split_report(f,d,lock['min_dev_groups_per_class']);row.update(fold_id=name,internal_dev_device=lock['device_codes'][int(d)]);splits.append(row)
        summaries.append(dict(fold_id=name,rows=len(y),groups=len(np.unique(f['group_id'])),held_device=spec['evaluation_devices'][0],
            benign_rows=int(np.sum(y==0)),weights_sha256=hashlib.sha256(np.ascontiguousarray(w).tobytes()).hexdigest(),weights=weight_rows,
            exact_FIT36_metadata_only=True,all_selected_groups_role_FIT=True))
    put(target/'FIT36_support.json',dict(folds=summaries,class_source_counts=counts))
    put(target/'internal_device_split_feasibility.json',splits)
    put(target/'input_access.json',dict(events=events,feature_arrays_opened=False,CAL_EVAL_arrays_opened=False,model_objects_loaded=False,outer4_numerical_arrays_opened=False))
    for p,h in lock['bindings'].items():assert sha(ROOT/p)==h,p
    put(target/'decision.json',dict(version=44,P0_complete=True,all11_feasible_internal_device_splits=sum(x['all11_device_holdout_feasible'] for x in splits),
        splits_examined=len(splits),selection_policy='fixed_configuration_no_tuning_no_early_stopping',
        P1_program_tests_pending=True,P2_FIT_feature_freeze_pending=True,training_started=False,latest_trained_model=42,reference_version=10))
    put(target/'completion.json',dict(status='P0_completed_metadata_only',lock_sha256=sha(OUT/'P0_metadata_lock.json'),files={p.name:sha(p) for p in sorted(target.iterdir()) if p.is_file()}))
    print(json.dumps(read(target/'decision.json')))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);a=p.parse_args();{'prepare':prepare,'run':run}[a.stage]()
