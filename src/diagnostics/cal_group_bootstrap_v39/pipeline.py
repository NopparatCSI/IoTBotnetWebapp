"""Future execution stages. No stage runs automatically on import or preflight."""
from pathlib import Path
import csv
import json
import numpy as np
from .inputs import ROOT, load_cal, verify_preserved, require
from .storage import read_record, read_json, write_json, write_npz, sha256, safe_path
from .methods import ATTEMPTS, draw_multiplicities, paired_result, summarize
from .audit import audit_pair, audit_summary, source_safety
from .preflight import CHECK, SOURCE, verify_readiness

CHUNK = 100


def validate_chunk(ids, multiplicities, groups, start, stop, fold_index, check_seed=True):
    ids = np.asarray(ids); weights = np.asarray(multiplicities)
    require(ids.dtype == np.int64 and np.array_equal(ids, np.arange(start, stop, dtype=np.int64)), 'Chunk replicate IDs differ')
    require(weights.dtype == np.uint32 and weights.shape == (stop - start, groups), 'Chunk shape/dtype differs')
    require(np.all(weights.sum(axis=1, dtype=np.uint64) == groups), 'Draw group counts do not sum to G_f')
    if check_seed:
        for rid, row in zip(ids, weights):
            require(np.array_equal(row, draw_multiplicities(groups, fold_index, int(rid))), 'Draw differs from locked seed')


def read_chunk(path, entry, groups, fold_index, check_seed=False):
    require(sha256(path) == entry['sha256'], 'Draw chunk SHA mismatch')
    with np.load(path, allow_pickle=False) as bundle:
        require(set(bundle.files) == {'replicate_ids', 'multiplicities'}, 'Unexpected draw arrays')
        ids = bundle['replicate_ids']; weights = bundle['multiplicities']
    validate_chunk(ids, weights, groups, entry['start'], entry['stop'], fold_index, check_seed)
    return ids, weights


def validate_manifest(manifest, folds):
    require(set(manifest['folds']) == {f.name for f in folds}, 'All three fold draws must be sealed first')
    for fold in folds:
        spec = manifest['folds'][fold.name]
        require(spec['groups'] == len(fold.universe), 'Draw universe size changed')
        require([(c['start'], c['stop']) for c in spec['chunks']] == [(s, s + CHUNK) for s in range(0, ATTEMPTS, CHUNK)], 'All 5,000 attempts must be present once')
        require(len({c['path'] for c in spec['chunks']}) == ATTEMPTS // CHUNK, 'Duplicate draw paths')


def context(root=ROOT):
    ready, _ = verify_readiness(root)
    plan, inventory, snapshot, folds, loaded = load_cal(root)
    run = safe_path(root, plan['future_paths']['output'])
    return ready, plan, snapshot, folds, run


def generate_draws(root=ROOT, resume=False):
    ready, plan, snapshot, folds, run = context(root)
    if run.exists() and not resume:
        raise FileExistsError('Existing run preserved; explicit resume is required for unsealed draws')
    if (run / 'draw_manifest.json').exists():
        raise FileExistsError('Sealed draws preserved; proceed to analyze')
    if not run.exists():
        run.mkdir()
        write_json(run / 'run_lock.json', dict(implementation_sha256=ready['sha256'],
            implementation_manifest_sha256=sha256(Path(root) / CHECK / 'IMPLEMENTATION_MANIFEST.json'),
            protocol_plan_sha256=ready['protocol_plan_sha256'], attempts_per_fold=ATTEMPTS,
            groups={f.name: len(f.universe) for f in folds}), sealed=True)
    lock = read_record(run / 'run_lock.json')
    require(lock['implementation_sha256'] == ready['sha256'], 'Run uses a different implementation')
    specs = {}
    for fold in folds:
        folder = run / 'draws' / fold.name; folder.mkdir(parents=True, exist_ok=True)
        universe_path = folder / 'group_ids.npz'
        if universe_path.exists():
            with np.load(universe_path, allow_pickle=False) as z:
                require(set(z.files) == {'group_ids'} and z['group_ids'].dtype == np.int64 and np.array_equal(z['group_ids'], fold.universe), 'Resumed group universe changed')
        else:
            write_npz(universe_path, group_ids=fold.universe.astype(np.int64))
        chunks = []
        for start in range(0, ATTEMPTS, CHUNK):
            stop = start + CHUNK; path = folder / f'part_{start // CHUNK:04d}.npz'
            if path.exists():
                with np.load(path, allow_pickle=False) as z:
                    require(set(z.files) == {'replicate_ids', 'multiplicities'}, 'Unexpected resumed chunk arrays')
                    validate_chunk(z['replicate_ids'], z['multiplicities'], len(fold.universe), start, stop, fold.index)
            else:
                ids = np.arange(start, stop, dtype=np.int64)
                w = np.stack([draw_multiplicities(len(fold.universe), fold.index, int(r)) for r in ids])
                validate_chunk(ids, w, len(fold.universe), start, stop, fold.index, check_seed=False)
                write_npz(path, replicate_ids=ids, multiplicities=w)
            chunks.append(dict(path=path.relative_to(run).as_posix(), start=start, stop=stop, sha256=sha256(path)))
            print(json.dumps(dict(stage='draws', fold=fold.name, attempts_stored=stop)), flush=True)
        specs[fold.name] = dict(groups=len(fold.universe), universe_path=universe_path.relative_to(run).as_posix(),
                                universe_sha256=sha256(universe_path), chunks=chunks)
    manifest = dict(status='all_draws_sealed_before_derived_cuts', implementation_sha256=ready['sha256'],
                    run_lock_sha256=sha256(run / 'run_lock.json'), folds=specs)
    validate_manifest(manifest, folds)
    verify_preserved(snapshot, root); verify_readiness(root)
    return write_json(run / 'draw_manifest.json', manifest, sealed=True)


def sealed_context(root=ROOT):
    ready, plan, snapshot, folds, run = context(root)
    manifest = read_record(run / 'draw_manifest.json')
    lock = read_record(run / 'run_lock.json')
    require(manifest['status'] == 'all_draws_sealed_before_derived_cuts', 'Draws have not been sealed')
    require(manifest['implementation_sha256'] == ready['sha256'] == lock['implementation_sha256'], 'Implementation lock changed')
    require(manifest['run_lock_sha256'] == sha256(run / 'run_lock.json'), 'Run lock changed')
    require(lock['implementation_manifest_sha256'] == sha256(Path(root) / CHECK / 'IMPLEMENTATION_MANIFEST.json'), 'Implementation manifest changed')
    validate_manifest(manifest, folds)
    # Verify ALL folds, including universes/chunks, before evaluating even one cut.
    for fold in folds:
        spec = manifest['folds'][fold.name]; path = safe_path(run, spec['universe_path'])
        require(sha256(path) == spec['universe_sha256'], 'Universe SHA mismatch')
        with np.load(path, allow_pickle=False) as z:
            require(np.array_equal(z['group_ids'], fold.universe) and z['group_ids'].dtype == np.int64, 'Group universe differs from eligible CAL')
        for chunk in spec['chunks']:
            read_chunk(safe_path(run, chunk['path']), chunk, len(fold.universe), fold.index)
    return ready, snapshot, folds, run, manifest


def attempt_rows(fold, ids, weights):
    return [paired_result(fold.blocks['V36'], fold.blocks['V37'], row, int(rid)) for rid, row in zip(ids, weights)]


def write_attempts(path, rows):
    # Encode first so invalid JSON cannot leave an apparently valid partial chunk.
    text = ''.join(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n' for row in rows)
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(text)


def read_attempts(path):
    with Path(path).open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream]


def analyze(root=ROOT):
    ready, snapshot, folds, run, draws = sealed_context(root)
    output = run / 'analysis'
    if output.exists():
        raise FileExistsError('Existing analysis preserved; do not overwrite partial or completed results')
    output.mkdir(); files = {}
    for fold in folds:
        folder = output / fold.name; folder.mkdir(); attempts = []
        for chunk in draws['folds'][fold.name]['chunks']:
            ids, weights = read_chunk(safe_path(run, chunk['path']), chunk, len(fold.universe), fold.index)
            rows = attempt_rows(fold, ids, weights)
            path = folder / (Path(chunk['path']).stem + '.jsonl'); write_attempts(path, rows)
            files[path.relative_to(run).as_posix()] = sha256(path); attempts.extend(rows)
        require([a['replicate_index'] for a in attempts] == list(range(ATTEMPTS)), 'Analysis omitted/reordered attempts')
        summary = summarize(attempts, {v: c['threshold'] for v, c in fold.original_cuts.items()})
        path = folder / 'summary.json'; write_json(path, summary); files[path.relative_to(run).as_posix()] = sha256(path)
        write_tables(folder, attempts, summary)
        for path in folder.glob('*.csv'):
            files[path.relative_to(run).as_posix()] = sha256(path)
        print(json.dumps(dict(stage='analyzed_awaiting_audit', fold=fold.name, valid=summary['valid'], attempts=ATTEMPTS)), flush=True)
    report_path = output / 'DIAGNOSTIC_REPORT_TH.md'
    lines = ['# CAL group bootstrap รุ่น39 — ผลคำนวณรอตรวจรับ', '',
             'วินิจฉัย conditional empirical source CAL โดยคงโมเดล36/37 ไม่ใช้ EVAL เลือกจุดตัด ไม่มีโมเดลหรือ policy ใหม่', '',
             '| Fold | Valid/5,000 | Support unstable | รุ่น36 q2.5–q97.5 | รุ่น37 q2.5–q97.5 |', '|---|---:|---|---|---|']
    for f in folds:
        s = read_json(output / f.name / 'summary.json')
        lines.append(f"| {f.name} | {s['valid']}/5000 | {s['support_unstable']} | {s['V36']['cut']['interval_95']} | {s['V37']['cut']['interval_95']} |")
    lines += ['', 'ช่วงเป็น valid-only percentile interval ไม่ใช่การรับรอง FPR/coverage95% บนเครื่องใหม่ ต้องอ่านจำนวนรอบที่ใช้ไม่ได้และ concentration ควบคู่กัน', '',
              'ดู attempts ทุกแถวรวม invalid, support_blocks.csv, binding_blocks.csv, binding_sources.csv และ summary.json แยกแต่ละ fold รวม paired delta และสองครึ่ง Monte Carlo', '',
              'ใช้ source/block stress รุ่น38เป็นบริบทเดิมเท่านั้น: sourceที่กันออกจากCALยังอยู่ในFIT ไม่ใช่ unseen-model-device validation; casesสัมพันธ์กัน ไม่ถือว่าเป็นหลักฐานใหม่', '',
              'หากช่วงแคบก็ยังมี device shift ได้ ไม่ใช้ median/upper endpoint เป็น policy และยังคง primary/anchor/practical guards เดิมสำหรับ candidate รอบต่อไป', '']
    with report_path.open('x', encoding='utf-8', newline='\n') as stream:stream.write('\n'.join(lines))
    files[report_path.relative_to(run).as_posix()] = sha256(report_path)
    verify_preserved(snapshot, root)
    return write_json(run / 'analysis_manifest.json', dict(status='computed_awaiting_independent_audit',
        draw_manifest_sha256=sha256(run / 'draw_manifest.json'), implementation_sha256=ready['sha256'], files=files), sealed=True)


def write_tables(folder, attempts, summary):
    tables = {
        'attempts.csv': [dict(replicate_index=a['replicate_index'], valid=a['valid'], cut36=a['V36']['cut'], cut37=a['V37']['cut'], delta=a['delta']) for a in attempts],
        'support_blocks.csv': [dict(version=v, **{k: val for k, val in b.items() if k not in ('support', 'block_cut')},
                                    **{k + '_q50': stats['quantiles'][2] if stats['quantiles'] else None for k, stats in b['support'].items()},
                                    block_cut_q025=b['block_cut']['quantiles'][0] if b['block_cut']['quantiles'] else None,
                                    block_cut_q975=b['block_cut']['quantiles'][-1] if b['block_cut']['quantiles'] else None)
                               for v in ('V36', 'V37') for b in summary[v]['blocks']],
        'binding_blocks.csv': [dict(version=v, **b) for v in ('V36', 'V37') for b in summary[v]['binding']['blocks']],
        'binding_sources.csv': [dict(version=v, **b) for v in ('V36', 'V37') for b in summary[v]['binding']['sources']]}
    for name, rows in tables.items():
        with (folder / name).open('x', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)


def audit_run(root=ROOT):
    ready, snapshot, folds, run, draws = sealed_context(root)
    if (run / 'completion.json').exists():
        raise FileExistsError('Completed audit preserved')
    analysis = read_record(run / 'analysis_manifest.json')
    require(analysis['draw_manifest_sha256'] == sha256(run / 'draw_manifest.json'), 'Analysis draw binding changed')
    require(analysis['implementation_sha256'] == ready['sha256'], 'Analysis implementation binding changed')
    for name, h in analysis['files'].items():require(sha256(safe_path(run, name)) == h, 'Analysis file changed: ' + name)
    total = 0
    for fold in folds:
        attempts = []
        for chunk in draws['folds'][fold.name]['chunks']:
            ids, weights = read_chunk(safe_path(run, chunk['path']), chunk, len(fold.universe), fold.index, check_seed=True)
            path = run / 'analysis' / fold.name / (Path(chunk['path']).stem + '.jsonl')
            rows = read_attempts(path)
            require(len(rows) == len(ids), 'Attempt chunk length mismatch')
            for rid, w, row in zip(ids, weights, rows):
                require(row['replicate_index'] == int(rid), 'Attempt ID mismatch'); audit_pair(fold, w, row); total += 1
            attempts.extend(rows)
        require([a['replicate_index'] for a in attempts] == list(range(ATTEMPTS)), 'Missing attempts')
        stored = read_json(run / 'analysis' / fold.name / 'summary.json')
        rebuilt = summarize(attempts, {v: c['threshold'] for v, c in fold.original_cuts.items()})
        # JSON converts integer tie-count keys into strings.
        require(json.loads(json.dumps(rebuilt, allow_nan=False)) == stored, 'Summary reconstruction mismatch')
        audit_summary(attempts, stored)
    preserved = verify_preserved(snapshot, root); verify_readiness(root); source_safety(Path(root) / SOURCE)
    summaries = {fold.name: read_json(run / 'analysis' / fold.name / 'summary.json') for fold in folds}
    lines = ['# สรุป CAL group bootstrap รุ่น39', '',
             '**คำนวณและตรวจรับแล้ว** วินิจฉัยความไม่แน่นอนของจุดตัด source CAL โดยคงโมเดล36/37และselectorเดิม', '',
             '| Fold | Valid/5,000 | ธง support unstable | Paired delta q2.5/q50/q97.5 |', '|---|---:|---|---|']
    for name, summary in summaries.items():
        q = summary['paired_delta']['quantiles']
        displayed = [q[0], q[2], q[4]] if q is not None else None
        lines.append(f"| {name} | {summary['valid']}/5000 | {summary['support_unstable']} | {displayed} |")
    lines += ['', 'ช่วงทั้งหมดมีเงื่อนไขต่อ valid support และกลุ่มที่พบใน source CAL ไม่รับรอง FPR/95% coverage ของเครื่องใหม่ '
              'ไม่ใช้ EVAL เลือกcut ไม่เลือกmedianหรือupper endpointเป็นpolicy ไม่ฝึกใหม่หรือเปลี่ยนreferenceรุ่น10', '',
              'source/block stress รุ่น38ยังเป็นหลักฐานเดิม sourceที่กันออกจากCALยังอยู่ในFIT ไม่ใช่การประเมินโมเดลกับเครื่องใหม่', '',
              '[รายละเอียดการคำนวณ](./analysis/DIAGNOSTIC_REPORT_TH.md) · [ผลตรวจรับ](./completion.json)', '']
    with (run / 'SUMMARY_SIMPLE_TH.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines))
    write_json(run / 'REPORT_MANIFEST.json', dict(status='audited_bootstrap_artifacts',
        implementation_sha256=ready['sha256'],
        files={p.relative_to(run).as_posix(): sha256(p) for p in sorted(run.rglob('*'))
               if p.is_file() and p.name not in {'REPORT_MANIFEST.json', 'completion.json'}}), sealed=True)
    return write_json(run / 'completion.json', dict(status='completed_and_audited', paired_attempts_audited=total,
        block_records_audited=total * 40, implementation_sha256=ready['sha256'],
        draw_manifest_sha256=sha256(run / 'draw_manifest.json'), analysis_manifest_sha256=sha256(run / 'analysis_manifest.json'),
        report_manifest_sha256=sha256(run / 'REPORT_MANIFEST.json'),
        parent_files_unchanged=preserved, new_models=0, new_predictions=0, selected_or_deployed_new_cutoffs=0,
        EVAL_used=False, dataset_modified=False, reference_changed=False), sealed=True)
