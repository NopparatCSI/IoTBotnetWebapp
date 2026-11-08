from pathlib import Path
import argparse
import gc
import hashlib
import json
import time
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits
from src.common import CLASSES
from src.experiments.rf_group_mask_v10.pipeline import MaskMIH
from src.experiments.rf_binary_inner_v30.methods import outputs
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap as legacy_bootstrap
from src.experiments.rf_benign_coverage_v37.methods import assess
from src.experiments.rf_benign_density_coverage_v42.contracts import calibrate
from src.experiments.rf_benign_density_coverage_v42_p2.loader import array_sha,sha
from src.experiments.rf_benign_density_coverage_v42_p2.run import runtime
from .access import StageReader,identity,META
from .audit import calibration_audit,metric_audit,guard_audit
from .bootstrap import bootstrap

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/"results/rf_benign_density_coverage_v42"
REV=BASE/"revisions/P3_P5_001"
OUT=BASE/"P3_P5_001"


def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def put(p,x):
    with Path(p).open("x",encoding="utf-8",newline="\n") as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def record(p):
    x=read(p)
    if x["sha256"]!=digest({k:v for k,v in x.items() if k!="sha256"}):raise ValueError("Canonical digest changed: "+str(p))
    return x
def save_record(p,x):x=dict(x);x["sha256"]=digest(x);put(p,x);return x
def load_npz(p):
    with np.load(p,allow_pickle=False) as data:return {key:data[key] for key in data.files}
def seal(folder,lock):
    return save_record(folder/"completion.json",dict(execution_lock_digest=lock["sha256"],
        files={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}))
def check_seal(folder,lock):
    value=record(folder/"completion.json")
    if value["execution_lock_digest"]!=lock["sha256"]:raise ValueError("Stage belongs to different lock")
    for rel,h in value["files"].items():
        if sha(folder/rel)!=h:raise ValueError("Sealed artifact changed")
    return value


def prepare():
    if OUT.exists() or (REV/"execution_lock.json").exists():raise FileExistsError("P3/P5 outputs preserved")
    tests=read(REV/"synthetic_test_record.json")
    if not tests["successful"] or tests["tests_run"]!=10:raise ValueError("P3 synthetic tests required")
    handoff=read(BASE/"revisions/P2_selection_001/P3_TRAINING_HANDOFF.json")
    if runtime()!=handoff["runtime"]:raise ValueError("Frozen runtime changed")
    p2=record(BASE/"revisions/P2_selection_001/REPORT_MANIFEST.json")
    for rel,h in p2["files"].items():
        if sha(ROOT/rel)!=h:raise ValueError("P2 artifact changed: "+rel)
    parent=record(ROOT/"results/rf_benign_coverage_v37/experiment_lock.json");known={}
    for entry in (parent["cache_inputs"],parent["bindings"]):
        for path,h in entry.items():
            try:known[Path(path).resolve().relative_to(ROOT).as_posix()]=h
            except ValueError:pass
    for name in ("rf_benign_coverage_v37","rf_benign_diversity_v36","rf_source_diversity_v34"):
        known.update(record(ROOT/"results"/name/"REPORT_MANIFEST.json")["files"])
    parents={};paired={};old_scores={}
    def bind(rel):
        if rel not in known or sha(ROOT/rel)!=known[rel]:raise ValueError("Parent hash missing/changed: "+rel)
        parents[rel]=known[rel];return rel
    for rel in ("results/rf_benign_diversity_v36/cutoffs.json","results/rf_source_diversity_v34/cutoffs.json",
                "results/rf_binary_inner_v30/inner_cutoffs.json","results/rf_benign_coverage_v37/cutoffs.json",
                "results/rf_benign_diversity_v36/route_metrics.json","results/rf_benign_coverage_v37/route_metrics.json"):
        bind(rel)
    for fold in parent["folds"]:
        name=fold["fold_id"];paired[name]=[];held=fold["evaluation_devices"][0]
        for version,arm,prefix in [(30,"rf11","rf_binary_inner_v30"),(36,"hybrid","rf_benign_diversity_v36")]:
            ref_path=bind(f"results/{prefix}/models/{name}/{arm}/reference.json");ref=read(ROOT/ref_path)
            model_path=Path(ref["model_path"]).resolve().relative_to(ROOT).as_posix()
            bind(model_path);paired[name].append(dict(version=version,reference_path=ref_path,model_path=model_path,model_sha256=ref["model_sha256"]))
        for arm,prefix,label in [("source2","rf_source_diversity_v34","A"),("hybrid","rf_benign_diversity_v36","B36"),("coverage","rf_benign_coverage_v37","D37")]:
            old_scores[name,label]=bind(f"results/{prefix}/scores/{name}/{arm}/{held}/EVAL/scores.npz")
    # Tuple keys are represented as stable records in the execution lock.
    sources=[*sorted((ROOT/"src/experiments/rf_benign_density_coverage_v42_p3").glob("*.py")),
             *sorted((ROOT/"tests/experiments/rf_benign_density_coverage_v42_p3").glob("*.py"))]
    imports=["src/experiments/rf_benign_coverage_v37/methods.py","src/experiments/rf_source_diversity_v34/methods.py",
             "src/experiments/rf_group_holdout_v24/metrics.py","src/experiments/rf_binary_inner_v30/methods.py",
             "src/experiments/rf_group_mask_v10/pipeline.py","src/core/multiclass.py",
             "src/experiments/rf_benign_density_coverage_v42/contracts.py",
             "src/experiments/rf_benign_density_coverage_v42_p2/loader.py",
             "src/experiments/rf_benign_density_coverage_v42_p2/run.py"]
    lock=dict(version=42,stage="P3_P5_locked_before_training",runtime=runtime(),folds=parent["folds"],
        RF_parameters=handoff["RF_parameters"],mask_indices=handoff["mask_indices"],samples=handoff["samples"],
        P2_handoff_sha256=sha(BASE/"revisions/P2_selection_001/P3_TRAINING_HANDOFF.json"),
        P2_execution_lock_sha256=sha(BASE/"revisions/P2_selection_001/execution_lock.json"),
        input_manifest_sha256=handoff["input_manifest_sha256"],all_inputs_frozen_sha256=handoff["all_inputs_frozen_sha256"],
        source_test_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sources},
        helper_hashes={p:sha(ROOT/p) for p in imports},parent_bindings=parents,paired_models=paired,
        old_EVAL_scores=[dict(fold_id=f,label=label,path=path) for (f,label),path in old_scores.items()],
        tests_sha256=sha(REV/"synthetic_test_record.json"),all_CAL_cuts_before_any_EVAL_features=True,
        training_authorized=True,new_models=3,new_CAL_scores=12,new_EVAL_scores=3,bootstrap_replicates=2000,
        bootstrap_seed="[44,24,2400,class_index]",reference_version=10,auto_promote=False,outer4_permitted=False)
    save_record(REV/"execution_lock.json",lock)
    print('{"stage":"P3_P5_locked_before_training","models":3,"CAL_scores":12,"EVAL_scores":3}',flush=True)


def verify_lock():
    lock=record(REV/"execution_lock.json")
    if runtime()!=lock["runtime"]:raise ValueError("Runtime changed")
    for group in ("source_test_hashes","helper_hashes","parent_bindings"):
        for path,h in lock[group].items():
            if sha(ROOT/path)!=h:raise ValueError("Bound input/source changed: "+path)
    if sha(BASE/"revisions/P2_selection_001/input_manifest.json")!=lock["input_manifest_sha256"]:raise ValueError("Input manifest changed")
    if sha(BASE/"P2_selection_001/all_inputs_frozen.json")!=lock["all_inputs_frozen_sha256"]:raise ValueError("Input freeze changed")
    return lock


def bootstrap_identity(pipe,labels,mask):
    seeds=np.array([t.random_state for t in pipe["rf"].estimators_],np.int64);h=hashlib.sha256()
    for tree in pipe["rf"].estimators_:
        draws=np.random.RandomState(tree.random_state).randint(0,len(labels),len(labels));h.update(draws.astype("<i8").tobytes())
        counts=np.bincount(labels[draws],minlength=11);represented=counts>0
        value=tree.tree_.value[0,0];np.testing.assert_allclose(value/value.sum(),represented/represented.sum(),rtol=1e-8,atol=1e-8)
        if np.isin(tree.tree_.feature,mask).any():raise ValueError("Masked feature used in tree")
    return dict(tree_seeds_sha256=array_sha(seeds),bootstrap_draws_sha256=h.hexdigest(),roots_and_masks_checked=len(seeds))


def cuts_ready(lock):
    p=OUT/"all_cutoffs_frozen.json"
    if not p.exists():return False
    marker=record(p)
    if marker["execution_lock_digest"]!=lock["sha256"] or sha(OUT/"cutoffs.json")!=marker["cutoffs_sha256"]:
        raise ValueError("Cut freeze changed")
    if sha(OUT/"all_models_CAL_scores_frozen.json")!=marker["models_CAL_freeze_sha256"]:
        raise ValueError("Model/CAL freeze changed")
    if not marker["CAL_only"] or marker["cuts"]!=3 or not marker["before_any_EVAL_feature_access"]:
        raise ValueError("Invalid source-CAL cut freeze")
    return True


def predict_verified(pipe,x):
    parts={}
    for start in range(0,len(x),5000):
        values=x[start:start+5000];p=pipe.predict_proba(values)
        np.testing.assert_array_equal(p,pipe.predict_proba(values))
        result=outputs(p,pipe["rf"].classes_,"rf11")
        canonical=p[:,np.argsort(pipe["rf"].classes_)]
        np.testing.assert_array_equal(result["scores"],1.-canonical[:,0])
        np.testing.assert_array_equal(result["closed_set"],np.argmax(canonical,axis=1))
        np.testing.assert_array_equal(result["candidate_class"],1+np.argmax(canonical[:,1:],axis=1))
        for key,value in result.items():parts.setdefault(key,[]).append(value)
    return {key:np.concatenate(value) for key,value in parts.items()}


def fit(fold,reader,lock):
    name=fold["fold_id"];dst=OUT/"models"/name
    if dst.exists():raise FileExistsError("Existing model preserved")
    item=next(v for v in lock["samples"] if v["fold_id"]==name)
    if sha(ROOT/item["rows_path"])!=item["rows_file_sha256"]:raise ValueError("FIT rows changed")
    f=load_npz(ROOT/item["rows_path"]);x=reader.fit_features(f);before=array_sha(x)
    if before!=item["raw_feature_sha256"] or identity(f)!=item["identity_sha256"]:raise ValueError("Frozen FIT feature/identity SHA differs")
    pipe=Pipeline([("mask",MaskMIH(tuple(lock["mask_indices"]))),("rf",RandomForestClassifier(**lock["RF_parameters"]))])
    dst.mkdir(parents=True);print(json.dumps(dict(stage="fit_started",fold=name,rows=len(x),trees=300)),flush=True)
    start=time.perf_counter();pipe.fit(x,f["classes"]);seconds=time.perf_counter()-start
    if pipe["rf"].get_params()!=lock["RF_parameters"] or array_sha(x)!=before:raise ValueError("Training parameters/input changed")
    stats=bootstrap_identity(pipe,f["classes"],lock["mask_indices"]);paired=[]
    for ref in lock["paired_models"][name]:
        if sha(ROOT/ref["model_path"])!=ref["model_sha256"]:raise ValueError("Control model changed")
        old=joblib.load(ROOT/ref["model_path"])
        if stats!=bootstrap_identity(old,f["classes"],lock["mask_indices"]):raise ValueError("Paired tree/bootstrap identity differs")
        paired.append(ref["version"]);del old
    joblib.dump(pipe,dst/"model.joblib",compress=3);restored=joblib.load(dst/"model.joblib")
    probe=x[np.linspace(0,len(x)-1,300,dtype=int)];expected=pipe.predict_proba(probe)
    np.testing.assert_array_equal(expected,restored.predict_proba(probe));changed=probe.copy();changed[:,lock["mask_indices"]]=123456
    np.testing.assert_array_equal(expected,restored.predict_proba(changed))
    put(dst/"reference.json",dict(fold_id=name,model_sha256=sha(dst/"model.joblib"),model_path=str(dst/"model.joblib"),
        fit_rows=len(x),fit_seconds=seconds,raw_training_x_sha256=before,fit_identity_sha256=identity(f),
        canonical_classes=pipe["rf"].classes_.tolist(),RF_parameters=lock["RF_parameters"],mask_indices=lock["mask_indices"],
        paired_versions=paired,roundtrip_and_mask_invariance=True,**stats))
    seal(dst,lock);del restored,x;gc.collect()
    print(json.dumps(dict(stage="model_trained_audited_frozen",fold=name,fit_seconds=round(seconds,2))),flush=True)
    return pipe


def score(fold,device,role,pipe,reader,lock):
    name=fold["fold_id"];check_seal(OUT/"models"/name,lock)
    f,x=reader.cohort(fold,device,role);before=array_sha(x);values=predict_verified(pipe,x)
    if array_sha(x)!=before:raise ValueError("Prediction changed input")
    dst=OUT/"scores"/name/role/device;dst.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(dst/"scores.npz",**f,**values)
    put(dst/"identity.json",dict(fold_id=name,device=device,role=role,rows=len(x),raw_feature_sha256=before,
        model_sha256=sha(OUT/"models"/name/"model.joblib"),full_probability_reproduction=True,
        EVAL_cuts_frozen_before_access=cuts_ready(lock) if role=="EVAL" else None))
    seal(dst,lock);del x;gc.collect()
    print(json.dumps(dict(stage="score_frozen",fold=name,device=device,role=role,rows=len(f["classes"]))),flush=True)


def calibrate_all(lock):
    frozen=record(OUT/"all_models_CAL_scores_frozen.json")
    for relative,h in frozen["files"].items():
        if sha(OUT/relative)!=h:raise ValueError("Frozen model/CAL score changed")
    cuts=[];audits=[]
    for fold in lock["folds"]:
        scores=[];blocks=[];sources=sorted(fold["calibration_devices"])
        for i,device in enumerate(sources):
            f=load_npz(OUT/"scores"/fold["fold_id"]/"CAL"/device/"scores.npz")
            if np.any(f["classes"]!=0):raise ValueError("CAL must be benign")
            scores.append(f["scores"]);blocks.append(f["blocks"].astype(np.int64)+5*i)
        values=np.concatenate(scores);ids=np.concatenate(blocks);cut,constraints=calibrate(values,ids)
        audit=calibration_audit(values,ids,cut,constraints);audits.append(dict(fold_id=fold["fold_id"],**audit))
        for row in constraints:row.update(device=sources[row["block"]//5],source_block=row["block"]%5)
        cuts.append(dict(fold_id=fold["fold_id"],threshold=cut,threshold_hex=cut.hex(),source_devices=sources,
                         held_device=fold["evaluation_devices"][0],constraints=constraints))
    put(OUT/"cutoffs.json",cuts);put(OUT/"CAL_independent_audit.json",audits)
    save_record(OUT/"all_cutoffs_frozen.json",dict(execution_lock_digest=lock["sha256"],CAL_only=True,cuts=3,
        constraints=60,cutoffs_sha256=sha(OUT/"cutoffs.json"),before_any_EVAL_feature_access=True,
        models_CAL_freeze_sha256=sha(OUT/"all_models_CAL_scores_frozen.json")))
    print(json.dumps(dict(stage="all_three_CAL_cuts_frozen_before_EVAL",cuts=[{k:c[k] for k in ("fold_id","threshold")} for c in cuts])),flush=True)


def evaluate(lock):
    if not cuts_ready(lock):raise PermissionError("Cuts must be frozen")
    cuts=read(OUT/"cutoffs.json");old36=read(ROOT/"results/rf_benign_diversity_v36/cutoffs.json")
    anchor=read(ROOT/"results/rf_source_diversity_v34/cutoffs.json");old30=read(ROOT/"results/rf_binary_inner_v30/inner_cutoffs.json")
    old37=read(ROOT/"results/rf_benign_coverage_v37/cutoffs.json")
    records=[];paired={n:[] for n in ("primary","anchor","practical")};bundles={n:[] for n in paired};audits=[];reproduced=[]
    old_routes36=read(ROOT/"results/rf_benign_diversity_v36/route_metrics.json")
    old_routes37=read(ROOT/"results/rf_benign_coverage_v37/route_metrics.json")
    old_map={(v["fold_id"],v["label"]):v["path"] for v in lock["old_EVAL_scores"]}
    for fold in lock["folds"]:
        name=fold["fold_id"];held=fold["evaluation_devices"][0]
        current=load_npz(OUT/"scores"/name/"EVAL"/held/"scores.npz")
        data={label:load_npz(ROOT/old_map[name,label]) for label in ("A","B36","D37")};data["candidate"]=current
        for f in data.values():
            for key in META:np.testing.assert_array_equal(f[key],current[key])
        pick=lambda rows,arm:next(v["threshold"] for v in rows if v["fold_id"]==name and v.get("arm")==arm)
        thresholds=dict(candidate=next(v["threshold"] for v in cuts if v["fold_id"]==name),
            B36=pick(old36,"hybrid"),A=pick(anchor,"source2"),practical=pick(old30,"rf11"),D37=pick(old37,"coverage"))
        for method,label,threshold in [("candidate42","candidate",thresholds["candidate"]),("hybrid_CAL4","B36",thresholds["B36"]),
                ("source2_CAL4","A",thresholds["A"]),("source2_V30_CAL2","A",thresholds["practical"]),("coverage37_CAL4","D37",thresholds["D37"])]:
            f=data[label];metrics=summarize(f,f["scores"],f["closed_set"],f["candidate_class"],threshold)
            audits.append(dict(fold_id=name,method=method,**metric_audit(f,f["scores"],f["closed_set"],f["candidate_class"],threshold,metrics)))
            if label!="candidate":
                old=next(v for v in (old_routes37 if label=="D37" else old_routes36)
                         if v["fold_id"]==name and v["method"]==("coverage_CAL4" if label=="D37" else method))
                if old["metrics"]!=metrics or old["threshold"]!=threshold:raise ValueError("Old control/context metrics not reproduced")
                reproduced.append(dict(fold_id=name,method=method,exact_metrics=True))
            records.append(dict(fold_id=name,evaluation_device=held,method=method,threshold=threshold,metrics=metrics))
        for comparison,label,key in [("primary","B36","B36"),("anchor","A","A"),("practical","A","practical")]:
            for arm,f,cut in [("control",data[label],thresholds[key]),("coverage",current,thresholds["candidate"])]:
                paired[comparison].append(dict(fold_id=name,evaluation_device=held,arm=arm,threshold=cut,
                    metrics=summarize(f,f["scores"],f["closed_set"],f["candidate_class"],cut)))
            bundles[comparison].append(dict(device=held,frame=current,scores=[data[label]["scores"],current["scores"]],cutoffs=[thresholds[key],thresholds["candidate"]]))
    assessments={name:assess(rr) for name,rr in paired.items()}
    guards={name:guard_audit(paired[name],assessments[name]) for name in paired}
    intervals=[];draws={};bootstrap_audits=[]
    with threadpool_limits(limits=2):
        for comparison,b in bundles.items():
            rr,dd=bootstrap(b,2000)
            # Independently implemented, frozen V24 resampler reproduces all actual draws.
            legacy_rows,legacy_draws=legacy_bootstrap(b,2000)
            if set(dd)!=set(legacy_draws):raise ValueError("Bootstrap draw fields differ")
            for key in dd:np.testing.assert_array_equal(dd[key],legacy_draws[key])
            for row,old in zip(rr,legacy_rows):
                for key in ("CI95_lower","CI95_upper","valid_replicates"):
                    if row[key]!=old[key]:raise ValueError("Bootstrap interval differs")
                if row["delta_candidate_minus_control"]!=old["delta_coverage_minus_uniform"]:raise ValueError("Bootstrap point differs")
                row["comparison"]=comparison
            intervals.extend(rr);draws.update({comparison+"__"+k:v for k,v in dd.items()})
            bootstrap_audits.append(dict(comparison=comparison,status="passed",replicates=2000,all_draws_and_intervals_reproduced=True))
    decision=dict(primary_passed=assessments["primary"]["passed"],anchor_passed=assessments["anchor"]["passed"],
        practical_passed=assessments["practical"]["passed"],candidate_eligible_for_multiseed_validation=all(v["passed"] for v in assessments.values()),
        reference_changed=False,new_method_promoted=False,production_ready=False,posthoc_development=True)
    for name,obj in [("route_metrics",records),("paired_comparison_metrics",paired),("assessments",assessments),("decision",decision),
                     ("group_bootstrap_intervals",intervals),("independent_metric_audit",audits),("independent_guard_audit",guards),
                     ("old_control_context_reproduction",reproduced),("bootstrap_independent_audit",bootstrap_audits)]:put(OUT/(name+".json"),obj)
    np.savez_compressed(OUT/"group_bootstrap_draws.npz",**draws)
    print(json.dumps(dict(stage="evaluation_and_independent_audit_complete",decision=decision)),flush=True)


def run():
    lock=verify_lock()
    if OUT.exists():raise FileExistsError("Existing complete/partial real run preserved")
    OUT.mkdir()
    manifest=read(BASE/"revisions/P2_selection_001/input_manifest.json");frozen=read(BASE/"P2_selection_001/all_inputs_frozen.json")
    reader=StageReader(ROOT,manifest,frozen,lambda:cuts_ready(lock))
    try:
        reader.preflight_bytes()
        for fold in lock["folds"]:
            pipe=fit(fold,reader,lock)
            for device in fold["calibration_devices"]:score(fold,device,"CAL",pipe,reader,lock)
            del pipe;gc.collect()
        files={p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob("*")) if p.is_file()}
        save_record(OUT/"all_models_CAL_scores_frozen.json",dict(execution_lock_digest=lock["sha256"],files=files,new_models=3,new_CAL_scores=12,before_cutoffs=True))
        calibrate_all(lock)
        for fold in lock["folds"]:
            pipe=joblib.load(OUT/"models"/fold["fold_id"]/"model.joblib")
            score(fold,fold["evaluation_devices"][0],"EVAL",pipe,reader,lock);del pipe;gc.collect()
        save_record(OUT/"all_EVAL_scores_frozen.json",dict(execution_lock_digest=lock["sha256"],before_EVAL_metrics=True,
            cut_freeze_sha256=sha(OUT/"all_cutoffs_frozen.json"),files={p.relative_to(OUT).as_posix():sha(p) for p in (OUT/"scores").glob("*/EVAL/*/scores.npz")}))
        evaluate(lock)
        # Unlike the P2 finish receipt, this log explicitly records CAL/EVAL access.
        for relative in reader.verified:reader.checked(relative)
        put(OUT/"input_access.json",dict(events=reader.events,FIT_features_used=True,CAL_features_used=True,EVAL_features_used=True,
            all_EVAL_after_all_CAL_cuts_frozen=True,outer4_opened=False,cut_selection_uses_CAL_only=True))
        seal(OUT,lock)
    except BaseException as exc:
        if not (OUT/"input_access.json").exists():put(OUT/"input_access.json",dict(events=reader.events,stopped=True))
        put(OUT/"error.json",dict(type=type(exc).__name__,message=str(exc),partial_output_preserved=True));raise


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["prepare","run"]);a=p.parse_args()
    prepare() if a.action=="prepare" else run()
