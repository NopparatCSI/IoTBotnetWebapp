from pathlib import Path
from collections import Counter,defaultdict
import argparse,hashlib,json,platform,shutil,sys
import numpy as np
from . import methods as m,audit as a

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_proxy_fp_v50';PARENT=ROOT/'results/xgb_depth_proxy_v49';DATA=PARENT/'pilot_001'
PROTOCOL='docs/protocols/XGB_PROXY_FP_V50_DIAGNOSTIC_TH.md'

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def runtime():return dict(python=platform.python_version(),numpy=np.__version__)
def sources():
    paths=[*Path(__file__).parent.glob('*.py'),*(ROOT/'tests/diagnostics/xgb_proxy_fp_v50').glob('*.py'),ROOT/PROTOCOL,
        *[ROOT/f'src/diagnostics/xgb_cal_transfer_v45/{n}.py' for n in ('methods','audit')]]
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}

def numeric_guard(root,allowed):
    root=Path(root).resolve();allowed={Path(p).resolve() for p in allowed};seen=[]
    def hook(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,Path)):return
        p=Path(args[0]).resolve()
        if p.suffix.lower() not in {'.npy','.npz','.ubj','.joblib','.pkl','.csv'} or not p.is_relative_to(root):return
        if p not in allowed:raise PermissionError('Numerical access outside50 cached-score allowlist: '+str(p))
        seen.append(p.relative_to(root).as_posix())
    sys.addaudithook(hook);return seen

class Reader:
    def __init__(self,root,entries):self.root=Path(root).resolve();self.entries={e['path']:e for e in entries};self.events=[]
    def load(self,e):
        if e['path'] not in self.entries or e!=self.entries[e['path']] or e['role'] not in ('PROXY_CAL','MODEL_DEV'):raise PermissionError('Undeclaredscore/role')
        p=(self.root/e['path']).resolve()
        if not p.is_relative_to(self.root):raise PermissionError('Pathescaped')
        if sha(p)!=e['sha256']:raise ValueError('Cachedscore SHA changed')
        info=read(p.parent/'identity.json')
        if (info['fold_id'],info['depth'],info['local_role'])!=(e['fold_id'],e['depth'],e['role']):raise PermissionError('Identity mismatch')
        with np.load(p,allow_pickle=False) as z:f={k:z[k] for k in z.files}
        m.validate(f,e['role'])
        if len(f['scores'])!=info['rows']:raise ValueError('Frozenrowschanged')
        for v in f.values():v.flags.writeable=False
        self.events.append(dict(**e,rows=len(f['scores']),action='cached49_score_fields_only'));return f

def prepare():
    BASE.mkdir(exist_ok=True)
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Frozen50preserved')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful'] and tests['source_hashes_before']==tests['source_hashes_after']==sources()
    manifest=read(PARENT/'REPORT_MANIFEST.json')['files']
    for rel,h in manifest.items():assert sha(ROOT/rel)==h,rel
    archived=[]
    for rel,h in read(PARENT/'current_document_bindings.json')['files'].items():
        assert sha(ROOT/rel)==h;dst=BASE/'documentation_before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(ROOT/rel,dst)
        archived.append(dict(path=rel,before_sha256=h,preserved_previous_edition=dst.relative_to(ROOT).as_posix()))
    put(BASE/'documentation_archive_before.json',dict(files=archived))
    bindings={};entries=[];contract=read(DATA/'run_contract.json')
    def bind(p):
        rel=p.relative_to(ROOT).as_posix();h=sha(p)
        if rel in manifest:assert h==manifest[rel]
        bindings[rel]=h
    for fold in contract['folds']:
        for d in (3,6):
            for role in ('PROXY_CAL','MODEL_DEV'):
                p=DATA/'scores'/fold['fold_id']/str(d)/role/'scores.npz';bind(p)
                for n in ('identity.json','completion.json'):bind(p.parent/n)
                entries.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),fold_id=fold['fold_id'],depth=d,role=role))
    for name in ('proxy_cutoffs.json','all_proxy_cuts_frozen.json','models_CAL_frozen.json','MODEL_DEV_scores_frozen.json','run_contract.json','proxy_metrics.json','decision.json','input_access.json','completion.json'):bind(DATA/name)
    for name in ('REPORT_MANIFEST.json','completion.json','paired_proxy_errors.json','quality_limitations.json','PRESERVATION_BASELINE.json'):bind(PARENT/name)
    bind(ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json')
    bindings.update(sources())
    put(BASE/'execution_lock.json',dict(version=50,stage='frozen_after_synthetic_before_cached_arrays',runtime=runtime(),bindings=bindings,entries=entries,
        folds=contract['folds'],device_codes=read(ROOT/contract['dataset_manifest_path'])['device_codes'],tests_sha256=sha(BASE/'synthetic_test_record.json'),
        parent_manifest_sha256=sha(PARENT/'REPORT_MANIFEST.json'),only_cached49_scores=True,new_fit=False,new_predict=False,new_cut=False,
        FIT_feature_model_officialCAL_EVAL_outer4_permitted=False,latest_trained_experiment=49,latest_full_FIT_training_version=44,research_reference=10))
    print(json.dumps(dict(stage='50locked_before_score_values',score_bundles=len(entries),synthetic_tests=tests['tests_run'])))

def verify_lock():
    lock=read(BASE/'execution_lock.json');assert lock['runtime']==runtime()
    for rel,h in lock['bindings'].items():assert sha(ROOT/rel)==h,rel
    assert sha(BASE/'synthetic_test_record.json')==lock['tests_sha256'];return lock

def analyze(lock,out):
    out.mkdir(exist_ok=False);reader=Reader(ROOT,lock['entries']);data={};profiles=[];tails=[];cuts=[];cases=[];pairs=[];confusions=[];checks=0
    opened=numeric_guard(ROOT,[ROOT/e['path'] for e in lock['entries']])
    try:
        for e in lock['entries']:data[e['fold_id'],e['depth'],e['role']]=reader.load(e)
        originals=read(DATA/'proxy_cutoffs.json');oldmetrics=read(DATA/'proxy_metrics.json')
        for fold in lock['folds']:
            fid=fold['fold_id'];own={};codes=[lock['device_codes'].index(d) for d in fold['fit_devices']]
            for role in ('PROXY_CAL','MODEL_DEV'):m.paired(data[fid,3,role],data[fid,6,role])
            normal_by={}
            for depth in (3,6):
                cal=data[fid,depth,'PROXY_CAL'];dev=data[fid,depth,'MODEL_DEV'];normal=m.subset(dev,dev['classes']==0);normal_by[depth]=normal
                if set(np.unique(cal['devices']))!=set(codes) or set(np.unique(dev['devices']))!=set(codes):raise ValueError('Four declaredsourcesrequired')
                if set(map(int,cal['group_id'])) & set(map(int,dev['group_id'])):raise PermissionError('CAL/DEV inputgroup overlap')
                old=next(r for r in originals if r['fold_id']==fid and r['depth']==depth);cut=old['threshold'];own[depth]=cut
                report=m.calibrate(cal,cut);a.equal(report,a.calibration_ref(cal,cut));a.equal(report,old['calibration']);cuts.append(dict(fold_id=fid,depth=depth,**report));checks+=1
                conf=m.closed_pairs(dev);a.equal(conf,a.closed_pairs_ref(dev,m.CLASSES));confusions.append(dict(fold_id=fid,depth=depth,pairs=conf));checks+=1
                def describe(f,role,code,block):
                    nonlocal checks
                    result=m.profile(f,cut);a.equal(result,a.profile_ref(f,cut));checks+=1
                    profiles.append(dict(fold_id=fid,depth=depth,role=role,device_code=code,block=block,cut=cut,**result))
                for role,f in [('PROXY_CAL',cal),('MODEL_DEV',normal)]:
                    describe(f,role,None,None)
                    for code in codes:
                        g=m.subset(f,f['devices']==code);describe(g,role,code,None)
                        other=cal if role=='MODEL_DEV' else normal
                        blocks=sorted(set(map(int,g['blocks']))|set(map(int,other['blocks'][other['devices']==code])))
                        for block in blocks:describe(m.subset(g,g['blocks']==block),role,code,block)
                for code in [None,*codes]:
                    c=cal if code is None else m.subset(cal,cal['devices']==code);n=normal if code is None else m.subset(normal,normal['devices']==code)
                    tail=m.tail_support(c,n,cut);a.equal(tail,a.tail_ref(c,n,cut));tails.append(dict(fold_id=fid,depth=depth,device_code=code,**tail));checks+=1
                metrics=next(r['metrics'] for r in oldmetrics if r['fold_id']==fid and r['depth']==depth)
                det=metrics['row_detection'];normal_profile=next(p for p in profiles if (p['fold_id'],p['depth'],p['role'],p['device_code'],p['block'])==(fid,depth,'MODEL_DEV',None,None))
                assert normal_profile['FP']==det['FP'] and normal_profile['rows']==det['per_class']['benign']['support']
                assert sum(r['rows'] for r in conf)==metrics['row_closed']['actual_type_errors']
                assert int(np.sum((dev['classes']>0)&(dev['scores']<cut)))==det['FN']
                for code in codes:
                    p=next(p for p in profiles if (p['fold_id'],p['depth'],p['role'],p['device_code'],p['block'])==(fid,depth,'MODEL_DEV',code,None))
                    oldsource=next(s for s in metrics['sources'] if s['device_code']==code);assert p['FP']==oldsource['FP'] and p['rows']==oldsource['normal_rows'] and p['groups']==oldsource['normal_groups'];a.equal(p['FPR'],oldsource['FPR'])
            row=m.cases(data[fid,3,'MODEL_DEV'],data[fid,6,'MODEL_DEV'],own[3],own[6]);a.equal(row,a.cases_ref(data[fid,3,'MODEL_DEV'],data[fid,6,'MODEL_DEV'],own[3],own[6]));checks+=1
            states=Counter(c['state'] for c in row);pairs.append(dict(fold_id=fid,states=dict(sorted(states.items()))));cases.extend(dict(fold_id=fid,**c) for c in row)
            oldpair=next(r for r in read(PARENT/'paired_proxy_errors.json')['folds'] if r['fold_id']==fid)
            for label,keys in [('FP',('shared_FP','new_depth3_FP','resolved_depth3_FP')),('FN',('shared_FN','new_depth3_FN','recovered_depth3_FN'))]:
                assert [states[k] for k in keys]==[oldpair[label][k] for k in ('shared','new_in_depth3','resolved_by_depth3')]
        fp=[c for c in cases if c['classes']==0];groups=defaultdict(list);raw=defaultdict(list)
        for c in fp:groups[c['group_id']].append(c['fold_id']);raw[c['file_id'],c['row_index']].append(c['fold_id'])
        recurrence=dict(FP_union_fold_rows=len(fp),FP_union_distinct_raw_rows=len(raw),FP_union_distinct_inputgroups=len(groups),
            FP_groups_across_folds=[dict(group_id=g,folds=sorted(set(folds)),fold_rows=len(folds)) for g,folds in sorted(groups.items())],
            repeated_FP_raw_rows_across_folds=sum(len(set(fs))>1 for fs in raw.values()),
            counts_are_descriptive_not_independent_events=True)
        # Exact row-preserving counts; no changing cuts, labels, comparator or decision.
        for name,value in [('normal_profiles.json',profiles),('tail_transfer.json',tails),('calibration_audit.json',cuts),('paired_summary.json',pairs),('error_cases.json',cases),('closed_type_pairs.json',confusions),('recurrence.json',recurrence)]:put(out/name,value)
        put(out/'input_access.json',dict(reader_events=reader.events,numeric_open_paths=sorted(set(opened)),cached_bundles=len(reader.events),
            raw_features_opened=False,FIT_arrays_opened=False,models_deserialized=0,new_training=False,new_predict=False,new_cut=False,official_CAL_EVAL_opened=False,outer4_opened=False))
        put(out/'independent_audit.json',dict(status='passed',independent_product_checks=checks,profiles=len(profiles),tails=len(tails),proxycuts_reproduced=6,
            metrics49_and_pairs49_reproduced=True,all_cases_scalar_verified=True,parent49_decision_unchanged=read(DATA/'decision.json'),latest_trained_experiment=49,research_reference=10))
        put(out/'completion.json',dict(files={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()}))
    except BaseException as exc:
        put(out/'ERROR.json',dict(type=type(exc).__name__,message=str(exc),partial_preserved=True));raise

def run():
    lock=verify_lock();analyze(lock,BASE/'analysis_001');verify_lock()
    print(json.dumps(read(BASE/'analysis_001/independent_audit.json'),ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run','verify']);args=parser.parse_args()
    if args.action=='prepare':prepare()
    elif args.action=='run':run()
    else:print(json.dumps(verify_lock(),ensure_ascii=False,indent=2))
