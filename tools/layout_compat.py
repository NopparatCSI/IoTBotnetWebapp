"""Run byte-exact legacy sources from a physically organized source tree."""
from contextlib import contextmanager
from pathlib import Path
import fnmatch,hashlib,json,os,shutil

MAP=Path('configs/compat/runtime_layout.json')


def sha256(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def safe_path(root,relative):
    rel=Path(relative)
    if rel.is_absolute() or '..' in rel.parts or not rel.parts:
        raise ValueError('Layout paths must be relative workspace paths')
    path=root/rel
    if not path.resolve().is_relative_to(root) or path.resolve()==root:
        raise ValueError('Layout path escaped project root')
    return path


def load_layout(root,mapping=None):
    root=Path(root).resolve()
    data=mapping if mapping is not None else json.loads((root/MAP).read_text(encoding='utf-8'))
    names=set()
    for row in data['files']:
        original=safe_path(root,row['original_path']);canonical=safe_path(root,row['canonical_path'])
        if original.resolve()==canonical.resolve() or row['original_path'].casefold() in names:
            raise ValueError('Duplicate or self-referencing layout entry')
        names.add(row['original_path'].casefold())
        if not canonical.is_file():raise FileNotFoundError(canonical)
        if row.get('strict_hash',True) and sha256(canonical)!=row['sha256_before_move']:
            raise ValueError('Frozen source changed: '+row['canonical_path'])
    return data


def translate_arguments(root,args,data):
    root=Path(root).resolve();args=list(args)
    canonical_files={r['canonical_path'].casefold():r['original_path'] for r in data['files']}
    originals={r['original_path'].casefold():r for r in data['files']}
    dirs=sorted(data['directories'],key=lambda r:len(r['canonical_path']),reverse=True)
    def module_name(module):
        for row in dirs:
            prefix=row['canonical_path'].replace('/','.');old=row['original_path'].replace('/','.')
            if module==prefix or module.startswith(prefix+'.'):return old+module[len(prefix):]
        return module
    if args and args[0]=='-m':
        if len(args)<2:raise ValueError('Module name required')
        args[1]=module_name(args[1])
        if args[1]=='unittest':
            # An explicit module list prevents discovery from traversing both
            # canonical tests/core and its temporary legacy view under tests/.
            if len(args)>2 and args[2]=='discover' and not any(v in args for v in ['-h','--help']):
                start='tests';pattern='test*.py';forward=[];i=3
                while i<len(args):
                    key=args[i]
                    if key in ('-s','--start-directory','-p','--pattern','-t','--top-level-directory'):
                        if i+1==len(args):raise ValueError('Missing unittest discovery option value')
                        if key in ('-s','--start-directory'):start=args[i+1]
                        if key in ('-p','--pattern'):pattern=args[i+1]
                        i+=2;continue
                    forward.append(key);i+=1
                p=Path(start);p=p if p.is_absolute() else root/p
                if not p.resolve().is_relative_to(root):raise ValueError('Tests must be inside project root')
                start=p.resolve().relative_to(root).as_posix()
                for row in dirs:
                    if start.casefold()==row['canonical_path'].casefold():start=row['original_path'];break
                modules=[]
                for row in data['files']:
                    rel=Path(row['original_path'])
                    if rel.suffix=='.py' and rel.is_relative_to(Path(start)) and fnmatch.fnmatch(rel.name,pattern):
                        modules.append('.'.join(rel.with_suffix('').parts))
                if not modules:raise ValueError('No registered tests match this directory and pattern')
                return ['-m','unittest',*sorted(set(modules)),*forward]
            args[2:]=[module_name(v) if not v.startswith('-') else v for v in args[2:]]
            for i in range(2,len(args)-1):
                if args[i] not in ('-s','--start-directory','-t','--top-level-directory'):continue
                p=Path(args[i+1]);p=p if p.is_absolute() else root/p
                if not p.resolve().is_relative_to(root):continue
                rel=p.resolve().relative_to(root).as_posix()
                for row in dirs:
                    if rel.casefold()==row['canonical_path'].casefold():args[i+1]=row['original_path'];break
    elif args:
        path=Path(args[0]);path=path if path.is_absolute() else root/path
        if not path.resolve().is_relative_to(root):raise ValueError('Script outside project root')
        rel=path.resolve().relative_to(root).as_posix();key=rel.casefold()
        if key in canonical_files:args[0]=canonical_files[key]
        elif key in originals:args[0]=originals[key]['original_path']
        elif path.suffix!='.py' or not path.is_file():raise ValueError('Unknown project script')
    return args


@contextmanager
def _lease(root):
    runtime=root/'tools/_runtime/layout_compat';runtime.mkdir(parents=True,exist_ok=True)
    stream=(runtime/'lease.lock').open('a+b')
    if stream.tell()==0:stream.write(b'0');stream.flush()
    stream.seek(0);locked=False
    try:
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as exc:raise RuntimeError('Another project command is running') from exc
        else:
            import fcntl
            try:fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as exc:raise RuntimeError('Another project command is running') from exc
        locked=True;yield runtime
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


def cleanup(root,journal):
    if not journal.exists():return
    record=json.loads(journal.read_text(encoding='utf-8'));owned=[];directories=[]
    # Validate every file before removing any recorded copy.
    for row in record['files']:
        path=safe_path(root,row['path']);canonical=safe_path(root,row['canonical_path'])
        if path.resolve()==canonical.resolve():raise ValueError('Unsafe self-referencing journal')
        if path.exists() or path.is_symlink():
            stat=path.stat()
            if path.is_symlink() or [stat.st_dev,stat.st_ino]!=row['identity'] or sha256(path)!=row['sha256']:
                raise RuntimeError('Modified or foreign runtime file preserved: '+row['path'])
            owned.append(path)
    for row in record['directories']:
        path=safe_path(root,row['path'])
        if path.exists():
            stat=path.stat()
            if path.is_symlink() or [stat.st_dev,stat.st_ino]!=row['identity']:
                raise RuntimeError('Foreign runtime directory preserved: '+row['path'])
            directories.append(path)
    for path in owned:path.unlink()
    for path in sorted(directories,key=lambda p:len(p.parts),reverse=True):
        if not any(path.iterdir()):path.rmdir()  # Never recursively delete user output.
    journal.unlink()


@contextmanager
def legacy_layout(root,mapping=None):
    root=Path(root).resolve()
    with _lease(root) as runtime:
        journal=runtime/'files.json';cleanup(root,journal)
        data=load_layout(root,mapping)
        for row in data['files']:
            path=safe_path(root,row['original_path'])
            if path.exists() or path.is_symlink():raise FileExistsError('Existing file preserved: '+row['original_path'])
        record=dict(pid=os.getpid(),files=[],directories=[])
        def save():journal.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        save()
        try:
            for row in data['files']:
                path=safe_path(root,row['original_path']);source=safe_path(root,row['canonical_path'])
                missing=[];parent=path.parent
                while not parent.exists():missing.append(parent);parent=parent.parent
                for parent in reversed(missing):
                    parent.mkdir();stat=parent.stat()
                    record['directories'].append(dict(path=parent.relative_to(root).as_posix(),identity=[stat.st_dev,stat.st_ino]));save()
                with path.open('xb') as stream:
                    stat=os.fstat(stream.fileno());expected=sha256(source)
                    record['files'].append(dict(path=row['original_path'],canonical_path=row['canonical_path'],identity=[stat.st_dev,stat.st_ino],sha256=expected));save()
                    with source.open('rb') as original:shutil.copyfileobj(original,stream)
                if sha256(path)!=expected:raise ValueError('Runtime source copy failed')
            yield data
        finally:cleanup(root,journal)
        load_layout(root,data)  # Source hashes must still agree after execution.
