import json,shutil
from importlib.metadata import version
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_source_diversity_v34.common import OUT as V34,V33,V30,V23,verify as verify34,load_npz,META

OUT=ROOT/'results/source_diversity_v35';SOURCE=ROOT/'src/diagnostics/source_diversity_v35'
PROTOCOL=ROOT/'docs/protocols/SOURCE_DIVERSITY_V35_DIAGNOSTIC_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Existing diagnostic preserved')
    p=verify34(deep=True);manifest=verify_record(read_json(V34/'REPORT_MANIFEST.json'))
    for rel,h in manifest['files'].items():assert sha256(ROOT/rel)==h,rel
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/source_diversity_v35').glob('*.py')),PROTOCOL]
    deps=[ROOT/n for n in ('src/diagnostics/binary_new_fp_v31/run.py','src/diagnostics/binary_new_fp_v31/methods.py',
                          'src/diagnostics/feature_coverage_v20/methods.py')]
    bindings=dict(p['bindings']);bindings.update({str(f):sha256(f) for f in [*sources,*deps,V34/'REPORT_MANIFEST.json']})
    cache=dict(p['cache_inputs']);cache.update({str(ROOT/rel):h for rel,h in manifest['files'].items()})
    OUT.mkdir()
    for f in sources:
        dst=OUT/'source_snapshot'/f.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
    lock=dict(version=35,folds=p['folds'],files=p['files'],mask_indices=p['mask_indices'],
              feature_names=read_json(ROOT/'results/multidevice_preparation_v1/feature_schema.json')['feature_names'],
              expected_Ennio_FP=226,expected_Ennio_FP_patterns=69,expected_lost_attack_rows=13,expected_recovered_attack_rows=3,
              controls='Ennio stableTN226 blockmatched RNG[44,35,block]; lost sameclass retainedTP control, sameblock then nearest rawrow',
              distance='source4 selected FIT benign empirical midrank 85features; Euclidean/sqrt85; referencegroup representatives',
              diagnostic_probability_model_row_pairs=58,probabilities_only_frozen_models=True,
              no_new_score_bundles=True,new_models=0,new_thresholds=0,fit_authorized=False,
              source_EVAL_references_forbidden=True,association_only=True,posthoc_development=True,
              dataset_modified=False,AE_modified=False,current_reference_changed=False,outer_validation_or_test=False,
              runtime=runtime_versions(),scipy_version=version('scipy'),bindings=bindings,cache_inputs=cache)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock)
    print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)


def verify(deep=False):
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));assert lock['runtime']==runtime_versions() and lock['scipy_version']==version('scipy')
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    if deep:
        for p,h in lock['cache_inputs'].items():assert sha256(p)==h,p
    return lock


def save(name,rows):
    from src.common import write_csv
    write_json(OUT/(name+'.json'),rows)
    if rows:write_csv(OUT/(name+'.csv'),rows,fields=list(dict.fromkeys(k for r in rows for k in r)))
