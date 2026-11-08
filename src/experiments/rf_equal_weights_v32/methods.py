import numpy as np
from src.experiments.rf_binary_inner_v30.methods import targets,outputs,assess


def fixed_weights(labels):
    y=targets(labels,'rf11');counts=np.bincount(y.astype(int),minlength=11)
    if np.any(counts==0):raise ValueError('Fixed11 weights require all canonical FIT classes')
    weights=(len(y)/(11.*counts[y])).astype(np.float64)
    if not np.isfinite(weights).all() or np.any(weights<=0):raise ValueError('Positive finite weights required')
    return weights,counts


def expected_root(labels,weights,draws,arm):
    y=targets(labels,arm);w=np.asarray(weights,dtype=float);draws=np.asarray(draws)
    if w.shape!=y.shape or not np.isfinite(w).all() or np.any(w<=0) or draws.ndim!=1 or draws.dtype.kind not in 'iu' or np.any(draws<0) or np.any(draws>=len(y)):raise ValueError('Aligned weights and bootstrap indices required')
    mass=np.bincount(y[draws].astype(int),weights=w[draws],minlength=11 if arm=='rf11' else 2)
    return mass/mass.sum()


def combine(primary,practical):
    return dict(primary_comparison='binary_fixed_vs_RF11_fixed',practical_comparison='binary_fixed_vs_RF11_V30',
                primary_passed=bool(primary['primary_passed']),practical_passed=bool(practical['primary_passed']),
                candidate_eligible_for_future_confirmation=bool(primary['primary_passed'] and practical['primary_passed']),
                confirmation_run=False,current_reference_changed=False,new_method_promoted=False,production_ready=False)
