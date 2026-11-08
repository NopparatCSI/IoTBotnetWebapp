"""Allowlisted cached inner-EVAL bundles, frozen after candidate CAL cuts."""
from pathlib import Path
import numpy as np
from .schema import META
from src.diagnostics.cal_group_bootstrap_v39.storage import read_record,read_json,sha256,safe_path

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'results/cal_tail_protocol_v40'
CAL=BASE/'stage_B_candidate_001'
PATHS={'coverage':('rf_benign_coverage_v37','coverage'),'hybrid':('rf_benign_diversity_v36','hybrid'),'source2':('rf_source_diversity_v34','source2')}

def require(ok,message):
    if not ok:raise ValueError(message)

def specification(root=ROOT):
    root=Path(root);base=root/'results/cal_tail_protocol_v40';cal=base/'stage_B_candidate_001'
    manifest=read_record(cal/'CAL_CUTOFF_MANIFEST.json');done=read_record(cal/'completion.json')
    require(manifest['status']=='CAL_cutoffs_audited_frozen_before_EVAL' and done['cutoff_manifest_digest']==manifest['sha256'],'Candidate CAL cuts not frozen/audited')
    require(not manifest['all_folds_unchanged'],'Degenerate candidate: no new EVAL to search for differences')
    frozen=read_record(base/'diagnostic_lock.json');protected=read_record(root/'results/cal_group_bootstrap_v39/preparation/preservation_snapshot.json')['files']
    sources=[]
    for f in frozen['original_folds']:
        require(len(f['evaluation_devices'])==1,'One original held device per fold required')
        held=f['evaluation_devices'][0];require(held not in f['fit_devices'] and held not in f['calibration_devices'],'Held source exclusion changed')
        for arm,(folder,subdir) in PATHS.items():
            name=f"results/{folder}/scores/{f['fold_id']}/{subdir}/{held}/EVAL/scores.npz"
            require(name in protected,'Score bundle has no historical SHA binding')
            require(sha256(safe_path(root,name))==protected[name],'Cached EVAL bundle changed')
            sources.append(dict(fold_id=f['fold_id'],device=held,arm=arm,path=name,sha256=protected[name]))
    require(len(sources)==9 and len({x['path'] for x in sources})==9,'Exactly nine existing inner-EVAL bundles required')
    inputs={u['path']:u['sha256'] for u in sources}
    context_paths=['results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json',
        'results/cal_tail_protocol_v40/stage_B_candidate_001/completion.json','results/cal_tail_protocol_v40/stage_B_candidate_001/candidate_CAL_cutoffs.json',
        'results/rf_benign_coverage_v37/cutoffs.json','results/rf_benign_diversity_v36/cutoffs.json','results/rf_source_diversity_v34/cutoffs.json',
        'results/rf_binary_inner_v30/inner_cutoffs.json','results/rf_benign_coverage_v37/route_metrics.json',
        'results/pattern_holdout_v23/groups/groups.npz','models/research_reference/CURRENT_RESEARCH_REFERENCE.json']
    for f in frozen['original_folds']:
        context_paths.append(f"results/rf_benign_coverage_v37/cohorts/{f['evaluation_devices'][0]}/EVAL/rows.npz")
    for name in context_paths:inputs[name]=sha256(safe_path(root,name))
    return frozen['original_folds'],sources,inputs,manifest

class EVALAccess:
    def __init__(self,root,bindings):self.root=Path(root);self.bindings=bindings;self.loaded=[]
    def npz(self,name,keys):
        require(name in self.bindings,'Input is not evaluation-allowlisted')
        p=safe_path(self.root,name);require(sha256(p)==self.bindings[name],'EVAL/metadata SHA mismatch before load')
        with np.load(p,allow_pickle=False) as z:out={k:z[k].copy() for k in keys}
        require(sha256(p)==self.bindings[name],'EVAL/metadata changed while loading')
        self.loaded.append(name);return out

def load_frames(lock,root=ROOT):
    allowed={u['path']:u['sha256'] for u in lock['score_units']}
    role='results/pattern_holdout_v23/groups/groups.npz';allowed[role]=lock['input_bindings'][role]
    for f in lock['folds']:
        name=f"results/rf_benign_coverage_v37/cohorts/{f['evaluation_devices'][0]}/EVAL/rows.npz"
        allowed[name]=lock['input_bindings'][name]
    access=EVALAccess(root,allowed);roles=access.npz(role,['role'])['role'];frames={}
    for f in lock['folds']:
        held=f['evaluation_devices'][0];cohort=access.npz(f'results/rf_benign_coverage_v37/cohorts/{held}/EVAL/rows.npz',META)
        for u in [u for u in lock['score_units'] if u['fold_id']==f['fold_id']]:
            require(u['device']==held and u['arm'] in PATHS,'Unexpected evaluation device/arm')
            expected=f"results/{PATHS[u['arm']][0]}/scores/{f['fold_id']}/{PATHS[u['arm']][1]}/{held}/EVAL/scores.npz"
            require(u['path']==expected,'Unexpected/outer/CAL score path')
            frame=access.npz(u['path'],[*META,'scores','closed_set','candidate_class']);g=frame['group_id']
            require(g.dtype.kind in 'iu' and np.all(g>=0) and np.all(g<len(roles)) and np.all(roles[g]==2),'Only frozen EVAL-role groups allowed')
            for k in META:require(np.array_equal(frame[k],cohort[k]),'EVAL cohort/score alignment differs: '+k)
            frames[f['fold_id'],u['arm']]=frame
    require(len(frames)==9,'Missing evaluation score bundles')
    return frames,access.loaded
