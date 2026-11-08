import numpy as np
from src.experiments.xgb_depth_proxy_v48.metrics import assess as legacy_assess
from src.experiments.xgb_depth_proxy_v48.audit import decision_ref,compare

def weights(y,base):
    if y.shape!=base.shape or y.dtype.kind not in 'iu' or np.any(y>10) or base.dtype!=np.float64 or not np.isfinite(base).all() or np.any(base<=0) or not np.array_equal(base,base.astype(np.float32).astype(np.float64)):raise ValueError('Frozen canonical baseweights')
    out=base.copy();out[y==0]=(out[y==0]*10.).astype(np.float32).astype(np.float64)
    if not np.isfinite(out).all() or np.any(out<=0):raise ValueError('Candidateweight overflow')
    np.testing.assert_array_equal(out[y>0],base[y>0]);return out

def assess(rows):
    # Legacy comparison slots3/6 mean candidate/control HERE ONLY, never physical model depth.
    adapted=[dict(fold_id=r['fold_id'],depth=slot,metrics=r[key]) for r in rows for slot,key in [(3,'benign10'),(6,'baseline')]]
    x=legacy_assess(adapted);compare(x,decision_ref(adapted))
    return dict(guards=x['guards'],mean_source_FPR=dict(baseline=x['mean_source_FPR']['6'],benign10=x['mean_source_FPR']['3']),
        balanced_macro_attack_recall=dict(baseline=x['class_fold_balanced_macro_recall']['6'],benign10=x['class_fold_balanced_macro_recall']['3']),
        class_failures=x['class_failures'],mean_FPR_reduced=x['mean_FPR_reduced'],candidate_passed=x['depth3_proxy_passed'],
        both_arms_model_depth=6,full_refit_started=False,official_cut_changed=False,reference_changed=False,production_ready=False)
