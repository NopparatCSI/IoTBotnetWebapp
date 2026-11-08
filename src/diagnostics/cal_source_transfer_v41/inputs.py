"""Explicit historical source-CAL allowlist; no model/EVAL/FIT reader."""
from pathlib import Path
import numpy as np
from src.diagnostics.cal_group_bootstrap_v39.storage import read_record,read_json,sha256,safe_path,runtime
from .schema import META,VERSIONS
from .methods import require,validate_frame,validate_pair,validate_groups
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/cal_source_transfer_v41';PREP=BASE/'preparation';OUT=BASE/'analysis_001'

def specification(root=ROOT):
    root=Path(root);prep=root/'results/cal_source_transfer_v41/preparation';plan=read_record(prep/'protocol_plan.json');inv=read_record(prep/'input_inventory.json')
    require(sha256(root/plan['protocol_path'])==plan['protocol_sha256'] and sha256(prep/'input_inventory.json')==plan['input_inventory_sha256'],'Frozen protocol/inventory changed')
    require(plan['runtime_to_lock']==runtime() and plan['models']==list(VERSIONS),'Frozen runtime/models changed')
    require(plan['source_leaveout_cases']==24 and plan['original_block_cuts_to_verify']==120 and not plan['stage2_started'],'Historical protocol edition changed')
    expected={}
    for i,f in enumerate(plan['folds']):
        require(f['fold_id']==f'inner_{i:02d}' and len(set(f['calibration_devices']))==4,'Original folds/four sources required')
        require(set(f['calibration_devices'])==set(f['fit_devices']) and not set(f['evaluation_devices'])&set(f['calibration_devices']),'Source/held roles changed')
        for v,(folder,arm) in VERSIONS.items():
            for s in f['calibration_devices']:expected[f"results/{folder}/scores/{f['fold_id']}/{arm}/{s}/CAL/scores.npz"]=(v,f['fold_id'],s)
    units=inv['score_inputs'];require(len(units)==24 and len({u['path'] for u in units})==24,'Exactly 24 distinct source CAL score bundles required')
    for u in units:require(u['role']=='CAL' and expected.get(u['path'])==(u['version'],u['fold_id'],u['source_device']),'Non-CAL/held/outer score input')
    sources={s for f in plan['folds'] for s in f['calibration_devices']};meta={u['path']:u['sha256'] for u in inv['metadata_inputs']}
    expected_meta={'results/pattern_holdout_v23/groups/groups.npz'}|{f'results/rf_benign_coverage_v37/cohorts/{s}/CAL/{n}' for s in sources for n in ('rows.npz','identity.json')}
    require(set(meta)==expected_meta,'Only original source CAL metadata allowed')
    bindings={**{u['path']:u['sha256'] for u in units},**meta,**inv['context_inputs']}
    for p in [prep/'protocol_plan.json',prep/'input_inventory.json',root/plan['protocol_path'],prep/'REPORT_MANIFEST.json',prep/'completion.json',root/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json']:
        bindings[p.relative_to(root).as_posix()]=sha256(p)
    for n,h in bindings.items():require(sha256(safe_path(root,n))==h,'Bound input changed: '+n)
    return plan,inv,bindings

class CALAccess:
    def __init__(self,root,bindings):self.root=Path(root);self.bindings=bindings;self.loaded=[]
    def npz(self,name,keys):
        require(name in self.bindings and (name=='results/pattern_holdout_v23/groups/groups.npz' or '/CAL/' in name),'Only allowlisted source CAL/role arrays permitted')
        require(not any('/'+s+'/' in name for s in ('EVAL','FIT')),'EVAL/FIT forbidden')
        p=safe_path(self.root,name);require(sha256(p)==self.bindings[name],'Input hash changed before load')
        with np.load(p,allow_pickle=False) as z:result={k:z[k].copy() for k in keys}
        require(sha256(p)==self.bindings[name],'Input hash changed during load');self.loaded.append(name);return result

def load_cal(lock,root=ROOT):
    plan=lock['plan'];inv=lock['inventory'];allowed={u['path']:u['sha256'] for u in inv['score_inputs']+inv['metadata_inputs']}
    access=CALAccess(root,allowed);roles=access.npz('results/pattern_holdout_v23/groups/groups.npz',['role'])['role'];cohorts={}
    sources=sorted({s for f in plan['folds'] for s in f['calibration_devices']})
    for s in sources:
        n=f'results/rf_benign_coverage_v37/cohorts/{s}/CAL/';cohorts[s]=access.npz(n+'rows.npz',META)
        identity=read_json(Path(root)/(n+'identity.json'));require(identity['role']==1 and identity['rows']==len(cohorts[s]['classes']),'Original CAL identity changed')
    frames={}
    for f in plan['folds']:
        for u in [u for u in inv['score_inputs'] if u['fold_id']==f['fold_id']]:
            require(u['source_device'] in f['calibration_devices'] and u['source_device'] not in f['evaluation_devices'],'Excluded original held input')
            frame=access.npz(u['path'],[*META,'scores']);validate_frame(frame);g=frame['group_id']
            require(np.all(g<len(roles)) and np.all(roles[g]==1),'Only CAL-role global groups allowed')
            for k in META:require(np.array_equal(frame[k],cohorts[u['source_device']][k]),'Cached cohort alignment mismatch: '+k)
            frames[u['version'],f['fold_id'],u['source_device']]=frame
        for s in f['calibration_devices']:validate_pair(frames['V36',f['fold_id'],s],frames['V37',f['fold_id'],s])
        for v in VERSIONS:validate_groups([frames[v,f['fold_id'],s] for s in f['calibration_devices']])
    require(len(frames)==24,'Missing CAL frames');return frames,access.loaded
