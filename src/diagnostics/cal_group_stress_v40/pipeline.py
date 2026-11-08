"""Future CAL-only computation; never called by check or verify."""
from pathlib import Path
from .inputs import ROOT,load_inputs,require
from .preflight import verify,CANDIDATE,IMPL
from .methods import solve_fold,calibration_scope,real_search_calls
from .audit import audit_fold
from src.diagnostics.cal_group_bootstrap_v39.storage import write_json,write_npz,read_record,sha256,safe_path


def context(root=ROOT):
    ready=verify(root);decision,folds,bindings,_,_=load_inputs(root)
    require(bindings==ready['input_bindings'],'Inputs differ from accepted edition')
    return ready,decision,folds,Path(root)/CANDIDATE


def calibrate(root=ROOT):
    ready,decision,folds,folder=context(root)
    if folder.exists():raise FileExistsError('Existing partial/completed candidate preserved')
    folder.mkdir()
    write_json(folder/'calibration_lock.json',dict(implementation_digest=ready['sha256'],
        implementation_manifest_sha256=sha256(Path(root)/IMPL/'IMPLEMENTATION_MANIFEST.json'),
        candidate_decision_digest=decision['sha256'],protocol_sha256=decision['protocol_sha256'],
        input_bindings=ready['input_bindings'],scope='CAL_only_no_EVAL'),sealed=True)
    results=[];audit_records=[];files={}
    with calibration_scope():
        for fold in folds:
            solved=solve_fold(fold.blocks,fold.baseline_cut)
            audited=audit_fold(fold.blocks,fold.universe,solved)
            result=dict(fold_id=fold.name,held_device=fold.held,source_devices=fold.sources,**solved)
            results.append(result);audit_records.append(dict(fold_id=fold.name,**audited))
            path=folder/(fold.name+'_group_ids.npz');write_npz(path,group_ids=fold.universe)
            files[path.relative_to(folder).as_posix()]=sha256(path)
    for name,rows in [('candidate_CAL_cutoffs.json',results),('independent_CAL_constraint_audit.json',audit_records)]:
        path=folder/name;write_json(path,rows);files[name]=sha256(path)
    for name,h in ready['input_bindings'].items():require(sha256(safe_path(root,name))==h,'Input changed during CAL calculation')
    verify(root)
    unchanged=all(r['unchanged'] for r in results)
    manifest=write_json(folder/'CAL_CUTOFF_MANIFEST.json',dict(status='CAL_cutoffs_audited_frozen_before_EVAL',
        implementation_digest=ready['sha256'],calibration_lock_sha256=sha256(folder/'calibration_lock.json'),files=files,
        candidate_fold_cuts=len(results),candidate_block_cuts=sum(len(r['blocks']) for r in results),
        nominal_block_constraints_checked=sum(a['nominal_checks'] for a in audit_records),
        global_stress_block_constraints_checked=sum(a['global_stress_block_constraints_checked'] for a in audit_records),
        all_folds_unchanged=unchanged,has_CAL_cut_changes=not unchanged,
        degenerate_skip_EVAL_if_all_unchanged=unchanged,EVAL_stage_not_executed=True,
        required_comparisons=decision['required_comparisons'],all_guards_required=True,
        new_models=0,new_predictions=0,new_draws=0,EVAL_used=False,reference_changed=False,
        real_CAL_search_function_calls=real_search_calls()),sealed=True)
    write_json(folder/'completion.json',dict(status='CAL_only_candidate_calculated_audited_not_EVAL_qualified',
        cutoff_manifest_digest=manifest['sha256'],candidate_fold_cuts=len(results),candidate_EVAL_metrics=0,
        no_auto_promote=True,reference_version=10),sealed=True)
    return manifest


def verify_cuts(root=ROOT):
    ready,decision,_,folder=context(root)
    manifest=read_record(folder/'CAL_CUTOFF_MANIFEST.json');lock=read_record(folder/'calibration_lock.json')
    require(manifest['implementation_digest']==ready['sha256']==lock['implementation_digest'],'CAL implementation binding changed')
    require(manifest['calibration_lock_sha256']==sha256(folder/'calibration_lock.json'),'CAL lock changed')
    require(lock['input_bindings']==ready['input_bindings'] and lock['candidate_decision_digest']==decision['sha256'],'CAL input/decision binding differs')
    require(lock['implementation_manifest_sha256']==sha256(Path(root)/IMPL/'IMPLEMENTATION_MANIFEST.json'),'Accepted implementation manifest changed')
    require(manifest['status']=='CAL_cutoffs_audited_frozen_before_EVAL' and manifest['candidate_fold_cuts']==3 and manifest['candidate_block_cuts']==60,'CAL result status/counts differ')
    require(manifest['nominal_block_constraints_checked']==60 and manifest['all_guards_required'] and manifest['required_comparisons']==decision['required_comparisons'],'Required comparisons/constraints changed')
    require(not any(manifest[k] for k in ('new_models','new_predictions','new_draws','EVAL_used','reference_changed')),'CAL-only scope violated')
    for name,h in manifest['files'].items():require(sha256(safe_path(folder,name))==h,'Candidate result file changed')
    require(read_record(folder/'completion.json')['cutoff_manifest_digest']==manifest['sha256'],'Candidate completion differs')
    return manifest
