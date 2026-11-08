from pathlib import Path
import argparse,json,shutil
import numpy as np
from . import methods as m
from src.diagnostics.xgb_proxy_fp_v50.run import Reader,numeric_guard,read,put,sha,runtime
from src.experiments.xgb_depth_proxy_v48.common import record,checked_record,check_seal,seal
from src.experiments.xgb_depth_proxy_v48.audit import compare

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_proxy_cal_v51';OLD=ROOT/'results/xgb_depth_proxy_v49';DATA=OLD/'pilot_001'
PROTOCOL='docs/protocols/XGB_PROXY_CAL_V51_PROTOCOL_TH.md'
HELPERS=['src/diagnostics/xgb_proxy_fp_v50/run.py','src/diagnostics/xgb_proxy_fp_v50/methods.py','src/diagnostics/xgb_proxy_fp_v50/audit.py',
    'src/diagnostics/xgb_cal_transfer_v45/methods.py','src/diagnostics/xgb_cal_transfer_v45/audit.py',
    'src/experiments/xgb_depth_proxy_v48/common.py','src/experiments/xgb_depth_proxy_v48/metrics.py','src/experiments/xgb_depth_proxy_v48/audit.py']

def sources():
    paths=[*Path(__file__).parent.glob('*.py'),*(ROOT/'tests/experiments/xgb_proxy_cal_v51').glob('*.py'),ROOT/PROTOCOL,*[ROOT/p for p in HELPERS]]
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}

def ready(out,lock_digest,fold_ids):
    out=Path(out);p=out/'all_cuts_frozen.json'
    if not p.exists():return False
    proof=checked_record(p)
    if proof['execution_lock_sha256']!=lock_digest or not proof['before_MODEL_DEV'] or proof['cuts_sha256']!=sha(out/'proxy_cuts.json'):raise ValueError('Foreign/tamperedcutproof')
    cuts=read(out/'proxy_cuts.json')
    if len(cuts)!=3 or {r['fold_id'] for r in cuts}!=set(fold_ids):raise ValueError('Three distinctcuts')
    for c in cuts:
        if len(c['sources'])!=4 or len({s['device_code'] for s in c['sources']})!=4 or not np.isfinite(c['candidate_cut']) or c['candidate_cut']!=max(s['cut'] for s in c['sources']) or c['candidate_cut']<c['baseline']['cut']:raise ValueError('Invalid source-maxcut')
    return True

def authorize(e,proof):
    if e['depth']!=6 or e['role'] not in ('PROXY_CAL','MODEL_DEV'):raise PermissionError('Depth6proxyonly')
    if e['role']=='MODEL_DEV' and not proof():raise PermissionError('ThreecandidatecutsbeforeDEV')

class ReplayReader(Reader):
    def __init__(self,root,entries,proof):super().__init__(root,entries);self.proof=proof
    def load(self,e):
        authorize(e,self.proof);f=super().load(e);self.events[-1]['all_three_cuts_verified_before_DEV']=e['role']=='MODEL_DEV';return f

def prepare():
    BASE.mkdir(exist_ok=True)
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Preserve51lock')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful'] and tests['source_hashes_before']==tests['source_hashes_after']==sources()
    bindings=sources();oldmanifest=read(OLD/'REPORT_MANIFEST.json')['files'];context=read(ROOT/'results/xgb_proxy_fp_v50/execution_lock.json');entries=[]
    for e in context['entries']:
        if e['depth']!=6:continue
        entries.append(e)
        for name in ('scores.npz','identity.json','completion.json'):
            p=(ROOT/e['path']).parent/name;rel=p.relative_to(ROOT).as_posix();assert sha(p)==oldmanifest[rel];bindings[rel]=sha(p)
    for rel in ['results/xgb_depth_proxy_v49/REPORT_MANIFEST.json','results/xgb_depth_proxy_v49/completion.json','results/xgb_depth_proxy_v49/pilot_001/proxy_metrics.json',
        'results/xgb_depth_proxy_v49/pilot_001/proxy_cutoffs.json','results/xgb_proxy_fp_v50/REPORT_MANIFEST.json',
        'deliverables/after_v50_development_review_2026-10-30_v1/REVIEW_MANIFEST.json','models/research_reference/CURRENT_RESEARCH_REFERENCE.json']:
        bindings[rel]=sha(ROOT/rel)
    archived=[]
    for rel,h in read(ROOT/'results/xgb_proxy_fp_v50/current_document_bindings.json')['files'].items():
        assert sha(ROOT/rel)==h;dst=BASE/'documentation_before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(ROOT/rel,dst)
        archived.append(dict(path=rel,before_sha256=h,preserved_previous_edition=dst.relative_to(ROOT).as_posix()))
    put(BASE/'documentation_archive_before.json',dict(files=archived))
    record(BASE/'execution_lock.json',dict(version=51,runtime=runtime(),bindings=bindings,entries=entries,folds=context['folds'],device_codes=context['device_codes'],
        test_sha256=sha(BASE/'synthetic_test_record.json'),stage='frozen_before_candidate_CAL_values',depth=6,new_fit=False,new_predict=False,
        official_CAL_EVAL_outer4=False,one_policy='max_four_source_empirical_1percent_cuts',DEV_seen_in49_50=True))
    print(json.dumps(dict(stage='51frozen',cached_bundles=len(entries),tests=tests['tests_run'])))

def verify_lock():
    lock=checked_record(BASE/'execution_lock.json');assert runtime()==lock['runtime']
    for rel,h in lock['bindings'].items():assert sha(ROOT/rel)==h,rel
    assert sha(BASE/'synthetic_test_record.json')==lock['test_sha256'];return lock

def execute(lock,out):
    out.mkdir(exist_ok=False);opened=numeric_guard(ROOT,[ROOT/e['path'] for e in lock['entries']]);digest=sha(BASE/'execution_lock.json')
    proof=lambda:ready(out,digest,[f['fold_id'] for f in lock['folds']]);reader=ReplayReader(ROOT,lock['entries'],proof);cuts=[];calframes={};rows=[];losses=[]
    try:
        for fold in lock['folds']:
            fid=fold['fold_id'];codes=[lock['device_codes'].index(d) for d in fold['fit_devices']];e=next(e for e in lock['entries'] if (e['fold_id'],e['role'])==(fid,'PROXY_CAL'))
            cal=reader.load(e);calframes[fid]=cal;c=m.source_cut(cal,codes);compare(c,m.source_cut_ref(cal,codes))
            original=next(r for r in read(DATA/'proxy_cutoffs.json') if r['depth']==6 and r['fold_id']==fid)
            assert c['baseline']['cut']==original['threshold'];assert c['baseline']['FP']==original['calibration']['FP'];cuts.append(dict(fold_id=fid,**c))
        put(out/'proxy_cuts.json',cuts);record(out/'all_cuts_frozen.json',dict(execution_lock_sha256=digest,before_MODEL_DEV=True,cuts_sha256=sha(out/'proxy_cuts.json')))
        assert proof()
        for fold in lock['folds']:
            fid=fold['fold_id'];codes=[lock['device_codes'].index(d) for d in fold['fit_devices']];e=next(e for e in lock['entries'] if (e['fold_id'],e['role'])==(fid,'MODEL_DEV'))
            f=reader.load(e);assert not set(map(int,f['group_id']))&set(map(int,calframes[fid]['group_id']));c=next(c for c in cuts if c['fold_id']==fid)
            old=m.metrics(f,c['baseline']['cut'],codes);new=m.metrics(f,c['candidate_cut'],codes)
            parent=next(r['metrics'] for r in read(DATA/'proxy_metrics.json') if r['fold_id']==fid and r['depth']==6);compare(old,parent)
            rows.append(dict(fold_id=fid,pooled=old,source_max=new))
            a=f['scores']>=c['baseline']['cut'];b=f['scores']>=c['candidate_cut']
            for i in np.flatnonzero(a!=b):losses.append(dict(fold_id=fid,**{k:int(f[k][i]) for k in m.META},score=float(f['scores'][i]),
                baseline_cut=c['baseline']['cut'],candidate_cut=c['candidate_cut'],transition='removed_FP' if f['classes'][i]==0 else 'lost_attack_alert'))
        decision=m.assess(rows);compare(decision,m.assess_ref(rows))
        for name,value in [('metrics.json',rows),('decision.json',decision),('changed_alert_cases.json',losses)]:put(out/name,value)
        put(out/'input_access.json',dict(events=reader.events,numerical_paths=sorted(set(opened)),all_candidate_cuts_before_DEV=True,new_fit=False,new_predict=False,
            models_loaded=0,FIT_features_opened=False,official_CAL_EVAL_opened=False,outer4_opened=False))
        seal(out);return decision
    except BaseException as exc:
        put(out/'ERROR.json',dict(type=type(exc).__name__,message=str(exc),partial_preserved=True));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);args=p.parse_args()
    if args.action=='prepare':prepare()
    else:lock=verify_lock();result=execute(lock,BASE/'replay_001');verify_lock();print(json.dumps(result,ensure_ascii=False,indent=2))
