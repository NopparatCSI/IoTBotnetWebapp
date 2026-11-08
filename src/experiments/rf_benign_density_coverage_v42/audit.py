"""Independent reconstruction using counters, scalar scans and rational quotas.

Does not import or call the production selector, allocation or geometry helpers.
"""
from collections import Counter
from fractions import Fraction
import math
import numpy as np


def reference_hamilton(total, weights, keys):
    values = [total, *weights, *keys]
    if any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)) for v in values):
        raise ValueError("Integer counts required")
    weights = list(map(int, weights))
    keys = list(map(int, keys))
    total = int(total)
    if total < 0 or len(keys) != len(weights) or len(set(keys)) != len(keys) or any(w < 0 for w in weights) or total > sum(weights):
        raise ValueError("Invalid rational allocation")
    if not total:
        return [0 for _ in weights]
    shares = [Fraction(total * w, sum(weights)) for w in weights]
    assigned = [math.floor(s) for s in shares]
    residual = total - sum(assigned)
    # Choose the maximum fraction repeatedly, independently of the production sort.
    remaining = {i for i, w in enumerate(weights) if w}
    for _ in range(residual):
        chosen = max(remaining, key=lambda i: (shares[i] - math.floor(shares[i]), -keys[i]))
        assigned[chosen] += 1
        remaining.remove(chosen)
    for take, w in zip(assigned, weights):
        if not 0 <= take <= w or abs(take * sum(weights) - total * w) >= sum(weights):
            raise AssertionError("Allocation outside exact quota")
    return assigned


def _distance(a, b):
    # Same frozen floating primitive, but independent scalar decision traversal.
    difference = (a - b)[None, :]
    return float(np.einsum("ij,ij->i", difference, difference)[0])


def reference_geometry(x, groups):
    ids = sorted(set(map(int, groups)))
    first = {g: next(i for i, v in enumerate(groups) if int(v) == g) for g in ids}
    columns = []
    for j in range(30, 115):
        counts = Counter(map(float, x[:, j]))
        ranks = {}
        below = 0
        for value in sorted(counts):
            ranks[value] = float(np.float32(Fraction(2 * below + counts[value], 2 * len(x))))
            below += counts[value]
        columns.append(ranks)
    z = np.array([[column[float(x[first[g], j + 30])] for j, column in enumerate(columns)] for g in ids], np.float64)
    return ids, first, z


def reconstruct(pool, quota):
    if pool.declared_role != "FIT":
        raise ValueError("Audit rejects non-FIT")
    keys = ("group_id", "row_index", "roles", "classes", "devices", "file_id")
    meta = {key: np.asarray(getattr(pool, key)) for key in keys}
    n = len(meta["row_index"])
    if (not n or any(a.shape != (n,) or a.dtype.kind not in "iu" or np.any(a < 0) for a in meta.values())
            or np.any(meta["roles"] != 0) or np.any(meta["classes"] != 0)
            or np.any(meta["devices"] != pool.source_device)
            or len(set(map(int, meta["file_id"]))) != 1
            or len(set(map(int, meta["row_index"]))) != n):
        raise ValueError("Audit metadata invalid")
    raw = np.asarray(pool.x)
    if raw.shape != (n, 115) or raw.dtype.kind not in "fiu" or not np.isfinite(raw).all():
        raise ValueError("Audit features invalid")
    with np.errstate(over="ignore"):
        x = raw.astype(np.float32)
    if not np.isfinite(x).all():
        raise ValueError("Audit float32 overflow")
    order = sorted(range(n), key=lambda i: int(meta["row_index"][i]))
    x = x[order]
    meta = {key: a[order] for key, a in meta.items()}
    groups = meta["group_id"].tolist()
    ids, first, z = reference_geometry(x, groups)
    for i, g in enumerate(groups):
        if not np.array_equal(x[i, 30:], x[first[g], 30:]):
            raise ValueError("Audit group has inconsistent active inputs")
    if isinstance(quota, bool) or not isinstance(quota, (int, np.integer)):
        raise ValueError("Audit quota must be integer")
    k = max(1, quota // 5)
    if not 0 < quota <= n or k > len(ids):
        raise ValueError("Audit capacity invalid")
    chosen = []
    unchosen = set(range(len(ids)))
    distances = {i: math.inf for i in unchosen}
    for step in range(k):
        if not step:
            at = min(unchosen, key=lambda i: (_distance(z[i], np.full(85, .5)), ids[i]))
        else:
            at = max(unchosen, key=lambda i: (distances[i], -ids[i]))
        chosen.append(at)
        unchosen.remove(at)
        for i in unchosen:
            distances[i] = min(distances[i], _distance(z[i], z[at]))
    anchors = sorted(ids[i] for i in chosen)
    row_lists = {g: [int(meta["row_index"][i]) for i, v in enumerate(groups) if v == g] for g in ids}
    owner_map = {}
    for i, g in enumerate(ids):
        owner_map[g] = anchors.index(g) if g in anchors else min(
            range(k), key=lambda c: (_distance(z[i], z[ids.index(anchors[c])]), anchors[c]))
    masses = [sum(len(row_lists[g]) for g in ids if owner_map[g] == c) for c in range(k)]
    extras = reference_hamilton(quota - k, [m - 1 for m in masses], anchors)
    selected = [row_lists[g][0] for g in anchors]
    selected_counts = {g: 0 for g in ids}
    remaining_counts = {g: 0 for g in ids}
    for c, a in enumerate(anchors):
        members = [g for g in ids if owner_map[g] == c]
        available = {g: [r for r in row_lists[g] if not (g == a and r == row_lists[a][0])] for g in members}
        counts = reference_hamilton(extras[c], [len(available[g]) for g in members], members)
        for g, count in zip(members, counts):
            remaining_counts[g] = len(available[g])
            selected_counts[g] = count + int(g == a)
            for j in range(count):
                index = math.floor(Fraction((2 * j + 1) * len(available[g]), 2 * count))
                selected.append(available[g][index])
    return dict(selected_rows=sorted(selected), anchor_rows=[row_lists[g][0] for g in anchors],
                cell_mass=masses, cell_extra=extras, group_remaining=[remaining_counts[g] for g in ids],
                selected_group_counts=[selected_counts[g] for g in ids], group_ids=ids,
                representative_rows=[row_lists[g][0] for g in ids], geometry=z.tolist(),
                farthest_group_ids=[ids[i] for i in chosen], anchor_ids=anchors,
                owner=[owner_map[g] for g in ids], quota=int(quota),
                selector_id="density_coverage_anchors20_hamilton_v1", source_device=int(pool.source_device))


def audit_selection(pool, quota, result):
    expected = reconstruct(pool, quota)
    if set(result) != set(expected):
        raise ValueError("Selection audit field mismatch")
    for key in expected:
        if result[key] != expected[key]:
            raise ValueError("Selection independent audit mismatch: " + key)
    return {"status": "passed", "quota": int(quota), "independent_reconstruction": True}


def reference_diagnostics(z, population, chosen):
    population, chosen = list(map(int, population)), list(map(int, chosen))
    selected = [i for i, count in enumerate(chosen) if count]
    if not selected or sum(population) < 1:
        raise ValueError("Empty audit diagnostic distribution")
    distances = [math.sqrt(min(_distance(a, z[j]) for j in selected) / 85) for a in z]
    ranked = sorted(range(len(z)), key=lambda i: (distances[i], i))
    def quantile(weights):
        mass = 0
        for i in ranked:
            mass += weights[i]
            if mass * 100 >= 95 * sum(weights):
                return distances[i]
        raise AssertionError("Missing quantile")
    return dict(max_radius=max(distances), pattern_mean=sum(distances) / len(distances),
                pattern_q95=quantile([1] * len(z)),
                row_mean=sum(d * w for d, w in zip(distances, population)) / sum(population),
                row_q95=quantile(population),
                group_mass_TV=float(sum(abs(Fraction(a, sum(chosen)) - Fraction(b, sum(population)))
                                        for a, b in zip(chosen, population)) / 2))
