"""Pure bootstrap arithmetic; actual source CAL is loaded only by inputs.py."""
from dataclasses import dataclass
import math
import numpy as np

ATTEMPTS = 5000
BLOCKS = 20
MINIMUM = 1000
QUANTILES = (.025, .25, .5, .75, .975)


def integer(value, name, low=0, high=None):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(name + ' must be an integer')
    value = int(value)
    if value < low or (high is not None and value > high):
        raise ValueError(name + ' out of range')
    return value


def weights_array(values, size=None):
    w = np.asarray(values)
    if w.ndim != 1 or w.dtype.kind not in 'iu' or np.any(w < 0):
        raise ValueError('Multiplicities must be a nonnegative integer vector')
    if size is not None and len(w) != size:
        raise ValueError('Multiplicities and group universe differ')
    if len(w) and int(w.max()) > np.iinfo(np.int64).max // max(1, len(w)):
        raise ValueError('Integer weight overflow')
    return w.astype(np.int64, copy=False)


def draw_multiplicities(groups, fold_index, replicate_index):
    """A fresh seed per replicate makes chunk order/resume immaterial."""
    groups = integer(groups, 'groups', 1, np.iinfo(np.uint32).max)
    fold_index = integer(fold_index, 'fold_index', 0, 2)
    replicate_index = integer(replicate_index, 'replicate_index', 0, ATTEMPTS - 1)
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(
        [44, 39, 20261028, fold_index, replicate_index])))
    result = rng.multinomial(groups, np.full(groups, 1.0 / groups, dtype=np.float64))
    return result.astype(np.uint32)


@dataclass(frozen=True)
class Block:
    source: str
    block: int
    group_positions: np.ndarray
    group_counts: np.ndarray
    row_group_sorted: np.ndarray
    scores_sorted: np.ndarray


def make_block(source, block, group_positions, scores):
    g = weights_array(group_positions)
    s = np.asarray(scores, dtype=np.float64)
    if not len(g) or s.shape != g.shape or not np.isfinite(s).all() or np.any((s < 0) | (s > 1)):
        raise ValueError('Finite nonempty, aligned, unit-interval scores required')
    block = integer(block, 'block', 0, 4)
    order = np.argsort(s, kind='stable')
    unique, counts = np.unique(g, return_counts=True)
    return Block(str(source), block, unique, counts, g[order], s[order])


def block_result(block, multiplicities):
    w = weights_array(multiplicities)
    if block.group_positions[-1] >= len(w):
        raise ValueError('Block contains a group outside the universe')
    a = w[block.group_positions] * block.group_counts
    if int(w.max(initial=0)) * len(block.scores_sorted) > np.iinfo(np.int64).max:
        raise ValueError('Replicated row count overflow')
    n = int(a.sum())
    selected = a > 0
    squared = float(np.dot(a.astype(np.float64), a.astype(np.float64)))
    result = dict(source=block.source, block=block.block, rows=n,
                  original_rows_selected=int(block.group_counts[selected].sum()),
                  groups_selected=int(selected.sum()),
                  max_group_row_share=float(a.max(initial=0) / n) if n else None,
                  G_eff=float(n * n / squared) if squared else None,
                  valid=n >= MINIMUM, reason=None if n >= MINIMUM else 'support_below_1000',
                  budget=None, boundary=None, cut=None, weighted_FP=None)
    if n < MINIMUM:
        return result
    budget = int(np.floor(.01 * n + 1e-12))
    row_weights = w[block.row_group_sorted]
    cumulative = np.cumsum(row_weights, dtype=np.int64)
    index = int(np.searchsorted(cumulative, n - budget - 1, side='right'))
    boundary = float(block.scores_sorted[index])
    cut = float(np.nextafter(boundary, np.inf))
    fp = int(row_weights[block.scores_sorted >= cut].sum())
    if fp > budget:
        raise ArithmeticError('Weighted block FP budget violated')
    result.update(budget=budget, boundary=boundary, cut=cut, weighted_FP=fp)
    return result


def fold_result(blocks, multiplicities):
    if len(blocks) != BLOCKS or len({(b.source, b.block) for b in blocks}) != BLOCKS:
        raise ValueError('Exactly four sources x five distinct blocks required')
    if len({b.source for b in blocks}) != 4 or any(
            {b.block for b in blocks if b.source == s} != set(range(5)) for s in {b.source for b in blocks}):
        raise ValueError('Source/block grid is incomplete')
    rows = [block_result(b, multiplicities) for b in blocks]
    valid = all(b['valid'] for b in rows)
    cut = max(b['cut'] for b in rows) if valid else None
    bindings = [[b['source'], b['block']] for b in rows if b['cut'] == cut] if valid else None
    return dict(valid=valid, cut=cut, bindings=bindings, blocks=rows)


def paired_result(blocks36, blocks37, multiplicities, replicate_index):
    a = fold_result(blocks36, multiplicities)
    b = fold_result(blocks37, multiplicities)
    support = ('source', 'block', 'rows', 'original_rows_selected', 'groups_selected', 'valid')
    if [tuple(row[k] for k in support) for row in a['blocks']] != [
            tuple(row[k] for k in support) for row in b['blocks']]:
        raise ValueError('Paired source/block support masks differ')
    return dict(replicate_index=int(replicate_index), valid=a['valid'],
                delta=b['cut'] - a['cut'] if a['valid'] else None, V36=a, V37=b)


def distribution(values):
    s = np.asarray(values, dtype=np.float64)
    if s.ndim != 1 or not np.isfinite(s).all():
        raise ValueError('Summary needs finite values; remove invalid attempts explicitly')
    q = np.quantile(s, QUANTILES, method='linear').tolist() if len(s) >= 2 else None
    return dict(count=len(s), minimum=float(s.min()) if len(s) else None,
                maximum=float(s.max()) if len(s) else None, quantiles=q,
                interval_95=[q[0], q[-1]] if q is not None else None,
                width_95=q[-1] - q[0] if q is not None else None,
                distinct_values=len(np.unique(s)))


def binding_frequencies(attempts, version):
    valid = [a[version] for a in attempts if a['valid']]
    keys = sorted({(b['source'], b['block']) for a in attempts for b in a[version]['blocks']})
    counts = {k: 0 for k in keys}; credit = {k: 0.0 for k in keys}
    source_counts = {s: 0 for s, _ in keys}; ties = {}
    for a in valid:
        bindings = [tuple(v) for v in a['bindings']]
        if not bindings or len(bindings) != len(set(bindings)):
            raise ValueError('Invalid exact binding set')
        ties[len(bindings)] = ties.get(len(bindings), 0) + 1
        for k in bindings:
            counts[k] += 1; credit[k] += 1 / len(bindings)
        for s in {k[0] for k in bindings}:
            source_counts[s] += 1
    n = len(valid)
    blocks = [dict(source=s, block=b, any_binding_count=counts[s, b],
                   any_binding_frequency=counts[s, b] / n if n else None,
                   fractional_credit=credit[s, b], fractional_frequency=credit[s, b] / n if n else None)
              for s, b in keys]
    sources = [dict(source=s, any_binding_count=count, any_binding_frequency=count / n if n else None,
                    fractional_frequency=sum(credit[k] for k in keys if k[0] == s) / n if n else None)
               for s, count in source_counts.items()]
    return dict(denominator_valid_attempts=n, tie_counts=ties, blocks=blocks, sources=sources)


def summarize(attempts, original_cuts):
    ids = [a['replicate_index'] for a in attempts]
    if len(ids) != len(set(ids)) or ids != sorted(ids):
        raise ValueError('Attempt IDs must be unique and ordered')
    valid = [a for a in attempts if a['valid']]
    n = len(valid)
    out = dict(attempts=len(attempts), valid=n, invalid=len(attempts) - n,
               valid_fraction=n / len(attempts) if attempts else None,
               support_unstable=n < 4000,
               interval_interpretation='conditional on valid support and empirical source CAL only',
               invalid_block_count_distribution={}, paired_delta=distribution([a['delta'] for a in valid]))
    delta = [a['delta'] for a in valid]
    out['delta_sign_fractions'] = {name: sum(test(x) for x in delta) / n if n else None
                                   for name, test in [('negative', lambda x: x < 0), ('zero', lambda x: x == 0), ('positive', lambda x: x > 0)]}
    for a in attempts:
        k = sum(not b['valid'] for b in a['V36']['blocks'])
        key = str(k); out['invalid_block_count_distribution'][key] = out['invalid_block_count_distribution'].get(key, 0) + 1
    for version in ('V36', 'V37'):
        cuts = [a[version]['cut'] for a in valid]; base = original_cuts[version]
        blocks = []
        for index, first in enumerate(attempts[0][version]['blocks'] if attempts else []):
            rows = [a[version]['blocks'][index] for a in attempts]
            blocks.append(dict(source=first['source'], block=first['block'], attempts=len(rows),
                               valid=sum(b['valid'] for b in rows), invalid=sum(not b['valid'] for b in rows),
                               block_cut=distribution([b['cut'] for b in rows if b['valid']]),
                               support={k: distribution([b[k] for b in rows if b[k] is not None])
                                        for k in ('rows', 'original_rows_selected', 'groups_selected', 'max_group_row_share', 'G_eff')}))
        out[version] = dict(original_cut=base, cut=distribution(cuts), blocks=blocks,
                            cut_vs_original_fractions={name: sum(test(x, base) for x in cuts) / n if n else None
                                for name, test in [('lower', lambda x, y: x < y), ('equal', lambda x, y: x == y), ('higher', lambda x, y: x > y)]},
                            binding=binding_frequencies(attempts, version))
    halves = []
    for lo, hi in ((0, 2499), (2500, 4999)):
        selected = [a for a in attempts if lo <= a['replicate_index'] <= hi]
        halves.append(dict(replicate_range=[lo, hi], attempts=len(selected), valid=sum(a['valid'] for a in selected),
                           **{v: distribution([a[v]['cut'] for a in selected if a['valid']]) for v in ('V36', 'V37')}))
    out['halves'] = halves
    out['half_quantile_difference_second_minus_first'] = {
        v: [b - a for a, b in zip(halves[0][v]['quantiles'], halves[1][v]['quantiles'])]
        if all(h[v]['quantiles'] is not None for h in halves) else None for v in ('V36', 'V37')}
    return out
