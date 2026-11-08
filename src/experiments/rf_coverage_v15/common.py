import json,shutil
from pathlib import Path
import sklearn.ensemble._forest as forest
import sklearn.utils.class_weight as class_weight_module
from src.common import ROOT,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from rf_group_mask_v10.common import OUT as PARENT,PARENT as ORIGINAL,BASE,INPUTS,JOB,key,verify as verify10
from coverage_diagnostics_v14.main import verify as verify14
from rf_pattern_v3.common import seal,check
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest

OUT=ROOT/'results/rf_coverage_v15'
SOURCE=ROOT/'src/experiments/rf_coverage_v15'
PROTOCOL=ROOT/'docs/protocols/RF_COVERAGE_V15_PROTOCOL_TH.md'
FAMILY='mask_coverage'
HASH_ROOT=ROOT/'results/coverage_diagnostics_v14/hashes'
FIELDS=('classes','devices','file_id','row_index','blocks')


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing experiment')
    parent=verify10();verify14();dataset_unchanged()
    for stage in [PARENT,ORIGINAL,ROOT/'results/rf_masked_weights_v13',ROOT/'results/coverage_diagnostics_v14']:
        verify_manifest(stage/'REPORT_MANIFEST.json')
    control=verify_record(read_json(ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json'))
    assert control['family']=='mask_mih' and control['max_features']=='sqrt'
    sources=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/rf_coverage_v15').glob('*.py')),PROTOCOL,
        ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'configs/compat/runtime_layout.json',
        ROOT/'docs/organization/migration_v2/DOCUMENT_LOCATIONS.json',ROOT/'results/coverage_diagnostics_v14/REPORT_MANIFEST.json',
        PARENT/'REPORT_MANIFEST.json',ROOT/'results/coverage_diagnostics_v14/NEXT_STEP_PROPOSAL_TH.md',
        ROOT/'src/experiments/rf_masked_weights_v13/methods.py']
    m=read_json(INPUTS/key(JOB)/'split_manifest.json');inventory=read_json(BASE/'implementation_lock.json')['inventory']
    sources.extend(HASH_ROOT/f"file_{r['file_id']:03d}.npz" for r in inventory if m['devices'][r['device_id']]=='train')
    OUT.mkdir()
    for p in sources:
        if p.suffix in ('.py','.md'):
            dest=OUT/'source_snapshot'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
    dependencies=[Path(forest.__file__).resolve(),Path(class_weight_module.__file__).resolve()]
    lock=dict(job=JOB,fitsets=parent['fitsets'],routes=parent['routes'],runtime=runtime_versions(),mask_indices=parent['mask_indices'],
        bindings={str(p):sha256(p) for p in sources},candidate=FAMILY,training_change='only TCP/UDP row selection',
        dependencies={str(p):sha256(p) for p in dependencies},
        targets=['gafgyt_tcp','gafgyt_udp'],budget_per_target_source=2000,seed_rule='default_rng([44,file_id,15])',
        same_RF_parameters_labels_file_counts_schema_mask=True,new_models=10,new_score_bundles=20,
        frozen_reference_cohorts_for_primary_comparison=True,joint_raw_and_masked_cohorts_required_for_novelty_claim=True,
        all_ten_samples_frozen_before_fit=True,outer_test=False,AE_modified=False,dataset_modified=False,old_models_replaced=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock)
    print(json.dumps(dict(status='prepared',sha256=lock['sha256'],new_models=10)),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'));verify10();verify14()
    assert lock['runtime']==runtime_versions()
    for p,h in {**lock['bindings'],**lock['dependencies']}.items():assert sha256(p)==h,p
    return lock
