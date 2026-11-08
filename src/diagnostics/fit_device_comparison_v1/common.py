from pathlib import Path
import shutil,json
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from measurements_4_6_v1.run import verify_manifest
from rf_inner_device_v4.common import OUT as FIT3,BASE,INPUTS,JOBS,key,verify as verify3
from rf_multical_v5.common import OUT as FIT2,verify as verify2,dataset_unchanged

OUT=ROOT/'results/fit_device_comparison_v1'
PROTOCOL=ROOT/'FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md'


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing paired comparison')
    a,b=verify3(),verify2();verify_manifest(FIT3/'REPORT_MANIFEST.json');verify_manifest(FIT2/'REPORT_MANIFEST.json');dataset_unchanged()
    sources=[*sorted((ROOT/'fit_device_comparison_v1').glob('*.py')),*sorted((ROOT/'tests_fit_device_comparison_v1').glob('*.py')),PROTOCOL,FIT3/'REPORT_MANIFEST.json',FIT2/'REPORT_MANIFEST.json']
    OUT.mkdir()
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(jobs=JOBS,pairs=60,runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},fit3_experiment_sha256=a['sha256'],fit2_experiment_sha256=b['sha256'],
        no_fit=True,no_new_inference=True,outer_test=False,source_cutoff_policy='same first calibration device, exact benign max-block budget 1%',
        primary_fixed_unmatched='not matched to fit3; references verified fit2 subset of fit3',previous_results_already_seen=True,model_selection=False)
    lock['sha256']=digest(lock);write_json(OUT/'analysis_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'analysis_lock.json'));verify3();verify2();assert lock['runtime']==runtime_versions()
    for p,h in lock['bindings'].items():assert sha256(p)==h,p
    return lock
