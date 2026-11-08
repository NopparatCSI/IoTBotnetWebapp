import numpy as np
from multidevice_v1.calibration import exact
from src.experiments.rf_group_holdout_v24.metrics import decide as paired_decide


def transform(bundle):
    s=np.asarray(bundle['attack_sum'],dtype=np.float64);a=np.asarray(bundle['candidate_score'],dtype=np.float64)
    if s.ndim!=1 or a.shape!=s.shape or not all(np.isfinite(x).all() for x in (s,a)) or np.any(s<0) or np.any(s>1) or np.any(a<0) or np.any(a>s+1e-12):
        raise ValueError('Aligned finite canonical attack scores required')
    signed=a-(1-s)
    if np.any(signed < -1) or np.any(signed > 1):raise ValueError('Signed score outside [-1,1]')
    return dict(attack_sum=s.copy(),signed_margin=signed)


def select(sources,held,expected,minimum=1000):
    """Same 20 integer 1% constraints as V25; scores may be negative."""
    expected=sorted(expected)
    if len(expected)!=4 or len(set(expected))!=4 or held in expected or set(sources)!=set(expected):
        raise ValueError('Exactly four predeclared non-held CAL devices required')
    arrays={};blockcuts=[]
    for name in expected:
        f=sources[name];s=np.asarray(f['scores']);b=np.asarray(f['blocks']);y=np.asarray(f['classes'])
        if (f.get('role')!='calibration' or s.ndim!=1 or b.shape!=s.shape or y.shape!=s.shape or not len(s)
            or not np.isfinite(s).all() or np.any(s < -1) or np.any(s > 1) or not np.all(y==0)
            or b.dtype.kind not in 'iu' or set(b.tolist())!=set(range(5))):
            raise ValueError('Finite benign CAL signed scores and five blocks required')
        for block in range(5):
            v=s[b==block]
            if len(v)<minimum:raise ValueError('Minimum CAL block support cannot be relaxed')
            blockcuts.append(dict(device=name,block=block,cutoff=exact(v,.01)))
        arrays[name]=(s,b)
    cutoff=max(r['cutoff'] for r in blockcuts)
    def count(v):
        n=len(v);fp=int(np.sum(v>=cutoff));budget=int(np.floor(.01*n+1e-12))
        return dict(rows=n,FP=fp,FP_budget=budget,FPR=fp/n,within_1pct_integer_budget=fp<=budget)
    devices=[dict(device=n,**count(arrays[n][0])) for n in expected]
    blocks=[dict(device=n,block=b,**count(arrays[n][0][arrays[n][1]==b])) for n in expected for b in range(5)]
    assert all(r['within_1pct_integer_budget'] for r in blocks)
    return dict(policy='block_max',threshold=cutoff,evaluation_device_excluded=held,source_devices=expected,
                pooled=count(np.concatenate([arrays[n][0] for n in expected])),devices=devices,blocks=blocks,
                all_source_devices_within_1pct=all(r['within_1pct_integer_budget'] for r in devices),
                all_source_blocks_within_1pct=True,binding_constraints=[r for r in blockcuts if r['cutoff']==cutoff])


def assess(records):
    pair=[dict(r,arm='uniform10k' if r['method']=='attack_sum' else 'coverage10k') for r in records]
    r=paired_decide(pair);before=r['objectives']['uniform10k']['mean_device_FPR'];after=r['objectives']['coverage10k']['mean_device_FPR']
    return dict(primary_method='signed_margin',guards=r['pilot_guards'],all_guards_passed=r['pilot_guards_passed'],
                class_guard_failures=r['class_guard_failures'],objectives=r['objectives'],mean_FPR_reduced=after<before-1e-12,
                primary_passed=bool(r['pilot_guards_passed'] and after<before-1e-12),
                candidate_selected_from_EVAL=False,current_reference_changed=False,deployable_selection=False,
                full_5device_qualification_evaluated=False)
