from pathlib import Path
import argparse,csv,hashlib,json,platform,sys
import numpy as np
from .methods import META,CLASSES,aligned,summarize
from .audit import check

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'results/paired_errors_v43'
V36=ROOT/'results/rf_benign_diversity_v36'
V42=ROOT/'results/rf_benign_density_coverage_v42/P3_P5_001'
PROTOCOL=ROOT/'docs/protocols/PAIRED_ERRORS_V43_PROTOCOL_TH.md'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def write_csv(p,rows):
    with Path(p).open('x',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def runtime():return dict(python=platform.python_version(),numpy=np.__version__)


class ScoreReader:
    def __init__(self,allowed):self.allowed={str((ROOT/p).resolve()):h for p,h in allowed.items()};self.events=[]
    def load(self,p,role='EVAL'):
        path=str(Path(p).resolve())
        if role!='EVAL' or path not in self.allowed: raise PermissionError('Only six bound EVAL score bundles permitted')
        if sha(path)!=self.allowed[path]: raise ValueError('Score SHA changed')
        with np.load(path,allow_pickle=False) as z: f={k:z[k] for k in (*META,'scores','closed_set','candidate_class')}
        self.events.append(dict(path=path,role=role,sha256=self.allowed[path],rows=len(f['classes'])))
        return f


def prepare():
    if (OUT/'execution_lock.json').exists():raise FileExistsError('Existing lock preserved')
    tests=read(OUT/'synthetic_test_record.json')
    if not tests['successful']:raise ValueError('Tests must pass before array access')
    lock42=read(ROOT/'results/rf_benign_density_coverage_v42/revisions/P3_P5_001/execution_lock.json')
    seal42=read(V42/'completion.json')['files'];manifest36=read(V36/'REPORT_MANIFEST.json')['files']
    bound={};pairs=[]
    def bind(p,expected=None):
        rel=Path(p).relative_to(ROOT).as_posix();h=sha(p)
        if expected is not None and h!=expected:raise ValueError('Parent seal differs: '+rel)
        bound[rel]=h;return rel
    for fold in lock42['folds']:
        name=fold['fold_id'];d=fold['evaluation_devices'][0]
        a=V36/f'scores/{name}/hybrid/{d}/EVAL/scores.npz';b=V42/f'scores/{name}/EVAL/{d}/scores.npz'
        pa=bind(a,manifest36[a.relative_to(ROOT).as_posix()]);pb=bind(b,seal42[b.relative_to(V42).as_posix()])
        pairs.append(dict(fold_id=name,device=d,v36=pa,v42=pb))
        for p in [a.parent/'completion.json',a.parent/'performance.json',b.parent/'completion.json',b.parent/'identity.json']:bind(p)
    for p in [V36/'cutoffs.json',V42/'cutoffs.json',V42/'route_metrics.json',V42/'decision.json',PROTOCOL,
              ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json']:
        bind(p)
    src=[*sorted(Path(__file__).parent.glob('*.py')),*sorted((ROOT/'tests/diagnostics/paired_errors_v43').glob('*.py'))]
    for p in src:bind(p)
    allowed={v[k]:bound[v[k]] for v in pairs for k in ('v36','v42')}
    put(OUT/'execution_lock.json',dict(version=43,stage='locked_before_score_array_access',runtime=runtime(),pairs=pairs,
        bindings=bound,allowed_score_bundles=allowed,tests_sha256=sha(OUT/'synthetic_test_record.json'),
        protocol_sha256=sha(PROTOCOL),near_cut_absolute_margin=.01,cut_search=False,fit=False,predict=False,
        FIT_CAL_raw_features_model_objects_outer4_permitted=False,latest_trained_model=42,reference_version=10))
    print(json.dumps(dict(stage='v43_locked',score_bundles=len(allowed))))


def run():
    lock=read(OUT/'execution_lock.json')
    if runtime()!=lock['runtime']:raise ValueError('Runtime changed')
    for p,h in lock['bindings'].items():
        if sha(ROOT/p)!=h:raise ValueError('Bound input changed: '+p)
    if sha(OUT/'synthetic_test_record.json')!=lock['tests_sha256']:raise ValueError('Tests changed')
    target=OUT/'analysis_001';target.mkdir(exist_ok=False)
    reader=ScoreReader(lock['allowed_score_bundles']);c36=read(V36/'cutoffs.json');c42=read(V42/'cutoffs.json')
    routes=read(V42/'route_metrics.json');tables=[];cases=[];guard=[];totals=[];audits=[]
    for pair in lock['pairs']:
        name=pair['fold_id'];d=pair['device'];a=reader.load(ROOT/pair['v36']);b=reader.load(ROOT/pair['v42'])
        ca=next(x['threshold'] for x in c36 if x['fold_id']==name and x['arm']=='hybrid')
        cb=next(x['threshold'] for x in c42 if x['fold_id']==name)
        states,rows=summarize(a,b,ca,cb);audits.append(dict(fold_id=name,**check(a,b,ca,cb,states,rows,CLASSES)))
        # Published score bundles share raw feature identity; no raw features opened here.
        assert read(ROOT/pair['v36'].replace('scores.npz','performance.json'))['raw_feature_sha256']==read(ROOT/pair['v42'].replace('scores.npz','identity.json'))['raw_feature_sha256']
        for label,f in [('v36',a),('v42',b)]:
            _,first,inverse=np.unique(f['group_id'],return_index=True,return_inverse=True)
            for key in ('scores','closed_set','candidate_class'):
                if not np.array_equal(f[key],f[key][first][inverse]):raise ValueError('Same-input scores/heads differ')
        fact=dict(fold_id=name,device=d,rows=len(states),patterns=len(np.unique(a['group_id'])),cut36=ca,cut42=cb)
        for state in sorted(set(states)):fact[state]=int(np.sum(states==state))
        for version,f,cut,method in [(36,a,ca,'hybrid_CAL4'),(42,b,cb,'candidate42')]:
            m=next(x for x in routes if x['fold_id']==name and x['method']==method)
            assert m['threshold']==cut
            for cls in range(11):
                mask=f['classes']==cls;r=m['metrics']['row_weighted']['detection']['per_class'][CLASSES[cls]]
                assert int(mask.sum())==r['support']
                if r['support']:assert int(np.sum(f['scores'][mask]>=cut))==r['alerts']
            det=m['metrics']['row_weighted']['detection'];benign=f['classes']==0;alert=f['scores']>=cut
            fp=int(np.sum(benign&alert));fn=int(np.sum(~benign&~alert))
            assert (fp,fn)==(det['FP'],det['FN']);fact['FP'+str(version)]=fp;fact['FN'+str(version)]=fn
        for r in rows:tables.append(dict(fold_id=name,device=d,**r))
        for i,state in enumerate(states):
            cls=int(a['classes'][i]);is_guard=(name=='inner_00' and cls==5) or (name=='inner_02' and cls==4)
            if state in ('both_correct','both_detected') and not is_guard:continue
            r=dict(case_id=f"{name}:{int(a['file_id'][i])}:{int(a['row_index'][i])}",fold_id=name,device=d,
                class_id=CLASSES[cls],transition=str(state),group_id=int(a['group_id'][i]),
                file_id=int(a['file_id'][i]),row_index=int(a['row_index'][i]),block=int(a['blocks'][i]),
                score36=float(a['scores'][i]),score42=float(b['scores'][i]),cut36=ca,cut42=cb,
                closed36=CLASSES[int(a['closed_set'][i])],closed42=CLASSES[int(b['closed_set'][i])],
                candidate36=CLASSES[int(a['candidate_class'][i])],candidate42=CLASSES[int(b['candidate_class'][i])],
                margin36=float(a['scores'][i]-ca),margin42=float(b['scores'][i]-cb),historical_regression_only=True)
            if state not in ('both_correct','both_detected'):cases.append(r)
            if is_guard:guard.append(r)
        totals.append(fact)
    overall={k:sum(x.get(k,0) for x in totals) for k in ('FP36','FP42','FN36','FN42','persistent_FP','new_FP','resolved_FP','persistent_FN','new_FN','recovered_FN')}
    assert (overall['FP36'],overall['FP42'],overall['FN36'],overall['FN42'])==(337,479,20,15)
    assert overall['new_FP']-overall['resolved_FP']==142 and overall['recovered_FN']-overall['new_FN']==5
    put(target/'transition_summary.json',dict(overall=overall,per_device=totals))
    put(target/'transition_slices.json',tables);write_csv(target/'transition_slices.csv',tables)
    write_csv(target/'error_regression_cases.csv',cases);write_csv(target/'guard_regression_cases.csv',guard)
    put(target/'independent_audit.json',dict(status='passed',folds=audits,original_class_support_alerts_FP_FN_reproduced=True,
        paired_raw_identity_metadata_equal=True,repeated_input_outputs_exact=True,error_cases=len(cases),guard_cases=len(guard)))
    put(target/'input_access.json',dict(events=reader.events,numerical_FIT_CAL_features_model_objects_outer4_opened=False))
    for p,h in lock['bindings'].items():assert sha(ROOT/p)==h,p
    put(target/'completion.json',dict(version=43,status='completed_audited_diagnostic_only',execution_lock_sha256=sha(OUT/'execution_lock.json'),
        files={p.relative_to(target).as_posix():sha(p) for p in sorted(target.iterdir()) if p.is_file()},parents_unchanged=True))
    print(json.dumps(dict(stage='v43_complete',**overall,audits_passed=True)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);args=p.parse_args()
    {'prepare':prepare,'run':run}[args.stage]()
