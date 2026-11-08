from pathlib import Path
from collections import Counter
import argparse,csv,hashlib,json,platform
import numpy as np
from . import methods as m
from . import audit

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_cal_transfer_v45';V44=ROOT/'results/rf_xgb_v44';DATA=V44/'P3_P5_001'
PROTOCOL=ROOT/'docs/protocols/XGB_CAL_TRANSFER_V45_PROTOCOL_TH.md'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def write_csv(p,rows):
    with Path(p).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def runtime():return dict(python=platform.python_version(),numpy=np.__version__)


class ScoreReader:
    def __init__(self,entries):self.entries={x['path']:x for x in entries};self.events=[]
    def load(self,entry):
        rel=entry['path']
        if rel not in self.entries or entry!=self.entries[rel]:raise PermissionError('Undeclared score/fold/role/arm/device')
        if entry['role'] not in ('CAL','EVAL'):raise PermissionError('Only CAL/EVAL cached scores')
        p=(ROOT/rel).resolve()
        if not p.is_relative_to(ROOT):raise PermissionError('Path escaped project')
        if sha(p)!=entry['sha256']:raise ValueError('Frozen score SHA differs')
        info=read(p.parent/'identity.json')
        for key in ('fold_id','arm','role','device'):
            if info[key]!=entry[key]:raise PermissionError('Score identity role mismatch')
        with np.load(p,allow_pickle=False) as z:f={key:z[key] for key in m.FIELDS}
        m.validate(f,entry['role'])
        if len(f['scores'])!=info['rows']:raise ValueError('Identity rowcount changed')
        self.events.append(dict(**entry,rows=len(f['scores']),action='cached_score_fields_only'))
        return f


def prepare():
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Existing45lock preserved')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful']
    manifest=read(V44/'REPORT_MANIFEST.json')['files'];parent=read(V44/'P3_execution_lock.json');entries=[];bindings={}
    def bind(p,expected=None):
        rel=p.relative_to(ROOT).as_posix();h=sha(p)
        if expected is not None and h!=expected:raise ValueError('Parent manifest SHA differs: '+rel)
        bindings[rel]=h
    for fold in parent['folds']:
        for arm in ('rf_fixed','xgb'):
            for role,devices in [('CAL',fold['calibration_devices']),('EVAL',fold['evaluation_devices'])]:
                for device in devices:
                    p=DATA/'scores'/fold['fold_id']/arm/role/device/'scores.npz';rel=p.relative_to(ROOT).as_posix();bind(p,manifest[rel])
                    for name in ('identity.json','completion.json'):bind(p.parent/name,manifest[(p.parent/name).relative_to(ROOT).as_posix()])
                    entries.append(dict(path=rel,sha256=sha(p),fold_id=fold['fold_id'],arm=arm,role=role,device=device))
    for p in [DATA/'cutoffs.json',DATA/'route_metrics.json',DATA/'all_cutoffs_frozen.json',DATA/'input_access.json',DATA/'decision.json',DATA/'completion.json',V44/'REPORT_MANIFEST.json',V44/'completion.json',V44/'DATA_AUDIT.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json']:
        bind(p,manifest.get(p.relative_to(ROOT).as_posix()))
    for folder in [Path(__file__).parent,ROOT/'tests/diagnostics/xgb_cal_transfer_v45']:
        for p in folder.glob('*.py'):bind(p)
    bind(PROTOCOL)
    put(BASE/'execution_lock.json',dict(version=45,stage='locked_before_cached_score_array_access',runtime=runtime(),folds=parent['folds'],entries=entries,bindings=bindings,
        synthetic_tests_sha256=sha(BASE/'synthetic_test_record.json'),analysis_output='analysis_002',previous_attempt='execution_lock_001.json',only_cached_scores=True,new_fit=False,new_predict=False,new_cut=False,
        rawfeatures_FIT_modelobjects_outer4_permitted=False,latest_trained_model=44,research_reference=10))
    print(json.dumps(dict(stage='v45_locked_before_arrays',bundles=len(entries),CAL=24,EVAL=6)))


def verify_lock():
    lock=read(BASE/'execution_lock.json');assert runtime()==lock['runtime']
    for p,h in lock['bindings'].items():assert sha(ROOT/p)==h,p
    assert sha(BASE/'synthetic_test_record.json')==lock['synthetic_tests_sha256'];return lock


def run():
    lock=verify_lock();out=BASE/lock['analysis_output'];out.mkdir(exist_ok=False);reader=ScoreReader(lock['entries'])
    data={};profiles=[];transfer=[];cut_audits=[];pairs=[];cases=[];slice_rows=[];independent_checks=0
    cuts=read(DATA/'cutoffs.json');routes=read(DATA/'route_metrics.json')
    for entry in lock['entries']:
        data[entry['fold_id'],entry['arm'],entry['role'],entry['device']]=reader.load(entry)
    def profile(name,arm,role,device,block,f,cut):
        nonlocal independent_checks
        for weighting,g in [('row_weighted',f),('pattern_weighted',m.collapse(f))]:
            result=m.describe(g,cut);audit.equal(result,audit.describe_ref(g,cut));independent_checks+=1
            profiles.append(dict(fold_id=name,arm=arm,role=role,device=device,block=block,weighting=weighting,**result))
    for fold in lock['folds']:
        name=fold['fold_id'];held=fold['evaluation_devices'][0];cal_by_arm={};normal_by_arm={};owncuts={}
        for role,devices in [('CAL',fold['calibration_devices']),('EVAL',[held])]:
            for device in devices:
                a=data[name,'rf_fixed',role,device];b=data[name,'xgb',role,device];m.paired(a,b)
                for arm in ('rf_fixed','xgb'):
                    p=next(e['path'] for e in lock['entries'] if (e['fold_id'],e['arm'],e['role'],e['device'])==(name,arm,role,device))
                    info=read((ROOT/p).parent/'identity.json')
                    if arm=='rf_fixed':feature_identity=info['raw_feature_sha256']
                    else:assert info['raw_feature_sha256']==feature_identity
        for arm in ('rf_fixed','xgb'):
            own=next(c for c in cuts if c['fold_id']==name and c['arm']==arm);cut=own['threshold'];owncuts[arm]=cut
            sources={d:data[name,arm,'CAL',d] for d in fold['calibration_devices']};constraints,drivers=m.calibration(sources,cut)
            audit.calibration_ref(sources,cut,constraints)
            for row,original in zip(constraints,own['constraints']):
                for k in ('block','rows','budget','cutoff'):assert row[k]==original[k]
                assert row['FP_at_block_cut']==original['FP']
            cut_audits.append(dict(fold_id=name,arm=arm,official_cut=cut,drivers=drivers,constraints=constraints,independent_audit=True))
            cal=m.concatenate(list(sources.values()));m.collapse(cal)
            heldframe=data[name,arm,'EVAL',held];m.collapse(heldframe)
            normal=m.subset(heldframe,heldframe['classes']==0);normal_by_arm[arm]=normal;cal_by_arm[arm]=cal
            assert not np.intersect1d(cal['group_id'],heldframe['group_id']).size
            profile(name,arm,'CAL','__pooled__',None,cal,cut)
            source_fprs=[]
            for d,f in sources.items():
                source_fprs.append(float(np.mean(f['scores']>=cut)));profile(name,arm,'CAL',d,None,f,cut)
                for block in range(5):profile(name,arm,'CAL',d,block,m.subset(f,f['blocks']==block),cut)
            profile(name,arm,'EVAL',held,None,normal,cut)
            for block in range(5):profile(name,arm,'EVAL',held,block,m.subset(normal,normal['blocks']==block),cut)
            for weighting,c,h in [('row_weighted',cal,normal),('pattern_weighted',m.collapse(cal),m.collapse(normal))]:
                cs=m.describe(c,cut);hs=m.describe(h,cut);tails=m.tail_support(c,h,cut);audit.equal(tails,audit.tail_ref(c,h,cut));independent_checks+=1
                transfer.append(dict(fold_id=name,arm=arm,device=held,weighting=weighting,official_cut=cut,cut_drivers=drivers,
                    CAL_normal_rows=len(c['scores']),held_normal_rows=len(h['scores']),CAL_FPR=cs['FPR'],held_FPR=hs['FPR'],
                    held_minus_CAL_FPR=hs['FPR']-cs['FPR'],held_over_CAL_FPR=hs['FPR']/cs['FPR'] if cs['FPR'] else None,
                    mean_source_row_FPR=float(np.mean(source_fprs)),CAL_score_quantiles=cs['score_quantiles'],held_score_quantiles=hs['score_quantiles'],
                    FP=hs['FP'],FP_closed_heads=hs['FP_closed_heads'],FP_candidate_heads=hs['FP_candidate_heads'],FP_score_ge_05=hs['FP_score_ge_05'],
                    FP_margin_0_to_001=hs['FP_margin_0_to_001'],FP_margin_001_to_01=hs['FP_margin_001_to_01'],FP_margin_gt_01=hs['FP_margin_gt_01'],
                    FP_score_quantiles=hs['FP_score_quantiles'],**tails))
            r=next(r for r in routes if r['fold_id']==name and r['method']==arm);det=r['metrics']['row_weighted']['detection']
            assert r['threshold']==cut
            for cls,label in enumerate(m.CLASSES):
                at=heldframe['classes']==cls;original=det['per_class'][label]
                assert int(at.sum())==original['support']
                if original['support']:assert int(np.sum(heldframe['scores'][at]>=cut))==original['alerts']
            assert det['FP']==int(np.sum(normal['scores']>=cut))
            assert det['FN']==int(np.sum((heldframe['classes']>0)&(heldframe['scores']<cut)))
        a=data[name,'rf_fixed','EVAL',held];b=data[name,'xgb','EVAL',held];ca=owncuts['rf_fixed'];cb=owncuts['xgb'];states=m.transitions(a,b,ca,cb)
        expected=[audit.state_ref(y,x,z,ca,cb) for y,x,z in zip(a['classes'],a['scores'],b['scores'])];assert list(states)==expected
        totals={k:int(np.sum(states==k)) for k in ('shared_FP','new_XGB_FP','resolved_RF_FP','both_correct','shared_FN','new_XGB_FN','recovered_RF_FN','both_detected')}
        pairs.append(dict(fold_id=name,device=held,rows=len(states),**totals))
        for cls in np.unique(a['classes']):
            for state in sorted(set(states[a['classes']==cls])):
                at=(a['classes']==cls)&(states==state);slice_rows.append(dict(fold_id=name,device=held,class_id=m.CLASSES[int(cls)],transition=state,rows=int(at.sum()),patterns=int(len(np.unique(a['group_id'][at]))),
                    RF_closed_heads=dict(Counter(m.CLASSES[int(c)] for c in a['closed_set'][at])),XGB_closed_heads=dict(Counter(m.CLASSES[int(c)] for c in b['closed_set'][at])),
                    XGB_candidate_heads=dict(Counter(m.CLASSES[int(c)] for c in b['candidate_class'][at]))))
        refs={arm:np.sort(f['scores']) for arm,f in cal_by_arm.items()}
        for i,state in enumerate(states):
            if state in ('both_correct','both_detected'):continue
            row=dict(case_id=f"{name}:{int(a['file_id'][i])}:{int(a['row_index'][i])}",fold_id=name,device=held,class_id=m.CLASSES[int(a['classes'][i])],
                transition=str(state),file_id=int(a['file_id'][i]),row_index=int(a['row_index'][i]),group_id=int(a['group_id'][i]),block=int(a['blocks'][i]))
            for label,f,cut in [('RF',a,ca),('XGB',b,cb)]:
                reference=refs['rf_fixed' if label=='RF' else 'xgb'];s=float(f['scores'][i])
                row.update({label+'_score':s,label+'_cut':cut,label+'_margin':s-cut,label+'_closed':m.CLASSES[int(f['closed_set'][i])],
                    label+'_candidate':m.CLASSES[int(f['candidate_class'][i])],label+'_candidate_score':float(f['candidate_score'][i]),
                    label+'_CAL_ge_score':int(len(reference)-np.searchsorted(reference,s,side='left')),label+'_above_CAL_max':s>float(reference[-1])})
            row['historical_regression_only']=True;cases.append(row)
    overall={k:sum(x[k] for x in pairs) for k in ('shared_FP','new_XGB_FP','resolved_RF_FP','shared_FN','new_XGB_FN','recovered_RF_FN')}
    assert overall['shared_FP']+overall['resolved_RF_FP']==334 and overall['shared_FP']+overall['new_XGB_FP']==483
    assert overall['shared_FN']+overall['recovered_RF_FN']==20 and overall['shared_FN']+overall['new_XGB_FN']==4
    for name,value in [('normal_score_profiles',profiles),('transfer_summary',transfer),('CAL_cut_audit',cut_audits),('paired_error_summary',dict(overall=overall,per_device=pairs)),('paired_error_slices',slice_rows)]:put(out/(name+'.json'),value)
    write_csv(out/'transfer_summary.csv',transfer);write_csv(out/'paired_error_slices.csv',slice_rows);write_csv(out/'held_error_regression_cases.csv',cases)
    put(out/'independent_audit.json',dict(status='passed',normal_and_tail_profiles_verified=independent_checks,CAL_constraints_verified=120,cuts_verified=6,
        paired_rows_verified=sum(x['rows'] for x in pairs),original_class_metrics_reproduced=True,error_cases=len(cases),CAL_EVAL_group_overlap=0))
    put(out/'input_access.json',dict(events=reader.events,distinct_cached_bundles=30,FIT_rawfeatures_modelobjects_outer4_opened=False,new_fit_predict_cut=False))
    verify_lock()
    put(out/'completion.json',dict(version=45,status='completed_diagnostic_only',execution_lock_sha256=sha(BASE/'execution_lock.json'),files={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}))
    print(json.dumps(dict(stage='v45_analysis_complete',overall=overall,profiles=len(profiles),independent_checks=independent_checks,error_cases=len(cases))))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);a=p.parse_args();{'prepare':prepare,'run':run}[a.stage]()
