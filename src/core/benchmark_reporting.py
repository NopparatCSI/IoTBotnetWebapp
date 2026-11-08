"""Full-row metrics, overlap diagnostics and seed/device summaries."""
from pathlib import Path

import numpy as np

from .common import CLASSES, read_json, write_csv, write_json
from .decision_policy import decide
from .evaluate import binary_metrics, evaluate, predictions
from .overlap import overlap_counts


def report_role(output, role, cache, rf_score, ae_error, state, config):
    output = Path(output)
    metrics = {budget: evaluate(rf_score, ae_error, cache["classes"], points)
               for budget, points in state["thresholds"]["budgets"].items()}
    write_json(output / f"{role}_metrics.json", metrics)
    flat, per_class, alerts, comparisons, overlap_rows, subgroups = [], [], [], [], [], []
    overlap_masks = {}
    point_predictions = {(budget, method): predictions(rf_score, ae_error, point)
                         for budget, points in state["thresholds"]["budgets"].items() for method, point in points.items()}
    for precision, key in (("float64", "hash64"), ("float32_before_AE_transform", "hash32")):
        refs = {name: state["train"][name][key] for name in ("rf_train", "ae_fit", "ae_stop")}
        refs["union_train_uses"] = np.concatenate(list(refs.values()))
        if role in ("validation_threshold", "test"):
            refs["validation_model_used_for_selection"] = state["validation_model"][key]
        if role == "test":
            refs["validation_threshold_used_for_calibration"] = state["validation_threshold"][key]
        refs["all_prior_development_exposure"] = np.concatenate([
            refs["union_train_uses"], *[state[r][key] for r in
                (("validation_model",) if role == "validation_threshold" else
                 ("validation_model", "validation_threshold") if role == "test" else ())]])
        for name, reference in refs.items():
            mask, records = overlap_counts(cache[key], cache["classes"], reference, CLASSES)
            mask_name = f"{precision}_{name}"
            overlap_masks[mask_name] = mask
            overlap_rows.extend(dict(role=role, precision=precision, reference=name, **r) for r in records)
            for group, subset in (("matching", mask), ("nonmatching", ~mask)):
                classes = cache["classes"][subset]
                support = np.bincount(classes, minlength=len(CLASSES))
                for (budget, method), pred in point_predictions.items():
                    positive = np.bincount(classes, weights=pred[subset], minlength=len(CLASSES)).astype(np.int64)
                    for cls in (None, *range(len(CLASSES))):
                        if cls is None:
                            counts = dict(TP=int(positive[1:].sum()), FP=int(positive[0]),
                                          TN=int(support[0]-positive[0]), FN=int((support[1:]-positive[1:]).sum()))
                        elif cls == 0:
                            counts = dict(TP=0, FN=0, FP=int(positive[0]), TN=int(support[0]-positive[0]))
                        else:
                            counts = dict(TP=int(positive[cls]), FN=int(support[cls]-positive[cls]), FP=0, TN=0)
                        subgroups.append(dict(role=role, feature_precision=precision, reference=name, group=group,
                            class_id="all" if cls is None else CLASSES[cls], budget=budget, method=method,
                            **metrics_from_counts(counts)))
    all_predictions = {}
    for budget, points in state["thresholds"]["budgets"].items():
        for method, point in points.items():
            value = metrics[budget][method]
            flat.append(dict(role=role, budget=budget, method=method,
                             **{k: v for k, v in value.items() if k != "per_class"}))
            for cls, record in value["per_class"].items():
                per_class.append(dict(role=role, budget=budget, method=method, class_id=CLASSES[int(cls)], **record))
            all_predictions[f"decision_{budget}_{method}"] = point_predictions[(budget, method)]
        point = points["E3"]
        codes, _ = decide(rf_score, ae_error, float(point["rf_threshold"]), float(point["ae_threshold"]))
        all_predictions[f"alert_group_{budget}"] = codes
        for code in ("BOTH_ALERT", "RF_ONLY", "AE_ONLY", "NO_ALERT"):
            group = codes == code
            alerts.append(dict(role=role, budget=budget, decision_code=code,
                               **binary_metrics(cache["classes"] != 0, group)))
        rf_only = all_predictions[f"decision_{budget}_E1"]
        joint = all_predictions[f"decision_{budget}_E3"]
        labels = cache["classes"] != 0
        rf_at_pair = rf_score >= float(point["rf_threshold"])
        ae_at_pair = ae_error >= float(point["ae_threshold"])
        comparisons.append(dict(role=role, budget=budget,
            ae_rescue_at_OR_pair=int(np.sum(labels & ~rf_at_pair & ae_at_pair)),
            extra_benign_FP_at_OR_pair=int(np.sum(~labels & ~rf_at_pair & ae_at_pair)),
            OR_gain_over_independently_tuned_RF=int(np.sum(labels & joint)) - int(np.sum(labels & rf_only)),
            OR_extra_FP_over_independently_tuned_RF=int(np.sum(~labels & joint)) - int(np.sum(~labels & rf_only))))
    write_csv(output / f"{role}_confusion_matrices.csv", flat)
    write_csv(output / f"{role}_per_attack_metrics.csv", per_class)
    write_csv(output / f"{role}_alert_groups.csv", alerts)
    write_csv(output / f"{role}_policy_comparison.csv", comparisons)
    write_csv(output / f"{role}_overlap.csv", overlap_rows)
    write_csv(output / f"{role}_subgroup_metrics.csv", subgroups)
    folder = output / "predictions" / role
    folder.mkdir(parents=True)
    partitions = []
    for at in range(0, len(rf_score), config["chunk_rows"]):
        end = min(at + config["chunk_rows"], len(rf_score))
        name = f"part_{len(partitions):05d}.npz"
        np.savez_compressed(folder / name,
                            **{k: cache[k][at:end] for k in ("file_id", "row_index", "classes", "devices")},
                            rf_score=rf_score[at:end], ae_error=ae_error[at:end],
                            **{k: v[at:end] for k, v in all_predictions.items()},
                            **{f"overlap_{k}": v[at:end] for k, v in overlap_masks.items()})
        partitions.append(dict(file=name, rows=end - at))
    write_json(folder / "index.json", dict(partitions=partitions, rows=len(rf_score),
               csv_line_offset=2, source_inventory="../../source_inventory.csv"))
    return metrics, comparisons


def aggregate_runs(runs, output, seeds):
    """Require every fold/seed; never select a best seed or omit failed jobs."""
    expected = {(f"fold_{fold:02d}", seed) for fold in range(1, 10) for seed in seeds}
    identities = [(r["fold_id"], r["seed"]) for r in runs]
    if len(set(identities)) != len(identities) or set(identities) != expected:
        raise ValueError("Summary requires all 27 unique fold/seed jobs")
    devices = {r["test_device"] for r in runs}
    if len(devices) != 9 or any(sum(r["test_device"] == d for r in runs) != len(seeds) for d in devices):
        raise ValueError("Summary requires nine devices with all seeds")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for run in runs:
        for budget, methods in run["metrics"].items():
            for method, value in methods.items():
                if method == "continuous":
                    continue
                rows.append(dict(fold_id=run["fold_id"], seed=run["seed"], device=run["test_device"],
                                 budget=budget, method=method,
                                 **{k: v for k, v in value.items() if k != "per_class"}))
    write_csv(output / "metrics_by_device_seed.csv", rows)
    columns = ["recall", "macro_attack_recall", "fpr", "precision", "f1", "mcc", "balanced_accuracy"]

    def stats(values):
        usable = [v for v in values if v is not None]
        return dict(mean=float(np.mean(usable)) if usable else None,
                    std=float(np.std(usable)) if usable else None, support=len(usable))

    by_device, summary, variation, micro = [], [], [], []
    groups = sorted({(r["budget"], r["method"]) for r in rows})
    for budget, method in groups:
        subset = [r for r in rows if (r["budget"], r["method"]) == (budget, method)]
        for device in sorted(devices):
            devrows = [r for r in subset if r["device"] == device]
            for metric in columns:
                by_device.append(dict(budget=budget, method=method, device=device, metric=metric,
                                      **stats([r[metric] for r in devrows])))
        for metric in columns:
            device_means = [r["mean"] for r in by_device if r["budget"] == budget and r["method"] == method and r["metric"] == metric]
            summary.append(dict(aggregation="macro_equal_device_after_seed_mean", budget=budget, method=method,
                                metric=metric, **stats(device_means)))
        for seed in seeds:
            seedrows = [r for r in subset if r["seed"] == seed]
            counts = {k: sum(r[k] for r in seedrows) for k in ("TP", "FP", "TN", "FN")}
            value = metrics_from_counts(counts)
            micro.append(dict(budget=budget, method=method, seed=seed, **value))
        for metric in ("recall", "fpr", "precision", "f1", "mcc", "balanced_accuracy"):
            summary.append(dict(aggregation="micro_counts_per_seed_then_seed_mean", budget=budget, method=method,
                                metric=metric, **stats([r[metric] for r in micro if r["budget"] == budget and r["method"] == method])))
        devfpr = [r for r in by_device if r["budget"] == budget and r["method"] == method and r["metric"] == "fpr" and r["mean"] is not None]
        devrecall = [r for r in by_device if r["budget"] == budget and r["method"] == method and r["metric"] == "recall" and r["mean"] is not None]
        variation.append(dict(budget=budget, method=method,
            worst_FPR_device=max(devfpr, key=lambda r: r["mean"])["device"] if devfpr else None,
            highest_device_mean_FPR=max((r["mean"] for r in devfpr), default=None),
            worst_recall_device=min(devrecall, key=lambda r: r["mean"])["device"] if devrecall else None,
            lowest_device_mean_recall=min((r["mean"] for r in devrecall), default=None),
            device_seed_FPR_budget_exceedances=sum(r["fpr"] is not None and r["fpr"] > float(budget) for r in subset)))
    write_csv(output / "metrics_by_device.csv", by_device)
    write_csv(output / "macro_micro_metrics.csv", summary)
    write_csv(output / "micro_metrics_by_seed.csv", micro)
    write_csv(output / "seed_variation.csv", by_device)
    write_csv(output / "worst_device_metrics.csv", variation)
    attack_rows = []
    for budget, method in groups:
        for cls, name in enumerate(CLASSES):
            seed_rates = []
            support = None
            for seed in seeds:
                values = [r["metrics"][budget][method]["per_class"][str(cls)] for r in runs if r["seed"] == seed]
                support = sum(v["support"] for v in values)
                seed_rates.append(sum(v["support"] * (v["alert_rate"] or 0) for v in values) / support if support else None)
            attack_rows.append(dict(budget=budget, method=method, class_id=name, support_per_seed=support,
                                    **stats(seed_rates)))
    write_csv(output / "per_attack_metrics.csv", attack_rows)
    comparisons, performance = [], []
    for run in runs:
        comparisons.extend(dict(device=run["test_device"], seed=run["seed"], fold_id=run["fold_id"], **r)
                           for r in run.get("comparison", []))
        if "performance" in run:
            value = run["performance"]
            performance.append(dict(device=run["test_device"], seed=run["seed"], fold_id=run["fold_id"],
                                    **{k: v for k, v in value.items() if k != "latency"}))
    if comparisons:
        write_csv(output / "policy_comparison_by_device_seed.csv", comparisons)
    if performance:
        write_csv(output / "performance_by_device_seed.csv", performance)
    (output / "report.md").write_text(
        "# Benchmark summary\n\n27/27 jobs complete. See macro_micro_metrics.csv, metrics_by_device.csv, "
        "worst_device_metrics.csv and per_attack_metrics.csv. std uses ddof=0. "
        "Recording independence remains unverified; numeric equality alone does not establish shared recording. "
        "Results describe this dataset and device split. No deployment approval.\n", encoding="utf-8")
    return dict(status="complete", jobs=len(runs), devices=len(devices), seeds=seeds)


def metrics_from_counts(counts):
    # Reconstruct the metric algebra directly; do not allocate millions of rows.
    tp, fp, tn, fn = (counts[k] for k in ("TP", "FP", "TN", "FN"))
    div = lambda a, b: a / b if b else None
    recall, fpr = div(tp, tp + fn), div(fp, fp + tn)
    denominator = float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** .5
    return dict(**counts, rows=tp + fp + tn + fn, recall=recall, fpr=fpr, precision=div(tp, tp + fp),
                f1=div(2 * tp, 2 * tp + fp + fn), mcc=div(tp * tn - fp * fn, denominator),
                balanced_accuracy=(recall + 1 - fpr) / 2 if recall is not None and fpr is not None else None)
