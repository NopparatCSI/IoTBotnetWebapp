import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


def binary_metrics(labels, predictions):
    labels, predictions = np.asarray(labels, dtype=bool), np.asarray(predictions, dtype=bool)
    tp, fp = int(np.sum(labels & predictions)), int(np.sum(~labels & predictions))
    fn, tn = int(np.sum(labels & ~predictions)), int(np.sum(~labels & ~predictions))
    divide = lambda a, b: a / b if b else None
    recall, fpr, precision = divide(tp, tp + fn), divide(fp, fp + tn), divide(tp, tp + fp)
    denom = float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** .5
    return dict(rows=len(labels), TP=tp, FP=fp, TN=tn, FN=fn, recall=recall, fpr=fpr, precision=precision,
                f1=divide(2 * tp, 2 * tp + fp + fn), mcc=divide(tp * tn - fp * fn, denom),
                balanced_accuracy=(recall + 1 - fpr) / 2 if recall is not None and fpr is not None else None)


def predictions(rf, ae, threshold):
    r = rf >= float(threshold["rf_threshold"]) if threshold["rf_threshold"] is not None else np.zeros(len(rf), dtype=bool)
    a = ae >= float(threshold["ae_threshold"]) if threshold["ae_threshold"] is not None else np.zeros(len(ae), dtype=bool)
    if threshold["method"] == "RF":
        return r
    if threshold["method"] == "AE":
        return a
    return r | a if threshold["method"] == "OR" else r & a


def evaluate(rf, ae, classes, thresholds):
    result = dict(continuous={})
    labels = classes != 0
    for name, score in (("RF", rf), ("AE", ae)):
        both = len(np.unique(labels)) == 2
        result["continuous"][name] = dict(roc_auc=float(roc_auc_score(labels, score)) if both else None,
                                           average_precision=float(average_precision_score(labels, score)) if both else None)
    for key, point in thresholds.items():
        pred = predictions(rf, ae, point)
        value = binary_metrics(labels, pred)
        per_class = {}
        recalls = []
        for cls in range(11):
            group = classes == cls
            n = int(group.sum())
            rate = float(pred[group].mean()) if n else None
            per_class[str(cls)] = dict(support=n, alert_rate=rate)
            if cls and n:
                recalls.append(rate)
        value.update(macro_attack_recall=float(np.mean(recalls)) if recalls else None, per_class=per_class)
        result[key] = value
    return result
