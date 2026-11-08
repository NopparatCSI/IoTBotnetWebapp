"""FIT-only quota allocation and fixed-policy selection."""
import numpy as np
from src.experiments.rf_group_holdout_v24.sampling import choose


def equal_quotas(total, capacities):
    """Equal shares; sorted device name resolves largest-remainder ties.

    Insufficient capacity fails rather than silently moving budget to a device.
    Missing classes are omitted by the caller, never synthesized.
    """
    if not isinstance(total, (int, np.integer)) or total <= 0 or not capacities:
        raise ValueError('Positive integer class budget and source capacities required')
    names = sorted(capacities)
    if any(not isinstance(capacities[n], (int, np.integer)) or capacities[n] <= 0
           for n in names):
        raise ValueError('Each participating device needs a positive integer FIT pool')
    base, remainder = divmod(int(total), len(names))
    result = {n: base + int(i < remainder) for i, n in enumerate(names)}
    if any(result[n] <= 0 or result[n] > capacities[n] for n in names):
        raise ValueError('Equal source allocation infeasible; do not rebalance or resample')
    return result


def select_fit(pool_groups, quota, file_id):
    """Extend V24 policy to a smaller quota without consulting held rows.

    Uniform without replacement with V24 seeds. If all file patterns fit in the
    quota, minimally replace redundant rows to retain every FIT pattern. When
    unique groups exceed quota, retain the uniform sample; full coverage is then
    impossible and is explicitly reported instead of requiring it.
    """
    groups = np.asarray(pool_groups)
    if groups.ndim != 1:
        raise ValueError('One FIT-source-file group vector required')
    can_cover_all = len(np.unique(groups)) <= quota
    selected, record = choose(groups, quota, file_id, coverage=can_cover_all)
    record['policy'] = 'all_patterns_minimal_replacement' if can_cover_all else 'uniform_budget_limited'
    record['all_patterns_fit_in_budget'] = bool(can_cover_all)
    return selected, record
