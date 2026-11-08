"""Exactly 12 V37 source-CAL score bundles; no V36 scores or EVAL loader."""
from pathlib import Path
from dataclasses import dataclass
import hashlib
import numpy as np
from src.diagnostics.cal_group_bootstrap_v39.storage import read_json,read_record,sha256,safe_path,runtime
from src.diagnostics.cal_group_bootstrap_v39.inputs import CALAccess,META
from .methods import make_block,check_grid,validate

ROOT=Path(__file__).resolve().parents[3]
BASE='results/cal_tail_protocol_v40'
PREP='results/cal_group_bootstrap_v39/preparation'

def require(ok,message):
    if not ok:raise ValueError(message)

def source_allowlist(plan,inventory):
    expected={}
    for spec in plan['folds']:
        require(len(spec['calibration_devices'])==4 and len(set(spec['calibration_devices']))==4,'Four distinct sources required')
        for source in spec['calibration_devices']:
            require(source not in spec['evaluation_devices'],'Held source forbidden')
            name=f"results/rf_benign_coverage_v37/scores/{spec['fold_id']}/coverage/{source}/CAL/scores.npz"
            expected[name]=(spec['fold_id'],source)
    selected=[u for u in inventory['score_inputs'] if u['version']=='V37']
    require(len(selected)==12 and len({u['path'] for u in selected})==12,'Exactly 12 distinct V37 CAL score bundles required')
    for u in selected:
        require(u['role']=='CAL' and expected.get(u['path'])==(u['fold_id'],u['source_device']),'Non-allowlisted/V36/held/EVAL input')
    return {u['path']:u['sha256'] for u in selected}

@dataclass
class Fold:
    name: str
    held: str
    sources: list
    universe: np.ndarray
    blocks: list
    baseline_cut: float

def load_inputs(root=ROOT):
    root=Path(root);decision=read_record(root/BASE/'candidate_protocol_lock.json')
    require(decision['candidate']=='one_extra_global_input_group_feasibility_guard','Candidate changed')
    require(decision['extra_copies']==decision['groups_changed_at_once']==1 and decision['nominal_constraints_required'],'Stress policy changed')
    require(not decision['severity_grid'] and not decision['uses_bootstrap_interval_endpoint'] and not decision['uses_cut36_floor'],'Policy search is forbidden')
    require(not decision['stage_B_started'] and decision['candidate_cutoffs_computed']==0,'Parent protocol is not the unexecuted edition')
    require(sha256(safe_path(root,decision['protocol_path']))==decision['protocol_sha256'],'Protocol SHA changed')
    plan=read_record(root/PREP/'protocol_plan.json');inventory=read_record(root/PREP/'input_inventory.json')
    require(runtime()==plan['runtime_to_lock'],'Frozen runtime changed')
    require(sha256(root/PREP/'input_inventory.json')==plan['input_inventory_sha256'],'Inventory changed')
    oldlock=read_record(root/BASE/'diagnostic_lock.json')
    require(plan['folds']==oldlock['original_folds'],'Fold/source roles changed')
    scores=source_allowlist(plan,inventory)
    sources=sorted({s for f in plan['folds'] for s in f['calibration_devices']})
    metadata={u['path']:u['sha256'] for u in inventory['metadata_inputs']}
    expected_meta={'results/pattern_holdout_v23/groups/groups.npz'}|{
        f'results/rf_benign_coverage_v37/cohorts/{s}/CAL/{name}' for s in sources for name in ('rows.npz','identity.json')}
    require(set(metadata)==expected_meta,'Unexpected metadata allowlist')
    bindings={**scores,**metadata}
    for path in (root/BASE/'candidate_protocol_lock.json',root/decision['protocol_path'],root/PREP/'protocol_plan.json',root/PREP/'input_inventory.json',root/BASE/'REPORT_MANIFEST.json',root/BASE/'completion.json',root/'results/rf_benign_coverage_v37/cutoffs.json',root/'results/cal_transfer_v38/source_CAL_block_summary.json'):
        bindings[path.relative_to(root).as_posix()]=sha256(path)
    access=CALAccess(root,{**scores,**metadata})
    roles=access.npz('results/pattern_holdout_v23/groups/groups.npz',['role'])['role']
    cohorts={s:access.npz(f'results/rf_benign_coverage_v37/cohorts/{s}/CAL/rows.npz',META) for s in sources}
    originals=read_json(root/'results/rf_benign_coverage_v37/cutoffs.json')
    oldblocks={(r['fold_id'],r['source_device'],r['block']):r for r in read_json(root/'results/cal_transfer_v38/source_CAL_block_summary.json') if r['version']=='V37'}
    folds=[];baseline=[]
    for index,spec in enumerate(plan['folds']):
        name=spec['fold_id'];require(name==f'inner_{index:02d}','Unexpected fold order')
        frames={};all_groups=[];all_scores=[]
        original=next(c for c in originals if c['fold_id']==name)
        require(sorted(original['source_devices'])==sorted(spec['calibration_devices']),'Original cut sources changed')
        for source in spec['calibration_devices']:
            path=f'results/rf_benign_coverage_v37/scores/{name}/coverage/{source}/CAL/scores.npz'
            f=access.npz(path,[*META,'scores']);s=f['scores'];g=f['group_id']
            require(s.ndim==1 and len(s)>0 and s.dtype==np.float64 and np.isfinite(s).all() and np.all((s>=0)&(s<=1)),'Invalid score vector')
            require(g.dtype.kind in 'iu' and np.all(g>=0) and np.all(g<len(roles)),'Invalid group IDs')
            require(np.all(roles[g]==1) and np.all(f['classes']==0),'Only benign CAL role allowed')
            require(set(f['blocks'].tolist())==set(range(5)),'Missing CAL block')
            for k in META:require(f[k].shape==s.shape and np.array_equal(f[k],cohorts[source][k]),'Cached metadata/cohort mismatch: '+k)
            frames[source]=f;all_groups.append(g);all_scores.append(s)
        universe=np.unique(np.concatenate(all_groups)).astype('<i8')
        expected=next(f for f in inventory['fold_inventory'] if f['fold_id']==name)
        require(hashlib.sha256(universe.tobytes()).hexdigest()==expected['sorted_group_ids_int64_le_sha256'],'Eligible source-only universe changed')
        g=np.concatenate(all_groups);s=np.concatenate(all_scores);order=np.argsort(g,kind='stable');same=g[order][1:]==g[order][:-1]
        require(np.all(s[order][1:][same]==s[order][:-1][same]),'Group score differs across source/block')
        blocks=[]
        for source in spec['calibration_devices']:
            f=frames[source]
            for b in range(5):
                at=f['blocks']==b;block=make_block(source,b,f['group_id'][at],f['scores'][at],provenance='frozen_CAL');n=validate(block)
                old=oldblocks[name,source,b];fp=int(block.counts[block.scores>=original['threshold']].sum())
                require(n==old['rows'] and fp==old['FP'] and n//100==old['budget'] and fp<=n//100,'Original fixed-cut CAL constraint mismatch')
                baseline.append(dict(fold=name,source=source,block=b,rows=n,FP=fp,budget=n//100,frozen_cut=original['threshold']))
                blocks.append(block)
        check_grid(blocks);folds.append(Fold(name,spec['evaluation_devices'][0],spec['calibration_devices'],universe,blocks,original['threshold']))
    for name,h in bindings.items():require(sha256(safe_path(root,name))==h,'Bound CAL input changed: '+name)
    require(len([p for p in access.loaded if p.endswith('/CAL/scores.npz')])==12,'Score load count differs')
    return decision,folds,bindings,baseline,access.loaded
