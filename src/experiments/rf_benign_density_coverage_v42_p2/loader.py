from pathlib import Path
import hashlib
import json
import numpy as np


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def array_sha(x):
    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()


def fingerprints(x):
    values = np.ascontiguousarray(x, dtype="<f4").copy()
    values[values == 0] = 0
    return np.array([hashlib.blake2b(row.tobytes(), digest_size=16).digest() for row in values], dtype="V16")


class BoundReader:
    """Allowlisted immutable bytes, role metadata, and row-scoped FIT features."""
    def __init__(self, root, manifest):
        self.root = Path(root).resolve()
        self.manifest = manifest
        self.entries = manifest["entries"]
        self.records = {int(f["file_id"]): f for f in manifest["inventory"]}
        self.codes = manifest["device_codes"]
        self.verified = {}
        self.metadata_cache = {}
        self.events = []
        self.global_groups = None

    def checked(self, relative):
        if relative not in self.entries:
            raise PermissionError("Input is not bound: " + relative)
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root):
            raise PermissionError("Input escaped project root")
        before = path.stat()
        stamp = (before.st_size, before.st_mtime_ns)
        if relative not in self.verified:
            if sha(path) != self.entries[relative]["sha256"]:
                raise ValueError("Input SHA mismatch: " + relative)
            after = path.stat()
            if stamp != (after.st_size, after.st_mtime_ns):
                raise ValueError("Input changed while hashing")
            self.verified[relative] = stamp
            self.events.append(dict(action="byte_SHA_verified", path=relative, numerical_values_accessed=False))
        elif self.verified[relative] != stamp:
            raise ValueError("Previously verified input changed")
        return path

    def preflight_bytes(self):
        for relative in self.entries:
            self.checked(relative)

    def metadata(self, relative, keys):
        item = self.entries.get(relative, {})
        if item.get("kind") not in {"metadata_npz", "FIT_derived_geometry_npz"} or not set(keys) <= set(item.get("allowed_keys", [])):
            raise PermissionError("Not permitted metadata fields")
        path = self.checked(relative)
        cache_key = relative, tuple(keys)
        if cache_key not in self.metadata_cache:
            with np.load(path, allow_pickle=False) as data:
                self.metadata_cache[cache_key] = {key: data[key] for key in keys}
            derived = item["kind"] == "FIT_derived_geometry_npz"
            self.events.append(dict(action="derived_FIT_geometry_read" if derived else "role_or_row_metadata_read",
                                    path=relative, keys=list(keys), feature_values_accessed=False,
                                    FIT_derived_geometry_accessed=derived))
        return self.metadata_cache[cache_key]

    def groups(self):
        if self.global_groups is None:
            self.global_groups = self.metadata(self.manifest["groups_path"], ["role", "hashes"])
        return self.global_groups

    def assignment(self, fid):
        record = self.records.get(int(fid))
        if record is None:
            raise PermissionError("File outside original train5")
        return self.metadata(record["assignment_path"], ["row_index", "group_id", "role", "block"])

    def validate_frame(self, frame):
        required = {"classes", "devices", "file_id", "row_index", "group_id", "blocks"}
        if set(frame) != required:
            raise ValueError("Canonical FIT metadata required")
        n = len(frame["classes"])
        if not n or any(np.asarray(v).shape != (n,) or np.asarray(v).dtype.kind not in "iu"
                        or np.any(np.asarray(v) < 0) for v in frame.values()):
            raise ValueError("Nonempty aligned integer FIT metadata required")
        groups = self.groups()
        if (np.any(frame["group_id"] >= len(groups["role"]))
                or np.any(groups["role"][frame["group_id"]] != 0)):
            raise PermissionError("Requested group is not FIT")
        identities = np.rec.fromarrays([frame["file_id"], frame["row_index"]])
        if len(np.unique(identities)) != n:
            raise ValueError("Duplicate raw identity")
        for fid in np.unique(frame["file_id"]):
            record = self.records.get(int(fid))
            if record is None or record["device_id"] not in self.manifest["original_train_devices"]:
                raise PermissionError("File/device outside allowed sources")
            take = frame["file_id"] == fid
            assignment = self.assignment(fid)
            rows = assignment["row_index"]
            at = np.searchsorted(rows, frame["row_index"][take])
            if np.any(at >= len(rows)) or not np.array_equal(rows[at], frame["row_index"][take]):
                raise PermissionError("Requested raw row missing")
            if (np.any(assignment["role"][at] != 0)
                    or not np.array_equal(assignment["group_id"][at], frame["group_id"][take])
                    or not np.array_equal(assignment["block"][at], frame["blocks"][take])
                    or np.any(frame["classes"][take] != record["class_index"])
                    or np.any(frame["devices"][take] != self.codes.index(record["device_id"]))):
                raise PermissionError("FIT row/group/class/device identity mismatch")

    def fit_features(self, frame, *, role="FIT"):
        if role != "FIT":
            raise PermissionError("P2 does not read CAL/EVAL features")
        self.validate_frame(frame)  # Must finish before any feature mapping.
        x = np.empty((len(frame["classes"]), 115), np.float32)
        for fid in np.unique(frame["file_id"]):
            record = self.records[int(fid)]
            feature_path = record["feature_path"]
            rows_path = record["cache_rows_path"]
            if self.entries[feature_path]["kind"] != "FIT_row_scoped_feature_cache":
                raise PermissionError("Not a row-scoped feature capability")
            if self.entries[rows_path]["kind"] != "metadata_npy":
                raise PermissionError("Not a permitted raw-row index")
            rows = np.load(self.checked(rows_path), mmap_mode="r", allow_pickle=False)
            take = np.flatnonzero(frame["file_id"] == fid)
            requested = frame["row_index"][take]
            at = np.searchsorted(rows, requested)
            try:
                if rows.ndim != 1 or rows.dtype.kind not in "iu" or np.any(rows[:-1] >= rows[1:]):
                    raise ValueError("Invalid cache raw-row ordering")
                if np.any(at >= len(rows)) or not np.array_equal(rows[at], requested):
                    raise PermissionError("Cache raw rows do not match request")
                values = np.load(self.checked(feature_path), mmap_mode="r", allow_pickle=False)
                try:
                    if values.dtype != np.float32 or values.shape != (len(rows), 115):
                        raise ValueError("Feature cache schema/dtype changed")
                    x[take] = values[at]  # Only role-validated FIT rows are interpreted.
                finally:
                    values._mmap.close()
            finally:
                rows._mmap.close()
            self.events.append(dict(action="FIT_feature_rows_read", file_id=int(fid), path=feature_path,
                                    rows=len(take), requested_role=0, global_roles_verified=[0],
                                    raw_rows_sha256=array_sha(requested), cache_can_contain_other_roles=True))
        if not np.isfinite(x).all():
            raise ValueError("Nonfinite FIT values")
        masked = x.copy()
        masked[:, :30] = 0
        if not np.array_equal(fingerprints(masked), self.groups()["hashes"][frame["group_id"]]):
            raise ValueError("V23 masked85 fingerprints changed")
        return x

    def finish(self):
        for relative in self.verified:
            self.checked(relative)
        return dict(events=self.events, byte_SHA_verified_files=len(self.verified),
                    interpreted_feature_roles=[0], CAL_feature_rows=0, EVAL_feature_rows=0,
                    model_objects_loaded=0, raw_CSV_parsed=False)
