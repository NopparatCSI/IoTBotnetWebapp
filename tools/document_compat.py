"""Temporarily expose relocated legacy documents without modifying old code.

Canonical documents live in docs/. Old ML sources bind root document paths.
Temporary byte-exact copies exist only while a command runs and are removed.
The journal permits safe recovery after interruption; foreign files are never
overwritten or removed. The original experiment sources and hashes stay intact.
"""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import os
import shutil

MAP = Path('docs/organization/migration_v2/DOCUMENT_LOCATIONS.json')


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def resolve_entries(root, mapping=None):
    root=Path(root).resolve()
    data=mapping if mapping is not None else json.loads((root/MAP).read_text(encoding='utf-8'))
    entries=[];names=set()
    for item in data['documents']:
        if not item.get('legacy_runtime_path', False):continue
        name=item['original_name'];relative=Path(item['canonical_path'])
        if Path(name).name!=name or not name.endswith('.md') or name=='README.md' or name in names:
            raise ValueError('Unsafe or duplicate legacy document name')
        target=(root/relative).resolve()
        if relative.is_absolute() or not target.is_relative_to(root) or not target.is_file():
            raise ValueError('Canonical document must be an existing workspace file')
        if item.get('strict_hash') and sha256(target)!=item['sha256_before_move']:
            raise ValueError('Frozen document changed: '+name)
        entries.append((name,target,item));names.add(name)
    return entries


@contextmanager
def _lease(root):
    folder=root/'tools/_runtime/document_compat';folder.mkdir(parents=True,exist_ok=True)
    stream=(folder/'lease.lock').open('a+b')
    if stream.tell()==0:stream.write(b'0');stream.flush()
    stream.seek(0);locked=False
    try:
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as exc:raise RuntimeError('Another legacy command is using document compatibility paths') from exc
        else:
            import fcntl
            try:fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as exc:raise RuntimeError('Another legacy command is using document compatibility paths') from exc
        locked=True;yield folder
    finally:
        if locked:
            stream.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(),fcntl.LOCK_UN)
        stream.close()


def _cleanup(root, journal):
    if not journal.exists():return
    record=json.loads(journal.read_text(encoding='utf-8'))
    # Validate the entire journal before unlinking a single entry.
    pairs=[]
    for row in record['entries']:
        name=row['name'];target=(root/row['canonical_path']).resolve();alias=root/name
        if Path(name).name!=name or not name.endswith('.md') or name=='README.md' or not target.is_relative_to(root):
            raise ValueError('Unsafe compatibility journal')
        if alias.exists() or alias.is_symlink():
            stat=alias.stat()
            identity=(stat.st_dev,stat.st_ino)
            if alias.is_symlink() or not target.is_file() or identity!=tuple(row.get('file_identity',())) or sha256(alias)!=row.get('copy_sha256'):
                raise RuntimeError('Foreign document preserved at legacy path: '+name)
            pairs.append(alias)
    for alias in pairs:alias.unlink()
    journal.unlink()


@contextmanager
def legacy_documents(root, mapping=None):
    root=Path(root).resolve()
    with _lease(root) as runtime:
        journal=runtime/'links.json'
        _cleanup(root,journal)  # Only paths recorded by a previous interrupted run.
        entries=resolve_entries(root,mapping)
        for name,_,_ in entries:
            alias=root/name
            if alias.exists() or alias.is_symlink():
                raise FileExistsError('Existing document preserved: '+name)
        record=dict(pid=os.getpid(),entries=[])
        journal.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        try:
            for name,target,_ in entries:
                alias=root/name
                with alias.open('xb') as stream:
                    stat=os.fstat(stream.fileno())
                    row=dict(name=name,canonical_path=target.relative_to(root).as_posix(),file_identity=[stat.st_dev,stat.st_ino],copy_sha256=sha256(target))
                    record['entries'].append(row)
                    journal.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
                    with target.open('rb') as source:shutil.copyfileobj(source,stream)
                if sha256(alias)!=row['copy_sha256']:raise ValueError('Temporary document copy failed: '+name)
            yield len(entries)
        finally:
            _cleanup(root,journal)
        # Detect accidental edits to a legacy source after cleaning root links.
        for name,target,item in entries:
            if item.get('strict_hash') and sha256(target)!=item['sha256_before_move']:
                raise ValueError('Frozen document changed during command: '+name)
