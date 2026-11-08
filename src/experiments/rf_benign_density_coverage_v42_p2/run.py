"""Prepare SHA capabilities, then select/audit/freeze FIT. No model operations."""
from pathlib import Path
import argparse
import csv
import hashlib
import importlib.metadata
import json
import platform
import time
import numpy as np
from src.experiments.rf_benign_density_coverage_v42.selector import Pool, select, geometry, farthest_order
from src.experiments.rf_benign_density_coverage_v42.contracts import replace_benign_slots, diagnostics, validate_fold
from .loader import BoundReader, array_sha, sha
from .audit import audit_selection, audit_diagnostics

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "results/rf_benign_density_coverage_v42"
REV = BASE / "revisions/P2_selection_001"
OUT = BASE / "P2_selection_001"
META = ("classes", "devices", "file_id", "row_index", "group_id", "blocks")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def put(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)


def record(path):
    value = read(path)
    if value["sha256"] != digest({k:v for k,v in value.items() if k != "sha256"}):
        raise ValueError("Canonical record mismatch: " + str(path))
    return value


def runtime():
    return dict(python=platform.python_version(), numpy=importlib.metadata.version("numpy"),
                packages={n:importlib.metadata.version(n) for n in ("scikit-learn","joblib","scipy","threadpoolctl")})


def rel(path):
    path=Path(path)
    return (path if path.is_absolute() else ROOT/path).resolve().relative_to(ROOT).as_posix()


def prepare():
    if (REV/"execution_lock.json").exists() or OUT.exists():
        raise FileExistsError("P2 already prepared or partial output exists")
    tests=read(REV/"loader_unit_test_record.json")
    if tests["tests_run"]!=12 or tests["failures"] or tests["errors"] or not tests["successful"]:
        raise ValueError("P2 synthetic loader/auditor tests must pass first")
    p1=record(BASE/"revisions/P1_implementation_001/implementation_lock.json")
    if runtime()!=p1["tested_runtime"]:
        raise ValueError("P1 runtime mismatch")
    for name,h in p1["source_and_test_hashes"].items():
        if sha(ROOT/name)!=h:raise ValueError("Frozen P1 code changed")
    protected=read(BASE/"preparation/protected_parent_files.json")["files"]
    for item in protected:
        if sha(ROOT/item["path"])!=item["sha256"]:raise ValueError("Protected parent changed")
    parent=record(ROOT/"results/rf_benign_coverage_v37/experiment_lock.json")
    known={}
    for entries in (parent["cache_inputs"],parent["bindings"]):
        for name,h in entries.items():
            try:known[rel(name)]=h
            except ValueError:pass
    for name in ("rf_benign_coverage_v37","rf_benign_diversity_v36","rf_source_diversity_v34"):
        known.update(record(ROOT/"results"/name/"REPORT_MANIFEST.json")["files"])
    entries={}
    def bind(name,kind="byte_only",keys=(),expected=None):
        name=rel(name)
        h=expected or known.get(name)
        if h is None:raise ValueError("No parent SHA for "+name)
        if name in entries and entries[name]["sha256"]!=h:raise ValueError("Conflicting parent hashes")
        entries[name]=dict(sha256=h,kind=kind,allowed_keys=list(keys))
        return name
    def metadata_json(name):
        name=bind(name)
        if sha(ROOT/name)!=entries[name]["sha256"]:raise ValueError("Metadata changed")
        return read(ROOT/name)
    index=metadata_json("results/rf_inner_device_v4/train_device_features/index.json")
    codes=metadata_json("results/rf_source_diversity_v33/preparation_lock.json")["device_codes"]
    data_root=Path(metadata_json("results/multidevice_preparation_v1/implementation_lock.json")["data_root"])
    outer=metadata_json("results/multidevice_development_analysis_v1/diagnostics/inputs/fold_04_seed_44/split_manifest.json")
    features={int(item["file_id"]):item for item in index}
    inventory=[]
    classes=metadata_json("results/pattern_holdout_v23/preparation_lock.json")["classes"]
    for original in parent["files"]:
        item=dict(original);fid=item["file_id"];cache=features[fid]
        if (outer["devices"].get(item["device_id"])!="train"
                or item["device_id"] not in parent["original_train_devices"]
                or cache["source_file"]!=item["source_file"] or cache["source_sha256"]!=item["sha256"]):
            raise PermissionError("File is not an unchanged original train5 source")
        item["class_index"]=classes.index(item["class_id"])
        item["assignment_path"]=bind(f"results/pattern_holdout_v23/assignments/file_{fid:03d}/rows.npz","metadata_npz",["row_index","group_id","role","block"])
        folder=Path(cache["folder"])
        for basename,kind in (("rows.npy","metadata_npy"),("x.npy","FIT_row_scoped_feature_cache"),("hash32.npy","byte_only")):
            name=bind(folder/basename,kind)
            if entries[name]["sha256"]!=cache["files"][basename]:raise ValueError("Cache identity mismatch")
            if basename=="x.npy":item["feature_path"]=name
            if basename=="rows.npy":item["cache_rows_path"]=name
        bind(data_root/item["source_file"],expected=item["sha256"])
        inventory.append(item)
    groups_path=bind("results/pattern_holdout_v23/groups/groups.npz","metadata_npz",["role","hashes"])
    for device in parent["original_train_devices"]:
        prefix=f"results/rf_benign_coverage_v37/benign_selection/{device}"
        bind(prefix+"/pool_rows.npz","metadata_npz",META)
        bind(prefix+"/geometry_and_order.npz","FIT_derived_geometry_npz",["group_ids","representative_positions","z","order"])
        bind(prefix+"/identity.json")
        for role in (["CAL","EVAL"] if device in {f["evaluation_devices"][0] for f in parent["folds"]} else ["CAL"]):
            for name in ("rows.npz","identity.json","completion.json"):
                bind(f"results/rf_source_diversity_v34/cohorts/{device}/{role}/{name}")
    for fold in parent["folds"]:
        validate_fold(fold)
        for version in (36,37):
            prefix=f"results/{'rf_benign_diversity' if version==36 else 'rf_benign_coverage'}_v{version}/samples/{fold['fold_id']}"
            bind(prefix+"/rows.npz","metadata_npz",META);bind(prefix+"/identity.json")
    manifest=dict(version=42,stage="P2_FIT_only",original_train_devices=parent["original_train_devices"],
                  device_codes=codes,inventory=inventory,groups_path=groups_path,folds=parent["folds"],
                  entries=entries,model_loading_permitted=False,CAL_EVAL_feature_access_permitted=False,
                  hash_entire_cache_bytes=True,feature_interpretation_scope="validated_role0_rows_only")
    put(REV/"input_manifest.json",manifest)
    sources=[*sorted((ROOT/"src/experiments/rf_benign_density_coverage_v42_p2").glob("*.py")),
             *sorted((ROOT/"tests/experiments/rf_benign_density_coverage_v42_p2").glob("*.py"))]
    lock=dict(version=42,stage="P2_locked_before_real_FIT_access",input_manifest_sha256=sha(REV/"input_manifest.json"),
              source_and_test_hashes={rel(p):sha(p) for p in sources},P1_lock_sha256=sha(BASE/"revisions/P1_implementation_001/implementation_lock.json"),
              runtime=runtime(),dataset_changes_permitted=False,new_training_permitted=False,
              CAL_EVAL_features_permitted=False,real_FIT_selection_authorized=True,
              synthetic_test_receipt_sha256=sha(REV/"loader_unit_test_record.json"))
    lock["sha256"]=digest(lock);put(REV/"execution_lock.json",lock)
    print(json.dumps(dict(stage="P2_prepared_before_arrays",bound_files=len(entries),source_files=len(sources))),flush=True)


def frame_identity(frame):
    h=hashlib.sha256()
    for key in ("file_id","row_index","classes","devices"):
        h.update(key.encode());h.update(np.ascontiguousarray(frame[key]).tobytes())
    return h.hexdigest()


def seal(folder,lock):
    files={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}
    value=dict(execution_lock_digest=lock["sha256"],files=files);value["sha256"]=digest(value)
    put(folder/"completion.json",value)


def run():
    lock=record(REV/"execution_lock.json")
    if runtime()!=lock["runtime"] or sha(REV/"input_manifest.json")!=lock["input_manifest_sha256"]:
        raise ValueError("P2 runtime/input manifest changed")
    for name,h in lock["source_and_test_hashes"].items():
        if sha(ROOT/name)!=h:raise ValueError("P2 implementation changed")
    if OUT.exists():raise FileExistsError("Existing P2 results preserved")
    OUT.mkdir()
    manifest=read(REV/"input_manifest.json");reader=BoundReader(ROOT,manifest)
    try:
        reader.preflight_bytes()
        print(json.dumps(dict(stage="all_parent_bytes_verified",files=len(manifest["entries"]))),flush=True)
        frames={}
        for version in (36,37):
            for fold in manifest["folds"]:
                name=fold["fold_id"];prefix=f"results/{'rf_benign_diversity' if version==36 else 'rf_benign_coverage'}_v{version}/samples/{name}"
                f=reader.metadata(prefix+"/rows.npz",META);reader.validate_frame(f)
                identity=read(reader.checked(prefix+"/identity.json"))
                if frame_identity(f)!=identity["identity_sha256"]:raise ValueError("Parent FIT identity mismatch")
                frames[version,name]=f
        selected={};source_data={};units={};audit_rows=[]
        for device in manifest["original_train_devices"]:
            start=time.monotonic();item=next(v for v in manifest["inventory"] if v["device_id"]==device and v["class_index"]==0)
            assignment=reader.assignment(item["file_id"]);at=np.flatnonzero(assignment["role"]==0);n=len(at)
            f=dict(classes=np.zeros(n,np.uint8),devices=np.full(n,manifest["device_codes"].index(device),np.uint8),
                   file_id=np.full(n,item["file_id"],np.uint16),row_index=assignment["row_index"][at],
                   group_id=assignment["group_id"][at],blocks=assignment["block"][at])
            x=reader.fit_features(f)
            prefix=f"results/rf_benign_coverage_v37/benign_selection/{device}"
            old_pool=reader.metadata(prefix+"/pool_rows.npz",META)
            for key in META:np.testing.assert_array_equal(f[key],old_pool[key])
            identity=read(reader.checked(prefix+"/identity.json"))
            if array_sha(x)!=identity["raw_feature_sha256"]:raise ValueError("Source FIT feature SHA mismatch")
            ids,first,z=geometry(x,f["group_id"])
            old_geometry=reader.metadata(prefix+"/geometry_and_order.npz",["group_ids","representative_positions","z","order"])
            for new,old in ((ids,old_geometry["group_ids"]),(first,old_geometry["representative_positions"]),(z,old_geometry["z"])):
                np.testing.assert_array_equal(new,old)
            order=farthest_order(z,identity["max_quota"])
            np.testing.assert_array_equal(order,old_geometry["order"])
            if array_sha(z)!=identity["geometry_sha256"]:raise ValueError("Geometry SHA mismatch")
            folder=OUT/"benign_selection"/device;folder.mkdir(parents=True)
            np.savez_compressed(folder/"pool_rows.npz",**f)
            np.savez_compressed(folder/"geometry_and_order.npz",group_ids=ids,representative_positions=first,z=z,order=order)
            put(folder/"identity.json",dict(identity,V37_pool_and_geometry_and_full_ranking_reproduced=True))
            p=Pool(x,f["group_id"],f["row_index"],np.zeros(n,np.uint8),f["classes"],f["devices"],f["file_id"],manifest["device_codes"].index(device))
            source_data[device]=(f,ids,z)
            for q in identity["quotas"]:
                result=select(p,q);audit=audit_selection(p,q,result)
                positions=np.searchsorted(f["row_index"],result["selected_rows"])
                np.testing.assert_array_equal(f["row_index"][positions],result["selected_rows"])
                chosen={key:f[key][positions] for key in META};reader.validate_frame(chosen)
                dest=folder/f"q_{q}";dest.mkdir()
                np.savez_compressed(dest/"selected_rows.npz",**chosen)
                serial={key:value for key,value in result.items() if key!="geometry"}
                serial["source_geometry_sha256"]=array_sha(z)
                put(dest/"selection.json",serial);put(dest/"independent_audit.json",audit)
                selected[device,q]=chosen;audit_rows.append(dict(device=device,quota=q,**audit))
            seal(folder,lock);units[folder.relative_to(OUT).as_posix()]=sha(folder/"completion.json")
            print(json.dumps(dict(stage="source_selection_audited_frozen",device=device,pool_rows=n,patterns=len(ids),quotas=identity["quotas"],seconds=round(time.monotonic()-start,2))),flush=True)
        samples={};diagnostic_rows=[];diagnostic_cache={}
        for fold in manifest["folds"]:
            name=fold["fold_id"];before=frames[36,name];replacements={}
            for device in fold["fit_devices"]:
                code=manifest["device_codes"].index(device);mask=(before["classes"]==0)&(before["devices"]==code)
                q=int(mask.sum());replacements[code]=selected[device,q]
                source,ids,z=source_data[device];population=np.array([np.sum(source["group_id"]==g) for g in ids])
                for arm,groups in (("V36",before["group_id"][mask]),("V37",frames[37,name]["group_id"][mask]),("V42",selected[device,q]["group_id"])):
                    positions=np.searchsorted(ids,groups)
                    np.testing.assert_array_equal(ids[positions],groups)
                    mass=np.bincount(positions,minlength=len(ids));key=device,array_sha(mass)
                    if key not in diagnostic_cache:
                        measured=diagnostics(z,population,mass);audit_diagnostics(z,population,mass,measured)
                        diagnostic_cache[key]=measured
                    diagnostic_rows.append(dict(fold_id=name,device=device,quota=q,arm=arm,
                        selected_patterns=int(np.count_nonzero(mass)),**diagnostic_cache[key],independently_audited=True))
            f=replace_benign_slots(before,replacements);reader.validate_frame(f)
            if np.any(f["devices"]==manifest["device_codes"].index(fold["evaluation_devices"][0])):
                raise PermissionError("Held device entered training")
            for key in META:np.testing.assert_array_equal(f[key][before["classes"]!=0],before[key][before["classes"]!=0])
            np.testing.assert_array_equal(f["classes"],before["classes"])
            if np.sum(f["classes"]==0)!=5198:raise ValueError("Benign budget changed")
            samples[name]=f
        # Freeze chosen row identities before binding any CAL/EVAL cohorts.
        put(OUT/"all_benign_selections_frozen.json",dict(execution_lock_digest=lock["sha256"],source_units=units,
            samples_metadata_sha256={name:{key:array_sha(value) for key,value in f.items()} for name,f in samples.items()},
            before_CAL_EVAL_feature_access=True,before_first_fit=True,selection_audits=audit_rows))
        print('{"stage":"all_benign_choices_frozen_before_cohort_binding"}',flush=True)
        sample_units={};readiness=[]
        for fold in manifest["folds"]:
            name=fold["fold_id"];f=samples[name];x=reader.fit_features(f)
            dest=OUT/"samples"/name;dest.mkdir(parents=True)
            np.savez_compressed(dest/"rows.npz",**f)
            classes=read(reader.checked("results/pattern_holdout_v23/preparation_lock.json"))["classes"]
            counts={cls:int(np.sum(f["classes"]==i)) for i,cls in enumerate(classes)}
            identity=dict(rows=len(x),groups=len(np.unique(f["group_id"])),role=0,identity_sha256=frame_identity(f),
                          raw_feature_sha256=array_sha(x),class_counts=counts,attack_slots_exact=True,
                          held_device_excluded=True,benign_rows=5198)
            if len(x)!=len(frames[36,name]["classes"]):raise ValueError("Total row count changed")
            put(dest/"identity.json",identity);seal(dest,lock)
            sample_units[dest.relative_to(OUT).as_posix()]=sha(dest/"completion.json")
            readiness.append(dict(fold_id=name,held_device=fold["evaluation_devices"][0],**identity))
            print(json.dumps(dict(stage="FIT_sample_features_audited_frozen",fold=name,rows=len(x))),flush=True)
        cohorts=[];block_rows=[]
        for device in manifest["original_train_devices"]:
            benign=next(v for v in manifest["inventory"] if v["device_id"]==device and v["class_index"]==0)
            assignment=reader.assignment(benign["file_id"])
            for block in range(5):
                count=int(np.sum((assignment["role"]==1)&(assignment["block"]==block)))
                if count<1000:raise ValueError("Old source CAL metadata support insufficient")
                block_rows.append(dict(device=device,block=block,rows=count))
            roles=["CAL","EVAL"] if device in {f["evaluation_devices"][0] for f in manifest["folds"]} else ["CAL"]
            for role in roles:
                prefix=f"results/rf_source_diversity_v34/cohorts/{device}/{role}"
                identity=read(reader.checked(prefix+"/identity.json"))
                if identity["role"]!={"CAL":1,"EVAL":2}[role]:raise ValueError("Cohort role changed")
                cohorts.append(dict(device=device,role=role,rows_path=prefix+"/rows.npz",
                    rows_file_sha256=manifest["entries"][prefix+"/rows.npz"]["sha256"],identity_path=prefix+"/identity.json",
                    identity_file_sha256=manifest["entries"][prefix+"/identity.json"]["sha256"],identity=identity,
                    access="byte_hash_and_identity_JSON_only_no_feature_or_row_array_load"))
        put(OUT/"FIT_geometry_coverage.json",diagnostic_rows)
        with (OUT/"FIT_geometry_coverage.csv").open("x",encoding="utf-8-sig",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=list(diagnostic_rows[0]));writer.writeheader();writer.writerows(diagnostic_rows)
        put(OUT/"readiness.json",readiness);put(OUT/"source_CAL_metadata_support.json",block_rows)
        put(OUT/"all_inputs_frozen.json",dict(execution_lock_digest=lock["sha256"],sample_units=sample_units,
            cohorts_bound=cohorts,input_units=11,samples=3,CAL_cohorts=5,EVAL_cohorts=3,
            all_FIT_roles_and_fingerprints_checked=True,global_FIT_CAL_EVAL_roles_disjoint=True,
            cohort_feature_access=False,before_first_fit=True,source_CAL_only=True))
        put(OUT/"input_access.json",reader.finish())
        seal(OUT,lock)
        print(json.dumps(dict(stage="P2_FIT_selection_complete_audited_frozen",samples=3,sources=5,source_quota_selections=len(selected),diagnostic_rows=len(diagnostic_rows),new_models=0,CAL_EVAL_feature_rows=0)),flush=True)
    except BaseException as exc:
        if not (OUT/"input_access.json").exists():put(OUT/"input_access.json",dict(events=reader.events,stopped=True))
        put(OUT/"error.json",dict(type=type(exc).__name__,message=str(exc),partial_output_preserved=True))
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("action",choices=["prepare","select"])
    args=parser.parse_args();prepare() if args.action=="prepare" else run()
