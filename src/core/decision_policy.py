import numpy as np


def decide(rf_scores, ae_errors, t_rf, t_ae, high_severity_validated=False):
    rf_scores, ae_errors = np.asarray(rf_scores), np.asarray(ae_errors)
    if rf_scores.shape != ae_errors.shape:
        raise ValueError("RF and AE scores must refer to the same rows")
    valid = np.isfinite(rf_scores) & np.isfinite(ae_errors)
    r, a = rf_scores >= t_rf, ae_errors >= t_ae
    codes = np.full(r.shape, "NO_ALERT", dtype="<U20")
    codes[r & ~a] = "RF_ONLY"
    codes[~r & a] = "AE_ONLY"
    codes[r & a] = "BOTH_ALERT"
    codes[~valid] = "UNEVALUABLE"
    severity = np.full(r.shape, "monitor", dtype="<U20")
    severity[r | a] = "review"
    if high_severity_validated:
        severity[r & a] = "high"
    severity[~valid] = "unevaluable"
    return codes, severity
