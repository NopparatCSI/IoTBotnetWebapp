"""Bind the batch implementation to the existing immutable 27 split manifests."""
from pathlib import Path
import shutil
from src.common import ROOT,read_json,digest
from src.benchmark_protocol import sha256,runtime_versions,verify_record,verify_completion
from multidevice_v1.protocol import verify as verify_base,resolved
from .storage import atomic_json,free_bytes


def validate_paths(config):
    paths=[resolved(config[k]) for k in ('preparation_output','output_root','work_root')]
    if any(not p.is_relative_to(ROOT/'results') or p==ROOT/'results' for p in paths):raise PermissionError('Batch folders must be dedicated project results subfolders')
    for i,a in enumerate(paths):
        for b in paths[i+1:]:
            if a.is_relative_to(b) or b.is_relative_to(a):raise ValueError('Preparation, durable and work folders must be separate')
    if config['max_parallel_jobs']!=1 or config['max_attempts']<1:raise ValueError('Only serial execution is supported')
    if config['reserve_bytes']<0 or config['scratch_factor']<1 or config['archive_factor']<1:raise ValueError('Unsafe capacity margin')
    return paths


def prepare(config_path):
    config_path=resolved(config_path);config=read_json(config_path);output,_,_=validate_paths(config)
    if output.exists():raise FileExistsError('Use a new batch preparation version')
    base=resolved(config['base_preparation']);checked=verify_base(base);base_lock=read_json(base/'implementation_lock.json')
    pilot=resolved(config['passed_pilot']);summary=read_json(pilot/'run_summary.json');gate=read_json(pilot/'pilot_gate.json')
    if not verify_completion(pilot,checked['sha256']) or not gate['passed'] or summary['status']!='complete_verified':raise ValueError('Verified passing Pilot required')
    if summary['implementation_lock_sha256']!=checked['sha256'] or summary['test_features_read']:raise ValueError('Pilot does not match development preparation')
    profile=base_lock['config']['profile']
    if profile=='real':
        if config['reserve_bytes']<2*1024**3 or config['scratch_factor']<1.5 or config['archive_factor']<2:raise ValueError('Real storage margins too small')
        if config['base_preparation']!='results/multidevice_preparation_v1' or config['passed_pilot']!='results/pilot_multidevice_v1':raise ValueError('New real preparation requires the declared Pilot')
        probe=verify_record(read_json(resolved(config['storage_probe_manifest'])))
        if config['archive_bytes_per_job']<probe['archive_bytes']*config['archive_factor']:raise ValueError('Archive estimate is below the measured Pilot margin')
    jobs=[dict(fold_id=j['fold_id'],seed=j['seed']) for j in read_json(base/'jobs.json')]
    if len(jobs)!=27 or len({(j['fold_id'],j['seed']) for j in jobs})!=27:raise ValueError('Expected 27 distinct fold/seed jobs')
    output.mkdir(parents=True)
    atomic_json(output/'jobs.json',jobs)
    sources=[*sorted((ROOT/'multidevice_batch_v1').glob('*.py')),*sorted((ROOT/'tests_multidevice_batch_v1').glob('*.py')),ROOT/'run_multidevice_batch.py']
    for p in sources:
        dst=output/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    bound=[config_path,resolved(config['protocol_document']),base/'implementation_lock.json',pilot/'completion.json',pilot/'pilot_gate.json',pilot/'run_summary.json',*sources]
    if config.get('storage_probe_manifest'):bound.append(resolved(config['storage_probe_manifest']))
    bound.extend(p for p in output.rglob('*') if p.is_file())
    lock=dict(version='ML1-multidevice-batch-v1',config=config,profile=profile,base_lock_sha256=checked['sha256'],runtime=runtime_versions(),
        bindings={str(p.resolve()):sha256(p) for p in sorted(set(bound))},metadata_only=True,real_training_performed=False,test_features_read=False,
        job_count=27,primary_policy=base_lock['config']['primary_policy'],primary_budget=base_lock['config']['primary_budget'],
        prior_test_results_seen=True,provenance_unresolved=True,execution_requires_explicit_flag=True,outer_test_requires_separate_flag=True)
    lock['sha256']=digest(lock);atomic_json(output/'batch_lock.json',lock)
    return verify(output)


def verify(preparation):
    preparation=resolved(preparation);lock=verify_record(read_json(preparation/'batch_lock.json'));validate_paths(lock['config'])
    if lock['runtime']!=runtime_versions():raise ValueError('Runtime differs from frozen batch preparation')
    for p,h in lock['bindings'].items():
        if sha256(p)!=h:raise ValueError(f'Batch binding changed: {p}')
    checked=verify_base(resolved(lock['config']['base_preparation']))
    if checked['sha256']!=lock['base_lock_sha256']:raise ValueError('Base preparation changed')
    return dict(status='verified_batch_preparation',jobs=lock['job_count'],bound_files=len(lock['bindings']),sha256=lock['sha256'],real_training_performed=False,test_features_read=False)


def capacity_plan(preparation,with_outer_test=False,remaining=None):
    lock=read_json(resolved(preparation)/'batch_lock.json');cfg=lock['config'];validate_paths(cfg)
    base=resolved(cfg['base_preparation']);jobs=read_json(base/'jobs.json');sizes=[]
    for j in jobs:
        m=read_json(Path(j['manifest_dir'])/'split_manifest.json')
        # x float32 + labels/device/file/row + two fingerprints = 504 bytes/row.
        entries=[e for e in m['entries'] if (e['role']=='train' and e['use'] in ('rf_train','ae_fit','ae_stop')) or e['role'].startswith('validation') or (with_outer_test and e['role']=='test')]
        cache_rows=sum(e['count'] for e in entries)
        eval_rows=sum(e['count'] for e in entries if e['role']!='train')
        raw=cache_rows*504+eval_rows*240+256*1024**2
        sizes.append(dict(fold_id=j['fold_id'],seed=j['seed'],cache_rows=cache_rows,evaluation_rows=eval_rows,estimated_scratch_bytes=int(raw*cfg['scratch_factor'])))
    scratch=max(j['estimated_scratch_bytes'] for j in sizes)
    per_job=cfg['archive_bytes_per_job']
    count=27 if remaining is None else remaining
    required=scratch+per_job*count+cfg['reserve_bytes'];available=free_bytes(ROOT)
    return dict(status='ready' if available>=required else 'insufficient_space',with_outer_test=with_outer_test,free_bytes=available,
        reserve_bytes=cfg['reserve_bytes'],maximum_scratch_bytes=scratch,archive_bytes_per_job=per_job,remaining_jobs=count,
        total_required_free_bytes=required,shortfall_bytes=max(0,required-available),jobs=sizes,estimate_only=True,
        policy='Serial; durable archive verified before generated work/cache cleanup; stop before next fit if capacity is insufficient')
