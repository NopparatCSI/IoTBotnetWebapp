import numpy as np
from src.experiments.rf_benign_density_coverage_v42_p2.loader import BoundReader, sha, array_sha, fingerprints

META=("classes","devices","file_id","row_index","group_id","blocks")


def authorize(role,device,fold,cuts_frozen):
    if role not in ("CAL","EVAL"):
        raise PermissionError("Only declared CAL/EVAL cohort roles")
    expected=fold["calibration_devices"] if role=="CAL" else fold["evaluation_devices"]
    if device not in expected or (role=="CAL" and device in fold["evaluation_devices"]):
        raise PermissionError("Device is not authorized for this fold/role")
    if role=="EVAL" and not cuts_frozen:
        raise PermissionError("Freeze all three source-CAL cuts before EVAL access")


def identity(frame):
    import hashlib
    h=hashlib.sha256()
    for key in ("file_id","row_index","classes","devices"):
        h.update(key.encode());h.update(np.ascontiguousarray(frame[key]).tobytes())
    return h.hexdigest()


class StageReader(BoundReader):
    def __init__(self,root,manifest,frozen,cuts_proof):
        super().__init__(root,manifest)
        self.frozen=frozen
        self.cuts_proof=cuts_proof

    def cohort(self,fold,device,role):
        # Call proof before interpreting any held metadata or feature array.
        authorize(role,device,fold,self.cuts_proof() if role=="EVAL" else False)
        entry=next(e for e in self.frozen["cohorts_bound"] if e["device"]==device and e["role"]==role)
        path=self.checked(entry["rows_path"])
        if sha(path)!=entry["rows_file_sha256"]:raise ValueError("Cohort byte seal changed")
        self.events.append(dict(action="cohort_access_authorized",fold=fold["fold_id"],device=device,
                                role=role,all_CAL_cuts_frozen=role=="EVAL"))
        with np.load(path,allow_pickle=False) as data:frame={key:data[key] for key in META}
        ident=entry["identity"]
        if identity(frame)!=ident["identity_sha256"]:raise ValueError("Cohort identity changed")
        target_role={"CAL":1,"EVAL":2}[role]
        if np.any(self.groups()["role"][frame["group_id"]]!=target_role):
            raise PermissionError("Cohort global role changed")
        if np.any(frame["devices"]!=self.codes.index(device)) or (role=="CAL" and np.any(frame["classes"]!=0)):
            raise PermissionError("Unexpected cohort device/class")
        for fid in np.unique(frame["file_id"]):
            record=self.records.get(int(fid))
            if record is None or record["device_id"]!=device:raise PermissionError("Cohort source file changed")
            mask=frame["file_id"]==fid;a=self.assignment(fid)
            at=np.searchsorted(a["row_index"],frame["row_index"][mask])
            if (np.any(at>=len(a["row_index"])) or not np.array_equal(a["row_index"][at],frame["row_index"][mask])
                    or np.any(a["role"][at]!=target_role)
                    or not np.array_equal(a["group_id"][at],frame["group_id"][mask])
                    or not np.array_equal(a["block"][at],frame["blocks"][mask])
                    or np.any(frame["classes"][mask]!=record["class_index"])):
                raise PermissionError("Cohort assignment identity changed")
        x=np.empty((len(frame["classes"]),115),np.float32)
        for fid in np.unique(frame["file_id"]):
            record=self.records[int(fid)];take=np.flatnonzero(frame["file_id"]==fid)
            rows=np.load(self.checked(record["cache_rows_path"]),mmap_mode="r",allow_pickle=False)
            try:
                at=np.searchsorted(rows,frame["row_index"][take])
                if np.any(at>=len(rows)) or not np.array_equal(rows[at],frame["row_index"][take]):
                    raise PermissionError("Cohort cache rows changed")
                values=np.load(self.checked(record["feature_path"]),mmap_mode="r",allow_pickle=False)
                try:
                    if values.dtype!=np.float32 or values.shape!=(len(rows),115):raise ValueError("Feature schema changed")
                    x[take]=values[at]
                finally:values._mmap.close()
            finally:rows._mmap.close()
            self.events.append(dict(action="cohort_feature_rows_read",fold=fold["fold_id"],device=device,
                                    role=role,rows=len(take),file_id=int(fid),global_role=target_role,
                                    all_CAL_cuts_frozen=role=="EVAL"))
        if not np.isfinite(x).all() or array_sha(x)!=ident["raw_feature_sha256"]:
            raise ValueError("Cohort features changed")
        masked=x.copy();masked[:,:30]=0
        np.testing.assert_array_equal(fingerprints(masked),self.groups()["hashes"][frame["group_id"]])
        return frame,x
