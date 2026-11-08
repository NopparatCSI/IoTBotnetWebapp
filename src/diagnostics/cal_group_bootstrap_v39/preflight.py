"""Implementation acceptance without generating any actual-CAL bootstrap draws."""
from pathlib import Path
import io
import unittest
from unittest.mock import patch
from .inputs import ROOT, PREP, load_cal, preparation, verify_preserved, require
from .audit import baseline, source_safety
from .storage import sha256, write_json, read_record, runtime, safe_path

CHECK = 'results/cal_group_bootstrap_v39/implementation_001'
SOURCE = 'src/diagnostics/cal_group_bootstrap_v39'
TESTS = 'tests/experiments/cal_group_bootstrap_v39'


def source_bindings(root=ROOT):
    paths = sorted((Path(root) / SOURCE).glob('*.py')) + sorted((Path(root) / TESTS).glob('*.py'))
    paths += [Path(root) / SOURCE / 'README.md']
    paths += sorted((Path(root) / PREP).glob('*.json'))
    plan, _, _ = preparation(root)
    paths.append(Path(root) / plan['protocol_path'])
    return {p.relative_to(root).as_posix(): sha256(p) for p in paths}


def verify_readiness(root=ROOT):
    root = Path(root); folder = root / CHECK
    manifest = read_record(folder / 'IMPLEMENTATION_MANIFEST.json')
    for name, h in manifest['files'].items():
        require(sha256(safe_path(root, name)) == h, 'Implementation artifact changed: ' + name)
    record = read_record(folder / 'implementation_lock.json')
    require(record['status'] == 'ready_before_actual_resampling', 'Implementation has not passed acceptance')
    require(record['runtime'] == runtime() and record['source_bindings'] == source_bindings(root), 'Implementation/runtime changed after acceptance')
    for name, h in record['source_bindings'].items():
        require(sha256(safe_path(root, name)) == h, 'Locked source/input changed: ' + name)
    plan, _, snapshot = preparation(root)
    verify_preserved(snapshot, root)
    require(record['protocol_plan_sha256'] == sha256(root / PREP / 'protocol_plan.json'), 'Protocol plan changed after acceptance')
    return record, manifest


def check(root=ROOT):
    root = Path(root); folder = root / CHECK
    if folder.exists():
        raise FileExistsError('Existing implementation acceptance preserved; use verify')
    before = source_bindings(root)
    plan, inventory, snapshot, folds, loaded = load_cal(root)
    preserved = verify_preserved(snapshot, root)
    scanned = source_safety(root / SOURCE)
    baseline_rows = baseline(folds, root)
    log = io.StringIO()
    from . import methods, pipeline
    original_draw = methods.draw_multiplicities; synthetic_sizes = []
    def synthetic_only(groups, fold_index, replicate_index):
        require(int(groups) < 64, 'Actual CAL group resampling is forbidden during implementation acceptance')
        synthetic_sizes.append(int(groups))
        return original_draw(groups, fold_index, replicate_index)
    with patch.object(methods, 'draw_multiplicities', side_effect=synthetic_only), \
         patch.object(pipeline, 'draw_multiplicities', side_effect=synthetic_only):
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in (
            'tests.experiments.cal_group_bootstrap_v39.test_methods',
            'tests.experiments.cal_group_bootstrap_v39.test_pipeline'))
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError('Implementation tests failed:\n' + log.getvalue())
    require(before == source_bindings(root), 'Source changed during acceptance')
    require(not safe_path(root, plan['future_paths']['output']).exists(), 'Actual run output already exists')
    after = verify_preserved(snapshot, root)
    folder.mkdir()
    with (folder / 'unit_tests.txt').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(log.getvalue())
    write_json(folder / 'baseline_all_ones.json', baseline_rows)
    write_json(folder / 'input_access.json', dict(npz_paths_loaded=loaded,
        CAL_score_bundles=len([x for x in loaded if x.endswith('/CAL/scores.npz')]),
        EVAL_or_outer_data_loaded=False, models_loaded=False))
    record = write_json(folder / 'implementation_lock.json', dict(
        status='ready_before_actual_resampling', planned_diagnostic=39, latest_trained_model=37,
        latest_completed_diagnostic=38, reference_parent_version=10, runtime=runtime(),
        protocol_plan_sha256=sha256(root / PREP / 'protocol_plan.json'), source_bindings=before,
        tests_run=result.testsRun, test_failures=len(result.failures), test_errors=len(result.errors),
        independent_baseline_block_order_statistics=120, original_cuts_bit_exact=6,
        original_bindings_bit_exact=True, source_AST_modules_checked=scanned,
        source_CAL_bundles_verified=24, group_universes={f.name: len(f.universe) for f in folds},
        protected_parent_files_before=preserved, protected_parent_files_after=after,
        actual_CAL_bootstrap_draws=0, actual_CAL_bootstrap_cutoffs=0,
        synthetic_draw_calls=len(synthetic_sizes), maximum_synthetic_group_universe=max(synthetic_sizes, default=0),
        synthetic_tests_only=True, new_models=0, new_predictions=0,
        dataset_modified=False, current_reference_changed=False,
        development_notes=['Initial synthetic file tests used an unwritable system temporary location; test temporary files now stay inside tools/_runtime with target-path verification.']), sealed=True)
    snapshot_folder = folder / 'source_snapshot'
    for name in before:
        src = root / name; dest = snapshot_folder / name; dest.parent.mkdir(parents=True, exist_ok=True)
        with src.open('rb') as source, dest.open('xb') as target:
            target.write(source.read())
    text = ('# ตรวจรับโปรแกรม CAL bootstrap แผนรุ่น39\n\n'
            'สถานะ: **โปรแกรมผ่านการตรวจรับก่อนสุ่มจริง** ไม่มีผล bootstrap ใหม่\n\n'
            f'ผ่าน {result.testsRun} tests ด้วยข้อมูลจำลอง ตรวจคะแนน source CAL 24 ชุด และคืนจุดตัดเดิม6ค่า/'
            'binding constraints ตรงทุกบิต พร้อม independent descending-rank audit 120 blocks\n\n'
            f'ตรวจ SHA ของหลักฐาน parent {after:,} ไฟล์ก่อน–หลังตรงเดิม ใช้เฉพาะ CAL score/metadata '
            'ในทางคำนวณ ไม่มี fit/predict/โหลดโมเดลหรือ EVAL เข้า bootstrap\n\n'
            'เลขรุ่น39ยังเป็นงานที่เตรียมไว้ รุ่นฝึกล่าสุด37 งานวินิจฉัยที่เสร็จล่าสุด38 reference10 '
            'ยังไม่เปลี่ยน dataset/selector/reference หรือ official cut\n\n'
            'ลำดับอนาคต: verify → generate-draws (ตรึงครบทุก fold) → analyze → audit '
            'ขั้นสุ่มจริงยังไม่ได้ดำเนินการ และไม่มีโฟลเดอร์ run_001\n\n'
            '[ผลทดสอบ](./unit_tests.txt) · [baseline](./baseline_all_ones.json) · '
            '[lock](./implementation_lock.json) · [input access](./input_access.json)\n')
    with (folder / 'READINESS_REPORT_TH.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(text)
    write_json(folder / 'IMPLEMENTATION_MANIFEST.json', dict(
        status='sealed_implementation_acceptance_not_bootstrap_results', implementation_sha256=record['sha256'],
        files={p.relative_to(root).as_posix(): sha256(p) for p in sorted(folder.rglob('*')) if p.is_file()}), sealed=True)
    verify_readiness(root)
    return record
