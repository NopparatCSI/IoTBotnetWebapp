"""Freeze and inspect existing V39 data only. No candidate-cut execution command."""
from pathlib import Path
import argparse
import ast
import json
import numpy as np
from src.diagnostics.cal_group_bootstrap_v39.inputs import load_cal,ROOT,require
from src.diagnostics.cal_group_bootstrap_v39.storage import sha256,read_json,read_record,write_json,write_npz,runtime
from .methods import frozen_profile,group_table,weighted_tail,margin_summary,binding_variance,describe

OUT=ROOT/'results/cal_tail_protocol_v40'
SOURCE=ROOT/'src/diagnostics/cal_tail_protocol_v40'
TESTS=ROOT/'tests/experiments/cal_tail_protocol_v40'
V39=ROOT/'results/cal_group_bootstrap_v39'
OLD=V39/'run_001'
PROTOCOL=ROOT/'docs/protocols/CAL_TAIL_INFLUENCE_V40_DIAGNOSTIC_TH.md'
DOCS=['README.md','docs/README.md','docs/status/README.md','docs/history/README.md','results/INDEX_TH.md',
      'docs/protocols/README.md','docs/development/CODE_MAP_TH.md','docs/development/TEST_SUITES_TH.md',
      'docs/status/LATEST_STATUS_TH.md','docs/history/MODEL_DEVELOPMENT_HISTORY_TH.md']


def source_safety():
    for path in SOURCE.glob('*.py'):
        tree=ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node,ast.Call):
                name=node.func.attr if isinstance(node.func,ast.Attribute) else node.func.id if isinstance(node.func,ast.Name) else ''
                require(name not in {'fit','predict','predict_proba','decision_function','draw_multiplicities','multinomial','nextafter','block_result','fold_result','paired_result'},'Forbidden RNG/model/threshold-selection call')


def prepare():
    if OUT.exists():raise FileExistsError('Existing V40 diagnostic preserved')
    source_safety();plan,inventory,_,folds,_=load_cal()
    require(read_record(V39/'completion.json')['status']=='completed_audited_and_documented','Parent39 not completed')
    draws=read_record(OLD/'draw_manifest.json');analysis=read_record(OLD/'analysis_manifest.json')
    inputs={u['path']:u['sha256'] for kind in ('score_inputs','metadata_inputs','frozen_context_inputs') for u in inventory[kind]}
    for p in (V39/'REPORT_MANIFEST.json',V39/'current_document_bindings.json',OLD/'draw_manifest.json',OLD/'analysis_manifest.json',OLD/'completion.json',ROOT/'results/cal_transfer_v38/source_CAL_block_summary.json'):
        inputs[p.relative_to(ROOT).as_posix()]=sha256(p)
    for spec in draws['folds'].values():
        inputs[(OLD/spec['universe_path']).relative_to(ROOT).as_posix()]=spec['universe_sha256']
        for chunk in spec['chunks']:inputs[(OLD/chunk['path']).relative_to(ROOT).as_posix()]=chunk['sha256']
    for name,h in analysis['files'].items():
        if name.endswith(('.jsonl','summary.json')):inputs[(OLD/name).relative_to(ROOT).as_posix()]=h
    for name,h in inputs.items():require(sha256(ROOT/name)==h,'Input changed: '+name)
    sources=[*sorted(SOURCE.glob('*.py')),*sorted(TESTS.glob('*.py')),SOURCE/'README.md',PROTOCOL]
    source_bindings={p.relative_to(ROOT).as_posix():sha256(p) for p in sources}
    OUT.mkdir()
    for p in sources:
        target=OUT/'source_snapshot'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream:stream.write(p.read_bytes())
    previous=[]
    for name in DOCS:
        original=ROOT/name;archived=OUT/'documentation_before'/name;archived.parent.mkdir(parents=True,exist_ok=True)
        with archived.open('xb') as stream:stream.write(original.read_bytes())
        previous.append(dict(path=name,before_sha256=sha256(original),preserved_previous_edition=archived.relative_to(ROOT).as_posix()))
    write_json(OUT/'documentation_revision_before.json',dict(files=previous,previous_bindings='results/cal_group_bootstrap_v39/current_document_bindings.json',previous_bindings_sha256=sha256(V39/'current_document_bindings.json')))
    record=write_json(OUT/'diagnostic_lock.json',dict(status='locked_before_stage_A',version=40,stage='A_existing_CAL_diagnostic_only',
        runtime=runtime(),source_bindings=source_bindings,input_bindings=inputs,
        original_folds=plan['folds'],independent_raw_check_replicates=[0,1,499,2499,2500,4999],
        new_draws=0,new_scores=0,new_models=0,candidate_cutoffs=0,EVAL_used=False),sealed=True)
    print(json.dumps(dict(status='prepared',input_files=len(inputs),sha256=record['sha256'])))


def verify():
    lock=read_record(OUT/'diagnostic_lock.json');require(lock['runtime']==runtime(),'Runtime changed')
    for name,h in {**lock['source_bindings'],**lock['input_bindings']}.items():require(sha256(ROOT/name)==h,'Locked file changed: '+name)
    source_safety();return lock


def run():
    lock=verify()
    if (OUT/'stage_A_complete.json').exists():raise FileExistsError('Stage A complete; preserved')
    if (OUT/'features').exists():raise FileExistsError('Partial features preserved; do not overwrite')
    _,_,_,folds,loaded=load_cal();draws=read_record(OLD/'draw_manifest.json')
    baseline={(x['version'],x['fold_id'],x['source_device'],x['block']):x for x in read_json(ROOT/'results/cal_transfer_v38/source_CAL_block_summary.json')}
    profiles=[];block_diagnostics=[];variance=[];support_reports=[];raw_checks=identities=margin_checks=0
    (OUT/'features').mkdir()
    for fold in folds:
        cached={};local_profiles={}
        for version in ('V36','V37'):
            for index,block in enumerate(fold.blocks[version]):
                old=baseline[version,fold.name,block.source,block.block]
                groups=fold.universe[block.row_group_sorted]
                g,c,s=group_table(groups,block.scores_sorted);positions=np.searchsorted(fold.universe,g)
                p=frozen_profile(groups,block.scores_sorted,old['boundary'],old['diagnostic_cut'],fold.original_cuts[version]['threshold'])
                row=dict(version=version,fold=fold.name,source=block.source,block=block.block,**p)
                profiles.append(row);local_profiles[version,index]=p;cached[version,index]=(positions,c,s)
        rows=np.zeros((5000,20),np.int64);fold_valid=np.zeros(5000,bool);stored={v:np.zeros((5000,20),np.float64) for v in ('V36','V37')}
        tails={v:np.zeros((5000,20),np.int64) for v in stored};full_cuts={v:[] for v in stored};full_bind={v:[] for v in stored}
        for chunk in draws['folds'][fold.name]['chunks']:
            with np.load(OLD/chunk['path'],allow_pickle=False) as data:
                ids=data['replicate_ids'];w=data['multiplicities']
            require(np.array_equal(ids,np.arange(chunk['start'],chunk['stop'])) and len(ids)==100,'Parent chunk IDs changed')
            record_path=OLD/'analysis'/fold.name/(Path(chunk['path']).stem+'.jsonl')
            with record_path.open(encoding='utf-8') as stream:records=[json.loads(line) for line in stream]
            require([r['replicate_index'] for r in records]==ids.tolist(),'Parent attempt IDs changed')
            fold_valid[ids]=[r['valid'] for r in records]
            for index in range(20):rows[ids,index]=[r['V36']['blocks'][index]['rows'] for r in records]
            for version in stored:
                for index,block in enumerate(fold.blocks[version]):
                    p=local_profiles[version,index];positions,c,s=cached[version,index]
                    t=weighted_tail(w,positions,c,s,p['block_cut']);tails[version][ids,index]=t
                    stored[version][ids,index]=[r[version]['blocks'][index]['cut'] if r[version]['blocks'][index]['valid'] else 0. for r in records]
                    require(np.array_equal(rows[ids,index],[r[version]['blocks'][index]['rows'] for r in records]),'Paired row support differs')
                    require(np.array_equal(rows[ids,index]>=1000,[r[version]['blocks'][index]['valid'] for r in records]),'Stored block validity differs')
                    for j,rid in enumerate(ids):
                        if int(rid) in lock['independent_raw_check_replicates']:
                            raw_w=w[j,block.row_group_sorted].astype(np.int64)
                            require(int(raw_w.sum())==rows[rid,index],'Independent raw-row support check failed')
                            require(int(raw_w[block.scores_sorted>=p['block_cut']].sum())==int(t[j]),'Independent raw-row tail check failed')
                            raw_checks+=1
                for record in records:
                    if record['valid']:
                        full_cuts[version].append(record[version]['cut']);full_bind[version].append(record[version]['bindings'])
            print(json.dumps(dict(stage='reuse_existing_draws',fold=fold.name,attempts_read=chunk['stop'])),flush=True) if chunk['stop']%1000==0 else None
        valid=rows>=1000;require(np.array_equal(fold_valid,np.all(valid,axis=1)),'Full-fold support gate differs')
        support_reports.append(dict(fold=fold.name,valid=int(fold_valid.sum()),invalid=int((~fold_valid).sum()),
            invalid_sources=sorted({fold.blocks['V36'][i].source for i in range(20) if np.any(~valid[:,i])}),
            invalid_block_count_distribution={str(n):int(np.sum(np.sum(~valid,axis=1)==n)) for n in np.unique(np.sum(~valid,axis=1))}))
        for version in stored:
            variance.append(dict(fold=fold.name,version=version,**binding_variance(full_cuts[version],full_bind[version])))
            for index,block in enumerate(fold.blocks[version]):
                p=local_profiles[version,index]
                m=margin_summary(tails[version][:,index],rows[:,index],stored[version][:,index],valid[:,index],p['original_FP'],p['original_budget'],p['block_cut'])
                identities+=m['cut_raise_identity_checks'];margin_checks+=m['margin_identity_checks']
                block_diagnostics.append(dict(fold=fold.name,version=version,source=block.source,block=block.block,**m,
                    existing_block_cut_all_block_valid=describe(stored[version][valid[:,index],index]),
                    existing_block_cut_fold_valid=describe(stored[version][fold_valid,index]),
                    existing_block_cut_block_valid_fold_invalid=describe(stored[version][valid[:,index]&~fold_valid,index])))
        write_npz(OUT/'features'/f'{fold.name}.npz',replicate_ids=np.arange(5000,dtype=np.int64),rows=rows,block_valid=valid,fold_valid=fold_valid,
            frozen_cut_tail_rows_V36=tails['V36'],frozen_cut_tail_rows_V37=tails['V37'],
            existing_block_cuts_V36=stored['V36'],existing_block_cuts_V37=stored['V37'])
    write_json(OUT/'frozen_tail_profiles.json',profiles);write_json(OUT/'existing_draw_diagnostics.json',block_diagnostics)
    write_json(OUT/'binding_variance.json',variance);write_json(OUT/'support_separation.json',support_reports)
    verify()
    completed=write_json(OUT/'stage_A_complete.json',dict(status='stage_A_audited_candidate_not_run',diagnostic_sha256=lock['sha256'],
        original_score_bundles=24,original_draws_reused=15000,block_records_reused=600000,tail_margin_identity_checks=margin_checks,
        exact_cut_raise_identity_checks=identities,independent_raw_row_checks=raw_checks,new_draws=0,new_models=0,new_predictions=0,
        new_candidate_cutoffs=0,EVAL_used=False,loaded_npz_paths=loaded,source_AST_checked=True,
        files={p.relative_to(OUT).as_posix():sha256(p) for p in [*sorted((OUT/'features').glob('*.npz')),*[OUT/n for n in ('frozen_tail_profiles.json','existing_draw_diagnostics.json','binding_variance.json','support_separation.json')]]}),sealed=True)
    print(json.dumps({k:v for k,v in completed.items() if k not in ('loaded_npz_paths','files')}))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=('prepare','run','verify'));args=parser.parse_args()
    prepare() if args.command=='prepare' else run() if args.command=='run' else print(json.dumps(dict(status='passed',sha256=verify()['sha256'])))
