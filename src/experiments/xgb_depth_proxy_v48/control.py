from pathlib import Path
import argparse,importlib.metadata,json,re,shutil
from .common import read,put,sha,record,checked_record

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_depth_proxy_v48';P47=ROOT/'results/xgb_group_stratified_v47'
HELPERS=['src/experiments/rf_benign_density_coverage_v42_p2/loader.py','src/experiments/rf_xgb_v44_p1/contracts.py']
PROTOCOL='docs/protocols/XGB_DEPTH_PROXY_V48_IMPLEMENTATION_TH.md'
def assert_test_workspace_unsealed(folder):
    if (Path(folder)/'implementation_lock.json').exists():raise FileExistsError('Frozen test receipts preserved; create a new implementation revision to test again')
def source_hashes():
    paths=[*sorted(Path(__file__).parent.glob('*.py')),*sorted((ROOT/'tests/experiments/xgb_depth_proxy_v48').glob('*.py')),
        ROOT/'scripts/experiments/run_xgb_depth_proxy_v48.py',ROOT/PROTOCOL,*[ROOT/p for p in HELPERS]]
    return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}


def build_template():
    # JSON and bytes only; never np.load a real array in implementation preparation.
    manifest=read(P47/'REPORT_MANIFEST.json')['files'];handoff=read(P47/'PILOT_HANDOFF.json')
    for p in [P47/'PILOT_HANDOFF.json',P47/'PILOT_METRIC_CONTRACT_TH.md',P47/'preparation_001/all_partitions_frozen.json']:
        if sha(p)!=manifest[p.relative_to(ROOT).as_posix()]:raise ValueError('Sealed47handoff changed')
    if not handoff['data_readiness_passed'] or handoff['training_started'] or handoff['official_CAL_EVAL_permitted']:raise ValueError('Unexpected47readiness')
    frozen=read(ROOT/handoff['frozen_partitions_path']);old=read(P47/'execution_lock.json');samples=[]
    for sample in frozen['folds']:
        spec=dict(sample,partition_path=f"results/xgb_group_stratified_v47/preparation_001/{sample['fold_id']}/partitions_and_weights.npz")
        samples.append(spec)
    p44=ROOT/'results/rf_xgb_v44/P2_inputs_001/all_inputs_frozen.json';inputs44=read(p44);metadata_manifest=ROOT/inputs44['manifest_path']
    if sha(metadata_manifest)!=inputs44['manifest_sha256']:raise ValueError('Role-scoped feature-manifest changed')
    if sha(ROOT/handoff['runtime_lock_path'])!=handoff['runtime_lock_sha256']:raise ValueError('Pinned native runtime changed')
    return dict(mode='real',real_training_allowed=False,rounds=300,parameters=handoff['candidate_parameters'],
        folds=[dict(fold_id=f['fold_id'],fit_devices=f['fit_devices']) for f in old['folds']],samples=samples,
        dataset_manifest_path=inputs44['manifest_path'],dataset_manifest_sha256=inputs44['manifest_sha256'],
        parent47_handoff_sha256=sha(P47/'PILOT_HANDOFF.json'),runtime_lock_path=handoff['runtime_lock_path'],runtime_lock_sha256=handoff['runtime_lock_sha256'],
        official_CAL_EVAL_permitted=False,no_early_stopping=True,no_weight_recompute=True,no_old_fullFIT_control=True)


def prepare():
    if (BASE/'implementation_lock.json').exists():raise FileExistsError('Implementation edition preserved')
    tests=read(BASE/'synthetic_test_record.json');code=source_hashes()
    if not tests['successful'] or tests['tests_run']<68 or tests['real_arrays_opened'] or tests['real_training_started']:raise ValueError('Synthetic tests must pass')
    if tests['source_test_hashes_before']!=code or tests['source_test_hashes_after']!=code:raise ValueError('Source changed since tests')
    template=build_template();put(BASE/'REAL_RUN_TEMPLATE.json',template)
    record(BASE/'implementation_lock.json',dict(version=48,stage='tested_synthetic_only_before_real',code_hashes=code,
        tests_sha256=sha(BASE/'synthetic_test_record.json'),template_sha256=sha(BASE/'REAL_RUN_TEMPLATE.json'),
        parent47_manifest_sha256=sha(P47/'REPORT_MANIFEST.json'),runtime_lock_sha256=template['runtime_lock_sha256'],
        real_training_started=False,real_execution_lock_created=False,latest_trained_model=44,research_reference=10))
    for rel,h in code.items():
        dst=BASE/'source_snapshot'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,dst)
    print(json.dumps(dict(stage='implementation48_frozen',tests=tests['tests_run'],real_training_started=False)))


def verify_implementation():
    lock=checked_record(BASE/'implementation_lock.json')
    for rel,h in lock['code_hashes'].items():
        if sha(ROOT/rel)!=h:raise ValueError('Frozen implementation changed:'+rel)
    if sha(BASE/'synthetic_test_record.json')!=lock['tests_sha256'] or sha(BASE/'REAL_RUN_TEMPLATE.json')!=lock['template_sha256']:raise ValueError('Tests/template changed')
    if sha(P47/'REPORT_MANIFEST.json')!=lock['parent47_manifest_sha256']:raise ValueError('Parent47manifest changed')
    if build_template()!=read(BASE/'REAL_RUN_TEMPLATE.json'):raise ValueError('Realtemplate no longer matches47')
    return lock


def future_directory(relative):
    p=(ROOT/relative).resolve()
    if not p.is_relative_to((ROOT/'results').resolve()) or not re.fullmatch(r'xgb_depth_proxy_v[0-9]+',p.name) or int(p.name.rsplit('v',1)[1])<49:raise PermissionError('Realrun requires new49+ results versiondirectory')
    return p


def freeze_real(run_directory,allow_real_fit=False):
    if not allow_real_fit:raise PermissionError('Current scope is implementation-only; explicit real-fit action required')
    verify_implementation();folder=future_directory(run_directory)
    if folder.exists():raise FileExistsError('Previous realrun preserved')
    contract=read(BASE/'REAL_RUN_TEMPLATE.json');contract['real_training_allowed']=True;folder.mkdir()
    record(folder/'REAL_EXECUTION_LOCK.json',dict(implementation48_sha256=sha(BASE/'implementation_lock.json'),contract=contract,stage='locked_before_real_features_or_training'))
    print(json.dumps(dict(stage='real_execution_lock_created',directory=str(folder))))


def run_real(run_directory):
    verify_implementation();folder=future_directory(run_directory);lock=checked_record(folder/'REAL_EXECUTION_LOCK.json')
    if lock['implementation48_sha256']!=sha(BASE/'implementation_lock.json'):raise ValueError('Foreign implementation')
    expected=read(BASE/'REAL_RUN_TEMPLATE.json');expected['real_training_allowed']=True
    if lock['contract']!=expected:raise ValueError('Executioncontract changed')
    from .workflow import execute
    execute(ROOT,lock['contract'],folder/'pilot_001');verify_implementation()


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True);sub.add_parser('prepare');sub.add_parser('verify')
    f=sub.add_parser('freeze-real');f.add_argument('--run-directory',required=True);f.add_argument('--allow-real-fit',action='store_true')
    r=sub.add_parser('run-real');r.add_argument('--run-directory',required=True);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='verify':print(json.dumps(verify_implementation(),indent=2))
    elif a.action=='freeze-real':freeze_real(a.run_directory,a.allow_real_fit)
    else:run_real(a.run_directory)
