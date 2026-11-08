from pathlib import Path
import argparse,shutil
from .workflow import execute
from src.experiments.xgb_depth_proxy_v48.common import read,put,sha,record,checked_record
from src.diagnostics.xgb_proxy_fp_v50.run import runtime
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_benign_mass_v53';PROTOCOL='docs/protocols/XGB_BENIGN_MASS_V53_PROTOCOL_TH.md'
def sources():
    paths=[*Path(__file__).parent.glob('*.py'),*(ROOT/'tests/experiments/xgb_benign_mass_v53').glob('*.py'),ROOT/PROTOCOL,ROOT/'scripts/experiments/run_benign_mass_v53.py',ROOT/'tests/experiments/xgb_depth_proxy_v48/fixture.py']
    inherited=read(ROOT/'results/xgb_depth_proxy_v48/implementation_lock.json')['code_hashes']
    paths.extend(ROOT/p for p in inherited if p.startswith('src/'));paths.extend([ROOT/'src/diagnostics/xgb_proxy_fp_v50/run.py',ROOT/'src/diagnostics/xgb_proxy_fp_v50/methods.py',ROOT/'src/diagnostics/xgb_proxy_fp_v50/audit.py',ROOT/'src/diagnostics/xgb_cal_transfer_v45/methods.py',ROOT/'src/diagnostics/xgb_cal_transfer_v45/audit.py'])
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(set(paths))}
def prepare():
    BASE.mkdir(exist_ok=True)
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Preserve53lock')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful'] and tests['source_hashes_before']==tests['source_hashes_after']==sources()
    c=read(ROOT/'results/xgb_depth_proxy_v48/REAL_RUN_TEMPLATE.json');c['real_training_allowed']=True;bindings=sources();baseline={}
    for sample in c['samples']:
        for p,h in [('rows_path','rows_sha256'),('partition_path','partition_sha256'),('full_weights_path','full_weights_sha256')]:assert sha(ROOT/sample[p])==sample[h];bindings[sample[p]]=sample[h]
    for fid in [f['fold_id'] for f in c['folds']]:
        rel=f'results/xgb_depth_proxy_v49/pilot_001/scores/{fid}/6/MODEL_DEV/scores.npz';h=read(ROOT/'results/xgb_depth_proxy_v49/REPORT_MANIFEST.json')['files'][rel];assert sha(ROOT/rel)==h;bindings[rel]=h
        cut=next(r['threshold'] for r in read(ROOT/'results/xgb_depth_proxy_v49/pilot_001/proxy_cutoffs.json') if r['fold_id']==fid and r['depth']==6);baseline[fid]=dict(path=rel,cut=cut,sha256=h)
    for rel in ['results/fit_normal_audit_v52/REPORT_MANIFEST.json','results/fit_normal_audit_v52/FACTS.json',c['dataset_manifest_path'],c['runtime_lock_path'],'models/research_reference/CURRENT_RESEARCH_REFERENCE.json']:
        bindings[rel]=sha(ROOT/rel)
    archived=[]
    for rel,h in read(ROOT/'results/fit_normal_audit_v52/current_document_bindings.json')['files'].items():
        assert sha(ROOT/rel)==h;dst=BASE/'documentation_before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(ROOT/rel,dst);archived.append(dict(path=rel,before_sha256=h,preserved_previous_edition=dst.relative_to(ROOT).as_posix()))
    put(BASE/'documentation_archive_before.json',dict(files=archived))
    record(BASE/'execution_lock.json',dict(version=53,stage='tested_before_candidate_training',contract=c,baseline=baseline,bindings=bindings,runtime=runtime(),
        tests_sha256=sha(BASE/'synthetic_test_record.json'),one_candidate_benign_multiplier=10,official_CAL_EVAL_outer4=False))
    print('53locked_after_synthetic_before_realtraining')
def verify_lock():
    lock=checked_record(BASE/'execution_lock.json');assert runtime()==lock['runtime']
    for rel,h in lock['bindings'].items():assert sha(ROOT/rel)==h,rel
    assert sha(BASE/'synthetic_test_record.json')==lock['tests_sha256'];return lock
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    if a.action=='prepare':prepare()
    else:lock=verify_lock();result=execute(ROOT,lock['contract'],lock['baseline'],BASE/'pilot_001');verify_lock();print(result)
