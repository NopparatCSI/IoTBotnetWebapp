"""Read-only checks against frozen inputs before preparing a new experiment."""
import json
import numpy as np
from src.common import read_json
from .common import PARENT,BASE,HASH_ROOT
from .run import FIELDS,measures
from .sampling import replace_redundant_rows

def main():
    records=[r for r in read_json(PARENT/'route_metrics.json') if r['arm']=='multiclass']
    assert len(records)==40
    for r in records:
        from .run import source_score
        with np.load(source_score(r['fit_id'],r['evaluation_device'],r['family']),allow_pickle=False) as a:
            result=measures({n:a[n] for n in FIELDS},a['scores'],r['threshold'],a['closed_set'],~a['matched'],a['common_unmatched'])
            assert result==r['metrics'],(r['fit_id'],r['family'],r['evaluation_device'])
    count=added=0
    for r in read_json(BASE/'implementation_lock.json')['inventory']:
        p=HASH_ROOT/f"file_{r['file_id']:03d}.npz"
        if r['class_id'] not in ('gafgyt_tcp','gafgyt_udp') or not p.exists():continue
        with np.load(p,allow_pickle=False) as a:
            selected,info=replace_redundant_rows(a['masked85'],np.flatnonzero(a['selected']),[44,r['file_id'],15],2000)
            assert len(selected)==2000 and info['new_patterns']==info['pool_patterns']
            count+=1;added+=len(info['added_positions'])
    assert count==10
    print(json.dumps(dict(status='passed',reference_routes_exact=40,target_source_files=10,unique_source_rows_to_swap=added)),flush=True)

if __name__=='__main__':main()
