"""Repair only heterogeneous CSV fields; preserve original locked analytical source.

The first analysis finished all 16 cases but reference_profiles.csv export failed:
fit reference profiles omit envelope fields while source profiles contain them.
This wrapper records an additive repair lock and proves all completed analytical
JSON files reproduce byte for byte. No feature/statistic/cohort formula changes.
"""
from src.common import write_csv,write_json,read_json,digest
from src.benchmark_protocol import sha256,verify_record
from . import run

def union_csv(path,records,fields=None):
    records=list(records)
    fields=fields or list(dict.fromkeys(k for r in records for k in r))
    return write_csv(path,records,fields)

def main():
    run.verify();out=run.OUT;lock_path=out/'export_repair_lock.json'
    if lock_path.exists():raise FileExistsError('Preserve repair history')
    complete_json=['feature_profiles.json','feature_contrasts.json','cohort_counts.json','reference_profiles.json','feature_access.json']
    prior={name:sha256(out/name) for name in complete_json}
    partial=out/'reference_profiles.csv';backup=out/'export_failure_reference_profiles.partial.csv';backup.write_bytes(partial.read_bytes())
    r=dict(reason='heterogeneous reference profile CSV fields only',analytical_formulas_changed=False,original_diagnostic_sha256=read_json(out/'diagnostic_lock.json')['sha256'],source_path=__file__,source_sha256=sha256(__file__),preexisting_completed_json=prior,preserved_partial_export_sha256=sha256(backup))
    r['sha256']=digest(r);write_json(lock_path,r)
    run.write_csv=union_csv;run.analyze_all()
    for name,h in prior.items():assert sha256(out/name)==h,name
    write_json(out/'export_repair_verification.json',dict(status='passed',completed_json_reproduced_byte_for_byte=len(prior),original_analytical_source_unchanged=True,repair_lock_sha256=r['sha256']))
    print('CSV export repaired; all five existing analytical JSON artifacts reproduced byte for byte',flush=True)

if __name__=='__main__':main()
