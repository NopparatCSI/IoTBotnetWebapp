"""Train-only signed-log preprocessing. No clipping or implicit imputation."""
from __future__ import annotations

import numpy as np
from sklearn.preprocessing import StandardScaler

from .common import digest


def checked_matrix(x, width=115):
    x = np.asarray(x, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != width or not np.isfinite(x).all():
        raise ValueError(f"Expected finite numeric (n, {width}) matrix")
    return x


def signed_log(x):
    x = checked_matrix(x)
    return (np.sign(x) * np.log1p(np.abs(x))).astype(np.float32)


class AEPreprocessor:
    def fit(self, x, labels, devices, uses):
        x = checked_matrix(x)
        labels, devices, uses = np.asarray(labels), np.asarray(devices), np.asarray(uses)
        if len(x) == 0 or any(len(v) != len(x) for v in (labels, devices, uses)):
            raise ValueError("Aligned nonempty provenance required")
        if not np.all(labels == 0) or not np.all(uses == "ae_fit"):
            raise ValueError("AE scaler may fit only train benign-fit rows")
        _, counts = np.unique(devices, return_counts=True)
        if len(set(counts.tolist())) != 1:
            raise ValueError("Scaler fit must be device balanced")
        self.scaler = StandardScaler().fit(signed_log(x))
        self.training_counts = dict(zip(*[v.tolist() for v in np.unique(devices, return_counts=True)]))
        self.sha256 = digest(dict(transform="signed_log1p_no_clip", mean=self.scaler.mean_.tolist(),
                                  scale=self.scaler.scale_.tolist(), training_counts=self.training_counts))
        return self

    def transform(self, x):
        result = self.scaler.transform(signed_log(x)).astype(np.float32)
        if not np.isfinite(result).all():
            raise ValueError("Nonfinite preprocessing output")
        return result
