"""Accept implementation with synthetic solvers and fixed-cut real metadata only."""
from pathlib import Path
import ast
import io
import unittest
from .inputs import ROOT,BASE,load_inputs,require
from .methods import real_search_calls
from src.diagnostics.cal_group_bootstrap_v39.storage import write_json,read_record,sha256,runtime,safe_path

SOURCE='src/diagnostics/cal_group_stress_v40'
TESTS='tests/experiments/cal_group_stress_v40'
IMPL=BASE+'/stage_B_implementation_001'
CANDIDATE=BASE+'/stage_B_candidate_001'


def source_bindings(root=ROOT):
    root=Path(root)
    paths=[*sorted((root/SOURCE).glob('*.py')),*sorted((root/TESTS).glob('*.py')),root/SOURCE/'README.md',
        root/'docs/protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md',root/BASE/'candidate_protocol_lock.json',
        root/'src/diagnostics/cal_group_bootstrap_v39/inputs.py',root/'src/diagnostics/cal_group_bootstrap_v39/storage.py']
    return {p.relative_to(root).as_posix():sha256(p) for p in paths}


def source_safety(root=ROOT):
    count=0
    for path in (Path(root)/SOURCE).glob('*.py'):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node,ast.Call):
                name=node.func.attr if isinstance(node.func,ast.Attribute) else node.func.id if isinstance(node.func,ast.Name) else ''
                require(name not in {'fit','predict','predict_proba','decision_function','multinomial','default_rng','draw_multiplicities'},'Training/inference/RNG call forbidden')
            if isinstance(node,ast.Import):require(all(n.name.split('.')[0] not in {'sklearn','joblib','pickle'} for n in node.names),'Model import forbidden')
            if isinstance(node,ast.ImportFrom):
                require(not any(n in (node.module or '') for n in ('sklearn','joblib','pickle','cal_transfer_v38.run','rf_benign_coverage_v37.run')),'Model/EVAL helper import forbidden')
        count+=1
    return count


def verify(root=ROOT):
    root=Path(root);manifest=read_record(root/IMPL/'IMPLEMENTATION_MANIFEST.json')
    for name,h in manifest['files'].items():require(sha256(safe_path(root,name))==h,'Accepted artifact changed: '+name)
    record=read_record(root/IMPL/'implementation_lock.json')
    require(record['status']=='ready_for_CAL_calculation_not_executed','Implementation is not accepted')
    require(record['runtime']==runtime() and record['source_bindings']==source_bindings(root),'Frozen implementation/runtime changed')
    for name,h in {**record['source_bindings'],**record['input_bindings']}.items():require(sha256(safe_path(root,name))==h,'Frozen source/input changed: '+name)
    source_safety(root)
    return record


def check(root=ROOT):
    root=Path(root);folder=root/IMPL
    if folder.exists():raise FileExistsError('Existing implementation acceptance preserved; use verify')
    require(not (root/CANDIDATE).exists(),'Candidate output already exists')
    before=source_bindings(root);decision,folds,inputs,baseline,loaded=load_inputs(root)
    require(real_search_calls()==0,'Real CAL solver has already been used in this check process')
    ast_count=source_safety(root)
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in (
        'tests.experiments.cal_group_stress_v40.test_methods','tests.experiments.cal_group_stress_v40.test_pipeline'))
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    require(result.wasSuccessful(),'Synthetic acceptance tests failed:\n'+log.getvalue())
    require(real_search_calls()==0,'Real CAL search occurred during acceptance')
    require(before==source_bindings(root),'Source changed during acceptance')
    for name,h in inputs.items():require(sha256(safe_path(root,name))==h,'Input changed during acceptance')
    require(not (root/CANDIDATE).exists(),'Acceptance must not create actual candidate output')
    folder.mkdir()
    with (folder/'unit_tests.txt').open('x',encoding='utf-8',newline='\n') as stream:stream.write(log.getvalue())
    write_json(folder/'fixed_original_cut_CAL_checks.json',baseline)
    write_json(folder/'input_access.json',dict(npz_paths_loaded=loaded,V37_source_CAL_score_bundles=12,
        V36_score_bundles_loaded=0,EVAL_score_bundles_loaded=0,models_loaded=0))
    record=write_json(folder/'implementation_lock.json',dict(status='ready_for_CAL_calculation_not_executed',version=40,stage='B_implementation_acceptance',
        model_version=37,reference_version=10,runtime=runtime(),source_bindings=before,input_bindings=inputs,
        candidate_protocol_sha256=decision['protocol_sha256'],candidate_decision_canonical_digest=decision['sha256'],
        tests_run=result.testsRun,test_failures=len(result.failures),test_errors=len(result.errors),
        source_AST_modules_checked=ast_count,source_CAL_score_bundles_verified=12,original_fixed_cut_block_constraints=60,
        fold_source_group_counts={f.name:len(f.universe) for f in folds},
        original_group_roles_and_source_exclusion_verified=True,original_support_minimum=1000,
        real_CAL_cut_search_calls=real_search_calls(),candidate_cutoffs=0,candidate_EVAL_metrics=0,
        new_models=0,new_predictions=0,new_draws=0,EVAL_used=False,dataset_modified=False,reference_changed=False,
        ready_for_step_2_CAL_only=True,ready_for_production=False),sealed=True)
    for name in before:
        dest=folder/'source_snapshot'/name;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as stream:stream.write((root/name).read_bytes())
    text=(f'# ตรวจรับโปรแกรม candidate รุ่น40 ขั้นB\n\n**ผ่านข้อ1 พร้อมทำข้อ2เฉพาะCAL** ยังไม่คำนวณcandidatecutหรือประเมินEVAL\n\n'
        f'ผ่าน{result.testsRun}deterministicunit/integrationtests ใช้binaryfeasibilityเทียบexpandedrowsและindependentdescendingrank '
        'รวมglobalgroupsข้ามsource/block, หลายแถวต่อกลุ่ม, exactties/nextafter/>=, budgetปรับตามN, support999/1000และdegeneratecase\n\n'
        'อ่านCALรุ่น37จริง12bundlesเพื่อตรวจmetadata/roles/sourceexclusion/60originalfixed-cutFPbudgetsเท่านั้น '
        'real-dataexecutiongateป้องกันทั้งsolverและindependentaudit จำนวนrealcutsearch/candidatecut/EVALmetricsยังเป็น0 '
        'โมเดลฝึกล่าสุด37และreference10เดิม ไม่สุ่ม/ฝึก/predictใหม่\n\n'
        '[ผลทดสอบ](./unit_tests.txt) · [inputaccess](./input_access.json) · [baselinechecks](./fixed_original_cut_CAL_checks.json) · [lock](./implementation_lock.json)\n')
    with (folder/'READINESS_REPORT_TH.md').open('x',encoding='utf-8',newline='\n') as stream:stream.write(text)
    write_json(folder/'IMPLEMENTATION_MANIFEST.json',dict(status='sealed_implementation_no_real_candidate_cuts',implementation_digest=record['sha256'],
        files={p.relative_to(root).as_posix():sha256(p) for p in sorted(folder.rglob('*')) if p.is_file()}),sealed=True)
    verify(root);return record
