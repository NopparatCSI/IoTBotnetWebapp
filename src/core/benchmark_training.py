"""Fit/select/calibrate without any test access, then freeze artifacts."""
import gc
from pathlib import Path
import shutil
from time import perf_counter

import joblib
import numpy as np
import torch

from .benchmark_protocol import seal_artifacts, sha256
from .calibrate_thresholds import calibrate, select_single
from .common import CLASSES, write_csv, write_json
from .preprocessing import AEPreprocessor
from .train_ae import Autoencoder, errors, train_ae
from .train_rf import attack_score, train_rf


def scores(rf, ae, prep, cache, batch):
    return rf_scores(rf, cache, batch), ae_scores(ae, prep, cache, batch)


def rf_scores(model, cache, batch):
    values = np.empty(len(cache["x"]), dtype=np.float64)
    for at in range(0, len(values), batch):
        values[at:at + batch] = attack_score(model, cache["x"][at:at + batch])
    return values


def ae_scores(model, prep, cache, batch):
    values = np.empty(len(cache["x"]), dtype=np.float64)
    for at in range(0, len(values), batch):
        values[at:at + batch] = errors(model, prep.transform(cache["x"][at:at + batch]), batch)
    return values


def load_models(artifacts):
    import json
    artifacts = Path(artifacts)
    rf = joblib.load(artifacts / "rf_binary.joblib")
    prep = joblib.load(artifacts / "ae_preprocessing.joblib")
    architecture = json.loads((artifacts / "ae_architecture.json").read_text())
    ae = Autoencoder(architecture)
    ae.load_state_dict(torch.load(artifacts / "ae_weights.pt", map_location="cpu", weights_only=True))
    return rf, ae, prep


def fit_development(data, plan, config, schema, context):
    """This stage has no API to accept test features or labels."""
    output = data.output
    artifacts, candidates = output / "artifacts", output / "candidates"
    artifacts.mkdir()
    candidates.mkdir()
    torch.set_num_threads(config["torch_threads"])
    started = perf_counter()
    train = data.train_caches()
    vm = data.validation_cache("validation_model")
    batch, seed = config["inference_batch"], data.manifest["seed"]
    selection = []

    def save_selection(kind, name, point, size, began, architecture):
        selection.append(dict(kind=kind, candidate=name, **point, size=size,
                              fit_and_selection_seconds=perf_counter() - began,
                              architecture=architecture, candidate_order=len(selection)))
        write_csv(output / "model_selection.csv", selection)

    for depth in plan["rf"]["max_depth_candidates"]:
        for leaf in plan["rf"]["min_samples_leaf_candidates"]:
            name, began = f"rf_depth_{depth}_leaf_{leaf}", perf_counter()
            print(f"Selecting {name}", flush=True)
            model = train_rf(train["rf_train"]["x"], (train["rf_train"]["classes"] != 0).astype(np.uint8),
                             seed=seed, n_estimators=plan["rf"]["n_estimators"], max_depth=depth,
                             min_samples_leaf=leaf, n_jobs=config["rf_n_jobs"])
            model.n_jobs = config["rf_inference_threads"]
            score = rf_scores(model, vm, batch)
            point, search = select_single(score, vm["classes"], "RF", config["primary_fpr_budget"])
            write_csv(candidates / f"{name}_provisional_search.csv", search)
            joblib.dump(model, candidates / f"{name}.joblib", compress=3)
            save_selection("RF", name, point, sum(t.tree_.node_count for t in model.estimators_),
                           began, f"depth={depth},leaf={leaf}")
            del model, score
            gc.collect()
    prep = AEPreprocessor().fit(train["ae_fit"]["x"], train["ae_fit"]["classes"], train["ae_fit"]["devices"],
                                ["ae_fit"] * len(train["ae_fit"]["x"]))
    joblib.dump(prep, artifacts / "ae_preprocessing.joblib")
    fit_z, stop_z = prep.transform(train["ae_fit"]["x"]), prep.transform(train["ae_stop"]["x"])
    for architecture in plan["ae"]["architecture_candidates"]:
        name, began = "ae_" + "_".join(map(str, architecture)), perf_counter()
        print(f"Selecting {name}", flush=True)
        cfg = plan["ae"]
        model, history = train_ae(fit_z, stop_z, train["ae_stop"]["devices"], train["ae_fit"]["classes"],
                                  train["ae_stop"]["classes"], architecture=architecture, seed=seed,
                                  epochs=cfg["max_epochs"], patience=cfg["patience"], batch_size=cfg["batch_size"],
                                  learning_rate=cfg["learning_rate"],
                                  progress_callback=lambda info: write_json(output / "progress.json",
                                      dict(stage="AE_selection", candidate=name, **info)))
        score = ae_scores(model, prep, vm, batch)
        point, search = select_single(score, vm["classes"], "AE", config["primary_fpr_budget"])
        write_csv(candidates / f"{name}_provisional_search.csv", search)
        write_json(candidates / f"{name}_history.json", history)
        torch.save(model.state_dict(), candidates / f"{name}.pt")
        save_selection("AE", name, point, sum(p.numel() for p in model.parameters()), began,
                       "_".join(map(str, architecture)))
        del model, score
        gc.collect()
    del fit_z, stop_z
    best = {kind: min((r for r in selection if r["kind"] == kind),
                      key=lambda r: (-r["macro_attack_recall"], r["size"], r["candidate_order"]))
            for kind in ("RF", "AE")}
    shutil.copyfile(candidates / f"{best['RF']['candidate']}.joblib", artifacts / "rf_binary.joblib")
    shutil.copyfile(candidates / f"{best['AE']['candidate']}.pt", artifacts / "ae_weights.pt")
    write_json(artifacts / "ae_architecture.json", list(map(int, best["AE"]["architecture"].split("_"))))
    write_json(artifacts / "feature_schema.json", schema)
    write_json(output / "selected_models.json", dict(selected=best, selection_role="validation_model",
               missing_validation_model_classes=[CLASSES[i] for i in range(11) if not np.any(vm["classes"] == i)]))
    frozen = {p.name: sha256(p) for p in artifacts.iterdir()}
    rf, ae, prep = load_models(artifacts)
    vt = data.validation_cache("validation_threshold")
    rf_vt, ae_vt = scores(rf, ae, prep, vt, batch)
    thresholds, search = calibrate(rf_vt, ae_vt, vt["classes"], config["fpr_budgets"])
    write_json(artifacts / "thresholds.json", thresholds)
    write_csv(output / "threshold_search.csv", search)
    # Severity remains experimental; no production approval is inferred from calibration.
    write_json(artifacts / "policy.json", dict(version="ML1-benchmark-policy-v1", comparator=">=",
               four_groups_at="E3_OR_threshold_pair", high_severity_validated=False, deployment_ready=False))
    write_json(artifacts / "run_context.json", context)
    for name, expected in frozen.items():
        if sha256(artifacts / name) != expected:
            raise ValueError("Fit artifact changed during calibration")
    # Independent deserialization check before any test read.
    x = np.asarray(vm["x"][np.linspace(0, len(vm["x"]) - 1, min(1000, len(vm["x"])), dtype=int)])
    before_rf, before_ae = attack_score(rf, x), errors(ae, prep.transform(x), batch)
    restored_rf, restored_ae, restored_prep = load_models(artifacts)
    np.testing.assert_array_equal(before_rf, attack_score(restored_rf, x))
    np.testing.assert_allclose(before_ae, errors(restored_ae, restored_prep.transform(x), batch), rtol=1e-6, atol=1e-7)
    np.savez_compressed(output / "roundtrip_reference.npz", x=x, rf_score=before_rf, ae_error=before_ae)
    write_json(output / "artifact_roundtrip.json", dict(status="passed", rf="exact", ae_rtol=1e-6, ae_atol=1e-7))
    seal = seal_artifacts(artifacts)
    write_json(output / "pre_test_seal.json", seal)
    if any(r["role"] == "test" for r in data.accesses):
        raise AssertionError("Development stage accessed held-out test")
    return dict(train=train, validation_model=vm, validation_threshold=vt, rf=restored_rf, ae=restored_ae,
                prep=restored_prep, thresholds=thresholds, seal=seal,
                development_seconds=perf_counter() - started)
