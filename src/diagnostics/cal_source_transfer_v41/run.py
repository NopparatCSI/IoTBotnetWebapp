"""Freeze program, reproduce V38 CAL results, describe overlap, independently audit."""
import argparse,ast,csv,json,unittest
import numpy as np
from src.diagnostics.cal_group_bootstrap_v39.storage import read_record,read_json,write_json,sha256,runtime
from .inputs import ROOT,BASE,PREP,OUT,specification,load_cal
from .methods import require,reproduce_block_cut,retained_cut,partition_metrics,paired_deltas
from .schema import VERSIONS
SOURCE=ROOT/'src/diagnostics/cal_source_transfer_v41';TESTS=ROOT/'tests/experiments/cal_source_transfer_v41'

def safety():
    for p in SOURCE.glob('*.py'):
        for n in ast.walk(ast.parse(p.read_text(encoding='utf-8'))):
            if isinstance(n,ast.Call):
                name=n.func.attr if isinstance(n.func,ast.Attribute) else n.func.id if isinstance(n.func,ast.Name) else ''
                require(name not in {'fit','predict','predict_proba','decision_function','default_rng','multinomial','bootstrap'},'Model or RNG execution forbidden')

def exclusive_directory(path):
    path.mkdir(exist_ok=False)

def prepare():
    if OUT.exists():raise FileExistsError('Existing analysis preserved')
    safety();plan,inventory,bindings=specification()
    suite=unittest.defaultTestLoader.loadTestsFromName('tests.experiments.cal_source_transfer_v41.test_methods')
    result=unittest.TextTestRunner(verbosity=2).run(suite);require(result.wasSuccessful() and result.testsRun>=20,'Synthetic tests must pass before freeze')
    sources=[*sorted(SOURCE.glob('*.py')),*sorted(TESTS.glob('*.py')),SOURCE/'README.md',ROOT/'src/diagnostics/cal_group_bootstrap_v39/storage.py']
    source_bindings={p.relative_to(ROOT).as_posix():sha256(p) for p in sources}
    exclusive_directory(OUT)
    for p in sources:
        dst=OUT/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb') as f:f.write(p.read_bytes())
    write_json(OUT/'unit_test_record.json',dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),successful=result.wasSuccessful(),scope='synthetic_only_before_real_CAL_arrays',runtime=runtime()),sealed=True)
    lock=write_json(OUT/'analysis_lock.json',dict(status='implementation_tested_locked_before_real_CAL_arrays',date_local='2026-10-29',version=41,plan=plan,inventory=inventory,input_bindings=bindings,source_bindings=source_bindings,runtime=runtime(),unit_test_record_sha256=sha256(OUT/'unit_test_record.json'),new_candidates=0,EVAL_allowed=False,new_models=0,new_predictions=0,new_draws=0),sealed=True)
    print(json.dumps(dict(status=lock['status'],tests_run=result.testsRun,lock_digest=lock['sha256'])))

def verify():
    lock=read_record(OUT/'analysis_lock.json');plan,inv,bindings=specification()
    require(lock['plan']==plan and lock['inventory']==inv and lock['input_bindings']==bindings,'Frozen preparation/input definitions changed')
    require(lock['runtime']==runtime(),'Runtime changed');safety()
    for n,h in {**bindings,**lock['source_bindings']}.items():require(sha256(ROOT/n)==h,'Frozen source/input changed: '+n)
    for n,h in lock['source_bindings'].items():require(sha256(OUT/'source_snapshot'/n)==h,'Source snapshot changed')
    require(sha256(OUT/'unit_test_record.json')==lock['unit_test_record_sha256'],'Test receipt changed');return lock

def save_table(name,rows):
    write_json(OUT/(name+'.json'),rows)
    with (OUT/(name+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:
        fields=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def compute(lock,frames):
    oldblocks=read_json(ROOT/'results/cal_transfer_v38/source_CAL_block_summary.json');oldcases=read_json(ROOT/'results/cal_transfer_v38/CAL_leave_source_sensitivity.json')
    originals={v:read_json(ROOT/f'results/{folder}/cutoffs.json') for v,(folder,_) in VERSIONS.items()}
    block_audits=[];cases=[];partitions=[];cuts_by={}
    # Reproduce every historical cut and CAL case before accepting any new partition table.
    for f in lock['plan']['folds']:
        fold=f['fold_id'];sources=f['calibration_devices'];held=f['evaluation_devices'][0]
        for v in VERSIONS:
            official=next(r for r in originals[v] if r['fold_id']==fold);require(sorted(official['source_devices'])==sorted(sources),'Official source set changed')
            blockcuts={}
            for source in sources:
                frame=frames[v,fold,source]
                for block in range(5):
                    s=frame['scores'][frame['blocks']==block];r=reproduce_block_cut(s)
                    prior=next(a for a in oldblocks if (a['version'],a['fold_id'],a['source_device'],a['block'])==(v,fold,source,block))
                    require(all(r[k]==prior[k] for k in ('rows','budget','boundary','diagnostic_cut')),'Historical block statistic differs')
                    require(int(np.count_nonzero(s>=official['threshold']))==prior['FP'],'Historical fixed-cut block FP differs')
                    blockcuts[source,block]=r['diagnostic_cut'];block_audits.append(dict(version=v,fold_id=fold,source_device=source,block=block,**r))
            full=float(max(blockcuts.values()));require(full.hex()==float(official['threshold']).hex(),'Official twenty-block cut not reproduced')
            cuts_by[v,fold]=blockcuts
            for excluded in sources:
                cut=retained_cut(blockcuts,excluded,sources);q=frames[v,fold,excluded];s=q['scores'];_,first=np.unique(q['group_id'],return_index=True)
                fp=int(np.count_nonzero(s>=cut));fpr=fp/len(s);pfpr=float(np.mean(s[first]>=cut));worst=max(float(np.mean(s[q['blocks']==b]>=cut)) for b in range(5))
                actual=dict(version=v,fold_id=fold,held_device=held,excluded_CAL_source=excluded,remaining_CAL_sources=3,diagnostic_cut=cut,official_cut=full,cut_drop=full-cut,excluded_source_still_in_model_FIT=True,uses_outer_EVAL=False,selected_new_policy=False,excluded_CAL_FP=fp,excluded_CAL_FPR=fpr,excluded_CAL_pattern_FPR=pfpr,excluded_CAL_worst_block_FPR=worst,exceeds_device_reference_limit=fpr>.012,exceeds_block_reference_limit=worst>.02)
                prior=next(r for r in oldcases if (r['version'],r['fold_id'],r['excluded_CAL_source'])==(v,fold,excluded))
                require(actual==prior,'Historical leave-source case not reproduced exactly');cases.append(actual)
    require(len(block_audits)==120 and len(cases)==24,'Complete historical reuse required')
    for f in lock['plan']['folds']:
        fold=f['fold_id'];sources=f['calibration_devices']
        for v in VERSIONS:
            for excluded in sources:
                case=next(c for c in cases if (c['version'],c['fold_id'],c['excluded_CAL_source'])==(v,fold,excluded))
                remaining=np.unique(np.concatenate([frames[v,fold,s]['group_id'] for s in sources if s!=excluded]))
                for r in partition_metrics(frames[v,fold,excluded],remaining,case['diagnostic_cut']):
                    partitions.append(dict(version=v,fold_id=fold,excluded_CAL_source=excluded,diagnostic_cut=case['diagnostic_cut'],**r))
    return block_audits,cases,partitions,paired_deltas(partitions)

def run():
    lock=verify()
    if (OUT/'analysis_computed.json').exists() or (OUT/'partition_metrics.json').exists():raise FileExistsError('Computed analysis preserved; no hidden retry')
    frames,loaded=load_cal(lock);blocks,cases,partitions,paired=compute(lock,frames)
    save_table('original_block_cut_audit',blocks);save_table('audit_existing_v38',cases);save_table('partition_metrics',partitions);save_table('paired_model_deltas',paired)
    flags=[{k:r[k] for k in ('version','fold_id','excluded_CAL_source','block','stratum','N_rows','N_groups','empty','low_support')} for r in partitions];save_table('support_flags',flags)
    write_json(OUT/'input_access.json',dict(loaded_npz_paths=loaded,source_CAL_score_bundles=24,EVAL_score_bundles=0,FIT_score_bundles=0,outer4_opened=False,raw_features_loaded=False,models_loaded=False))
    verify();files={p.name:sha256(p) for p in OUT.iterdir() if p.is_file() and p.name not in ('analysis_lock.json','unit_test_record.json')}
    r=write_json(OUT/'analysis_computed.json',dict(status='computed_awaiting_independent_audit',analysis_digest=lock['sha256'],files=files,original_block_cuts_reproduced=120,old_cases_reproduced=24,partition_rows=len(partitions),paired_rows=len(paired),new_candidates=0,new_deployable_cuts=0,EVAL_used=False,new_models=0,new_predictions=0,new_draws=0),sealed=True)
    print(json.dumps({k:r[k] for k in ('status','old_cases_reproduced','partition_rows','paired_rows')}))

def audit():
    from .audit import audit_block,audit_partition,audit_deltas
    lock=verify()
    if (OUT/'completion.json').exists():raise FileExistsError('Completed analysis preserved')
    computed=read_record(OUT/'analysis_computed.json');require(computed['analysis_digest']==lock['sha256'],'Analysis digest differs')
    for n,h in computed['files'].items():require(sha256(OUT/n)==h,'Computed table changed: '+n)
    frames,loaded=load_cal(lock);blocks=read_json(OUT/'original_block_cut_audit.json');cases=read_json(OUT/'audit_existing_v38.json');parts=read_json(OUT/'partition_metrics.json');paired=read_json(OUT/'paired_model_deltas.json')
    for b in blocks:
        frame=frames[b['version'],b['fold_id'],b['source_device']];audit_block(frame['scores'][frame['blocks']==b['block']],b)
    for c in cases:
        v,fold,e=c['version'],c['fold_id'],c['excluded_CAL_source'];f=next(f for f in lock['plan']['folds'] if f['fold_id']==fold)
        prior=next(r for r in read_json(ROOT/'results/cal_transfer_v38/CAL_leave_source_sensitivity.json') if (r['version'],r['fold_id'],r['excluded_CAL_source'])==(v,fold,e))
        require(c==prior,'Independent historical case equality differs')
        retained=[b['diagnostic_cut'] for b in blocks if b['version']==v and b['fold_id']==fold and b['source_device']!=e]
        require(len(retained)==15 and c['diagnostic_cut']==max(retained),'Independent source exclusion differs')
        require(c['official_cut']==max(b['diagnostic_cut'] for b in blocks if b['version']==v and b['fold_id']==fold),'Independent full cut differs')
        rows=[r for r in parts if (r['version'],r['fold_id'],r['excluded_CAL_source'])==(v,fold,e)]
        audit_partition(frames[v,fold,e],[frames[v,fold,s] for s in f['calibration_devices'] if s!=e],c['diagnostic_cut'],rows)
        allrow=next(r for r in rows if r['block']==-1 and r['stratum']=='all')
        require((allrow['FP'],allrow['FPR'],allrow['pattern_FPR'])==(c['excluded_CAL_FP'],c['excluded_CAL_FPR'],c['excluded_CAL_pattern_FPR']),'Partition all does not reproduce old case')
        require(max(r['FPR'] for r in rows if r['block']>=0 and r['stratum']=='all')==c['excluded_CAL_worst_block_FPR'],'Independent worst block differs')
        require(c['exceeds_device_reference_limit']==(allrow['FPR']>.012) and c['exceeds_block_reference_limit']==(c['excluded_CAL_worst_block_FPR']>.02),'Independent reference-limit flags differ')
    audit_deltas(parts,paired)
    expected_flags=[{k:r[k] for k in ('version','fold_id','excluded_CAL_source','block','stratum','N_rows','N_groups','empty','low_support')} for r in parts]
    require(read_json(OUT/'support_flags.json')==expected_flags,'Support flag table differs')
    for name in ('original_block_cut_audit','audit_existing_v38','partition_metrics','paired_model_deltas','support_flags'):
        data=read_json(OUT/(name+'.json'))
        with (OUT/(name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:csvrows=list(csv.DictReader(stream))
        require(csvrows==[{k:'' if value is None else str(value) for k,value in r.items()} for r in data],'JSON/CSV table differs: '+name)
    require((len(blocks),len(cases),len(parts),len(paired))==(120,24,432,216),'Incomplete output')
    require(loaded==read_json(OUT/'input_access.json')['loaded_npz_paths'],'Access log differs');verify()
    write_json(OUT/'independent_audit.json',dict(status='passed',block_rank_cuts=120,old_leave_source_cases=24,partition_rows=432,paired_delta_rows=216,source_CAL_score_bundles=24,EVAL_used=False,new_candidates=0),sealed=True)
    files={p.relative_to(OUT).as_posix():sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
    manifest=write_json(OUT/'REPORT_MANIFEST.json',dict(status='CAL_only_reuse_and_partition_audited',analysis_digest=lock['sha256'],files=files),sealed=True)
    done=write_json(OUT/'completion.json',dict(status='completed_CAL_only_audited_no_candidate',version=41,analysis_digest=lock['sha256'],report_manifest_digest=manifest['sha256'],old_cases_reused=24,original_block_cuts_audited=120,partition_rows_audited=432,paired_delta_rows_audited=216,new_candidates=0,new_deployable_cuts=0,new_models=0,new_predictions=0,new_draws=0,EVAL_used=False,reference_changed=False,reference_version=10,outer4_opened=False,production_ready=False,new_method_promoted=False),sealed=True)
    print(json.dumps(dict(status=done['status'],old_cases_reused=24,partition_rows_audited=432,EVAL_used=False)))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','audit','verify'));a=p.parse_args()
    prepare() if a.command=='prepare' else run() if a.command=='run' else audit() if a.command=='audit' else print(json.dumps(dict(status='passed',sha256=verify()['sha256'])))
