import json
import numpy as np
from src.common import read_json
from .common import PARENT,BASE,INPUTS,JOB,key,HASH_ROOT,FIELDS
from .sampling import nested_samples
from src.experiments.rf_coverage_v15.run import measures
from .common import score_path
from .methods import select
from .report import median

def main():
    assert median(v for v in (1,2,3))==2
    rows=[r for r in read_json(PARENT/'route_metrics.json') if r['arm']=='multiclass'];assert len(rows)==40
    for r in rows:
        with np.load(score_path(r['fit_id'],r['evaluation_device'],r['family']),allow_pickle=False) as a:
            assert measures({n:a[n] for n in FIELDS},a['scores'],r['threshold'],a['closed_set'],~a['matched'],a['common_unmatched'])==r['metrics']
    m=read_json(INPUTS/key(JOB)/'split_manifest.json');count=0;totals={cap:0 for cap in (2000,5000,10000)}
    for r in read_json(BASE/'implementation_lock.json')['inventory']:
        if m['devices'][r['device_id']]!='train' or r['class_id']=='benign':continue
        with np.load(HASH_ROOT/f"file_{r['file_id']:03d}.npz",allow_pickle=False) as a:
            selected=nested_samples(len(a['selected']),np.flatnonzero(a['selected']),[44,r['file_id'],16])
            for cap,v in selected.items():totals[cap]+=len(v)
        count+=1
    identical=[dict(r,joint_raw_metrics=r['metrics'],joint_effective_metrics=r['metrics']) for r in rows]
    for family in ('mask_n5000','mask_n10000'):identical.extend(dict(r,family=family,joint_raw_metrics=r['metrics'],joint_effective_metrics=r['metrics']) for r in rows if r['family']=='mask_mih')
    assert select(identical)['preferred_research_family']=='mask_mih'
    assert count==40;print(json.dumps(dict(status='passed',original_reference_routes_exact=40,attack_source_files=40,selected_attack_rows_all_five_source_devices=totals,unchanged_predictions_do_not_advance=True)),flush=True)

if __name__=='__main__':main()
