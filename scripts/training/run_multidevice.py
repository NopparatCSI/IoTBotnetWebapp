"""Prepare/verify the isolated runner or explicitly start one development Pilot."""
import argparse
from pathlib import Path
from src.common import ROOT
from multidevice_v1.protocol import prepare,verify


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','verify','run-pilot'],default='verify',nargs='?')
    parser.add_argument('--config',type=Path,default=ROOT/'configs/multidevice_runner_v1.json')
    parser.add_argument('--preparation',type=Path,default=ROOT/'results/multidevice_preparation_v1')
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if args.command=='prepare':print(prepare(args.config))
    elif args.command=='verify':print(verify(args.preparation))
    else:
        if not args.execute:parser.error('run-pilot requires --execute; preparation never starts training')
        from multidevice_v1.pipeline import run_pilot
        run_pilot(args.preparation,execute=True)


if __name__=='__main__':main()
