"""Verified lossless archives, bounded cleanup, and workspace capacity checks."""
from pathlib import Path,PurePosixPath
import gzip
import hashlib
import json
import os
import shutil
import tarfile
import uuid
from src.common import read_json,digest
from src.benchmark_protocol import sha256,verify_completion,verify_record


def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    os.replace(temporary,path)


def safe_member(name):
    p=PurePosixPath(name)
    if not name or p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:
        raise ValueError('Unsafe archive member path')
    return p


def verify_archive(archive,manifest=None):
    archive=Path(archive);manifest=read_json(str(archive)+'.json') if manifest is None else manifest
    verify_record(manifest)
    if sha256(archive)!=manifest['archive_sha256']:raise ValueError('Archive checksum changed')
    seen=set()
    with tarfile.open(archive,'r|gz') as packed:
        for member in packed:
            safe_member(member.name)
            if not member.isfile() or member.name in seen or member.name not in manifest['files']:
                raise ValueError('Unexpected/duplicate/non-file archive member')
            seen.add(member.name);h=hashlib.sha256();size=0
            stream=packed.extractfile(member)
            for block in iter(lambda:stream.read(1024*1024),b''):
                h.update(block);size+=len(block)
            expected=manifest['files'][member.name]
            if h.hexdigest()!=expected['sha256'] or size!=expected['bytes']:raise ValueError('Archive member roundtrip mismatch')
    if seen!=set(manifest['files']):raise ValueError('Missing archive members')
    return manifest


def archive_json(archive,name,manifest=None):
    safe_member(name);manifest=verify_record(read_json(str(archive)+'.json')) if manifest is None else manifest
    if name not in manifest['files']:raise ValueError('JSON member missing')
    with tarfile.open(archive,'r:gz') as packed:
        member=packed.getmember(name)
        if not member.isfile():raise ValueError('Expected regular JSON file')
        payload=packed.extractfile(member).read()
    if hashlib.sha256(payload).hexdigest()!=manifest['files'][name]['sha256']:raise ValueError('JSON member checksum changed')
    return json.loads(payload.decode('utf-8-sig'))


def pack_job(source,archive,protocol_sha,context=None):
    source,archive=Path(source).resolve(),Path(archive).resolve()
    if archive.is_relative_to(source):raise ValueError('Archive must be outside expanded job')
    if not verify_completion(source,protocol_sha):raise ValueError('Completed verified job required before packaging')
    files={}
    for p in sorted(source.rglob('*')):
        rel=p.relative_to(source)
        if 'cache' in rel.parts or not p.is_file():continue
        if p.is_symlink() or not p.resolve().is_relative_to(source):raise ValueError('Archive source escaped job folder')
        files[rel.as_posix()]=dict(sha256=sha256(p),bytes=p.stat().st_size)
    archive.parent.mkdir(parents=True,exist_ok=True)
    marker=Path(str(archive)+'.json')
    if marker.exists():
        existing=verify_archive(archive)
        if existing['protocol_sha256']!=protocol_sha or existing['files']!=files:raise ValueError('Existing archive belongs to different output')
        return existing
    # A crash after rename but before the sidecar can recover from the still-expanded job.
    if not archive.exists():
        partial=archive.with_name(archive.name+'.'+uuid.uuid4().hex+'.partial')
        with tarfile.open(partial,'w:gz',compresslevel=1) as packed:
            for name in files:packed.add(source/name,arcname=name,recursive=False)
        record=dict(version='ML1-job-archive-v1',protocol_sha256=protocol_sha,archive_sha256=sha256(partial),files=files,
            excluded_reconstructible_directory='cache',expanded_bytes=sum(r['bytes'] for r in files.values()),archive_bytes=partial.stat().st_size,context=context or {})
        record['sha256']=digest(record);verify_archive(partial,record)
        os.replace(partial,archive)
    else:
        record=dict(version='ML1-job-archive-v1',protocol_sha256=protocol_sha,archive_sha256=sha256(archive),files=files,
            excluded_reconstructible_directory='cache',expanded_bytes=sum(r['bytes'] for r in files.values()),archive_bytes=archive.stat().st_size,context=context or {})
        record['sha256']=digest(record);verify_archive(archive,record)
    atomic_json(marker,record)
    return record


def checked_cleanup(target,work_root,archive,expected_protocol):
    raw_target,raw_root=Path(target).absolute(),Path(work_root).absolute()
    if raw_target==raw_root or not raw_target.is_relative_to(raw_root):raise PermissionError('Cleanup raw path must stay inside generated work')
    # Inspect the attempt root and its ancestors before resolve can hide a junction.
    for p in [raw_target,*raw_target.parents]:
        if not p.is_relative_to(raw_root):break
        if p.exists():
            st=p.lstat()
            if p.is_symlink() or getattr(st,'st_file_attributes',0)&0x400:raise PermissionError('Cleanup refuses root/ancestor links or junctions')
    target,work_root=Path(target).resolve(),Path(work_root).resolve()
    if target==work_root or not target.is_relative_to(work_root):raise PermissionError('Cleanup must stay inside one generated job attempt')
    import re
    if not re.fullmatch(r'attempt_\d{3}',target.name) or not re.fullmatch(r'fold_\d{2}_seed_\d+',target.parent.name):raise PermissionError('Unexpected attempt cleanup target')
    manifest=verify_archive(archive)
    if manifest['protocol_sha256']!=expected_protocol:raise ValueError('Cleanup archive protocol differs')
    if target.exists():
        # Inspect every entry without following reparse points before any recursive removal.
        for directory,dirs,files in os.walk(target,followlinks=False):
            for name in dirs+files:
                p=Path(directory)/name;st=p.lstat()
                if p.is_symlink() or getattr(st,'st_file_attributes',0)&0x400:raise PermissionError('Cleanup refuses links/junctions')
                if not p.resolve().is_relative_to(target):raise PermissionError('Cleanup path escaped attempt')
        if not verify_completion(target,expected_protocol):raise ValueError('Expanded output changed before cleanup')
        for name,expected in manifest['files'].items():
            if sha256(target/name)!=expected['sha256']:raise ValueError('Expanded output differs from recoverable archive')
        shutil.rmtree(target)
    return dict(status='cleaned_after_archive_verification',removed_path=str(target),archive=str(Path(archive).resolve()),archive_sha256=manifest['archive_sha256'])


def restore_archive(archive,target):
    target=Path(target).resolve();manifest=verify_archive(archive)
    if target.exists():raise FileExistsError('Restore target must be new')
    target.mkdir(parents=True)
    with tarfile.open(archive,'r|gz') as packed:
        for member in packed:
            safe_member(member.name);destination=target/member.name
            if not destination.resolve().is_relative_to(target):raise PermissionError('Restore escaped target')
            destination.parent.mkdir(parents=True,exist_ok=True)
            with packed.extractfile(member) as src,destination.open('xb') as dst:shutil.copyfileobj(src,dst,1024*1024)
    return verify_completion(target,manifest['protocol_sha256'])


def free_bytes(path):return shutil.disk_usage(Path(path).resolve()).free


def reclaim_old_numeric_caches(project_root,archive_root,target_free,execute=False):
    if not execute:raise PermissionError('Cache reclamation requires explicit execute')
    project_root,archive_root=Path(project_root).resolve(),Path(archive_root).resolve()
    allowed=(project_root/'results/benchmark_binary_v1').resolve()
    if not archive_root.is_relative_to(project_root/'results') or archive_root.is_relative_to(allowed):raise PermissionError('Cache archive must be in a separate project results folder')
    objects=archive_root/'objects';objects.mkdir(parents=True,exist_ok=True)
    registry=archive_root/'registry.json';state=read_json(registry) if registry.exists() else dict(version='ML1-lossless-cache-archive-v2',files=[])
    candidates=[p for p in allowed.glob('fold_*/seed_*/attempt_001/cache/*/x.npy') if p.parent.name in {'rf_train','ae_fit','ae_stop','validation_model','validation_threshold'}]
    candidates.sort(key=lambda p:(-p.stat().st_size,str(p)))
    before=free_bytes(project_root);verified_objects=set();changed=[]
    for p in candidates:
        if free_bytes(project_root)>=target_free:break
        resolved=p.resolve()
        if not resolved.is_relative_to(allowed) or p.is_symlink():raise PermissionError('Unexpected old cache target')
        job=p.parents[2];completion=verify_record(read_json(job/'completion.json'))
        if any('cache' in PurePosixPath(name).parts for name in completion['files']):raise ValueError('Cache is bound by a durable completion manifest')
        stat=p.stat();original_sha=sha256(p);packed=objects/(original_sha+'.npy.gz')
        if not packed.exists():
            tmp=packed.with_suffix('.partial')
            with p.open('rb') as src,gzip.open(tmp,'xb',compresslevel=1) as dst:shutil.copyfileobj(src,dst,1024*1024)
            h=hashlib.sha256();size=0
            with gzip.open(tmp,'rb') as src:
                for block in iter(lambda:src.read(1024*1024),b''):h.update(block);size+=len(block)
            if h.hexdigest()!=original_sha or size!=stat.st_size:raise ValueError('Cache compression failed roundtrip')
            os.replace(tmp,packed);verified_objects.add(original_sha)
        if original_sha not in verified_objects:
            h=hashlib.sha256();size=0
            with gzip.open(packed,'rb') as src:
                for block in iter(lambda:src.read(1024*1024),b''):h.update(block);size+=len(block)
            if h.hexdigest()!=original_sha or size!=stat.st_size:raise ValueError('Stored cache object corrupted')
            verified_objects.add(original_sha)
        entry=dict(original_path=str(p),original_sha256=original_sha,original_bytes=stat.st_size,archive_path=str(packed),archive_sha256=sha256(packed),roundtrip_verified=True,status='archived_before_removal')
        state['files'].append(entry);atomic_json(registry,state)
        if p.stat().st_size!=stat.st_size or p.stat().st_mtime_ns!=stat.st_mtime_ns:raise ValueError('Old cache changed while archiving')
        # Individual known file only; resolved scope is checked again at the mutation boundary.
        if p.resolve()!=resolved or not resolved.is_relative_to(allowed) or p.name!='x.npy' or p.parent.name=='test':raise PermissionError('Cache removal target changed')
        p.unlink();entry['status']='original_cache_removed_after_verified_archive';atomic_json(registry,state);changed.append(entry)
        print(json.dumps(dict(status='cache_archived',path=str(p.relative_to(project_root)),free_bytes=free_bytes(project_root))),flush=True)
    result=dict(status='target_reached' if free_bytes(project_root)>=target_free else 'insufficient_reclaimable_cache',before_free_bytes=before,after_free_bytes=free_bytes(project_root),
        target_free_bytes=target_free,files_archived_this_run=len(changed),uncompressed_bytes_archived_this_run=sum(r['original_bytes'] for r in changed),
        dataset_models_predictions_metrics_changed=False,test_cache_files_touched=False)
    atomic_json(archive_root/'reclaim_summary.json',result)
    return result
