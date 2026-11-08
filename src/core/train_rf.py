"""RF uses raw features and class weights, without additional sample weights."""
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from .preprocessing import checked_matrix


def train_rf(x, labels, seed=42, n_estimators=300, max_depth=20, min_samples_leaf=1, n_jobs=2):
    x = checked_matrix(x)
    labels = np.asarray(labels)
    if len(labels) != len(x) or len(np.unique(labels)) < 2:
        raise ValueError("RF needs aligned labels and both benign and attack")
    model = RandomForestClassifier(n_estimators=n_estimators, max_depth=max_depth,
                                   min_samples_leaf=min_samples_leaf, max_features="sqrt",
                                   class_weight="balanced_subsample", random_state=seed, n_jobs=n_jobs)
    return model.fit(x, labels)


def attack_score(model, x, benign_class=0):
    classes = list(model.classes_)
    if benign_class not in classes:
        raise ValueError("RF artifact lacks benign class")
    probabilities = model.predict_proba(checked_matrix(x))
    scores = 1.0 - probabilities[:, classes.index(benign_class)]
    if not np.isfinite(scores).all():
        raise ValueError("Nonfinite RF scores")
    return scores
