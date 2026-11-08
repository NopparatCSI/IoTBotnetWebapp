"""Explicit stages: check/verify do not resample actual CAL."""
import argparse
import json
from .inputs import ROOT


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check', 'verify', 'generate-draws', 'analyze', 'audit'))
    parser.add_argument('--resume', action='store_true', help='Only resume incomplete, unsealed draw generation')
    args = parser.parse_args(argv)
    if args.resume and args.command != 'generate-draws':
        parser.error('--resume applies only to generate-draws')
    if args.command in ('check', 'verify'):
        from .preflight import check, verify_readiness
        result = check(ROOT) if args.command == 'check' else verify_readiness(ROOT)[0]
    else:
        from .pipeline import generate_draws, analyze, audit_run
        result = generate_draws(ROOT, args.resume) if args.command == 'generate-draws' else analyze(ROOT) if args.command == 'analyze' else audit_run(ROOT)
    print(json.dumps({k: v for k, v in result.items() if k in (
        'status', 'tests_run', 'original_cuts_bit_exact', 'actual_CAL_bootstrap_draws', 'actual_CAL_bootstrap_cutoffs',
        'source_CAL_bundles_verified', 'paired_attempts_audited', 'sha256')}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
