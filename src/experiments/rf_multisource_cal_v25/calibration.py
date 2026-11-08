import numpy as np
from multidevice_v1.calibration import exact
from src.experiments.rf_group_holdout_v24.metrics import decide as paired_decide

def select(sources, held_device, expected_sources, minimum=1000):
    """CAL-only API. Reject the evaluation device, attack rows and missing source blocks."""
    expected = sorted(expected_sources)
    if (not expected or len(expected) != len(set(expected)) or held_device in expected
            or set(sources) != set(expected)):
        raise ValueError('Exact predeclared non-held sources required')
    arrays = {}; block_cuts = []; device_cuts = []
    for device in expected:
        b = sources[device]; s = np.asarray(b['scores']); blocks = np.asarray(b['blocks'])
        if (b.get('role') != 'calibration' or s.ndim != 1 or blocks.shape != s.shape
                or np.asarray(b['classes']).shape != s.shape or not np.all(np.asarray(b['classes']) == 0)
                or not np.isfinite(s).all() or np.any(s < 0) or np.any(s > 1)
                or blocks.dtype.kind not in 'iu' or set(blocks.tolist()) != set(range(5))):
            raise ValueError('Finite benign global-CAL scores and exactly five rank blocks required')
        for block in range(5):
            values = s[blocks == block]
            if len(values) < minimum: raise ValueError('Minimum CAL block support cannot be relaxed')
            block_cuts.append(dict(device=device, block=block, cutoff=exact(values, .01)))
        arrays[device] = (s, blocks)
        device_cuts.append(dict(device=device, cutoff=exact(s, .01)))
    pooled = np.concatenate([arrays[d][0] for d in expected])
    cutoffs = dict(pooled=exact(pooled, .01),
                   device_max=max(r['cutoff'] for r in device_cuts),
                   block_max=max(r['cutoff'] for r in block_cuts))
    results = {}
    for policy, cutoff in cutoffs.items():
        def count(values):
            fp = int(np.sum(values >= cutoff)); n = len(values); budget = int(np.floor(.01*n+1e-12))
            return dict(rows=n, FP=fp, FP_budget=budget, FPR=fp/n, within_1pct_integer_budget=fp <= budget)
        devices = [dict(device=d, **count(arrays[d][0])) for d in expected]
        blocks = [dict(device=d, block=b, **count(arrays[d][0][arrays[d][1] == b]))
                  for d in expected for b in range(5)]
        total = count(pooled)
        enforced = [total] if policy == 'pooled' else devices if policy == 'device_max' else blocks
        assert all(r['within_1pct_integer_budget'] for r in enforced)
        candidates = block_cuts if policy == 'block_max' else device_cuts if policy == 'device_max' else []
        binding = [r for r in candidates if r['cutoff'] == cutoff]
        results[policy] = dict(policy=policy, threshold=cutoff, evaluation_device_excluded=held_device,
                               source_devices=expected, pooled=total, devices=devices, blocks=blocks,
                               all_source_devices_within_1pct=all(r['within_1pct_integer_budget'] for r in devices),
                               all_source_blocks_within_1pct=all(r['within_1pct_integer_budget'] for r in blocks),
                               binding_constraints=binding)
    assert cutoffs['block_max'] >= cutoffs['device_max'] >= cutoffs['pooled']
    return results

def assess(records):
    policies = ('pooled', 'device_max', 'block_max'); assessments = {}
    for policy in policies:
        pair = [dict(r, arm='uniform10k' if r['policy'] == 'single_source' else 'coverage10k')
                for r in records if r['policy'] in ('single_source', policy)]
        result = paired_decide(pair)
        before = result['objectives']['uniform10k']['mean_device_FPR']
        after = result['objectives']['coverage10k']['mean_device_FPR']
        assessments[policy] = dict(guards=result['pilot_guards'],
                                  all_guards_passed=result['pilot_guards_passed'],
                                  class_guard_failures=result['class_guard_failures'],
                                  source_comparison='retained V24 coverage, original single-source cutoffs',
                                  mean_FPR_reduced=after < before-1e-12,
                                  objective_metrics=result['objectives'],
                                  eligible_under_preservation_and_FPR_gates=bool(result['pilot_guards_passed'] and after < before-1e-12))
    primary = assessments['block_max']
    return dict(primary_policy='block_max', primary_passed=primary['eligible_under_preservation_and_FPR_gates'],
                assessments=assessments, secondary_policies_diagnostic_only=True,
                policy_selected_from_EVAL=False, deployable_selection=False,
                full_5device_qualification_evaluated=False, current_reference_changed=False)
