import json, shutil
from pathlib import Path
from src.common import ROOT, CLASSES, read_json, write_json, digest
from src.benchmark_protocol import sha256, verify_record, runtime_versions
from src.experiments.rf_class_confidence_v27.common import OUT as V27, V26, V25, V24, V23, verify as verify27, load_npz, derived_folder
from src.experiments.rf_multisource_cal_v25.common import assignments, verify_manifest, dataset_unchanged, cal_score

OUT = ROOT/'results/margin_lost_attacks_v28'
SOURCE = ROOT/'src/diagnostics/margin_lost_attacks_v28'
PROTOCOL = ROOT/'docs/protocols/MARGIN_LOST_ATTACKS_V28_PROTOCOL_TH.md'
META = ('classes','devices','file_id','row_index','group_id','blocks')


def prepare():
    if OUT.exists(): raise FileExistsError('Existing diagnostic preserved')
    p = verify27(deep=True); verify_manifest(V27/'REPORT_MANIFEST.json'); dataset_unchanged()
    p25 = read_json(V25/'experiment_lock.json')
    files = [*sorted(SOURCE.glob('*.py')), *sorted((ROOT/'tests/experiments/margin_lost_attacks_v28').glob('*.py')), PROTOCOL]
    bindings = dict(p['bindings'])
    bindings.update({str(ROOT/rel):h for rel,h in read_json(V27/'REPORT_MANIFEST.json')['files'].items()})
    bindings[str(V27/'REPORT_MANIFEST.json')] = sha256(V27/'REPORT_MANIFEST.json')
    bindings.update({str(f):sha256(f) for f in files})
    OUT.mkdir()
    for f in files:
        dest=OUT/'source_snapshot'/f.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dest)
    lock=dict(version=28,parent_manifest_sha256=read_json(V27/'REPORT_MANIFEST.json')['sha256'],
              model=p['model'],files=p25['files'],fit_devices=p25['definition']['fit_devices'],
              source_sets=p['source_sets'],mask_indices=p25['mask_indices'],
              feature_names=read_json(V26/'diagnostic_lock.json')['feature_schema'],
              expected_lost_rows=6,expected_controls=6,
              query_definition='V27 benign_margin attack_lost_TP; control same device/class, prefer same block, nearest old score, distinct row, file/raw tie break',
              distance_basis='selected coverage FIT all classes empirical-midrank percentiles, active85, Euclidean/sqrt85, unique groups per reference',
              references=['selected_FIT_benign','selected_FIT_any_attack','selected_FIT_same_class','full_FIT_same_class','source_CAL_benign'],
              runtime=runtime_versions(),bindings=bindings,cache_inputs=p['cache_inputs'],
              new_models=0,new_thresholds=0,model_inference_scope='12 diagnostic query rows, full 11-class probabilities; no refit',
              posthoc_development=True,causal_claim=False,outer_validation_or_test=False,
              dataset_modified=False,current_reference_changed=False,auto_promote=False)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock)
    print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)


def verify(deep=False):
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items(): assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items(): assert sha256(p)==h,p
    assert sha256(lock['model']['model_path'])==lock['model']['model_sha256']
    return lock


def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows: write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
