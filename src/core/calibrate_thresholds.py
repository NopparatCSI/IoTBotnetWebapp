"""Exact grid counts under >=, including direct OR/AND FPR constraints."""
import numpy as np


def threshold_json(value):
    return float(value) if np.isfinite(value) else ("inf" if value > 0 else "-inf")


def axes(rf, ae, classes):
    benign = np.asarray(classes) == 0
    if not benign.any() or not (~benign).any():
        raise ValueError("Calibration needs benign and attack rows")
    if not np.isfinite(rf).all() or not np.isfinite(ae).all():
        raise ValueError("Scores must be finite")
    return (np.r_[np.arange(101, dtype=float) / 100, np.inf],
            np.unique(np.r_[0., np.quantile(ae[benign], np.arange(900, 1001) / 1000), np.inf]))


def surfaces(rf, ae, classes, rf_axis, ae_axis):
    classes = np.asarray(classes)
    rf_rank = np.searchsorted(rf_axis, rf, side="right")
    ae_rank = np.searchsorted(ae_axis, ae, side="right")
    support, and_counts, or_counts, rf_counts, ae_counts = [], [], [], [], []
    for cls in range(11):
        mask = classes == cls
        support.append(int(mask.sum()))
        hist = np.bincount(rf_rank[mask] * (len(ae_axis) + 1) + ae_rank[mask],
                           minlength=(len(rf_axis) + 1) * (len(ae_axis) + 1)).reshape(len(rf_axis) + 1, len(ae_axis) + 1)
        both = hist[::-1, ::-1].cumsum(0).cumsum(1)[::-1, ::-1][1:, 1:]
        r = hist.sum(1)[::-1].cumsum()[::-1][1:]
        a = hist.sum(0)[::-1].cumsum()[::-1][1:]
        and_counts.append(both)
        or_counts.append(r[:, None] + a[None, :] - both)
        rf_counts.append(r)
        ae_counts.append(a)
    return dict(support=np.asarray(support), AND=np.asarray(and_counts), OR=np.asarray(or_counts),
                RF=np.asarray(rf_counts), AE=np.asarray(ae_counts))


def objective(counts, support):
    present = np.flatnonzero(support[1:]) + 1
    if not len(present) or support[0] == 0:
        raise ValueError("Missing benign/attack calibration support")
    shape = (len(present),) + (1,) * (counts.ndim - 1)
    recall = np.mean(counts[present] / support[present].reshape(shape), axis=0)
    fpr = counts[0] / support[0]
    return recall, fpr


def select_single(scores, classes, kind, budget=.01):
    scores, classes = np.asarray(scores), np.asarray(classes)
    if kind == "RF":
        grid = np.r_[np.arange(101) / 100, np.inf]
    else:
        grid = np.unique(np.r_[0., np.quantile(scores[classes == 0], np.arange(900, 1001) / 1000), np.inf])
    support = np.bincount(classes, minlength=11)
    counts = np.zeros((11, len(grid)), dtype=np.int64)
    for cls in range(11):
        values = np.sort(scores[classes == cls])
        counts[cls] = len(values) - np.searchsorted(values, grid, side="left")
    recall, fpr = objective(counts, support)
    indices = np.flatnonzero(fpr <= budget)
    index = min(indices, key=lambda i: (-recall[i], fpr[i], -grid[i]))
    return dict(threshold=threshold_json(grid[index]), macro_attack_recall=float(recall[index]),
                fpr=float(fpr[index]), useful=bool(recall[index] > 0)), [
        dict(method=kind, threshold=threshold_json(t), macro_attack_recall=float(r), fpr=float(f))
        for t, r, f in zip(grid, recall, fpr)]


def calibrate(rf, ae, classes, budgets=(.001, .005, .01)):
    rf_axis, ae_axis = axes(rf, ae, classes)
    table = surfaces(rf, ae, classes, rf_axis, ae_axis)
    support = table["support"]
    objectives = {method: objective(table[method], support) for method in ("RF", "AE", "OR", "AND")}
    searches = []
    for method, grid in (("RF", rf_axis), ("AE", ae_axis)):
        recall, fpr = objectives[method]
        for i, t in enumerate(grid):
            searches.append(dict(method=method, rf_threshold=threshold_json(t) if method == "RF" else "",
                                 ae_threshold=threshold_json(t) if method == "AE" else "",
                                 macro_attack_recall=float(recall[i]), fpr=float(fpr[i]), other_macro_recall=""))
    for method, other in (("OR", "AND"), ("AND", "OR")):
        recall, fpr = objectives[method]
        for i, r in enumerate(rf_axis):
            for j, a in enumerate(ae_axis):
                searches.append(dict(method=method, rf_threshold=threshold_json(r), ae_threshold=threshold_json(a),
                                     macro_attack_recall=float(recall[i, j]), fpr=float(fpr[i, j]),
                                     other_macro_recall=float(objectives[other][0][i, j])))
    selected = {}
    for budget in budgets:
        result = {}
        for method, grid, key in (("RF", rf_axis, "E1"), ("AE", ae_axis, "E2")):
            recall, fpr = objectives[method]
            ids = np.flatnonzero(fpr <= budget)
            i = min(ids, key=lambda i: (-recall[i], fpr[i], -grid[i]))
            result[key] = dict(method=method, rf_threshold=threshold_json(grid[i]) if method == "RF" else None,
                               ae_threshold=threshold_json(grid[i]) if method == "AE" else None,
                               macro_attack_recall=float(recall[i]), fpr=float(fpr[i]), useful=bool(recall[i] > 0))
        for method, other, key in (("OR", "AND", "E3"), ("AND", "OR", "E5")):
            recall, fpr = objectives[method]
            valid = np.argwhere(fpr <= budget)
            i, j = min(valid, key=lambda ij: (-recall[tuple(ij)], fpr[tuple(ij)],
                                             -objectives[other][0][tuple(ij)],
                                             -rf_axis[ij[0]], -ae_axis[ij[1]]))
            result[key] = dict(method=method, rf_threshold=threshold_json(rf_axis[i]), ae_threshold=threshold_json(ae_axis[j]),
                               macro_attack_recall=float(recall[i, j]), fpr=float(fpr[i, j]), useful=bool(recall[i, j] > 0))
            if method == "OR":
                result["E4"] = dict(method="AND_at_OR_thresholds", rf_threshold=threshold_json(rf_axis[i]),
                                    ae_threshold=threshold_json(ae_axis[j]),
                                    macro_attack_recall=float(objectives["AND"][0][i, j]),
                                    fpr=float(objectives["AND"][1][i, j]),
                                    useful=bool(objectives["AND"][0][i, j] > 0))
        selected[str(budget)] = result
    return dict(version="ML1-thresholds-v2", comparator=">=", budgets=selected,
                calibration_support=support.tolist(),
                objective="mean recall over attack classes present; constrain each method's own FPR",
                boundary_representation="inf string means never alert for finite scores"), searches
