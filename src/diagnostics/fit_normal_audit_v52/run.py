from pathlib import Path
import argparse,json,shutil,math
import numpy as np
from . import methods as m
from src.diagnostics.xgb_proxy_fp_v50.run import read,put,sha,numeric_guard
from src.experiments.xgb_depth_proxy_v48.common import load,arrsha,record,checked_record,seal
from src.experiments.xgb_depth_proxy_v48.audit import compare
from src.experiments.rf_benign_density_coverage_v42_p2.loader import BoundReader

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/fit_normal_audit_v52';PROTOCOL='docs/protocols/FIT_NORMAL_AUDIT_V52_PROTOCOL_TH.md'
ROLES=('PROXY_CAL','MODEL_DEV','INNER_FIT')
HELPERS=['src/diagnostics/xgb_proxy_fp_v50/run.py','src/diagnostics/xgb_proxy_fp_v50/methods.py','src/diagnostics/xgb_proxy_fp_v50/audit.py',
 'src/diagnostics/xgb_cal_transfer_v45/methods.py','src/diagnostics/xgb_cal_transfer_v45/audit.py','src/experiments/xgb_depth_proxy_v48/common.py',
 'src/experiments/xgb_depth_proxy_v48/audit.py','src/experiments/rf_benign_density_coverage_v42_p2/loader.py']
def runtime():
    import platform,scipy
    return dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
def sources():
    paths=[*Path(__file__).parent.glob('*.py'),*(ROOT/'tests/diagnostics/fit_normal_audit_v52').glob('*.py'),ROOT/PROTOCOL,*[ROOT/p for p in HELPERS]]
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
def prepare():
    BASE.mkdir(exist_ok=True)
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Preserve52lock')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful'] and tests['source_hashes_before']==tests['source_hashes_after']==sources()
    contract=read(ROOT/'results/xgb_depth_proxy_v48/REAL_RUN_TEMPLATE.json');manifest=read(ROOT/contract['dataset_manifest_path']);bindings=sources();allowed=[]
    def bind(rel,expected=None,numeric=False):
        h=sha(ROOT/rel)
        if expected is not None:assert h==expected,rel
        bindings[rel]=h
        if numeric:allowed.append(rel)
    bind(contract['dataset_manifest_path'],contract['dataset_manifest_sha256'])
    for s in contract['samples']:
        for p,h in [('rows_path','rows_sha256'),('partition_path','partition_sha256'),('full_weights_path','full_weights_sha256')]:bind(s[p],s[h],True)
    needed={manifest['groups_path']}
    for r in manifest['inventory']:
        needed.add(r['assignment_path'])
        if r['class_index']==0:needed.update([r['feature_path'],r['cache_rows_path']])
    for rel in sorted(needed):bind(rel,manifest['entries'][rel]['sha256'],True)
    for rel in ['results/xgb_group_stratified_v47/REPORT_MANIFEST.json','results/rf_xgb_v44/P2_inputs_001/all_inputs_frozen.json',
        'results/xgb_proxy_fp_v50/REGRESSION_CASES.json','results/xgb_proxy_fp_v50/DIAGNOSTIC_FACTS.json','results/xgb_proxy_cal_v51/REPORT_MANIFEST.json',
        'results/xgb_proxy_cal_v51/replay_001/decision.json','models/research_reference/CURRENT_RESEARCH_REFERENCE.json']:bind(rel)
    archived=[]
    for rel,h in read(ROOT/'results/xgb_proxy_cal_v51/current_document_bindings.json')['files'].items():
        assert sha(ROOT/rel)==h;dst=BASE/'documentation_before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(ROOT/rel,dst)
        archived.append(dict(path=rel,before_sha256=h,preserved_previous_edition=dst.relative_to(ROOT).as_posix()))
    put(BASE/'documentation_archive_before.json',dict(files=archived))
    record(BASE/'execution_lock.json',dict(version=52,stage='frozen_before_FIT_values',runtime=runtime(),bindings=bindings,numeric_allowlist=sorted(set(allowed)),contract=contract,
        tests_sha256=sha(BASE/'synthetic_test_record.json'),normal_features_only=True,model_objects_officialCAL_EVAL_outer4=False,new_fit=False,new_cut=False))
    print(json.dumps(dict(stage='52frozen',allowed_numeric_files=len(set(allowed)),tests=tests['tests_run'])))

def verify_lock():
    lock=checked_record(BASE/'execution_lock.json');assert runtime()==lock['runtime']
    for rel,h in lock['bindings'].items():assert sha(ROOT/rel)==h,rel
    assert sha(BASE/'synthetic_test_record.json')==lock['tests_sha256'];return lock

def execute(lock,out):
    out.mkdir(exist_ok=False);contract=lock['contract'];manifest=read(ROOT/contract['dataset_manifest_path']);backend=BoundReader(ROOT,manifest)
    opened=numeric_guard(ROOT,[ROOT/p for p in lock['numeric_allowlist']]);cases=read(ROOT/'results/xgb_proxy_fp_v50/REGRESSION_CASES.json')['cases']
    massrows=[];known=[];geometries=[];summaries=[];audits=[];all_records=[]
    try:
        for fold,sample in zip(contract['folds'],contract['samples']):
            fid=fold['fold_id'];full=load(ROOT/sample['rows_path']);parts=load(ROOT/sample['partition_path']);weights=np.load(ROOT/sample['full_weights_path'],allow_pickle=False);roles=parts['local_roles'];codes=[manifest['device_codes'].index(d) for d in fold['fit_devices']]
            assert set(np.unique(full['devices']))==set(codes);backend.validate_frame(full)
            assert arrsha(roles)==sample['local_roles_sha256'];assert sum(len(np.unique(full['group_id'][roles==i])) for i in range(3))==len(np.unique(full['group_id']))
            for role,at in [('FULL_FIT',np.arange(len(roles))),*[(name,parts[name+'_indices']) for name in ROLES]]:
                if role!='FULL_FIT':
                    code=ROLES.index(role);assert np.array_equal(at,np.flatnonzero(roles==code));assert arrsha(at)==sample['partitions'][role]['indices_sha256']
                    assert np.array_equal(weights[at],parts[role+'_weights']) and arrsha(weights[at])==sample['partitions'][role]['weights_sha256']
                row=m.mass(full['classes'][at],full['group_id'][at],weights[at]);compare(row,m.mass_ref(full['classes'][at],full['group_id'][at],weights[at]));normal=row['0']['weight_mass'];attack=sum(v['weight_mass'] for k,v in row.items() if k!='0')
                massrows.append(dict(fold_id=fid,role=role,rows=len(at),classes=row,normal_mass=normal,attack_mass=attack,attack_to_normal_ratio=attack/normal if normal else None))
            ids={(int(file),int(row)):i for i,(file,row) in enumerate(zip(full['file_id'],full['row_index']))};annotation={}
            for c in cases:
                if c['fold_id']!=fid:continue
                i=ids[c['file_id'],c['row_index']]
                for key in ('classes','devices','group_id'):assert int(full[key][i])==c[key]
                assert roles[i]==1;annotation[c['file_id'],c['row_index']]=c
                known.append(dict(fold_id=fid,**{k:c[k] for k in ('file_id','row_index','classes','devices','group_id','state')},local_role='MODEL_DEV',global_role=0))
            frames={};features={}
            for name in ('INNER_FIT','PROXY_CAL','MODEL_DEV'):
                at=parts[name+'_indices'];at=at[full['classes'][at]==0];f={k:v[at] for k,v in full.items()};x=backend.fit_features(f,role='FIT');frames[name]=f;features[name]=m.normal_features(f,x,codes)
            inner=features['INNER_FIT'];med,scale,iqr=m.transform(inner);ref=(inner-med)/scale;rf=frames['INNER_FIT']
            geometries.append(dict(fold_id=fid,diagnostic_only=True,fit_role='INNER_FIT_normal_only',median=med.tolist(),scale=scale.tolist(),zero_IQR_columns=(np.flatnonzero(iqr==0)+30).tolist(),active_columns=list(range(30,115))))
            fold_records=[];probes=0;distance_checks=0
            for role in ('INNER_FIT','PROXY_CAL','MODEL_DEV'):
                f=frames[role];query=(features[role]-med)/scale;neighbors=m.nearest(query,ref,f['group_id'],rf['group_id'],f['devices'],rf['devices'],role=='INNER_FIT')
                probe_indices=set()
                for d in codes:probe_indices.update(np.flatnonzero(f['devices']==d)[:2].tolist())
                for i in range(len(query)):
                    case=annotation.get((int(f['file_id'][i]),int(f['row_index'][i]))) if role=='MODEL_DEV' else None
                    if case:probe_indices.add(i)
                for i,r in enumerate(neighbors):
                    for key,prefix in [('global_index','global'),('source_index','source')]:
                        j=r[key];expected=math.sqrt(math.fsum(((float(a)-float(b))**2 for a,b in zip(query[i],ref[j])))/85)
                        assert math.isclose(r[prefix+'_distance'],expected,rel_tol=1e-10,abs_tol=1e-12)
                        if role=='INNER_FIT':assert rf['group_id'][j]!=f['group_id'][i]
                        if prefix=='source':assert rf['devices'][j]==f['devices'][i]
                        distance_checks+=1
                    if i in probe_indices:
                        expected=m.nearest_ref(query[i],ref,f['group_id'][i],rf['group_id'],f['devices'][i],rf['devices'],role=='INNER_FIT')
                        compare({k:r[k] for k in ('global_distance','source_distance')},{k:expected[k] for k in ('global_distance','source_distance')});probes+=1
                    c=annotation.get((int(f['file_id'][i]),int(f['row_index'][i]))) if role=='MODEL_DEV' else None
                    fp=bool(c and c['6']['score']>=c['6']['cut']);union=bool(c)
                    fold_records.append(dict(fold_id=fid,local_role=role,**{k:int(v[i]) for k,v in f.items()},baseline_depth6_FP=fp,known_FP_union=union,
                        global_distance=r['global_distance'],source_distance=r['source_distance'],nearest_global_group=int(rf['group_id'][r['global_index']]),nearest_source_group=int(rf['group_id'][r['source_index']])))
            for code in codes:
                refrows=[r for r in fold_records if r['local_role']=='INNER_FIT' and r['devices']==code];q95=float(np.quantile([r['source_distance'] for r in refrows],.95))
                for name,predicate in [('INNER_LOO',lambda r:r['local_role']=='INNER_FIT'),('CAL',lambda r:r['local_role']=='PROXY_CAL'),
                    ('DEV_FP6',lambda r:r['local_role']=='MODEL_DEV' and r['baseline_depth6_FP']),('DEV_TN6',lambda r:r['local_role']=='MODEL_DEV' and not r['baseline_depth6_FP']),
                    ('DEV_FP_union',lambda r:r['local_role']=='MODEL_DEV' and r['known_FP_union'])]:
                    at=[r for r in fold_records if r['devices']==code and predicate(r)];dist=[r['source_distance'] for r in at];groups=len({r['group_id'] for r in at});n=len(at)
                    summaries.append(dict(fold_id=fid,device_code=code,slice=name,rows=n,groups=groups,INNER_LOO_source_q95=q95,
                        distance_q50=float(np.quantile(dist,.5)) if n else None,distance_q95=float(np.quantile(dist,.95)) if n else None,
                        above_reference_q95=sum(v>q95 for v in dist),fraction_above_reference_q95=sum(v>q95 for v in dist)/n if n else None))
            all_records.extend(fold_records);audits.append(dict(fold_id=fid,normal_feature_rows=sum(len(f['classes']) for f in frames.values()),global_FIT_only=True,
                best_distance_checks=distance_checks,full_nearest_reference_probes=probes,all_subset_weights_scalar_verified=True,known_cases_verified=sum(c['fold_id']==fid for c in cases)))
        for name,value in [('weight_mass.json',massrows),('known_case_metadata.json',known),('diagnostic_transforms.json',geometries),('normal_neighbor_records.json',all_records),('coverage_profiles.json',summaries),('independent_audit.json',audits)]:put(out/name,value)
        put(out/'input_access.json',dict(byte_and_metadata_events=backend.events,numeric_paths=sorted(set(opened)),normal_feature_rows=sum(a['normal_feature_rows'] for a in audits),
            interpreted_feature_global_roles=[0],raw_CSV_parsed=False,attack_features_read=False,models_loaded=0,new_training=False,new_cut=False,official_CAL_EVAL_opened=False,outer4_opened=False))
        backend.finish();seal(out)
    except BaseException as exc:put(out/'ERROR.json',dict(type=type(exc).__name__,message=str(exc),partial_preserved=True));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);args=p.parse_args()
    if args.action=='prepare':prepare()
    else:lock=verify_lock();execute(lock,BASE/'audit_001');verify_lock();print(json.dumps(read(BASE/'audit_001/independent_audit.json'),ensure_ascii=False,indent=2))
