"""Independent P2 audit: full anchor-distance table and recomputed greedy checks.

Reuses frozen P1 audit's rational Hamilton and Counter midrank reference only;
never imports production selector helpers. Memory O(groups * anchors), not O(G²).
"""
from fractions import Fraction
import math
import numpy as np
from src.experiments.rf_benign_density_coverage_v42.audit import reference_geometry, reference_hamilton
from scipy.spatial.distance import cdist


def audit_selection(pool, quota, result):
    if pool.declared_role != "FIT" or np.any(pool.roles != 0) or np.any(pool.classes != 0):
        raise ValueError("Audit only benign FIT")
    order = np.argsort(pool.row_index, kind="stable")
    x = np.asarray(pool.x, np.float32)[order]
    raw = np.asarray(pool.row_index)[order]
    groups = np.asarray(pool.group_id)[order]
    if len(set(raw.tolist())) != len(raw) or np.any(pool.devices != pool.source_device) or len(set(pool.file_id.tolist())) != 1:
        raise ValueError("Audit raw/source identities invalid")
    ids, first, z = reference_geometry(x, groups)
    id_pos = {g: i for i, g in enumerate(ids)}
    k = max(1, quota // 5)
    proposed = result["farthest_group_ids"]
    if len(proposed) != k or len(set(proposed)) != k or any(g not in id_pos for g in proposed):
        raise ValueError("Invalid proposed anchor path")
    table = np.empty((len(ids), k), np.float64)
    for j, g in enumerate(proposed):
        delta = z - z[id_pos[g]]
        table[:, j] = np.einsum("ij,ij->i", delta, delta)
    remaining = np.ones(len(ids), bool)
    center = z - .5
    for j, g in enumerate(proposed):
        if j == 0:
            at = int(np.argmin(np.einsum("ij,ij->i", center, center)))
        else:
            # Recompute from all previously proposed anchors, not running minima.
            radius = np.min(table[:, :j], axis=1)
            at = int(np.argmax(np.where(remaining, radius, -np.inf)))
        if ids[at] != g:
            raise ValueError("Greedy anchor step mismatch")
        remaining[at] = False
    anchors = sorted(proposed)
    anchor_columns = [proposed.index(g) for g in anchors]
    owner = np.argmin(table[:, anchor_columns], axis=1)
    for c, g in enumerate(anchors):
        owner[id_pos[g]] = c
    row_lists = {g: raw[groups == g].tolist() for g in ids}
    representatives = {g: row_lists[g][0] for g in ids}
    for i, g in enumerate(ids):
        if not np.all(x[groups == g, 30:] == x[first[g], 30:]):
            raise ValueError("Audit global group features inconsistent")
    mass = [sum(len(row_lists[g]) for i, g in enumerate(ids) if owner[i] == c) for c in range(k)]
    extra = reference_hamilton(quota - k, [v - 1 for v in mass], anchors)
    selected = [representatives[g] for g in anchors]
    picked, available_counts = {}, {}
    for c, anchor in enumerate(anchors):
        members = [g for i, g in enumerate(ids) if owner[i] == c]
        available = {g: row_lists[g][1:] if g == anchor else row_lists[g] for g in members}
        counts = reference_hamilton(extra[c], [len(available[g]) for g in members], members)
        for g, count in zip(members, counts):
            available_counts[g] = len(available[g])
            picked[g] = count + int(g == anchor)
            selected.extend(available[g][math.floor(Fraction((2*j+1)*len(available[g]), 2*count))]
                            for j in range(count))
    expected = dict(selected_rows=sorted(selected), anchor_rows=[representatives[g] for g in anchors],
                    cell_mass=mass, cell_extra=extra, group_remaining=[available_counts[g] for g in ids],
                    selected_group_counts=[picked[g] for g in ids], group_ids=ids,
                    representative_rows=[representatives[g] for g in ids], geometry=z.tolist(),
                    farthest_group_ids=proposed, anchor_ids=anchors, owner=owner.tolist(), quota=quota,
                    selector_id="density_coverage_anchors20_hamilton_v1", source_device=int(pool.source_device))
    if set(result) != set(expected):
        raise ValueError("Audit field set differs")
    for key in expected:
        if expected[key] != result[key]:
            raise ValueError("P2 independent audit mismatch: " + key)
    return dict(status="passed", rows=quota, groups=len(ids), greedy_steps_verified=k,
                all_result_fields_verified=True, production_selector_called=False)


def audit_diagnostics(z, population, selected, actual):
    reference = z[np.asarray(selected) > 0]
    distance = np.empty(len(z))
    for start in range(0, len(z), 128):
        distance[start:start+128] = cdist(z[start:start+128], reference).min(axis=1) / math.sqrt(85)
    order = sorted(range(len(z)), key=lambda i: (float(distance[i]), i))
    def quantile(weights):
        mass = 0
        total_mass = sum(map(int, weights))
        for i in order:
            mass += int(weights[i])
            if mass * 100 >= 95 * total_mass:
                return float(distance[i])
        raise ValueError("No independent quantile")
    total, chosen = sum(map(int, population)), sum(map(int, selected))
    expected = dict(max_radius=float(distance.max()), pattern_mean=float(distance.mean()),
                    pattern_q95=quantile(np.ones(len(z), int)),
                    row_mean=math.fsum(float(d)*int(w) for d,w in zip(distance,population))/total,
                    row_q95=quantile(population),
                    group_mass_TV=float(sum(abs(Fraction(int(a),chosen)-Fraction(int(b),total))
                                            for a,b in zip(selected,population))/2))
    if set(expected) != set(actual) or any(abs(expected[k]-actual[k]) > 1e-12 for k in expected):
        raise ValueError("Independent FIT geometry/mass diagnostics disagree")
    return dict(status="passed", tolerance=1e-12, independent_distance_kernel="scipy_cdist")
