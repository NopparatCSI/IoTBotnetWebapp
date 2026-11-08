import numpy as np
from src.diagnostics.feature_coverage_v20.methods import percentile_basis,percentile_transform
from src.experiments.rf_source_diversity_v34.methods import assess as paired_assess


def geometry(x,groups,active):
    """Only one source's benign FIT rows. Row-weighted empirical midrank basis."""
    x=np.asarray(x);groups=np.asarray(groups);active=np.asarray(active)
    if x.ndim!=2 or not len(x) or groups.shape!=(len(x),) or not np.isfinite(x).all():raise ValueError('Finite aligned nonempty FIT rows required')
    if active.ndim!=1 or not len(active) or len(set(active.tolist()))!=len(active) or np.any(active<0) or np.any(active>=x.shape[1]):raise ValueError('Valid active columns required')
    unique,first=np.unique(groups,return_index=True)
    z=percentile_transform(x[first],active,percentile_basis(x,active)).astype(np.float64)
    return unique,first,z


def farthest_order(z,count):
    """Center-nearest first, then farthest from selected set; ties use input order.

    Caller orders unique patterns by frozen global group ID. Every prefix is a
    deterministic selection for its quota. No scores, labels or CAL/EVAL inputs.
    """
    z=np.asarray(z,np.float64)
    if z.ndim!=2 or not len(z) or not z.shape[1] or not np.isfinite(z).all() or not isinstance(count,(int,np.integer)) or not 0<count<=len(z):raise ValueError('Valid finite geometry and exact quota required')
    order=np.empty(count,np.int64);selected=np.zeros(len(z),bool);minimum=np.full(len(z),np.inf)
    center=np.einsum('ij,ij->i',z-.5,z-.5);at=int(np.argmin(center))
    for i in range(count):
        order[i]=at;selected[at]=True;diff=z-z[at];d=np.einsum('ij,ij->i',diff,diff)
        minimum=np.minimum(minimum,d)
        if i+1<count:at=int(np.argmax(np.where(selected,-np.inf,minimum)))
    assert len(np.unique(order))==count
    return order


def assess(records):
    if any(r['arm'] not in ('control','coverage') for r in records):raise ValueError('Only the declared control/candidate pair is allowed')
    r=paired_assess([dict(x,arm='source2' if x['arm']=='control' else 'source4') for x in records])
    r['objectives']={'control':r['objectives']['source2'],'coverage':r['objectives']['source4']}
    return r


def combine(assessments):
    names=('primary','anchor','practical')
    if set(assessments)!=set(names):raise ValueError('V36 control, original CAL4 anchor and V30 practical all required')
    return dict(primary_comparison='coverage_vs_V36_same_CAL4',anchor_comparison='coverage_vs_original_source2_same_CAL4',
                practical_comparison='coverage_vs_RF11_V30_CAL2',**{n+'_passed':bool(assessments[n]['passed']) for n in names},
                candidate_eligible_for_multiseed_validation=bool(all(assessments[n]['passed'] for n in names)),
                current_reference_changed=False,new_method_promoted=False,production_ready=False)
