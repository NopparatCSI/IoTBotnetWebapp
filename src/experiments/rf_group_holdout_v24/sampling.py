import numpy as np
from src.experiments.rf_coverage_v15.sampling import replace_redundant_rows

def choose(pool_groups, budget, file_id, coverage=False):
    """Caller supplies only FIT-eligible groups from ONE fit-source file."""
    groups = np.asarray(pool_groups)
    if (groups.ndim != 1 or not isinstance(budget, (int, np.integer))
            or not 0 < budget <= len(groups) or not isinstance(file_id, (int, np.integer))
            or file_id < 0):
        raise ValueError('Nonempty FIT pool and valid exact budget/file ID required')
    old = np.random.default_rng([44, int(file_id), 24, 0]).choice(
        len(groups), int(budget), replace=False).astype(np.int64)
    if not coverage:
        return old, dict(pool_rows=len(groups), pool_patterns=len(np.unique(groups)),
                         old_patterns=len(np.unique(groups[old])),
                         new_patterns=len(np.unique(groups[old])),
                         replacements=0, added_positions=[], removed_positions=[])
    chosen, record = replace_redundant_rows(
        groups, old, [44, int(file_id), 24, 1], budget=int(budget))
    ordered = old.copy()
    slots = {int(p): i for i, p in enumerate(old)}
    for before, after in zip(record['removed_positions'], record['added_positions']):
        ordered[slots[int(before)]] = after
    np.testing.assert_array_equal(np.sort(ordered), chosen)
    assert len(np.unique(ordered)) == budget
    assert np.isin(groups[old], groups[ordered]).all()
    record['replacements'] = record['missing_patterns']
    assert int(np.sum(ordered != old)) == record['replacements']
    return ordered, record
