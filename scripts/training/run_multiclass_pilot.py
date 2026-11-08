"""Exploratory paired RF binary/11-class + shared AE pilot; test stays blocked."""
from __future__ import annotations
import argparse
import gc
import importlib.metadata
from pathlib import Path
import platform
import shutil
import sys
from time import perf_counter

import joblib
import numpy as np
import torch

from src.analyze_duplicate_extent import load_manifest
from src.benchmark_protocol import (check_seal, runtime_versions, sha256, validate_rows,
                                    verify_preparation, verify_record)
from src.benchmark_training import fit_development, scores
from src.benchmark_reporting import report_role
from src.calibrate_thresholds import calibrate, select_single
from src.common import CLASSES, ROOT, digest, read_json, write_csv, write_json
from src.multiclass import (BEHAVIORS, CLASS_BEHAVIOR, CachedPilotData, behavior_metrics,
    choose_multiclass_candidate, confusion_pairs, fingerprint_label_conflicts, gated_classes,
    multiclass_metrics, predict_class_probabilities)
from src.train_rf import train_rf


def prepare(config_path):
    config_path=Path(config_path).resolve()
    config=read_json(config_path)
    if (not config["pilot_allowed"] or config["benchmark_allowed"] or config["test_inference_allowed"]
            or config["split_mode"]!="multiclass"):
        raise ValueError("Only explicitly permitted no-test multiclass pilot allowed")
    prior=verify_preparation(ROOT/config["previous_preparation"])
    plan=read_json(ROOT/config["original_plan"])
    audit,inventory=load_manifest(ROOT/config["audit_dir"])
    recheck=read_json(ROOT/config["recheck_dir"]/"recheck_summary.json")
    if audit["status"]!="complete" or recheck["previous_manifest_sha256"]!=audit["manifest_sha256"] or recheck["byte_identical_csv_files"]!=len(inventory):
        raise ValueError("Verified current dataset identity required")
    folder=ROOT/config["manifest_dir"]
    manifest=read_json(folder/"split_manifest.json")
    verify_record(manifest)
    if (manifest["fold_id"]!=config["fold_id"] or manifest["seed"]!=config["seed"]
            or manifest["split_mode"]!="multiclass" or manifest["audit_manifest_sha256"]!=audit["manifest_sha256"]):
        raise ValueError("Pilot row-manifest identity mismatch")
    roles=list(manifest["devices"].values())
    if {r:roles.count(r) for r in set(roles)}!={"train":6,"validation_model":1,"validation_threshold":1,"test":1}:
        raise ValueError("Invalid device roles")
    validate_rows(manifest,folder/"row_manifest.npz",inventory,plan)
    coverage=[]
    for role in ("train","validation_model","validation_threshold"):
        for name in CLASSES:
            n=sum(r["valid_rows"] for r in inventory if manifest["devices"][r["device_id"]]==role and r["class_id"]==name)
            if not n: raise ValueError(f"Missing class coverage: {role}/{name}")
            coverage.append(dict(role=role,class_id=name,valid_rows=n))
    output=ROOT/config["preparation_output"]
    if output.exists(): raise FileExistsError("Use a new preparation version")
    sources=[*sorted((ROOT/"src").glob("*.py")),*sorted((ROOT/"tests").glob("*.py")),
             ROOT/"run_multiclass_pilot.py",config_path,ROOT/config["protocol_document"],
             ROOT/config["original_plan"],ROOT/"MULTICLASS_PLAN_TH.md"]
    inputs=[*sources,folder/"split_manifest.json",folder/"row_manifest.npz",
            ROOT/config["audit_dir"]/"audit_summary.json",ROOT/config["audit_dir"]/"data_manifest.csv",
            ROOT/config["audit_dir"]/"feature_schema.json",ROOT/config["recheck_dir"]/"recheck_summary.json"]
    bindings={str(p.resolve()):sha256(p) for p in inputs}
    output.mkdir(parents=True)
    for p in sources:
        target=output/"source_snapshot"/p.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target)
    shutil.copyfile(folder/"row_manifest.npz",output/"row_manifest.npz")
    write_json(output/"split_manifest.json",manifest)
    write_csv(output/"class_coverage.csv",coverage)
    write_json(output/"class_schema.json",dict(version="N-BaIoT-11-v1",classes=CLASSES,
        behavior_groups=BEHAVIORS,class_behavior=CLASS_BEHAVIOR,metadata_is_model_input=False,
        probability_order="canonical class IDs; explicitly mapped from model.classes_"))
    for p in output.rglob("*"):
        if p.is_file(): bindings[str(p.resolve())]=sha256(p)
    lock=dict(version=config["protocol_version"],config=config,original_plan=plan,runtime_versions=runtime_versions(),
        data_root=recheck["extracted_inspection_root"],bindings=bindings,
        previous_binary_protocol_sha256=prior["protocol_sha256"],status="prepared_no_test_pilot",
        prior_binary_test_results_seen=True,test_inference_allowed=False)
    lock["sha256"]=digest(lock)
    write_json(output/"protocol_lock.json",lock)
    return verify(output)


def verify(preparation):
    lock=verify_record(read_json(Path(preparation)/"protocol_lock.json"))
    if lock["runtime_versions"]!=runtime_versions(): raise ValueError("Pilot runtime changed")
    for path,expected in lock["bindings"].items():
        if sha256(path)!=expected: raise ValueError(f"Locked pilot source/config/row file changed: {path}")
    verify_preparation(ROOT/lock["config"]["previous_preparation"])
    return dict(status="verified",protocol_sha256=lock["sha256"],bound_files=len(lock["bindings"]),test_inference_allowed=False)


def export_classification(out,role,cache,p,outputs,threshold):
    gated=gated_classes(outputs,threshold)
    metrics={"closed_set_argmax":multiclass_metrics(cache["classes"],outputs["closed_set"]),
             "gated_at_RF_threshold":multiclass_metrics(cache["classes"],gated),
             "behavior_closed_set":behavior_metrics(cache["classes"],outputs["closed_set"])}
    for name,value in metrics.items():
        write_csv(out/f"{role}_{name}_per_class.csv",value["per_class"])
        write_csv(out/f"{role}_{name}_confusion.csv",
            [dict(true_class=label,**dict(zip(value["class_order"],row)))
             for label,row in zip(value["class_order"],value["confusion_matrix"])])
        write_csv(out/f"{role}_{name}_confusion_pairs.csv",confusion_pairs(value,100))
    write_json(out/f"{role}_classification_metrics.json",metrics)
    np.savez_compressed(out/f"{role}_classification_outputs.npz",classes=cache["classes"],file_id=cache["file_id"],
        row_index=cache["row_index"],rf_score=outputs["attack_score"],closed_set=outputs["closed_set"],
        candidate_class=outputs["candidate_class"],candidate_score=outputs["candidate_score"],
        class_margin=outputs["class_margin"],gated_class=gated)
    assert np.array_equal(gated!=0,outputs["attack_score"]>=float(threshold))
    return metrics


def run(preparation,execute=False):
    if not execute: raise PermissionError("Pilot execution needs run --execute")
    preparation=Path(preparation)
    verified=verify(preparation)
    lock=read_json(preparation/"protocol_lock.json")
    config,plan=lock["config"],lock["original_plan"]
    output=ROOT/config["output"]
    if output.exists(): raise FileExistsError("Use a new output version; existing pilot is preserved")
    output.mkdir(parents=True)
    started=perf_counter()
    binary,multi=output/"binary_baseline",output/"multiclass"
    binary.mkdir();multi.mkdir();(multi/"candidates").mkdir();(multi/"artifacts").mkdir()
    shutil.copytree(preparation/"source_snapshot",output/"source_snapshot")
    shutil.copyfile(preparation/"row_manifest.npz",output/"row_manifest.npz")
    manifest=read_json(preparation/"split_manifest.json")
    original_sha=manifest.pop("sha256")
    historical_no_test=manifest.pop("no_test_outcomes_opened",None)
    manifest.update(original_diagnostic_manifest_sha256=original_sha,training_data_ready=True,
        training_readiness_scope="paired_multiclass_development_pilot_only",test_features_allowed=False,
        historical_manifest_no_test_outcomes_opened=historical_no_test,prior_binary_test_results_seen=True,
        test_outcomes_opened_in_this_run=False,protocol_sha256=verified["protocol_sha256"])
    manifest["sha256"]=digest(manifest)
    write_json(output/"split_manifest.json",manifest)
    write_json(output/"run_config.json",dict(config=config,original_plan=plan,protocol_sha256=verified["protocol_sha256"]))
    write_json(output/"environment.json",dict(**runtime_versions(),platform=platform.platform(),executable=sys.executable))
    audit,inventory=load_manifest(ROOT/config["audit_dir"])
    schema=read_json(ROOT/config["audit_dir"]/"feature_schema.json")
    for folder in (output,binary,multi): write_csv(folder/"source_inventory.csv",inventory)
    shutil.copyfile(preparation/"class_schema.json",multi/"artifacts/class_schema.json")
    torch.set_num_threads(config["torch_threads"])
    data=CachedPilotData(lock["data_root"],manifest,output/"row_manifest.npz",inventory,schema["feature_names"],binary,config["chunk_rows"])
    def progress(stage,**extra):
        write_json(output/"progress.json",dict(stage=stage,elapsed_seconds=perf_counter()-started,
            test_outcomes_opened_in_this_run=False,**extra))
    progress("building_shared_train_and_model_validation_caches")
    train=data.train_caches()
    vm=data.validation_cache("validation_model")
    if not np.all(np.bincount(train["rf_train"]["classes"],minlength=11)>0):
        raise ValueError("Training sample must contain all 11 classes")
    candidates=[]
    for depth in plan["rf"]["max_depth_candidates"]:
        for leaf in plan["rf"]["min_samples_leaf_candidates"]:
            name=f"rf11_depth_{depth}_leaf_{leaf}"
            progress("selecting_RF_11_class",candidate=name)
            print(f"Selecting multiclass {name}",flush=True)
            began=perf_counter()
            model=train_rf(train["rf_train"]["x"],train["rf_train"]["classes"],seed=config["seed"],
                n_estimators=plan["rf"]["n_estimators"],max_depth=depth,min_samples_leaf=leaf,n_jobs=config["rf_n_jobs"])
            model.n_jobs=1
            p,pred=predict_class_probabilities(model,vm["x"],config["inference_batch"])
            point,search=select_single(pred["attack_score"],vm["classes"],"RF",config["primary_fpr_budget"])
            class_metrics=multiclass_metrics(vm["classes"],pred["closed_set"])
            record=dict(candidate=name,**point,macro_f1_11=class_metrics["macro_f1"],accuracy_11=class_metrics["accuracy"],
                size=sum(t.tree_.node_count for t in model.estimators_),candidate_order=len(candidates),
                fit_and_selection_seconds=perf_counter()-began,actual_classes=model.classes_.tolist())
            candidates.append(record)
            write_csv(multi/"model_selection.csv",candidates)
            write_csv(multi/"candidates"/f"{name}_provisional_threshold_search.csv",search)
            write_json(multi/"candidates"/f"{name}_classification_metrics.json",class_metrics)
            joblib.dump(model,multi/"candidates"/f"{name}.joblib",compress=3)
            del model,p,pred
            gc.collect()
    best=choose_multiclass_candidate(candidates)
    shutil.copyfile(multi/"candidates"/f"{best['candidate']}.joblib",multi/"artifacts/rf_multiclass.joblib")
    write_json(multi/"selected_models.json",dict(RF11=best,selection_role="validation_model",class_rejection_calibrated=False))
    frozen_rf11=sha256(multi/"artifacts/rf_multiclass.joblib")
    progress("paired_binary_and_shared_AE_selection")
    context=dict(protocol_sha256=verified["protocol_sha256"],fold_id=config["fold_id"],seed=config["seed"],
        devices=manifest["devices"],split_manifest_sha256=manifest["sha256"],row_manifest_sha256=sha256(output/"row_manifest.npz"),
        audit_manifest_sha256=audit["manifest_sha256"],multiclass_RF_frozen_before_validation_threshold_sha256=frozen_rf11)
    state=fit_development(data,plan,config,schema,context)
    assert state["train"] is train and state["validation_model"] is vm
    assert sha256(multi/"artifacts/rf_multiclass.joblib")==frozen_rf11
    for name in ("ae_weights.pt","ae_architecture.json","ae_preprocessing.joblib","feature_schema.json"):
        shutil.copyfile(binary/"artifacts"/name,multi/"artifacts"/name)
    shared_AE={name:sha256(binary/"artifacts"/name) for name in ("ae_weights.pt","ae_architecture.json","ae_preprocessing.joblib")}
    for name,value in shared_AE.items(): assert sha256(multi/"artifacts"/name)==value
    progress("scoring_both_arms_and_calibrating_RF11")
    rf11=joblib.load(multi/"artifacts/rf_multiclass.joblib")
    role_data={}
    for role in ("validation_model","validation_threshold"):
        folder=multi/"probabilities";folder.mkdir(exist_ok=True)
        p,pred=predict_class_probabilities(rf11,state[role]["x"],config["inference_batch"],folder/f"{role}.npy")
        rb,ae=scores(state["rf"],state["ae"],state["prep"],state[role],config["inference_batch"])
        role_data[role]=dict(probabilities=p,outputs=pred,binary_score=rb,ae_error=ae)
    vt=role_data["validation_threshold"]
    thresholds,search=calibrate(vt["outputs"]["attack_score"],vt["ae_error"],state["validation_threshold"]["classes"],config["fpr_budgets"])
    write_json(multi/"artifacts/thresholds.json",thresholds)
    write_csv(multi/"threshold_search.csv",search)
    write_json(multi/"artifacts/policy.json",dict(version=config["protocol_version"],comparator=">=",
        class_rejection_calibrated=False,type_reporting_enabled_for_web=False,candidate_class_is_confirmed=False,
        high_severity_validated=False,deployment_ready=False))
    comparison=[];classification={};fingerprints=[]
    for role,record in role_data.items():
        progress("reporting_validation",role=role)
        binary_metrics,_=report_role(binary,role,state[role],record["binary_score"],record["ae_error"],state,config)
        multi_state=dict(state,thresholds=thresholds)
        multi_metrics,_=report_role(multi,role,state[role],record["outputs"]["attack_score"],record["ae_error"],multi_state,config)
        for budget in config["fpr_budgets"]:
            for method in ("E1","E2","E3","E4","E5"):
                for arm,values in (("binary_RF_plus_shared_AE",binary_metrics),("multiclass_RF_plus_shared_AE",multi_metrics)):
                    value=values[str(budget)][method]
                    comparison.append(dict(role=role,arm=arm,budget=budget,method=method,
                        **{k:v for k,v in value.items() if k!="per_class"}))
        classification[role]=export_classification(multi,role,state[role],record["probabilities"],record["outputs"],thresholds["budgets"]["0.01"]["E1"]["rf_threshold"])
    write_csv(output/"detection_comparison.csv",comparison)
    for role,cache in (("rf_train",train["rf_train"]),("validation_model",state["validation_model"]),("validation_threshold",state["validation_threshold"])):
        progress("fingerprint_label_conflict_diagnostics",role=role)
        for key in ("hash64","hash32"):
            fingerprints.append(dict(role=role,**fingerprint_label_conflicts(cache,key)))
    write_json(output/"fingerprint_label_conflicts.json",fingerprints)
    chosen=np.linspace(0,len(vm["x"])-1,min(1000,len(vm["x"])),dtype=int)
    restored=joblib.load(multi/"artifacts/rf_multiclass.joblib")
    fresh,outputs=predict_class_probabilities(restored,vm["x"][chosen],1000)
    np.testing.assert_array_equal(fresh,role_data["validation_model"]["probabilities"][chosen])
    np.savez_compressed(output/"multiclass_roundtrip_reference.npz",x=vm["x"][chosen],probabilities=fresh)
    assert not any(r["role"]=="test" for r in data.accesses)
    check_seal(binary/"artifacts",state["seal"])
    assert sha256(multi/"artifacts/rf_multiclass.joblib")==frozen_rf11
    write_json(output/"data_access_log.json",dict(test_features_read_in_this_run=False,reads=data.accesses))
    write_json(output/"shared_AE_identity.json",dict(shared_between_arms=True,files=shared_AE,refit_on_this_train_split=True,
        original_architecture_candidates_unchanged=True))
    summary=dict(status="complete",run_kind="exploratory_paired_multiclass_development_pilot",fold_id=config["fold_id"],seed=config["seed"],
        protocol_sha256=verified["protocol_sha256"],devices=manifest["devices"],selected_RF11=best["candidate"],
        selected_binary_RF=read_json(binary/"selected_models.json")["selected"]["RF"]["candidate"],
        selected_AE=read_json(binary/"selected_models.json")["selected"]["AE"]["candidate"],
        train_counts={u:len(c["x"]) for u,c in train.items()},validation_counts={r:len(state[r]["x"]) for r in role_data},
        classification=classification,shared_AE=shared_AE,test_outcomes_opened_in_this_run=False,
        prior_binary_test_results_seen=True,class_rejection_calibrated=False,benchmark_complete=False,deployment_ready=False,
        source_dataset_modified=False,elapsed_seconds=perf_counter()-started)
    write_json(output/"pilot_summary.json",summary)
    verify(preparation)
    artifact_files={p.relative_to(output).as_posix():sha256(p) for arm in (binary,multi) for p in (arm/"artifacts").iterdir() if p.is_file()}
    write_json(output/"artifact_manifest.json",dict(files=artifact_files,test_inference_allowed=False))
    progress("complete")
    data.arrays.close()
    print(dict(status="complete",output=str(output),elapsed_seconds=summary["elapsed_seconds"],test_inference_allowed=False),flush=True)
    return dict(status="complete",output=str(output))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("prepare","verify","run"),nargs="?",default="prepare")
    parser.add_argument("--config",type=Path,default=ROOT/"configs/pilot_multiclass_v1.json")
    parser.add_argument("--preparation",type=Path,default=ROOT/"results/pilot_multiclass_preparation_v1")
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    if args.command=="prepare": print(prepare(args.config))
    elif args.command=="verify": print(verify(args.preparation))
    else: run(args.preparation,args.execute)


if __name__=="__main__":
    main()
