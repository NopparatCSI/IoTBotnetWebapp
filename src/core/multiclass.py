"""11-class reporting and selection; compatible with frozen binary utilities."""
import numpy as np

from .common import CLASSES
from .preprocessing import checked_matrix
from .pilot_data import PilotData

BEHAVIORS = ["benign", "combo", "junk", "scan", "tcp_flood", "udp_flood", "ack_flood", "syn_flood"]
CLASS_BEHAVIOR = ["benign", "combo", "junk", "scan", "tcp_flood", "udp_flood", "ack_flood",
                  "scan", "syn_flood", "udp_flood", "udp_flood"]


class CachedPilotData(PilotData):
    """Share identical row caches between the two arms; retain the pilot test guard."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._train = None
        self._validations = {}

    def train_caches(self):
        if self._train is None:
            self._train = super().train_caches()
        return self._train

    def validation_cache(self, role):
        if role not in ("validation_model", "validation_threshold"):
            raise PermissionError("Only validation roles allowed in multiclass pilot")
        if role not in self._validations:
            self._validations[role] = super().validation_cache(role)
        return self._validations[role]


def probability_order(model):
    actual = np.asarray(model.classes_)
    if (actual.ndim != 1 or len(actual) != len(CLASSES) or len(set(actual.tolist())) != len(CLASSES)
            or set(actual.tolist()) != set(range(len(CLASSES)))):
        raise ValueError("RF 11-class artifact must contain exactly all canonical class IDs")
    return [actual.tolist().index(cls) for cls in range(len(CLASSES))]


def class_outputs(probabilities):
    p = np.asarray(probabilities)
    if (p.ndim != 2 or p.shape[1] != len(CLASSES) or not np.isfinite(p).all()
            or np.any(p < -1e-12) or np.any(p > 1+1e-12)
            or not np.allclose(p.sum(1), 1, rtol=0, atol=1e-10)):
        raise ValueError("Invalid canonical class probability matrix")
    attack = p[:, 1:]
    candidate = (np.argmax(attack, axis=1)+1).astype(np.uint8)
    ranked = np.partition(attack, -2, axis=1)[:, -2:]
    return dict(attack_score=1-p[:, 0], closed_set=np.argmax(p, axis=1).astype(np.uint8),
                candidate_class=candidate, candidate_score=p[np.arange(len(p)), candidate],
                class_margin=ranked[:, 1]-ranked[:, 0])


def predict_class_probabilities(model, x, batch=1000, path=None):
    order = probability_order(model)
    shape = (len(x), len(CLASSES))
    p = (np.lib.format.open_memmap(path, mode="w+", dtype=np.float64, shape=shape)
         if path else np.empty(shape, dtype=np.float64))
    for start in range(0, len(x), batch):
        p[start:start+batch] = model.predict_proba(checked_matrix(x[start:start+batch]))[:, order]
    if isinstance(p, np.memmap):
        p.flush()
    return p, class_outputs(p)


def gated_classes(outputs, rf_threshold):
    return np.where(outputs["attack_score"] >= float(rf_threshold), outputs["candidate_class"], 0).astype(np.uint8)


def multiclass_metrics(labels, predicted, names=CLASSES):
    labels, predicted = np.asarray(labels), np.asarray(predicted)
    width = len(names)
    if (labels.ndim != 1 or labels.shape != predicted.shape or labels.dtype.kind not in "iu"
            or predicted.dtype.kind not in "iu" or np.any(labels < 0) or np.any(labels >= width)
            or np.any(predicted < 0) or np.any(predicted >= width)):
        raise ValueError("Aligned integer class IDs required")
    matrix = np.bincount(labels.astype(np.int64)*width + predicted.astype(np.int64), minlength=width*width).reshape(width, width)
    support, predicted_support, tp = matrix.sum(1), matrix.sum(0), matrix.diagonal()
    records, f1_values = [], []
    for cls, name in enumerate(names):
        div = lambda a,b: a/b if b else None
        precision = div(int(tp[cls]), int(predicted_support[cls]))
        recall = div(int(tp[cls]), int(support[cls]))
        f1 = div(2*int(tp[cls]), int(support[cls]+predicted_support[cls]))
        f1_values.append(f1 if f1 is not None else 0.)
        records.append(dict(class_id=name, support=int(support[cls]), predicted_support=int(predicted_support[cls]),
                            TP=int(tp[cls]), FP=int(predicted_support[cls]-tp[cls]), FN=int(support[cls]-tp[cls]),
                            precision=precision, recall=recall, f1=f1))
    n = len(labels)
    return dict(rows=n, accuracy=float(tp.sum()/n) if n else None,
                macro_f1=float(np.mean(f1_values)), weighted_f1=float(np.dot(support, f1_values)/n) if n else None,
                macro_f1_definition="fixed label list; undefined class F1 contributes zero",
                confusion_matrix=matrix.tolist(), class_order=list(names), per_class=records)


def behavior_metrics(labels, predicted):
    mapping = np.array([BEHAVIORS.index(name) for name in CLASS_BEHAVIOR], dtype=np.uint8)
    return multiclass_metrics(mapping[np.asarray(labels)], mapping[np.asarray(predicted)], BEHAVIORS)


def choose_multiclass_candidate(records):
    if not records:
        raise ValueError("No candidate results")
    return min(records, key=lambda r: (-r["macro_attack_recall"], -r["macro_f1_11"], r["size"], r["candidate_order"]))


def confusion_pairs(metrics, limit=20):
    matrix = np.asarray(metrics["confusion_matrix"])
    pairs = [dict(true_class=metrics["class_order"][i], predicted_class=metrics["class_order"][j], rows=int(matrix[i,j]))
             for i in range(len(matrix)) for j in range(len(matrix)) if i != j and matrix[i,j]]
    return sorted(pairs, key=lambda r: (-r["rows"], r["true_class"], r["predicted_class"]))[:limit]


def fingerprint_label_conflicts(cache, key, exemplars=5):
    """Empirical deterministic row-accuracy ceiling conditional on fingerprint equality."""
    h, classes = cache[key], cache["classes"]
    pairs = np.empty(len(h), dtype=[("hash", "V16"), ("class", "u1")])
    pairs["hash"], pairs["class"] = h, classes
    unique, counts = np.unique(pairs, return_counts=True)
    hashes, starts, labels_per_hash = np.unique(unique["hash"], return_index=True, return_counts=True)
    totals = np.add.reduceat(counts, starts)
    maxima = np.maximum.reduceat(counts, starts)
    conflict = labels_per_hash > 1
    unavoidable = int(np.sum((totals-maxima)[conflict]))
    examples = []
    groups = np.flatnonzero(conflict)
    groups = groups[np.argsort(-totals[groups], kind="stable")[:exemplars]]
    for group in groups:
        lo, hi = starts[group], starts[group]+labels_per_hash[group]
        positions = np.flatnonzero(h == hashes[group])
        verified = None
        if key == "hash32":
            reference = np.asarray(cache["x"][positions[0]])
            verified = True
            for at in range(0, len(positions), 5000):
                if not np.all(np.asarray(cache["x"][positions[at:at+5000]]) == reference):
                    raise ValueError("Fingerprint collision is not exact float32 equality")
        examples.append(dict(fingerprint=hashes[group].tobytes().hex(), rows=int(totals[group]),
            labels={CLASSES[int(c)]:int(n) for c,n in zip(unique["class"][lo:hi],counts[lo:hi])},
            exact_float32_equality_checked=verified,
            witnesses=[dict(class_id=CLASSES[int(cache["classes"][i])], file_id=int(cache["file_id"][i]),
                            row_index=int(cache["row_index"][i]))
                       for c in np.unique(cache["classes"][positions]) for i in [positions[np.flatnonzero(cache["classes"][positions]==c)[0]]]]))
    return dict(rows=len(h), precision="float32" if key=="hash32" else "float64",
                conflicting_fingerprints=int(conflict.sum()), rows_in_conflicting_groups=int(totals[conflict].sum()),
                unavoidable_row_errors_given_fingerprints=unavoidable,
                oracle_row_accuracy_ceiling_given_fingerprints=1-unavoidable/len(h),
                assumption="Canonical full-feature fingerprints denote equality; not a test generalization bound or macro-F1 bound",
                data_rows_removed=0, examples=examples)
