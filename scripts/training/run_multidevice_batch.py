"""Preparation by default; training and outer test both require explicit flags."""
import argparse
import json
from pathlib import Path
from src.common import read_json
from multidevice_v1.protocol import resolved
from multidevice_batch_v1 import protocol,queue
from multidevice_batch_v1.storage import restore_archive


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','verify','status','storage-plan','run','resume','summarize','restore','_job'],nargs='?',default='status')
    parser.add_argument('--config',default='configs/multidevice_batch_v1.json')
    parser.add_argument('--preparation',default='results/multidevice_batch_preparation_v1')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--with-outer-test',action='store_true')
    parser.add_argument('--limit-jobs',type=int)
    parser.add_argument('--fold');parser.add_argument('--seed',type=int);parser.add_argument('--output')
    parser.add_argument('--archive');parser.add_argument('--restore-to')
    args=parser.parse_args();p=args.preparation
    if args.limit_jobs is not None and args.limit_jobs<1:parser.error('--limit-jobs must be positive')
    if args.command=='prepare':result=protocol.prepare(args.config)
    elif args.command=='verify':result=protocol.verify(p)
    elif args.command=='status':result=queue.status(p)
    elif args.command=='storage-plan':protocol.verify(p);result=protocol.capacity_plan(p,args.with_outer_test)
    elif args.command in ('run','resume'):result=queue.run(p,args.execute,args.with_outer_test,args.limit_jobs)
    elif args.command=='summarize':
        protocol.verify(p)
        from multidevice_batch_v1.aggregate import summarize
        result=summarize(p)
    elif args.command=='restore':
        if not args.archive or not args.restore_to:parser.error('restore requires --archive and --restore-to')
        result=dict(restored=restore_archive(args.archive,args.restore_to))
    else:
        if not args.execute:raise PermissionError('Worker requires explicit --execute')
        protocol.verify(p);lock,state,state_path=queue.load_state(p,args.with_outer_test)
        if not args.fold or args.seed is None or not args.output:parser.error('Worker identity required')
        job=next((j for j in state['jobs'] if j['fold_id']==args.fold and j['seed']==args.seed),None)
        output=Path(args.output).resolve()
        if not job or job['status']!='running' or not job['attempts'] or output!=Path(job['attempts'][-1]['output']).resolve():raise PermissionError('Worker must match the active queued attempt')
        with queue.lease(resolved(lock['config']['output_root'])/'worker.lease.json'):
            from multidevice_batch_v1.job import run_job
            result=run_job(resolved(lock['config']['base_preparation']),args.fold,args.seed,output,lock['sha256'],execute=True,with_outer_test=args.with_outer_test)
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
