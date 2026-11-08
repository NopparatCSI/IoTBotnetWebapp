from pathlib import Path
import hashlib,json,platform,shutil
import importlib.metadata
import numpy as np
from src.experiments.rf_benign_density_coverage_v42_p2.loader import BoundReader,array_sha,sha
from src.experiments.rf_benign_density_coverage_v42_p3.access import identity
from .native import shared_weights,native_params
from .contracts import xgb_params

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/rf_xgb_v44'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)


def main():
    target=BASE/'P2_inputs_001';target.mkdir(exist_ok=False)
    tests=read(BASE/'P1_implementation_001/synthetic_test_record.json');assert tests['successful'] and tests['tests_run']==24
    p0=read(BASE/'P0_metadata_lock.json')
    for p,h in p0['bindings'].items():assert sha(ROOT/p)==h,p
    source_files=[*Path(__file__).parent.glob('*.py'),*(ROOT/'tests/experiments/rf_xgb_v44_p1').glob('*.py'),ROOT/'scripts/experiments/run_rf_xgb_v44.py']
    helpers=['src/experiments/rf_benign_density_coverage_v42_p2/loader.py','src/experiments/rf_benign_density_coverage_v42_p3/access.py',
        'src/experiments/rf_xgb_v44/feasibility.py']
    runtime=read(BASE/'runtime_preparation/RUNTIME_LOCK.json')
    assert platform.python_version()==runtime['python']
    for n,v in runtime['base_versions'].items():assert importlib.metadata.version(n)==v
    assert importlib.metadata.version('xgboost')==runtime['xgboost_version']
    for rel,h in runtime['files'].items():assert sha(BASE/'runtime_preparation'/rel)==h
    protocol=ROOT/'docs/protocols/RF_XGB_V44_PREPARATION_TH.md';addendum=ROOT/'docs/protocols/RF_XGB_V44_NATIVE_API_ADDENDUM_TH.md'
    manifest=ROOT/'results/rf_benign_density_coverage_v42/revisions/P2_selection_001/input_manifest.json'
    for p in [protocol,addendum,manifest,BASE/'runtime_preparation/RUNTIME_LOCK.json',BASE/'P0_metadata_lock.json',BASE/'P0_METADATA_INDEPENDENT_AUDIT.json',BASE/'P1_implementation_001/synthetic_test_record.json']:
        source_files.append(p)
    rf=read(ROOT/'results/rf_benign_diversity_v36/experiment_lock.json')['RF_parameters'].copy();rf['class_weight']=None
    put(BASE/'P2_execution_lock.json',dict(version=44,stage='before_FIT_feature_access',P0_samples=p0['samples'],folds=p0['folds'],RF_parameters=rf,
        xgb_sklearn_style_recipe=xgb_params(),xgb_native_parameters=native_params(),num_boost_round=300,mask_indices=list(range(30)),
        bindings={p.relative_to(ROOT).as_posix():sha(p) for p in source_files},helper_hashes={p:sha(ROOT/p) for p in helpers},
        metadata_input_bindings=p0['bindings'],runtime=runtime,weight_policy='float64_ratio_to_float32_canonical_to_shared_float64',
        new_models_planned=6,training_started=False,CAL_EVAL_numerical_access_permitted=False))
    reader=BoundReader(ROOT,read(manifest));reader.preflight_bytes();samples=[]
    for item in p0['samples']:
        name=item['fold_id'];path=ROOT/item['path'];assert sha(path)==p0['bindings'][item['path']]
        with np.load(path,allow_pickle=False) as z:f={k:z[k] for k in ('file_id','row_index','classes','devices','group_id','blocks')}
        ident=read(path.parent/'identity.json');x=reader.fit_features(f)
        assert array_sha(x)==ident['raw_feature_sha256'] and identity(f)==ident['identity_sha256']
        w=shared_weights(f['classes']);counts={int(c):int(np.sum(f['classes']==c)) for c in range(11)}
        independent=np.array([float(np.float32(len(w)/(11*counts[int(c)]))) for c in f['classes']],np.float64)
        np.testing.assert_array_equal(w,independent)
        dst=target/name;dst.mkdir();np.save(dst/'shared_weights.npy',w,allow_pickle=False)
        samples.append(dict(fold_id=name,rows_path=item['path'],rows_sha256=sha(path),rows=len(w),groups=ident['groups'],
            identity_sha256=identity(f),raw_feature_sha256=array_sha(x),weights_path=(dst/'shared_weights.npy').relative_to(ROOT).as_posix(),
            weights_file_sha256=sha(dst/'shared_weights.npy'),weights_array_sha256=array_sha(w),
            class_weight_mass={str(c):float(w[f['classes']==c].sum()) for c in range(11)},all_selected_groups_role_FIT=True))
        del x
    put(target/'all_inputs_frozen.json',dict(version=44,stage='FIT36_features_and_shared_weights_verified_before_training',samples=samples,
        manifest_path=manifest.relative_to(ROOT).as_posix(),manifest_sha256=sha(manifest),folds=p0['folds'],
        cohort_bindings_path='results/rf_benign_density_coverage_v42/P2_selection_001/all_inputs_frozen.json',
        cohort_bindings_sha256=sha(ROOT/'results/rf_benign_density_coverage_v42/P2_selection_001/all_inputs_frozen.json'),
        source_CAL_only=True,no_tuning_no_earlystop=True,training_started=False))
    put(target/'input_access.json',dict(events=reader.events,FIT_feature_rows=sum(s['rows'] for s in samples),CAL_EVAL_feature_rows=0,outer4_numerical_arrays_opened=False))
    put(target/'completion.json',dict(version=44,status='FIT_and_weights_frozen_not_trained',execution_lock_sha256=sha(BASE/'P2_execution_lock.json'),
        files={p.relative_to(target).as_posix():sha(p) for p in sorted(target.rglob('*')) if p.is_file()}))
    for p in source_files:
        dst=BASE/'P1_implementation_001/source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    print(json.dumps(dict(stage='v44_P2_inputs_frozen',samples=len(samples),FIT_rows=sum(s['rows'] for s in samples),CAL_EVAL_feature_rows=0,training_started=False)))


if __name__=='__main__':main()
