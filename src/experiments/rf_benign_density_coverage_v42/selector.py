"""Pure in-memory selector. No dataset, model, score or filesystem loader."""
from dataclasses import dataclass
from numbers import Integral
import numpy as np


def integer(value, name="integer"):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral):
        raise ValueError(name + " must be an integer")
    return int(value)


@dataclass(frozen=True)
class Config:
    selector_id: str = "density_coverage_anchors20_hamilton_v1"
    coverage_divisor: int = 5
    candidate_count: int = 1

    def __post_init__(self):
        if (self.selector_id != "density_coverage_anchors20_hamilton_v1"
                or integer(self.coverage_divisor) != 5
                or integer(self.candidate_count) != 1):
            raise ValueError("Only the frozen protocol42 candidate is permitted")

    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict) or set(value) - set(cls.__dataclass_fields__):
            raise ValueError("Unknown selector configuration")
        return cls(**value)


@dataclass(frozen=True)
class Pool:
    x: object
    group_id: object
    row_index: object
    roles: object
    classes: object
    devices: object
    file_id: object
    source_device: int
    declared_role: str = "FIT"


def canonical_pool(pool):
    # Reject role and metadata before materializing the numerical feature object.
    if pool.declared_role != "FIT":
        raise ValueError("Selector accepts FIT only")
    arrays = {}
    for key in ("group_id", "row_index", "roles", "classes", "devices", "file_id"):
        a = np.asarray(getattr(pool, key))
        if a.ndim != 1 or a.dtype.kind not in "iu" or not len(a):
            raise ValueError("Nonempty integer metadata required: " + key)
        if np.any(a < 0) or np.any(a > np.iinfo(np.int64).max):
            raise ValueError("Metadata out of int64 range: " + key)
        arrays[key] = a.astype(np.int64, copy=True)
    n = len(arrays["row_index"])
    if any(len(a) != n for a in arrays.values()):
        raise ValueError("Metadata lengths differ")
    source = integer(pool.source_device, "source_device")
    if (np.any(arrays["roles"] != 0) or np.any(arrays["classes"] != 0)
            or np.any(arrays["devices"] != source)
            or len(np.unique(arrays["file_id"])) != 1
            or len(np.unique(arrays["row_index"])) != n):
        raise ValueError("Only unique benign raw FIT rows of one source/file allowed")
    raw = np.asarray(pool.x)
    if raw.shape != (n, 115) or raw.dtype.kind not in "fiu" or not np.isfinite(raw).all():
        raise ValueError("Finite numerical 115-column input required")
    with np.errstate(over="ignore", invalid="ignore"):
        x = raw.astype(np.float32, copy=True)
    if not np.isfinite(x).all():
        raise ValueError("float32 overflow")
    order = np.argsort(arrays["row_index"], kind="stable")
    return x[order], {key: a[order] for key, a in arrays.items()}


def geometry(x, group_ids):
    """V37-compatible row-weighted midranks, float32 then float64."""
    ids, first, inverse = np.unique(group_ids, return_index=True, return_inverse=True)
    active = x[:, 30:115]
    if not np.array_equal(active, active[first][inverse]):
        raise ValueError("One global group contains different active features")
    z = np.empty((len(ids), 85), np.float32)
    for j in range(85):
        basis = np.sort(active[:, j])
        values = active[first, j]
        z[:, j] = (np.searchsorted(basis, values, "left")
                   + np.searchsorted(basis, values, "right")) / (2. * len(x))
    return ids, first, z.astype(np.float64)


def farthest_order(z, count):
    z = np.asarray(z, np.float64)
    count = integer(count)
    if z.ndim != 2 or not len(z) or z.shape[1] != 85 or not np.isfinite(z).all() or not 0 < count <= len(z):
        raise ValueError("Finite85 geometry and feasible anchor count required")
    selected = np.zeros(len(z), bool)
    radius = np.full(len(z), np.inf)
    order = []
    center = z - .5
    at = int(np.argmin(np.einsum("ij,ij->i", center, center)))
    for _ in range(count):
        order.append(at)
        selected[at] = True
        d = z - z[at]
        radius = np.minimum(radius, np.einsum("ij,ij->i", d, d))
        at = int(np.argmax(np.where(selected, -np.inf, radius)))
    return np.array(order, dtype=np.int64)


def owners(z, group_ids, anchor_ids, block_size=256):
    """Only a block x85 difference buffer, independent of total cell count."""
    block_size = integer(block_size)
    if block_size < 1:
        raise ValueError("Positive block size required")
    z = np.asarray(z, np.float64)
    group_ids = np.asarray(group_ids)
    anchor_ids = np.asarray(anchor_ids)
    if (z.shape != (len(group_ids), 85) or not np.isfinite(z).all()
            or not len(anchor_ids) or not np.all(group_ids[:-1] < group_ids[1:])
            or not np.all(anchor_ids[:-1] < anchor_ids[1:])
            or not np.isin(anchor_ids, group_ids).all()):
        raise ValueError("Sorted unique group and anchor IDs required")
    positions = np.searchsorted(group_ids, anchor_ids)
    owner = np.empty(len(z), np.int64)
    for start in range(0, len(z), block_size):
        part = z[start:start + block_size]
        best = np.full(len(part), np.inf)
        result = np.zeros(len(part), np.int64)
        for cell, pos in enumerate(positions):
            delta = part - z[pos]
            distance = np.einsum("ij,ij->i", delta, delta)
            change = distance < best  # Sorted anchor IDs retain lower-ID ties.
            best[change] = distance[change]
            result[change] = cell
        owner[start:start + len(part)] = result
    owner[positions] = np.arange(len(positions))
    return owner


def hamilton(total, weights, keys):
    total = integer(total)
    weights = [integer(w, "weight") for w in weights]
    keys = [integer(k, "key") for k in keys]
    if (total < 0 or any(w < 0 for w in weights) or len(weights) != len(keys)
            or len(set(keys)) != len(keys) or total > sum(weights)):
        raise ValueError("Invalid Hamilton capacities, total or keys")
    if total == 0:
        return [0] * len(weights)
    mass = sum(weights)  # Python integers: products cannot overflow int64.
    out = [total * w // mass for w in weights]
    ranking = sorted((i for i, w in enumerate(weights) if w),
                     key=lambda i: (-(total * weights[i] % mass), keys[i]))
    for i in ranking[:total - sum(out)]:
        out[i] += 1
    if sum(out) != total or any(not 0 <= a <= w for a, w in zip(out, weights)):
        raise ValueError("Hamilton postcondition failed")
    return out


def midpoint_indices(capacity, count):
    capacity, count = integer(capacity), integer(count)
    if capacity < 0 or not 0 <= count <= capacity:
        raise ValueError("Invalid midpoint sample size")
    return [((2 * j + 1) * capacity) // (2 * count) for j in range(count)]


def allocate_rows(group_ids, rows_by_group, owner, anchor_ids, quota):
    """Allocation engine also accepts explicit anchors for small test fixtures."""
    quota = integer(quota)
    gids = [integer(g) for g in group_ids]
    anchors = [integer(g) for g in anchor_ids]
    if (not anchors or anchors != sorted(set(anchors)) or gids != sorted(set(gids))
            or len(rows_by_group) != len(gids) or len(owner) != len(gids)
            or any(a not in gids for a in anchors)):
        raise ValueError("Invalid allocation geometry")
    rows = [[integer(r) for r in values] for values in rows_by_group]
    flat = [r for values in rows for r in values]
    if (any(not v or v != sorted(set(v)) for v in rows) or len(set(flat)) != len(flat)
            or not len(anchors) <= quota <= len(flat)):
        raise ValueError("Invalid row capacity or identities")
    owner = [integer(o) for o in owner]
    if any(not 0 <= o < len(anchors) for o in owner):
        raise ValueError("Invalid cell owner")
    anchor_rows = [rows[gids.index(g)][0] for g in anchors]
    for cell, g in enumerate(anchors):
        if owner[gids.index(g)] != cell:
            raise ValueError("Anchors must own their cells")
    masses = [sum(len(rows[i]) for i in range(len(gids)) if owner[i] == c)
              for c in range(len(anchors))]
    extra = hamilton(quota - len(anchors), [m - 1 for m in masses], anchors)
    selected = list(anchor_rows)
    group_counts = [0] * len(gids)
    group_remaining = [0] * len(gids)
    for cell, anchor in enumerate(anchors):
        indices = [i for i in range(len(gids)) if owner[i] == cell]
        available = [rows[i][1:] if gids[i] == anchor else rows[i] for i in indices]
        counts = hamilton(extra[cell], [len(v) for v in available], [gids[i] for i in indices])
        for i, values, take in zip(indices, available, counts):
            group_remaining[i] = len(values)
            group_counts[i] = take + int(gids[i] == anchor)
            selected.extend(values[j] for j in midpoint_indices(len(values), take))
    if len(selected) != quota or len(set(selected)) != quota:
        raise ValueError("Selection is not exact and unique")
    return dict(selected_rows=sorted(selected), anchor_rows=anchor_rows, cell_mass=masses,
                cell_extra=extra, group_remaining=group_remaining, selected_group_counts=group_counts)


def select(pool, quota, config=None):
    config = Config() if config is None else config
    if not isinstance(config, Config):
        raise ValueError("Validated Config required")
    quota = integer(quota)
    if quota < 1:
        raise ValueError("Positive quota required")
    x, meta = canonical_pool(pool)
    gids, first, z = geometry(x, meta["group_id"])
    k = max(1, quota // config.coverage_divisor)
    if len(x) < quota or len(gids) < k:
        raise ValueError("Insufficient FIT capacity; no fallback")
    order = farthest_order(z, k)
    anchor_ids = np.sort(gids[order])
    owner = owners(z, gids, anchor_ids)
    rows = [meta["row_index"][meta["group_id"] == gid].tolist() for gid in gids]
    out = allocate_rows(gids, rows, owner, anchor_ids, quota)
    out.update(group_ids=gids.tolist(), representative_rows=meta["row_index"][first].tolist(),
               geometry=z.tolist(), farthest_group_ids=gids[order].tolist(),
               anchor_ids=anchor_ids.tolist(), owner=owner.tolist(), quota=quota,
               selector_id=config.selector_id, source_device=int(pool.source_device))
    return out
