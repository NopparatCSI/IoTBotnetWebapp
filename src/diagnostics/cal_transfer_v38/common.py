import json,shutil
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_benign_coverage_v37.common import OUT as V37,V36,V34,V30,V23,verify as verify37,load_npz,META
OUT=ROOT/'results/cal_transfer_v38';SOURCE=ROOT/'src/diagnostics/cal_transfer_v38'
PROTOCOL=ROOT/'docs/protocols/CAL_TRANSFER_V38_DIAGNOSTIC_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Existing calibration-transfer diagnostic preserved')
    p=verify37(deep=True);manifest=verify_record(read_json(V37/'REPORT_MANIFEST.json'))
    for rel,h in manifest['files'].items():assert sha256(ROOT/rel)==h,rel
    assert read_json(V37/'integrity.json')['status']=='passed'
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/cal_transfer_v38').glob('*.py')),PROTOCOL]
    bindings=dict(p['bindings']);bindings.update({str(f):sha256(f) for f in [*sources,V37/'REPORT_MANIFEST.json']})
    cache=dict(p['cache_inputs']);cache.update({str(ROOT/rel):h for rel,h in manifest['files'].items()})
    OUT.mkdir()
    for f in sources:
        dst=OUT/'source_snapshot'/f.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
    lock=dict(version=38,folds=p['folds'],models=['V36','V37'],original_train_devices=p['original_train_devices'],
              score_policy='cached V36 hybrid and V37 coverage probabilities only; exactly aligned same CAL/EVAL rows',
              frozen_cut_policy='only existing V36/V37 deployed experiment cuts; no EVAL-derived threshold',
              diagnostic_source_CAL_orderstats=True,diagnostic_leave_one_CAL_source=True,
              leave_CAL_source_still_seen_in_model_FIT=True,choose_threshold_or_policy_from_EVAL=False,
              selected_or_deployed_new_cutoffs=0,new_models=0,new_score_bundles=0,new_model_predictions=0,
              fit_authorized=False,feature_selection_changed=False,sampling_changed=False,
              posthoc_development=True,association_only=True,current_reference_changed=False,
              dataset_modified=False,AE_modified=False,outer_validation_or_test=False,
              runtime=runtime_versions(),bindings=bindings,cache_inputs=cache)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock)
    print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=0)),flush=True)


def verify(deep=False):
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    return lock


def scored(version,name,device,role):return (V36 if version=='V36' else V37)/'scores'/name/('hybrid' if version=='V36' else 'coverage')/device/role/'scores.npz'
def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
