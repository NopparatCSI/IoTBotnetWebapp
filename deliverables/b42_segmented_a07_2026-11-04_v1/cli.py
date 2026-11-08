"""Explicit opt-in real receiver command and role/hash-bound offline checks."""
import argparse
import json
from pathlib import Path
from contracts import Spec, Reject, code_bindings, digest, write_json
from receiver import HTTPTransport, acquire
from pair_check import inspect_pair
from independent_validator import audit

def main():
    parser=argparse.ArgumentParser(description='Engineering-only pair receiver; no model/feature extraction.')
    sub=parser.add_subparsers(dest='command',required=True)
    receive=sub.add_parser('acquire')
    receive.add_argument('--template',required=True);receive.add_argument('--schema',required=True)
    receive.add_argument('--output',required=True);receive.add_argument('--allow-real',action='store_true')
    check=sub.add_parser('check')
    check.add_argument('--directory',required=True);check.add_argument('--manifest-sha',required=True)
    check.add_argument('--output',required=True);check.add_argument('--header',choices=['none','label'],required=True)
    verify=sub.add_parser('audit')
    verify.add_argument('--directory',required=True);verify.add_argument('--manifest-sha',required=True)
    verify.add_argument('--pair-directory',required=True);verify.add_argument('--pair-sha',required=True)
    feature=sub.add_parser('features')
    feature.add_argument('--directory',required=True);feature.add_argument('--manifest-sha',required=True)
    feature.add_argument('--pair-directory',required=True);feature.add_argument('--pair-sha',required=True)
    feature.add_argument('--schema',required=True);feature.add_argument('--schema-sha',required=True);feature.add_argument('--output',required=True)
    args=parser.parse_args()
    if args.command=='acquire':
        if not args.allow_real:
            raise Reject('REMOTE_DISABLED','Explicit future real acquisition is required')
        template=json.loads(Path(args.template).read_text('utf-8'))
        if template['role']!='ENGINEERING_ONLY' or template['dataset_id']!=516:
            raise Reject('ROLE_DENIED')
        spec=Spec(tuple(m['expected_gzip_bytes_catalog'] for m in template['members']),args.schema,
            template['feature_schema_sha256'],source_mode='REAL_UCI516')
        spec.check()
        result={'manifest_sha256':acquire(spec,HTTPTransport(allow_real=True),args.output)}
    elif args.command=='check':
        result=inspect_pair(args.directory,args.manifest_sha,args.output,header_policy=args.header)
        result={k:v for k,v in result.items() if k!='prefix'}
    elif args.command=='audit':
        result=audit(args.directory,args.manifest_sha,args.pair_directory,args.pair_sha,trusted_code_bindings=code_bindings())
    else:
        from extract_pipeline import run
        result=run(args.directory,args.manifest_sha,args.pair_directory,args.pair_sha,args.output,
                   schema_path=args.schema,schema_sha256=args.schema_sha)
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':
    main()
