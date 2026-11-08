from pathlib import Path
from collections import Counter,defaultdict
import argparse,hashlib,json,platform
import numpy as np
from .split import assign,bucket,summarize,partition_indices,subset_weights,NAMES,CLASSES

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_depth_proxy_v46';V44=ROOT/'results/rf_xgb_v44';PROTOCOL=ROOT/'docs/protocols/XGB_DEPTH_PROXY_V46_PREPARATION_TH.md'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def array_sha(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def runtime():return dict(python=platform.python_version(),numpy=np.__version__)


class MetadataReader:
    def __init__(self,bindings):self.bindings=bindings;self.events=[]
    def load(self,path,keys,purpose):
        if purpose not in ('FIT_identity','FIT_role','FIT_assignment','FIT_weights') or path not in self.bindings:raise PermissionError('Only bound source FIT metadata/weights')
        p=(ROOT/path).resolve()
        if not p.is_relative_to(ROOT):raise PermissionError('Escaped root')
        if sha(p)!=self.bindings[path]:raise ValueError('SHA differs')
        if purpose=='FIT_weights':
            if keys!=['weights'] or not p.name.endswith('weights.npy'):raise PermissionError('Only frozen weights')
            result={'weights':np.load(p,allow_pickle=False)}
        else:
            allowed={'FIT_identity':{'file_id','row_index','classes','devices','group_id','blocks'},'FIT_role':{'role'},'FIT_assignment':{'row_index','group_id','block','role'}}[purpose]
            if not set(keys)<=allowed or not p.name.endswith('.npz'):raise PermissionError('Not allowed metadata keys')
            with np.load(p,allow_pickle=False) as z:result={k:z[k] for k in keys}
        self.events.append(dict(path=path,purpose=purpose,keys=keys));return result


def prepare():
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Old preparation preserved')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful']
    old=read(V44/'P0_metadata_lock.json');full=read(V44/'P2_inputs_001/all_inputs_frozen.json');bindings={}
    for path,h in old['bindings'].items():
        if path.endswith('.npz') or path.endswith('/identity.json'):
            assert sha(ROOT/path)==h,path;bindings[path]=h
    for sample in full['samples']:
        p=sample['weights_path'];assert sha(ROOT/p)==sample['weights_file_sha256'];bindings[p]=sample['weights_file_sha256']
    for p in [PROTOCOL,V44/'P0_metadata_lock.json',V44/'P2_inputs_001/all_inputs_frozen.json',ROOT/'results/xgb_cal_transfer_v45/REPORT_MANIFEST.json',ROOT/'results/xgb_cal_transfer_v45/completion.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json']:
        bindings[p.relative_to(ROOT).as_posix()]=sha(p)
    for folder in [Path(__file__).parent,ROOT/'tests/experiments/xgb_depth_proxy_v46']:
        for p in folder.glob('*.py'):bindings[p.relative_to(ROOT).as_posix()]=sha(p)
    put(BASE/'execution_lock.json',dict(version=46,stage='P0_locked_before_FIT_metadata_and_weights',bindings=bindings,folds=old['folds'],device_codes=old['device_codes'],groups_path=old['groups_path'],inventory=old['inventory'],samples=full['samples'],
        runtime=runtime(),tests_sha256=sha(BASE/'synthetic_test_record.json'),features_CAL_EVAL_scores_modelobjects_outer4_permitted=False,training_permitted=False,depth_chosen=False,latest_trained_model=44,reference_version=10))
    print('{"stage":"v46_metadata_locked","training_permitted":false}')


def verify_lock():
    lock=read(BASE/'execution_lock.json');assert runtime()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha(ROOT/p)==h,p
    assert sha(BASE/'synthetic_test_record.json')==lock['tests_sha256'];return lock


def run():
    lock=verify_lock();out=BASE/'preparation_001';out.mkdir(exist_ok=False);reader=MetadataReader(lock['bindings'])
    records={r['file_id']:r for r in lock['inventory']};group_roles=reader.load(lock['groups_path'],['role'],'FIT_role')['role'];reports=[];seals=[]
    for sample in lock['samples']:
        name=sample['fold_id'];fold=next(f for f in lock['folds'] if f['fold_id']==name)
        f=reader.load(sample['rows_path'],['file_id','row_index','classes','devices','group_id','blocks'],'FIT_identity')
        assert np.all(group_roles[f['group_id']]==0) and set(np.unique(f['classes']))==set(range(11))
        assert set(lock['device_codes'][int(c)] for c in np.unique(f['devices']))<=set(fold['fit_devices'])
        for fid in np.unique(f['file_id']):
            r=records[int(fid)];at=f['file_id']==fid;a=reader.load(r['assignment_path'],['row_index','group_id','role','block'],'FIT_assignment')
            idx=np.searchsorted(a['row_index'],f['row_index'][at]);assert np.all(idx<len(a['row_index']))
            assert np.array_equal(a['row_index'][idx],f['row_index'][at]) and np.array_equal(a['group_id'][idx],f['group_id'][at])
            assert np.array_equal(a['block'][idx],f['blocks'][at]) and np.all(a['role'][idx]==0)
            assert np.all(f['classes'][at]==r['class_index']) and np.all(f['devices'][at]==lock['device_codes'].index(r['device_id']))
        roles=assign(f['group_id']);indices=partition_indices(roles);w=reader.load(sample['weights_path'],['weights'],'FIT_weights')['weights']
        assert array_sha(w)==sample['weights_array_sha256'] and len(w)==sample['rows']
        # Independent scalar SHA computation and Counter/set support, not assign().
        expected=np.array([0 if (v:=int(hashlib.sha256(('v46|seed44|group|'+str(int(g))).encode()).hexdigest(),16)%5)==0 else 1 if v==1 else 2 for g in f['group_id']],np.uint8)
        np.testing.assert_array_equal(roles,expected)
        source_codes=[lock['device_codes'].index(d) for d in fold['fit_devices']];report=summarize(f,roles,source_codes)
        independent_counts=Counter();independent_groups=defaultdict(set)
        for role,y,g in zip(roles,f['classes'],f['group_id']):independent_counts[int(role),int(y)]+=1;independent_groups[int(role),int(y)].add(int(g))
        for r in report['class_support']:
            key=NAMES.index(r['role']),CLASSES.index(r['class_id']);assert (r['rows'],r['groups'])==(independent_counts[key],len(independent_groups[key]))
        dst=out/name;dst.mkdir();payload={'local_roles':roles};weight_hashes={}
        for role,idx in indices.items():
            payload[role+'_indices']=idx;sub=subset_weights(w,idx);np.testing.assert_array_equal(sub,w[idx]);payload[role+'_weights']=sub;weight_hashes[role]=array_sha(sub)
        combined=np.concatenate(list(indices.values()));np.testing.assert_array_equal(np.sort(combined),np.arange(len(w)))
        np.savez_compressed(dst/'partitions_and_weights.npz',**payload)
        identity=dict(fold_id=name,rows_path=sample['rows_path'],rows_sha256=sha(ROOT/sample['rows_path']),full_weights_path=sample['weights_path'],full_weights_sha256=sha(ROOT/sample['weights_path']),
            row_count=len(w),roles_sha256=array_sha(roles),subset_weights_sha256=weight_hashes,partition_file_sha256=sha(dst/'partitions_and_weights.npz'),global_roles_unchanged=True,feasible=report['feasible'])
        put(dst/'identity.json',identity);reports.append(dict(fold_id=name,held_device=fold['evaluation_devices'][0],**report));seals.append(identity)
    decision=dict(version=46,feasible_all_folds=all(r['feasible'] for r in reports),folds_passed=sum(r['feasible'] for r in reports),folds=3,
        new_fit=False,new_predict=False,depth_chosen=False,reroll_permitted=False,latest_trained_model=44,reference_version=10)
    put(out/'feasibility_report.json',reports);put(out/'decision.json',decision);put(out/'all_partitions_frozen.json',dict(folds=seals,not_official_CAL_or_EVAL=True,training_started=False))
    put(out/'input_access.json',dict(events=reader.events,rawfeatures_CAL_EVAL_scores_modelobjects_outer4_opened=False))
    verify_lock();put(out/'completion.json',dict(version=46,status='P0_complete_metadata_only',execution_lock_sha256=sha(BASE/'execution_lock.json'),files={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()}))
    print(json.dumps(dict(stage='v46_preparation_complete',**decision)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);a=p.parse_args();{'prepare':prepare,'run':run}[a.stage]()
