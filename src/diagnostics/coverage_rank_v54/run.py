from pathlib import Path
from collections import Counter,defaultdict
import argparse,json,math,shutil,subprocess,sys
import numpy as np
from . import methods as m
from src.diagnostics.fit_normal_audit_v52.run import runtime
from src.diagnostics.xgb_proxy_fp_v50.run import read,put,sha,numeric_guard
from src.experiments.rf_benign_density_coverage_v42_p2.loader import BoundReader
from src.experiments.xgb_depth_proxy_v48.common import META,arrsha,record,checked_record,seal
from src.experiments.xgb_depth_proxy_v48.audit import compare
from src.diagnostics.xgb_cal_transfer_v45.audit import qref

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/coverage_rank_v54';PROTOCOL='docs/protocols/COVERAGE_RANK_V54_PROTOCOL_TH.md';ROLES=('PROXY_CAL','MODEL_DEV','INNER_FIT')
HELPERS=['src/diagnostics/fit_normal_audit_v52/methods.py','src/diagnostics/fit_normal_audit_v52/run.py',
 'src/diagnostics/xgb_proxy_fp_v50/run.py','src/diagnostics/xgb_proxy_fp_v50/methods.py','src/diagnostics/xgb_proxy_fp_v50/audit.py',
 'src/diagnostics/xgb_cal_transfer_v45/methods.py','src/diagnostics/xgb_cal_transfer_v45/audit.py','src/experiments/rf_benign_density_coverage_v42_p2/loader.py',
 'src/experiments/xgb_depth_proxy_v48/common.py','src/experiments/xgb_depth_proxy_v48/audit.py']

def sources():
    paths=[*Path(__file__).parent.glob('*.py'),*(ROOT/'tests/diagnostics/coverage_rank_v54').glob('*.py'),ROOT/PROTOCOL,*[ROOT/p for p in HELPERS]]
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}

def metadata_npz(path,keys):
    with np.load(path,allow_pickle=False) as z:return {k:z[k] for k in keys}

def prepare():
    BASE.mkdir(exist_ok=True)
    if (BASE/'execution_lock.json').exists():raise FileExistsError('Preserve54lock')
    tests=read(BASE/'synthetic_test_record.json');assert tests['successful'] and tests['source_hashes_before']==tests['source_hashes_after']==sources()
    parent=ROOT/'results/xgb_benign_mass_v53';manifest53=read(parent/'REPORT_MANIFEST.json')['files']
    for rel,h in manifest53.items():assert sha(ROOT/rel)==h,rel
    contract=read(ROOT/'results/fit_normal_audit_v52/execution_lock.json')['contract'];manifest=read(ROOT/contract['dataset_manifest_path']);bindings=sources();allowed=[]
    def bind(rel,h=None,numeric=False):
        actual=sha(ROOT/rel)
        if h is not None:assert actual==h,rel
        bindings[rel]=actual
        if numeric:allowed.append(rel)
    bind(contract['dataset_manifest_path'],contract['dataset_manifest_sha256'])
    for s in contract['samples']:
        for p,h in [('rows_path','rows_sha256'),('partition_path','partition_sha256')]:bind(s[p],s[h],True)
        bind(s['full_weights_path'],s['full_weights_sha256'],False) # bytes only for preservation; never np.load.
    needed={manifest['groups_path']}
    for r in manifest['inventory']:
        if r['class_index']==0:needed.update([r['assignment_path'],r['feature_path'],r['cache_rows_path']])
    for rel in sorted(needed):bind(rel,manifest['entries'][rel]['sha256'],True)
    for rel in ['results/fit_normal_audit_v52/REPORT_MANIFEST.json','results/fit_normal_audit_v52/audit_001/normal_neighbor_records.json',
        'results/fit_normal_audit_v52/audit_001/coverage_profiles.json','results/fit_normal_audit_v52/audit_001/diagnostic_transforms.json',
        'results/xgb_benign_mass_v53/REPORT_MANIFEST.json','results/xgb_benign_mass_v53/pilot_001/decision.json',
        'results/xgb_depth_proxy_v49/PRESERVATION_BASELINE.json','models/research_reference/CURRENT_RESEARCH_REFERENCE.json',
        'src/experiments/rf_xgb_v44_p1/contracts.py']:bind(rel)
    # Preserve every53 trained model byte plus selected older models/WebApp bundles without loading them.
    protected=read(ROOT/'results/xgb_depth_proxy_v49/PRESERVATION_BASELINE.json');preserve={}
    for section in ('protected_old_files','webapp_handoff_files','parent_manifest_hashes'):
        for rel,h in protected[section].items():assert sha(ROOT/rel)==h;preserve[rel]=h
    for p in sorted((parent/'pilot_001/models').glob('*/*')):
        if p.is_file():preserve[p.relative_to(ROOT).as_posix()]=sha(p)
    preservation=dict(files=preserve,shared_docs_edition=53,parent53_manifest_sha256=sha(parent/'REPORT_MANIFEST.json'))
    if (BASE/'PRESERVATION_BASELINE.json').exists():assert read(BASE/'PRESERVATION_BASELINE.json')==preservation
    else:put(BASE/'PRESERVATION_BASELINE.json',preservation)
    archived=[]
    for rel,h in read(parent/'current_document_bindings.json')['files'].items():
        assert sha(ROOT/rel)==h;dst=BASE/'documentation_before'/rel;dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists():assert sha(dst)==h
        else:shutil.copyfile(ROOT/rel,dst)
        archived.append(dict(path=rel,before_sha256=h,preserved_previous_edition=dst.relative_to(ROOT).as_posix()))
    if (BASE/'documentation_archive_before.json').exists():assert read(BASE/'documentation_archive_before.json')==dict(files=archived)
    else:put(BASE/'documentation_archive_before.json',dict(files=archived))
    record(BASE/'execution_lock.json',dict(version=54,stage='frozen_before54_FIT_values',runtime=runtime(),bindings=bindings,numeric_input_allowlist=sorted(set(allowed)),
        contract=contract,tests_sha256=sha(BASE/'synthetic_test_record.json'),variants=list(m.VARIANTS),no_model_preprocessing_change=True,
        map_fit_role='INNER_FIT_normal_only',new_training=False,new_cut=False,official_CAL_EVAL_outer4=False,baseline_annotation='49depth6 fixed via52, plus50FPunion',
        analysis_output='audit_002',previous_complete_analysis='audit_001',previous_execution_lock_sha256=sha(BASE/'implementation_editions/edition_001/execution_lock.json'),
        postrun_byte_check='isolated_verify_only_process_after_guarded_analysis'))
    print(json.dumps(dict(stage='54locked_before_values',numeric_inputs=len(set(allowed)),tests=tests['tests_run'],variants=list(m.VARIANTS))))

def verify_lock():
    lock=checked_record(BASE/'execution_lock.json');assert runtime()==lock['runtime']
    for rel,h in lock['bindings'].items():assert sha(ROOT/rel)==h,rel
    assert sha(BASE/'synthetic_test_record.json')==lock['tests_sha256'];return lock

def postrun_byte_check(runner=subprocess.run):
    # Keep the analysis allowlist narrow. A fresh process checks protected bytes,
    # and its verify action never loads numerical arrays or model objects.
    return runner([sys.executable,'-B','-X','utf8','-m','src.diagnostics.coverage_rank_v54.run','verify'],cwd=ROOT,check=True)

def profiles(records):
    out=[]
    for fid in sorted({r['fold_id'] for r in records}):
        for variant in m.VARIANTS:
            for code in sorted({r['devices'] for r in records if r['fold_id']==fid}):
                f=[r for r in records if (r['fold_id'],r['variant'],r['devices'])==(fid,variant,code)]
                inner=[r for r in f if r['local_role']=='INNER_FIT'];q95=float(np.quantile([r['source_distance'] for r in inner],.95));assert math.isclose(q95,qref([r['source_distance'] for r in inner])['q95'],rel_tol=1e-12,abs_tol=1e-15)
                for name,predicate in [('INNER_LOO',lambda r:r['local_role']=='INNER_FIT'),('CAL',lambda r:r['local_role']=='PROXY_CAL'),
                    ('DEV_FP6',lambda r:r['local_role']=='MODEL_DEV' and r['baseline_depth6_FP']),('DEV_TN6',lambda r:r['local_role']=='MODEL_DEV' and not r['baseline_depth6_FP']),
                    ('DEV_FP_union',lambda r:r['local_role']=='MODEL_DEV' and r['known_FP_union'])]:
                    at=[r for r in f if predicate(r)];dist=[r['source_distance'] for r in at];n=len(at);groups={r['group_id'] for r in at};high=[r for r in at if r['source_distance']>q95]
                    out.append(dict(fold_id=fid,variant=variant,device_code=code,slice=name,rows=n,groups=len(groups),INNER_LOO_source_q95=q95,
                        distance_q50=float(np.quantile(dist,.5)) if n else None,distance_q95=float(np.quantile(dist,.95)) if n else None,
                        above_reference_q95=len(high),fraction_above_reference_q95=len(high)/n if n else None,
                        above_reference_q95_groups=len({r['group_id'] for r in high}),group_fraction_above_reference_q95=len({r['group_id'] for r in high})/len(groups) if groups else None,
                        rows_with_range_exceedance=sum(r['below_count']+r['above_count']>0 for r in at),rows_with_novel_constant=sum(r['novel_constant_count']>0 for r in at),
                        zero_source_rank_distance=sum(r['source_distance']==0 for r in at)))
    return out

def execute(lock,out):
    out.mkdir(exist_ok=False);contract=lock['contract'];manifest=read(ROOT/contract['dataset_manifest_path']);backend=BoundReader(ROOT,manifest)
    output_paths=[]
    for fold in contract['folds']:
        for variant in m.VARIANTS:
            output_paths.append(out/'diagnostic_maps'/fold['fold_id']/(variant+'.npz'))
            output_paths.extend(out/'ranked_normal'/fold['fold_id']/variant/(role+'.npz') for role in ('INNER_FIT','PROXY_CAL','MODEL_DEV'))
    opened=numeric_guard(ROOT,[*[ROOT/p for p in lock['numeric_input_allowlist']],*output_paths]);records=[];mapinfo=[];audits=[]
    baseline=read(ROOT/'results/fit_normal_audit_v52/audit_001/normal_neighbor_records.json');baseindex={(r['fold_id'],r['local_role'],r['file_id'],r['row_index']):r for r in baseline};assert len(baseindex)==15594
    try:
        for fold,sample in zip(contract['folds'],contract['samples']):
            fid=fold['fold_id'];full=metadata_npz(ROOT/sample['rows_path'],META);parts=metadata_npz(ROOT/sample['partition_path'],['local_roles',*[r+'_indices' for r in ROLES]])
            roles=parts['local_roles'];assert arrsha(roles)==sample['local_roles_sha256'];assert sum(len(np.unique(full['group_id'][roles==i])) for i in range(3))==len(np.unique(full['group_id']))
            for i,role in enumerate(ROLES):assert np.array_equal(parts[role+'_indices'],np.flatnonzero(roles==i)) and arrsha(parts[role+'_indices'])==sample['partitions'][role]['indices_sha256']
            codes=[manifest['device_codes'].index(d) for d in fold['fit_devices']];frames={};raw={};before={}
            def get_normal(role):
                at=parts[role+'_indices'];at=at[full['classes'][at]==0];f={k:v[at] for k,v in full.items()};x=backend.fit_features(f,role='FIT');values=m.normal_features(f,x,codes);values.flags.writeable=False
                frames[role]=f;raw[role]=values;before[role]=arrsha(values)
            get_normal('INNER_FIT');inner=raw['INNER_FIT'];rf=frames['INNER_FIT'];maps={};map_files={}
            for variant in m.VARIANTS:
                fitted=m.fit_map(inner,rf['group_id'],variant);maps[variant]=fitted;folder=out/'diagnostic_maps'/fid;folder.mkdir(parents=True,exist_ok=True)
                np.savez_compressed(folder/(variant+'.npz'),**{k:fitted[k] for k in ('fit_indices','sorted_values')});map_files[variant]=sha(folder/(variant+'.npz'))
                s=fitted['sorted_values'];n=len(s)
                mapinfo.append(dict(fold_id=fid,variant=variant,reference_rows=n,fit_role='INNER_FIT_normal_only',fit_raw_feature_sha256=before['INNER_FIT'],
                    per_feature=[dict(column=j+30,minimum=float(s[0,j]),maximum=float(s[-1,j]),unique_values=len(np.unique(s[:,j])),constant=bool(s[0,j]==s[-1,j]),
                        largest_tie_count=int(np.unique(s[:,j],return_counts=True)[1].max())) for j in range(85)]))
            record(out/'diagnostic_maps'/fid/'maps_frozen.json',dict(before_CAL_DEV_features=True,files=map_files,fit_rows=len(inner),fit_group_count=len(np.unique(rf['group_id']))))
            get_normal('PROXY_CAL');get_normal('MODEL_DEV');rankchecks=0;distchecks=0;probes=0;max_distance=0.;max_contribution=0.
            for role in ('PROXY_CAL','MODEL_DEV'):assert not set(map(int,frames[role]['group_id']))&set(map(int,rf['group_id']))
            for variant in m.VARIANTS:
                ref,_=m.map_values(maps[variant],inner)
                for role in ('INNER_FIT','PROXY_CAL','MODEL_DEV'):
                    f=frames[role];u,flags=m.map_values(maps[variant],raw[role]);independent=m.map_ref(inner,rf['group_id'],variant,raw[role]);np.testing.assert_array_equal(u,independent);rankchecks+=u.size
                    folder=out/'ranked_normal'/fid/variant;folder.mkdir(parents=True,exist_ok=True)
                    np.savez_compressed(folder/(role+'.npz'),**f,ranks=u,below=flags['below'],above=flags['above'],tied=flags['tied'],novel_constant=flags['novel_constant'])
                    neighbors=m.bounded_nearest(u,ref,f['group_id'],rf['group_id'],f['devices'],rf['devices'],role=='INNER_FIT');probe_indices=set()
                    for d in codes:probe_indices.update(np.flatnonzero(f['devices']==d)[:2].tolist())
                    for i in range(len(u)):
                        old=baseindex[fid,role,int(f['file_id'][i]),int(f['row_index'][i])]
                        for key in META:assert old[key]==int(f[key][i])
                        if old['known_FP_union']:probe_indices.add(i)
                    for i,row in enumerate(neighbors):
                        old=baseindex[fid,role,int(f['file_id'][i]),int(f['row_index'][i])];con={}
                        for prefix,key in [('global','global_index'),('source','source_index')]:
                            j=row[key];c=m.contributions(u[i],ref[j]);expected=math.sqrt(math.fsum((float(a)-float(b))**2 for a,b in zip(u[i],ref[j]))/85)
                            assert math.isclose(row[prefix+'_distance'],expected,rel_tol=1e-12,abs_tol=1e-15)
                            assert math.isclose(c['rms'],expected,rel_tol=1e-12,abs_tol=1e-15);max_contribution=max(max_contribution,c['max_single_squared_contribution']);distchecks+=1;con[prefix]=c
                            if role=='INNER_FIT':assert rf['group_id'][j]!=f['group_id'][i]
                            if prefix=='source':assert rf['devices'][j]==f['devices'][i]
                        if i in probe_indices:
                            expected=m.nearest_ref(u[i],ref,f['group_id'][i],rf['group_id'],f['devices'][i],rf['devices'],role=='INNER_FIT')
                            compare({k:row[k] for k in ('global_distance','source_distance')},{k:expected[k] for k in ('global_distance','source_distance')});probes+=1
                        max_distance=max(max_distance,row['global_distance'],row['source_distance'])
                        records.append(dict(fold_id=fid,variant=variant,local_role=role,**{k:int(v[i]) for k,v in f.items()},baseline_depth6_FP=old['baseline_depth6_FP'],known_FP_union=old['known_FP_union'],
                            global_distance=row['global_distance'],source_distance=row['source_distance'],nearest_global_index=row['global_index'],nearest_source_index=row['source_index'],
                            nearest_global_group=int(rf['group_id'][row['global_index']]),nearest_source_group=int(rf['group_id'][row['source_index']]),
                            old52_global_distance=old['global_distance'],old52_source_distance=old['source_distance'],old52_source_neighbor_group=old['nearest_source_group'],
                            below_count=int(flags['below'][i].sum()),above_count=int(flags['above'][i].sum()),tied_count=int(flags['tied'][i].sum()),novel_constant_count=int(flags['novel_constant'][i].sum()),
                            below_columns=(np.flatnonzero(flags['below'][i])+30).tolist(),above_columns=(np.flatnonzero(flags['above'][i])+30).tolist(),
                            novel_constant_columns=(np.flatnonzero(flags['novel_constant'][i])+30).tolist(),source_max_squared_contribution=con['source']['max_single_squared_contribution'],
                            global_max_squared_contribution=con['global']['max_single_squared_contribution'],source_max_fraction_of_total=con['source']['max_fraction_of_total'],
                            source_top_columns=[v['column'] for v in con['source']['top_features']],zero_rank_distance_different_group=bool(row['source_distance']==0 and rf['group_id'][row['source_index']]!=f['group_id'][i])))
                assert all(arrsha(raw[role])==before[role] for role in raw)
            audits.append(dict(fold_id=fid,normal_feature_rows=sum(len(f['classes']) for f in frames.values()),rank_values_scalar_verified=rankchecks,
                nearest_distance_and_contribution_checks=distchecks,full_nearest_independent_probes=probes,max_rank_distance=max_distance,max_single_squared_contribution=max_contribution,
                feature_input_unchanged=True,all_maps_frozen_before_CAL_DEV=True))
        p=profiles(records)
        for name,value in [('normal_neighbor_records.json',records),('coverage_profiles.json',p),('diagnostic_map_metadata.json',mapinfo),('independent_audit.json',audits)]:put(out/name,value)
        put(out/'input_access.json',dict(backend_events=backend.events,numeric_paths=sorted(set(opened)),numeric_input_allowlist=lock['numeric_input_allowlist'],
            diagnostic_output_numeric_paths=[p.relative_to(ROOT).as_posix() for p in output_paths],normal_feature_rows=sum(a['normal_feature_rows'] for a in audits),
            interpreted_feature_global_roles=[0],weight_values_loaded=False,attack_features_read=False,raw_CSV_parsed=False,models_loaded=0,new_training=False,new_predict=False,new_cut=False,
            model_preprocessing_changed=False,official_CAL_EVAL_opened=False,outer4_opened=False));backend.finish();seal(out)
        print(json.dumps(dict(stage='54rank_audit_complete',audit=audits,coverage_profiles=len(p)),ensure_ascii=False,indent=2))
    except BaseException as exc:put(out/'ERROR.json',dict(type=type(exc).__name__,message=str(exc),partial_preserved=True));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run','verify']);args=p.parse_args()
    if args.action=='prepare':prepare()
    elif args.action=='verify':verify_lock();print('54isolated_postrun_byte_check_passed_no_array_values')
    else:lock=verify_lock();execute(lock,BASE/lock['analysis_output']);postrun_byte_check()
