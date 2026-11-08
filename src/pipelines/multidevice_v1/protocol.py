"""Metadata-only row preparation and immutable implementation bindings."""
from pathlib import Path
from collections import Counter
import shutil
import numpy as np
from src.common import ROOT,CLASSES,read_json,read_csv,write_json,write_csv,digest,valid_indices
from src.analyze_duplicate_extent import load_manifest
from src.benchmark_protocol import sha256,runtime_versions,verify_record


def resolved(path):
    path=Path(path)
    return path.resolve() if path.is_absolute() else (ROOT/path).resolve()


def validate_roles(rows,inventory):
    coverage={d:{r['class_id'] for r in inventory if r['device_id']==d and r['valid_rows']>0}
              for d in {r['device_id'] for r in inventory}}
    if len(rows)!=9 or len({r['device_id'] for r in rows})!=9 or {r['device_id'] for r in rows}!=set(coverage):
        raise ValueError('Exactly nine unique audited devices required')
    if Counter(r['role'] for r in rows)!=dict(train=5,validation_model=1,validation_threshold=2,test=1):
        raise ValueError('Expected 5/1/2/1 roles')
    threshold={r['threshold_slot']:r['device_id'] for r in rows if r['role']=='validation_threshold'}
    if set(threshold)!={'primary','secondary'} or len(set(threshold.values()))!=2:
        raise ValueError('Two distinct threshold slots required')
    for r in rows:
        if r['role'].startswith('validation') and coverage[r['device_id']]!=set(CLASSES):
            raise ValueError('Each validation device needs all classes')
    if set().union(*(coverage[r['device_id']] for r in rows if r['role']=='train'))!=set(CLASSES):
        raise ValueError('Combined training class coverage incomplete')
    return {r['device_id']:r['role'] for r in rows},threshold


def make_rows(inventory,rows,plan,seed,fold,audit):
    roles,threshold=validate_roles(rows,inventory)
    train=[r for r in inventory if roles[r['device_id']]=='train']
    validity={r['source_file']:valid_indices(r) for r in train}
    cfg=plan['ae_early_stopping_split'];caps=plan['pilot_sampling_caps']
    spans={}
    for r in train:
        if r['label']:continue
        boundary=int(r['row_count']*cfg['boundary_fraction']);end=boundary-cfg['excluded_rows_before_boundary']
        valid=validity[r['source_file']];fit=valid[valid<end];stop=valid[valid>=boundary]
        if len(fit)<cfg['minimum_fit_rows_after_gap'] or len(stop)<cfg['minimum_stop_rows']:
            raise ValueError('Insufficient AE fit/stop support')
        spans[r['source_file']]=(fit,stop,end,boundary)
    fit_cap=min(caps['ae_fit_benign_per_device'],*(len(v[0]) for v in spans.values()))
    stop_cap=min(caps['ae_stop_benign_per_device'],*(len(v[1]) for v in spans.values()))
    class_caps={c:min(caps['rf_train_benign_per_device'] if c=='benign' else caps['rf_train_attack_per_file'],
        *(len(validity[r['source_file']]) for r in train if r['class_id']==c)) for c in CLASSES}
    rng=np.random.default_rng(seed);entries=[];arrays={}
    def add(r,use,choices=None,cap=None,span=None):
        e={k:r[k] for k in ('source_file','device_id','label','class_id','sha256')}
        e.update(role=roles[r['device_id']],use=use)
        if e['role']=='validation_threshold':e['threshold_slot']=next(k for k,v in threshold.items() if v==r['device_id'])
        if choices is None:e.update(all_valid_rows=True,count=r['valid_rows'])
        else:
            selected=np.sort(rng.choice(choices,min(cap,len(choices)),replace=False)) if cap is not None else choices
            key=f'rows_{len(arrays):03d}';arrays[key]=np.asarray(selected,dtype=np.int64)
            e.update(rows_key=key,count=len(selected))
        if span is not None:e['raw_row_span_half_open']=list(span)
        entries.append(e)
    for r in inventory:
        if roles[r['device_id']]!='train':add(r,'evaluation_full_valid');continue
        add(r,'rf_train',validity[r['source_file']],class_caps[r['class_id']])
        if not r['label']:
            fit,stop,end,boundary=spans[r['source_file']]
            add(r,'ae_fit',fit,fit_cap,(0,end));add(r,'ae_stop',stop,stop_cap,(boundary,r['row_count']))
            add(r,'ae_gap',np.arange(end,boundary,dtype=np.int64),span=(end,boundary))
    manifest=dict(version='ML1-multidevice-rows-v1',fold_id=fold,seed=seed,devices=roles,threshold_devices=threshold,
        entries=entries,rf_class_caps=class_caps,ae_equal_device_counts=dict(fit=fit_cap,stop=stop_cap),
        audit_manifest_sha256=audit['manifest_sha256'],schema_sha256=audit['schema_sha256'],
        paired_RF_row_use='rf_train',row_index_base=0,csv_line_offset=2,test_features_allowed=False,
        provenance_unresolved=True,prior_test_results_seen=True,training_data_ready=True)
    manifest['sha256']=digest(manifest)
    return manifest,arrays


def validate_rows(manifest,arrays,inventory,plan):
    verify_record(manifest)
    by_source={r['source_file']:r for r in inventory};seen=set();used=set()
    roles=manifest['devices'];counts={'ae_fit':[],'ae_stop':[]}
    if Counter(roles.values())!=dict(train=5,validation_model=1,validation_threshold=2,test=1):raise ValueError('Invalid row roles')
    for e in manifest['entries']:
        source,use=e['source_file'],e['use'];r=by_source[source];pair=(source,use)
        if pair in seen:raise ValueError('Repeated source/use')
        seen.add(pair)
        if any(e[k]!=r[k] for k in ['device_id','class_id','label','sha256']) or e['role']!=roles[r['device_id']]:raise ValueError('Row provenance mismatch')
        if e['role']!='train':
            if use!='evaluation_full_valid' or e.get('count')!=r['valid_rows'] or not e.get('all_valid_rows') or 'rows_key' in e:raise ValueError('Full validation/test coverage required')
            if e['role']=='validation_threshold' and manifest['threshold_devices'].get(e.get('threshold_slot'))!=r['device_id']:raise ValueError('Threshold slot mismatch')
            continue
        if use not in ['rf_train','ae_fit','ae_stop','ae_gap']:raise ValueError('Unexpected train use')
        key=e['rows_key'];p=np.asarray(arrays[key])
        if key in used or p.dtype.kind not in 'iu' or not len(p) or len(p)!=e['count'] or p.ndim!=1 or np.any(np.diff(p.astype(np.int64))<=0) or p[0]<0 or p[-1]>=r['row_count']:
            raise ValueError('Invalid selected row identities')
        used.add(key)
        if use!='ae_gap' and np.intersect1d(p,np.load(r['invalid_indices_path'],allow_pickle=False)).size:raise ValueError('Invalid training row')
        if use=='rf_train':
            if len(p)!=manifest['rf_class_caps'][r['class_id']]:raise ValueError('RF cap mismatch')
        else:
            if r['label']!=0:raise ValueError('AE must use benign only')
            cfg=plan['ae_early_stopping_split'];boundary=int(r['row_count']*cfg['boundary_fraction']);end=boundary-cfg['excluded_rows_before_boundary']
            spans={'ae_fit':(0,end),'ae_stop':(boundary,r['row_count']),'ae_gap':(end,boundary)};lo,hi=spans[use]
            if tuple(e['raw_row_span_half_open'])!=(lo,hi) or p[0]<lo or p[-1]>=hi:raise ValueError('AE gap/boundary violation')
            if use=='ae_gap' and not np.array_equal(p,np.arange(lo,hi)):raise ValueError('Incomplete AE gap')
            if use in counts:counts[use].append(len(p))
    expected={(r['source_file'],'rf_train' if roles[r['device_id']]=='train' else 'evaluation_full_valid') for r in inventory}
    for r in inventory:
        if roles[r['device_id']]=='train' and not r['label']:expected.update((r['source_file'],u) for u in ['ae_fit','ae_stop','ae_gap'])
    if expected!=seen or used!=set(arrays):raise ValueError('Incomplete/extra row selections')
    for use,values in counts.items():
        if len(values)!=5 or len(set(values))!=1 or values[0]!=manifest['ae_equal_device_counts']['fit' if use=='ae_fit' else 'stop']:raise ValueError('AE must be balanced across five train devices')


def prepare(config_path):
    config_path=resolved(config_path);config=read_json(config_path);plan=read_json(resolved(config['original_plan']))
    if config['test_inference_allowed'] or config['full_benchmark_allowed'] or config['web_deployment_allowed']:raise PermissionError('Development-only preparation required')
    output=resolved(config['preparation_output'])
    if output.exists():raise FileExistsError('Use a new preparation version')
    parent=None
    if config['profile']=='real':
        parent=verify_record(read_json(resolved(config['parent_preparation'])/'preparation_lock.json'))
        for name,expected in parent['bindings'].items():
            if sha256(resolved(name))!=expected:raise ValueError('Parent preparation changed')
        if plan!=read_json(ROOT/'experiment_plan.json') or config['calibration_gap']!=1000 or config['minimum_calibration_benign_rows']!=1000:raise ValueError('Real profile must keep approved plan/support')
        expected_policies=['C1_primary','C2_pooled','C3_device_max','C4_device_block_max']
        if (config['seeds']!=plan['seeds']['benchmark'] or config['blocks']!=5 or config['policies']!=expected_policies
                or config['primary_policy']!='C4_device_block_max' or config['budgets']!=plan['threshold_selection']['sensitivity_fpr_budgets']
                or config['primary_budget']!=.01 or config['pilot_fold']!='fold_01' or config['pilot_seed']!=42
                or config['rf_grid']!={'steps':100} or config['ae_quantiles']!={'start':.9,'stop':1.,'steps':100}
                or config['pilot_gate']!={'max_block_fpr':.02,'max_device_fpr':.012,'max_macro_recall_drop':.001,'max_class_recall_drop':.01}):
            raise ValueError('Real profile differs from the declared calibration protocol')
    elif config['profile']!='synthetic':raise ValueError('Unknown execution profile')
    audit,inventory=load_manifest(resolved(config['audit_dir']))
    split=read_csv(resolved(config['split_table']));folds=sorted({r['fold_id'] for r in split})
    if len(folds)!=9:raise ValueError('Nine folds required')
    recheck=read_json(resolved(config['recheck_dir'])/'recheck_summary.json')
    if recheck['previous_manifest_sha256']!=audit['manifest_sha256'] or recheck['byte_identical_csv_files']!=len(inventory):raise ValueError('Audited dataset identity mismatch')
    if config['profile']=='synthetic':
        data_root=Path(recheck['extracted_inspection_root']).resolve()
        if 'synthetic_data' not in data_root.parts or not data_root.is_relative_to(ROOT/'results/test_tmp'):raise PermissionError('Synthetic execution restricted to local test fixtures')
    output.mkdir(parents=True);jobs=[];bindings=[config_path,resolved(config['original_plan']),resolved(config['implementation_protocol']),ROOT/'MULTIDEVICE_CALIBRATION_PLAN_TH.md',
        resolved(config['audit_dir'])/'audit_summary.json',resolved(config['audit_dir'])/'data_manifest.csv',resolved(config['audit_dir'])/'feature_schema.json',resolved(config['split_table']),
        resolved(config['recheck_dir'])/'recheck_summary.json']
    for fold in folds:
        role_rows=[r for r in split if r['fold_id']==fold];validate_roles(role_rows,inventory)
        for seed in config['seeds']:
            manifest,arrays=make_rows(inventory,role_rows,plan,seed,fold,audit);validate_rows(manifest,arrays,inventory,plan)
            folder=output/'rows'/fold/f'seed_{seed}';folder.mkdir(parents=True)
            np.savez_compressed(folder/'row_manifest.npz',**arrays);write_json(folder/'split_manifest.json',manifest)
            bindings.extend([folder/'row_manifest.npz',folder/'split_manifest.json'])
            jobs.append(dict(fold_id=fold,seed=seed,manifest_dir=str(folder),status='prepared_not_executed',full_queue_execution_allowed=False))
    write_json(output/'jobs.json',jobs);write_csv(output/'source_inventory.csv',inventory)
    shutil.copyfile(resolved(config['audit_dir'])/'feature_schema.json',output/'feature_schema.json')
    sources=[*sorted((ROOT/'src').glob('*.py')),*sorted((ROOT/'multidevice_v1').glob('*.py')),*sorted((ROOT/'tests_multidevice_v1').glob('*.py')),ROOT/'run_multidevice.py']
    for p in sources:
        target=output/'source_snapshot'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    bindings.extend(sources)
    bindings.extend(p for p in output.rglob('*') if p.is_file())
    lock=dict(version=config['version'],config=config,plan=plan,runtime=runtime_versions(),data_root=recheck['extracted_inspection_root'],
        inventory=inventory,parent_lock_sha256=parent['sha256'] if parent else None,
        bindings={str(p.resolve()):sha256(p) for p in sorted(set(bindings))},test_inference_allowed=False,
        real_training_performed=False,metadata_only=True)
    lock['sha256']=digest(lock);write_json(output/'implementation_lock.json',lock)
    return verify(output,check_rows=False)


def verify(preparation,check_rows=True):
    preparation=resolved(preparation);lock=verify_record(read_json(preparation/'implementation_lock.json'))
    if lock['runtime']!=runtime_versions():raise ValueError('Runtime changed')
    for path,expected in lock['bindings'].items():
        if sha256(path)!=expected:raise ValueError(f'Bound implementation/input changed: {path}')
    jobs=read_json(preparation/'jobs.json')
    if check_rows:
        for job in jobs:
            folder=Path(job['manifest_dir']);manifest=read_json(folder/'split_manifest.json')
            with np.load(folder/'row_manifest.npz',allow_pickle=False) as arrays:validate_rows(manifest,arrays,lock['inventory'],lock['plan'])
    return dict(status='verified_preparation',jobs=len(jobs),bound_files=len(lock['bindings']),sha256=lock['sha256'],real_training_performed=False,test_features_read=False)
