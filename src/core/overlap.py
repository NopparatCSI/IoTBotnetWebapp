"""Feature equality diagnostics; no sampling or threshold choices depend on overlap."""
import hashlib
import numpy as np


def fingerprints(x, dtype="<f8"):
    values = np.ascontiguousarray(x, dtype=dtype).copy()
    values[values == 0] = 0
    out = np.empty(len(values), dtype="V16")
    out[:] = [hashlib.blake2b(row.tobytes(), digest_size=16).digest() for row in values]
    return out


def match_rows(query, references):
    references = np.unique(references)
    return np.isin(query, references)


def overlap_counts(query, classes, references, class_names):
    mask = match_rows(query, references)
    rows = []
    for cls, name in enumerate(class_names):
        group = classes == cls
        count = int(group.sum())
        matched = int(np.sum(mask & group))
        rows.append(dict(class_id=name, rows=count, matching_rows=matched, nonmatching_rows=count - matched,
                         matching_fraction=matched / count if count else None))
    return mask, rows
