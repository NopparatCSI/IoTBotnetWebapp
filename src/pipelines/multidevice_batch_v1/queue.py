"""Serial subprocess queue with job-level recovery and verified archive cleanup."""
from pathlib import Path
from contextlib import contextmanager
import ctypes
import json
import os
import subprocess
import sys
import time
import uuid
from src.common import ROOT,read_json
from src.benchmark_protocol import verify_completion
from multidevice_v1.protocol import resolved
from .protocol import verify,capacity_plan
from .storage import atomic_json,pack_job,verify_archive,archive_json,checked_cleanup


def process_alive(pid):
    if not isinstance(pid,int) or pid<=0:raise ValueError('Invalid lease PID')
    if os.name=='nt':
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.restype=ctypes.c_void_p
        handle=kernel.OpenProcess(0x1000,False,pid)
        if not handle:
            if ctypes.get_last_error()==87:return False
            return True # Access denied is treated as alive, never permission to take over.
        code=ctypes.c_ulong()
        try:
            if not kernel.GetExitCodeProcess(ctypes.c_void_p(handle),ctypes.byref(code)):return True
            return code.value==259
        finally:kernel.CloseHandle(ctypes.c_void_p(handle))
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False
    except PermissionError:return True


@contextmanager
def lease(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);token=uuid.uuid4().hex
    for _ in range(3):
        try:
            with path.open('x',encoding='utf-8') as stream:json.dump(dict(pid=os.getpid(),token=token,created_unix=time.time()),stream)
            break
        except FileExistsError:
            old=read_json(path)
            if process_alive(old['pid']):raise RuntimeError('Another live process owns this queue/worker')
            # Preserve stale lease evidence, only replace the exact token observed.
            if read_json(path)!=old:continue
            os.replace(path,path.with_name(path.name+'.stale.'+uuid.uuid4().hex+'.json'))
    else:raise RuntimeError('Could not acquire exclusive lease')
    try:yield
    finally:
        if path.exists() and read_json(path).get('token')==token:path.unlink()


def assert_no_worker(root):
    p=Path(root)/'worker.lease.json'
    if p.exists() and process_alive(read_json(p)['pid']):raise RuntimeError('A previous job process is still active; wait for it to finish')


def load_state(preparation,with_outer_test=False,create=False):
    prep=resolved(preparation);lock=read_json(prep/'batch_lock.json');cfg=lock['config'];root=resolved(cfg['output_root']);work=resolved(cfg['work_root']);path=root/'queue_state.json'
    if path.exists():
        state=read_json(path)
        if state['protocol_sha256']!=lock['sha256'] or state['with_outer_test']!=with_outer_test:raise ValueError('Queue protocol or evaluation scope differs; use a separate preparation/output version')
        for d in (root,work):
            if read_json(d/'OWNER.json')['protocol_sha256']!=lock['sha256']:raise ValueError('Output ownership changed')
        return lock,state,path
    state=dict(version='ML1-multidevice-queue-v1',protocol_sha256=lock['sha256'],with_outer_test=with_outer_test,status='prepared_not_executed',jobs=[dict(j,status='pending',attempts=[]) for j in read_json(prep/'jobs.json')],real_training_started=False,test_features_read=False)
    if create:
        # Existing unrelated folders are never adopted as generated work.
        if root.exists() or work.exists():raise FileExistsError('Batch output/work folder already exists without a matching queue')
        for d in (root,work):
            d.mkdir(parents=True);atomic_json(d/'OWNER.json',dict(protocol_sha256=lock['sha256'],generated_batch_folder=True))
        atomic_json(path,state)
    return lock,state,path


def check_job_context(archive,lock,job,outer):
    packed=verify_archive(archive)
    if packed['protocol_sha256']!=lock['sha256']:raise ValueError('Archive protocol differs')
    r=archive_json(archive,'run_summary.json',packed)
    if (r['fold_id']!=job['fold_id'] or r['seed']!=job['seed'] or r['test_features_read']!=outer
        or r['evaluation_scope']!=('outer_test' if outer else 'development_only') or r['status']!='complete_verified'):raise ValueError('Archived job identity/scope differs')
    verified=archive_json(archive,'overall_verification.json',packed)
    if verified['status']!='passed' or verified['test_features_read']!=outer:raise ValueError('Missing overall verification')
    return packed


def run_child(preparation,job,attempt,lock,outer,log):
    command=[sys.executable,str(ROOT/'run_multidevice_batch.py'),'_job','--preparation',str(resolved(preparation)),
        '--fold',job['fold_id'],'--seed',str(job['seed']),'--output',str(attempt),'--execute']
    if outer:command.append('--with-outer-test')
    log.parent.mkdir(parents=True,exist_ok=True)
    with log.open('ab') as stream:
        process=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        print(json.dumps(dict(status='job_started',fold_id=job['fold_id'],seed=job['seed'],pid=process.pid,log=str(log))),flush=True)
        code=process.wait()
    if code:raise RuntimeError(f'Job exited with code {code}; inspect {log}')


def run(preparation,execute=False,with_outer_test=False,limit_jobs=None,launcher=None):
    if not execute:raise PermissionError('Training requires explicit run/resume --execute; preparation never runs jobs')
    verify(preparation);lock,state,path=load_state(preparation,with_outer_test,create=True);cfg=lock['config']
    root,work=resolved(cfg['output_root']),resolved(cfg['work_root']);launcher=launcher or run_child;completed=0
    with lease(root/'queue.lease.json'):
        assert_no_worker(root)
        state['status']='running';atomic_json(path,state)
        for job in state['jobs']:
            key=f"{job['fold_id']}_seed_{job['seed']}"
            try:
                if job['status']=='complete':
                    check_job_context(job['archive'],lock,job,with_outer_test)
                    continue
                # Recover completed expanded output or verified archive before considering another fit.
                recovered=False
                for a in job['attempts']:
                    attempt=Path(a['output']);archive=Path(a['archive'])
                    if archive.exists() and Path(str(archive)+'.json').exists():
                        check_job_context(archive,lock,job,with_outer_test)
                    elif verify_completion(attempt,lock['sha256']):
                        pack_job(attempt,archive,lock['sha256'],dict(fold_id=job['fold_id'],seed=job['seed'],with_outer_test=with_outer_test))
                        check_job_context(archive,lock,job,with_outer_test)
                    elif archive.exists():raise ValueError('Orphan archive has no sidecar or valid expanded completion; preserve and investigate')
                    else:continue
                    receipt=checked_cleanup(attempt,work,archive,lock['sha256']);atomic_json(root/'cleanup'/f'{key}_{attempt.name}.json',receipt)
                    job.update(status='complete',archive=str(archive));recovered=True;atomic_json(path,state);break
                if recovered:
                    completed+=1
                    if limit_jobs is not None and completed>=limit_jobs:break
                    continue
                if len(job['attempts'])>=cfg['max_attempts']:raise RuntimeError('Maximum attempts reached; incomplete attempts preserved')
                plan=capacity_plan(preparation,with_outer_test,remaining=sum(j['status']!='complete' for j in state['jobs']))
                atomic_json(root/'last_capacity_check.json',plan)
                if plan['status']!='ready':raise OSError('Insufficient free space for serial work, remaining archives and reserve; stopped before fitting')
                attempt=work/key/f"attempt_{len(job['attempts'])+1:03d}";archive=root/'archives'/key/(attempt.name+'.tar.gz')
                a=dict(output=str(attempt),archive=str(archive),started_unix=time.time());job['attempts'].append(a);job['status']='running'
                state['real_training_started']=lock['profile']=='real';atomic_json(path,state)
                launcher(preparation,job,attempt,lock,with_outer_test,root/'logs'/f'{key}_{attempt.name}.log')
                if not verify_completion(attempt,lock['sha256']):raise ValueError('Worker exited without verified completion')
                pack_job(attempt,archive,lock['sha256'],dict(fold_id=job['fold_id'],seed=job['seed'],with_outer_test=with_outer_test))
                check_job_context(archive,lock,job,with_outer_test)
                receipt=checked_cleanup(attempt,work,archive,lock['sha256']);atomic_json(root/'cleanup'/f'{key}_{attempt.name}.json',receipt)
                job.update(status='complete',archive=str(archive));state['test_features_read']=with_outer_test
                atomic_json(path,state);completed+=1
                print(json.dumps(dict(status='job_archived',fold_id=job['fold_id'],seed=job['seed'],archive=str(archive))),flush=True)
                if limit_jobs is not None and completed>=limit_jobs:break
            except Exception as exc:
                job.update(status='failed',last_error=f'{type(exc).__name__}: {exc}');state['status']='needs_attention';atomic_json(path,state)
                raise
        state['status']='complete' if all(j['status']=='complete' for j in state['jobs']) else 'partial'
        atomic_json(path,state)
    return state


def status(preparation):
    lock=read_json(resolved(preparation)/'batch_lock.json');p=resolved(lock['config']['output_root'])/'queue_state.json'
    if not p.exists():return dict(status='prepared_not_executed',jobs=27,completed=0,real_training_started=False,test_features_read=False)
    state=read_json(p)
    if state['protocol_sha256']!=lock['sha256']:raise ValueError('Queue protocol changed')
    return dict(status=state['status'],jobs=len(state['jobs']),completed=sum(j['status']=='complete' for j in state['jobs']),failed=sum(j['status']=='failed' for j in state['jobs']),real_training_started=state['real_training_started'],test_features_read=state['test_features_read'],with_outer_test=state['with_outer_test'])
