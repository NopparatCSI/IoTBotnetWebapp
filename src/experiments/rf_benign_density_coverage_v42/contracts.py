"""Slot, scoring and evaluation invariants, exercised only on synthetic inputs in P1."""
from collections import Counter
import numpy as np
from .selector import integer

META = ("classes", "devices", "file_id", "row_index", "group_id", "blocks")
COMPARISONS = {"primary", "anchor", "practical"}


def replace_benign_slots(frame, replacements):
    if set(frame) != set(META) or not all(isinstance(a, np.ndarray) for a in frame.values()):
        raise ValueError("Canonical metadata columns required")
    n = len(frame["classes"])
    if any(a.shape != (n,) or a.dtype.kind not in "iu" for a in frame.values()):
        raise ValueError("Invalid frame")
    result = {key: value.copy() for key, value in frame.items()}
    expected_sources = set(map(int, frame["devices"][frame["classes"] == 0]))
    if set(replacements) != expected_sources:
        raise ValueError("Every benign source must have exact replacements")
    for device, replacement in replacements.items():
        if set(replacement) != set(META):
            raise ValueError("Missing replacement metadata")
        at = np.flatnonzero((frame["classes"] == 0) & (frame["devices"] == device))
        if any(np.asarray(v).shape != (len(at),) for v in replacement.values()):
            raise ValueError("Source quota changed")
        if np.any(replacement["classes"] != 0) or np.any(replacement["devices"] != device):
            raise ValueError("Wrong replacement class/device")
        order = np.argsort(replacement["row_index"], kind="stable")
        for key in META:
            a = np.asarray(replacement[key])
            if a.dtype.kind not in "iu" or np.any(a < 0) or np.any(a > np.iinfo(frame[key].dtype).max):
                raise ValueError("Replacement cannot be represented without overflow")
            result[key][at] = a[order]
    identities = list(zip(result["file_id"].tolist(), result["row_index"].tolist()))
    if len(set(identities)) != n:
        raise ValueError("Repeated raw identity after slot replacement")
    attacks = frame["classes"] != 0
    for key in META:
        if not np.array_equal(result[key][attacks], frame[key][attacks]):
            raise ValueError("Attack slot changed")
    if not np.array_equal(result["classes"], frame["classes"]):
        raise ValueError("Target vector changed")
    return result


def validate_roles(fit_groups, cal_groups, eval_groups, global_roles):
    sets = [set(map(int, g)) for g in (fit_groups, cal_groups, eval_groups)]
    if any(sets[i] & sets[j] for i in range(3) for j in range(i + 1, 3)):
        raise ValueError("Cross-role group overlap")
    for role, groups in enumerate(sets):
        if any(global_roles.get(g) != role for g in groups):
            raise ValueError("Global role mismatch")


def validate_fold(fold):
    held = set(fold["evaluation_devices"])
    fit, cal = set(fold["fit_devices"]), set(fold["calibration_devices"])
    if not held or held & (fit | cal) or fit != cal or len(fit) != 4:
        raise ValueError("Frozen four-source/no-target-CAL fold required")


def score_probabilities(probabilities, classes, cutoff):
    p = np.asarray(probabilities, np.float64)
    classes = np.asarray(classes)
    if (classes.shape != (11,) or classes.dtype.kind not in "iu" or set(classes.tolist()) != set(range(11))
            or p.ndim != 2 or p.shape[1] != 11 or not np.isfinite(p).all()
            or np.any(p < 0) or np.any(p > 1)
            or not np.allclose(p.sum(axis=1), 1, atol=1e-12, rtol=0)
            or not np.isfinite(cutoff) or not 0 <= cutoff <= np.nextafter(1., np.inf)):
        raise ValueError("Invalid canonical probability contract")
    p = p[:, np.argsort(classes)]
    score = 1. - p[:, 0]
    closed = np.argmax(p, axis=1)
    candidate = 1 + np.argmax(p[:, 1:], axis=1)
    alert = score >= float(cutoff)
    return dict(score=score, closed=closed, candidate=candidate, alert=alert,
                gated=np.where(alert, candidate, 0))


def calibrate(scores, blocks, *, role="CAL"):
    if role != "CAL":
        raise ValueError("Only source CAL may select thresholds")
    scores = np.asarray(scores, np.float64)
    blocks = np.asarray(blocks)
    if (scores.ndim != 1 or blocks.shape != scores.shape or blocks.dtype.kind not in "iu"
            or set(blocks.tolist()) != set(range(20)) or not np.isfinite(scores).all()
            or np.any(scores < 0) or np.any(scores > 1)):
        raise ValueError("Twenty finite source CAL blocks required")
    records = []
    for block in range(20):
        values = np.sort(scores[blocks == block])
        if len(values) < 1000:
            raise ValueError("CAL support below1000")
        budget = len(values) // 100
        cut = float(np.nextafter(values[len(values) - budget - 1], np.inf))
        records.append(dict(block=block, rows=len(values), budget=budget, cutoff=cut,
                            FP=int(np.sum(values >= cut))))
    return max(r["cutoff"] for r in records), records


def lost_alerts_pass(before, after, support):
    before, after, support = [integer(v) for v in (before, after, support)]
    if support <= 0 or not 0 <= before <= support or not 0 <= after <= support:
        raise ValueError("Invalid paired support/alert counts")
    return before - after <= support // 100


def require_comparisons(comparisons):
    if set(comparisons) != COMPARISONS:
        raise ValueError("All three declared controls required")
    for pair in comparisons.values():
        if (set(pair) != {"before", "after", "before_cohort", "after_cohort"}
                or pair["before_cohort"] != pair["after_cohort"]
                or not isinstance(pair["before_cohort"], str) or not pair["before_cohort"]):
            raise ValueError("Paired cohort identity required")
        before, after = pair["before"], pair["after"]
        required = {"devices", "macro_recall"}
        if set(before) != required or set(after) != required or set(before["devices"]) != set(after["devices"]):
            raise ValueError("Matched device metrics required")
        if not before["devices"]:
            raise ValueError("Empty comparison")
        all_ok = True
        before_fpr, after_fpr = [], []
        targets = {c: 0 for c in (4, 5, 7, 10)}
        rates = {"before": {}, "after": {}}
        for dev in before["devices"]:
            b, a = before["devices"][dev], after["devices"][dev]
            for item in (b, a):
                if set(item) != {"normal_rows", "FP", "block_FPR", "closed_F1", "classes"}:
                    raise ValueError("Missing device metric")
                if integer(item["normal_rows"]) <= 0 or not 0 <= integer(item["FP"]) <= item["normal_rows"]:
                    raise ValueError("Invalid benign counts")
                if (len(item["block_FPR"]) != 5 or not np.isfinite(item["block_FPR"]).all()
                        or any(not 0 <= rate <= 1 for rate in item["block_FPR"])):
                    raise ValueError("Five block rates required")
                if not np.isfinite(item["closed_F1"]) or not 0 <= item["closed_F1"] <= 1:
                    raise ValueError("Invalid F1")
            if (b["normal_rows"] != a["normal_rows"]
                    or set(b["classes"]) != set(range(1, 11)) or set(a["classes"]) != set(range(1, 11))):
                raise ValueError("Paired support changed")
            bf, af = b["FP"] / b["normal_rows"], a["FP"] / a["normal_rows"]
            before_fpr.append(bf)
            after_fpr.append(af)
            all_ok &= af <= .012 and max(a["block_FPR"]) <= .02
            all_ok &= b["closed_F1"] - a["closed_F1"] <= .01 + 1e-12
            for cls in b["classes"]:
                bs, ba = b["classes"][cls]
                ns, na = a["classes"][cls]
                if bs != ns:
                    raise ValueError("Paired class support changed")
                bs, ba, ns, na = [integer(v) for v in (bs, ba, ns, na)]
                if bs < 0 or not 0 <= ba <= bs or not 0 <= na <= ns:
                    raise ValueError("Invalid class support or alert count")
                if bs:
                    all_ok &= lost_alerts_pass(ba, na, bs)
                    rates["before"].setdefault(cls, []).append(ba / bs)
                    rates["after"].setdefault(cls, []).append(na / ns)
                    if cls in targets and ns >= 20:
                        targets[cls] += 1
        for item in (before, after):
            if not np.isfinite(item["macro_recall"]) or not 0 <= item["macro_recall"] <= 1:
                raise ValueError("Invalid macro recall")
        for arm, item in (("before", before), ("after", after)):
            if not rates[arm]:
                raise ValueError("Missing attack support")
            calculated = float(np.mean([np.mean(values) for values in rates[arm].values()]))
            all_ok &= abs(calculated - item["macro_recall"]) <= 1e-12
        all_ok &= before["macro_recall"] - after["macro_recall"] <= .001 + 1e-12
        all_ok &= after["macro_recall"] > 0 and min(targets.values()) >= 2
        all_ok &= float(np.mean(after_fpr)) < float(np.mean(before_fpr)) - 1e-12
        if not all_ok:
            return False
    return True


def interval(values):
    values = np.asarray(values, np.float64)
    finite = values[np.isfinite(values)]
    limits = np.quantile(finite, [.025, .975]).tolist() if len(finite) else [None, None]
    return dict(lower=limits[0], upper=limits[1], valid=len(finite), invalid=len(values) - len(finite))


def paired_bootstrap(groups, classes, devices, alerts, replicates=2000):
    """Fixed-decision class-stratified global-group bootstrap, not calibration."""
    groups, classes, devices = map(np.asarray, (groups, classes, devices))
    alerts = np.asarray(alerts)
    n = len(groups)
    if (any(a.shape != (n,) or a.dtype.kind not in "iu" for a in (groups, classes, devices))
            or alerts.shape != (2, n) or not np.isin(alerts, [0, 1]).all()
            or integer(replicates) <= 0):
        raise ValueError("Invalid paired bootstrap inputs")
    labels = {}
    for g, c in zip(groups, classes):
        if int(g) in labels and labels[int(g)] != int(c):
            raise ValueError("A global group has conflicting classes")
        labels[int(g)] = int(c)
    out = {}
    for cls in (0, 4, 5, 7, 10):
        mask = classes == cls
        ids = np.unique(groups[mask])
        if not len(ids):
            continue
        devs = np.unique(devices[mask])
        den = np.zeros((len(devs), len(ids)), np.int64)
        num = np.zeros((2, len(devs), len(ids)), np.int64)
        for j, dev in enumerate(devs):
            at = np.flatnonzero(mask & (devices == dev))
            positions = np.searchsorted(ids, groups[at])
            np.add.at(den[j], positions, 1)
            for arm in range(2):
                np.add.at(num[arm, j], positions, alerts[arm, at])
        if np.any((num != 0) & (num != den[None])):
            raise ValueError("Identical group must have identical decisions per device")
        rng = np.random.default_rng([44, 24, 2400, cls])
        multiplicity = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=replicates)
        draws = {}
        for weighting in ("row_weighted", "pattern_weighted"):
            denominator = den if weighting == "row_weighted" else (den > 0).astype(int)
            numerator = num if weighting == "row_weighted" else (num > 0).astype(int)
            totals = multiplicity @ denominator.T
            counts = (multiplicity @ numerator.reshape(2 * len(devs), len(ids)).T).reshape(-1, 2, len(devs))
            rates = np.divide(counts, totals[:, None], out=np.full(counts.shape, np.nan), where=totals[:, None] > 0)
            delta = rates[:, 1] - rates[:, 0]
            # At least one present device exists for every sampled group.
            values = np.c_[np.nanmean(delta, axis=1), delta]
            draws[weighting] = values
        out[cls] = dict(group_ids=ids, devices=devs, multiplicities=multiplicity, draws=draws,
                        intervals={w: [interval(v[:, j]) for j in range(v.shape[1])] for w, v in draws.items()})
    return out


def diagnostics(z, population, selected):
    z = np.asarray(z, np.float64)
    population, selected = np.asarray(population), np.asarray(selected)
    if (z.shape != (len(population), 85) or selected.shape != population.shape
            or population.dtype.kind not in "iu" or selected.dtype.kind not in "iu"
            or np.any(population <= 0) or np.any(selected < 0) or np.any(selected > population)
            or not np.isfinite(z).all() or not np.any(selected)):
        raise ValueError("Valid aligned diagnostic masses required")
    squared = np.full(len(z), np.inf)
    for point in z[selected > 0]:
        d = z - point
        squared = np.minimum(squared, np.einsum("ij,ij->i", d, d))
    distance = np.sqrt(squared / 85)
    order = np.argsort(distance, kind="stable")
    def q95(weights):
        mass = 0
        total = sum(map(int, weights))
        for i in order:
            mass += int(weights[i])
            if mass * 100 >= 95 * total:
                return float(distance[i])
        raise ValueError("Missing quantile")
    return dict(max_radius=float(distance.max()), pattern_mean=float(distance.mean()),
                pattern_q95=q95(np.ones(len(z), int)),
                row_mean=float(np.average(distance, weights=population)), row_q95=q95(population),
                group_mass_TV=float(.5 * np.abs(selected / selected.sum() - population / population.sum()).sum()))
