from copy import deepcopy
from rf_rotation_v6.methods import select as original_select

FAMILIES=('baseline','mask_mih')

def select(records):
    # Reuse the exact frozen V6 selector and quality gates. Weighted is only an
    # internal legacy family key here; no sample weights are used by this trial.
    if {r['family'] for r in records}!=set(FAMILIES):raise ValueError('Baseline and mask_mih required')
    mapped=[dict(r,family='weighted' if r['family']=='mask_mih' else 'baseline') for r in records]
    result=deepcopy(original_select(mapped));result['candidates']['mask_mih']=result['candidates'].pop('weighted')
    if result['selected_family']=='weighted':result['selected_family']='mask_mih'
    result['selection_scope']='single-fold group-masking development pilot; no deployed model selected'
    return result
