"""Explicit stage boundary: check/verify never select real candidate cutoffs."""
import argparse,json
from .inputs import ROOT

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('check','verify','calibrate','verify-cuts'))
    a=p.parse_args(argv)
    if a.command in ('check','verify'):
        from .preflight import check,verify
        result=check(ROOT) if a.command=='check' else verify(ROOT)
    else:
        from .pipeline import calibrate,verify_cuts
        result=calibrate(ROOT) if a.command=='calibrate' else verify_cuts(ROOT)
    print(json.dumps({k:v for k,v in result.items() if k in ('status','tests_run','candidate_cutoffs','real_CAL_cut_search_calls','candidate_fold_cuts','candidate_block_cuts','candidate_EVAL_metrics','ready_for_step_2_CAL_only','sha256')},ensure_ascii=False))

if __name__=='__main__':main()
