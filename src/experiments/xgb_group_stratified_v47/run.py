from pathlib import Path
import argparse,hashlib,json,platform
import numpy as np
from src.experiments.xgb_depth_proxy_v46.run import MetadataReader
from src.experiments.xgb_depth_proxy_v46.split import partition_indices,subset_weights
from .selector import select,assess
from .audit import verify_assignment

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_group_stratified_v47';PARENT=ROOT/'results/xgb_depth_proxy_v46';PROTOCOL=ROOT/'docs/protocols/XGB_GROUP_STRATIFIED_V47_PREPARATION_TH.md'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def array_sha(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def runtime():return dict(python=platform.python_version(),numpy=np.__version__)


def prepare():
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Existing47 preserved')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful'] and tests['tests_run']==17
    old=read(PARENT/'execution_lock.json');parent_manifest=read(PARENT/'REPORT_MANIFEST.json')['files'];bindings={}
    for rel,h in old['bindings'].items():assert sha(ROOT/rel)==h,rel;bindings[rel]=h
    for sample in old['samples']:
        rel=f"results/xgb_depth_proxy_v46/preparation_001/{sample['fold_id']}/partitions_and_weights.npz"
        assert sha(ROOT/rel)==parent_manifest[rel];bindings[rel]=parent_manifest[rel]
    for p in [PROTOCOL,PARENT/'REPORT_MANIFEST.json',PARENT/'completion.json',PARENT/'MIXED_GROUP_METADATA.json',ROOT/'src/experiments/xgb_depth_proxy_v46/run.py',ROOT/'src/experiments/xgb_depth_proxy_v46/split.py']:
        bindings[p.relative_to(ROOT).as_posix()]=sha(p)
    for folder in [Path(__file__).parent,ROOT/'tests/experiments/xgb_group_stratified_v47']:
        for p in folder.glob('*.py'):bindings[p.relative_to(ROOT).as_posix()]=sha(p)
    put(BASE/'execution_lock.json',dict(version=47,stage='metadata_locked_before_partitions47',runtime=runtime(),bindings=bindings,
        folds=old['folds'],samples=old['samples'],inventory=old['inventory'],device_codes=old['device_codes'],groups_path=old['groups_path'],
        tests_sha256=sha(BASE/'synthetic_test_record.json'),training_permitted=False,depth_chosen=False,official_CAL_EVAL_features_scores_permitted=False,
        mixed_attack_labels='retain_all_rows_labels_weights_whole_group',normal_membership='exact46',latest_trained_model=44,reference_version=10))
    print('{"stage":"v47_locked_before_metadata_partitions"}')


def verify_lock():
    lock=read(BASE/'execution_lock.json');assert runtime()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha(ROOT/p)==h,p
    assert sha(BASE/'synthetic_test_record.json')==lock['tests_sha256'];return lock


def run():
    lock=verify_lock();out=BASE/'preparation_001';out.mkdir(exist_ok=False);reader=MetadataReader(lock['bindings'])
    globals=reader.load(lock['groups_path'],['role'],'FIT_role')['role'];records={r['file_id']:r for r in lock['inventory']};reports=[];identities=[];audits=[]
    for sample in lock['samples']:
        name=sample['fold_id'];fold=next(f for f in lock['folds'] if f['fold_id']==name)
        f=reader.load(sample['rows_path'],['file_id','row_index','classes','devices','group_id','blocks'],'FIT_identity');assert np.all(globals[f['group_id']]==0)
        assert set(np.unique(f['classes']))==set(range(11)) and set(lock['device_codes'][int(d)] for d in np.unique(f['devices']))<=set(fold['fit_devices'])
        for fid in np.unique(f['file_id']):
            record=records[int(fid)];mask=f['file_id']==fid;a=reader.load(record['assignment_path'],['row_index','group_id','role','block'],'FIT_assignment');idx=np.searchsorted(a['row_index'],f['row_index'][mask])
            assert np.all(idx<len(a['row_index'])) and np.array_equal(a['row_index'][idx],f['row_index'][mask]) and np.array_equal(a['group_id'][idx],f['group_id'][mask])
            assert np.array_equal(a['block'][idx],f['blocks'][mask]) and np.all(a['role'][idx]==0)
            assert np.all(f['classes'][mask]==record['class_index']) and np.all(f['devices'][mask]==lock['device_codes'].index(record['device_id']))
        roles,allocation=select(f);audits.append(dict(fold_id=name,**verify_assignment(f,roles,allocation)))
        normal=f['classes']==0;previous=PARENT/'preparation_001'/name/'partitions_and_weights.npz'
        assert sha(previous)==lock['bindings'][previous.relative_to(ROOT).as_posix()]
        with np.load(previous,allow_pickle=False) as z:np.testing.assert_array_equal(roles[normal],z['local_roles'][normal])
        report=assess(f,roles,allocation,[lock['device_codes'].index(d) for d in fold['fit_devices']]);reports.append(dict(fold_id=name,held_device=fold['evaluation_devices'][0],**report))
        weights=reader.load(sample['weights_path'],['weights'],'FIT_weights')['weights'];assert array_sha(weights)==sample['weights_array_sha256']
        for cls in range(11):assert len(np.unique(weights[f['classes']==cls]))==1
        payload=dict(local_roles=roles);parts=partition_indices(roles);seals={}
        for local,indices in parts.items():
            payload[local+'_indices']=indices;payload[local+'_weights']=subset_weights(weights,indices);np.testing.assert_array_equal(payload[local+'_weights'],weights[indices]);seals[local]=dict(rows=len(indices),indices_sha256=array_sha(indices),weights_sha256=array_sha(weights[indices]))
        np.testing.assert_array_equal(np.sort(np.concatenate(list(parts.values()))),np.arange(len(weights)))
        dst=out/name;dst.mkdir();np.savez_compressed(dst/'partitions_and_weights.npz',**payload);put(dst/'allocation_and_trace.json',allocation)
        identity=dict(fold_id=name,rows_path=sample['rows_path'],rows_sha256=sha(ROOT/sample['rows_path']),full_weights_path=sample['weights_path'],full_weights_sha256=sha(ROOT/sample['weights_path']),
            partition_sha256=sha(dst/'partitions_and_weights.npz'),local_roles_sha256=array_sha(roles),partitions=seals,normal_roles_exact46=True,all_rows_labels_weights_preserved=True,data_readiness_passed=report['feasible'])
        put(dst/'identity.json',identity);identities.append(identity)
        print(json.dumps(dict(stage='fold_prepared_audited',fold=name,feasible=report['feasible'],anchors=allocation['anchor_groups'],failures=report['failures'])),flush=True)
    decision=dict(version=47,data_readiness_passed=all(r['feasible'] for r in reports),folds_passed=sum(r['feasible'] for r in reports),folds=3,new_fit=False,new_predict=False,depth_chosen=False,
        previous46_infeasible_preserved=True,latest_trained_model=44,latest_dedicated_diagnostic=45,reference_version=10,WebApp36_changed=False)
    for name,obj in [('feasibility_report',reports),('independent_assignment_audit',audits),('all_partitions_frozen',dict(folds=identities,source_FIT_only=True,training_started=False)),('decision',decision)]:put(out/(name+'.json'),obj)
    put(out/'input_access.json',dict(events=reader.events,previous46_FIT_derived_roles_only=True,features_official_CAL_EVAL_scores_modelobjects_outer4_opened=False))
    verify_lock();put(out/'completion.json',dict(version=47,status='preparation_completed_no_training',execution_lock_sha256=sha(BASE/'execution_lock.json'),files={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()}))
    print(json.dumps(dict(stage='v47_complete',**decision)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);a=p.parse_args();{'prepare':prepare,'run':run}[a.stage]()
