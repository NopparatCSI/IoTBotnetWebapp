"""Bounded-memory data access with an explicit test-device guard and SHA binding."""
import csv
import hashlib
from itertools import islice
from pathlib import Path

import numpy as np

from .common import CLASSES, read_json, write_json
from .data_inventory import numeric_block
from .overlap import fingerprints


def create_cache(directory, size):
    directory.mkdir(parents=True)
    specs = dict(x=(np.float32, (size, 115)), classes=(np.uint8, (size,)),
                 devices=(np.uint8, (size,)), file_id=(np.uint16, (size,)), row_index=(np.int64, (size,)),
                 hash64=("V16", (size,)), hash32=("V16", (size,)))
    return {name: np.lib.format.open_memmap(directory / f"{name}.npy", mode="w+", dtype=dtype, shape=shape)
            for name, (dtype, shape) in specs.items()}


def load_cache(directory):
    return {p.stem: np.load(p, mmap_mode="r", allow_pickle=False) for p in Path(directory).glob("*.npy")}


class PilotData:
    def __init__(self, data_root, manifest, rows_path, inventory, feature_names, output, chunk_rows=5000):
        self.root, self.manifest, self.output = Path(data_root), manifest, Path(output)
        self.arrays = np.load(rows_path, allow_pickle=False)
        self.inventory = {r["source_file"]: r for r in inventory}
        self.features = feature_names
        self.devices = sorted(manifest["devices"])
        self.chunk_rows = chunk_rows
        self.accesses = []

    def guard(self, source):
        device = source.split("/")[0]
        if self.manifest["devices"][device] == "test":
            raise PermissionError("Test features are forbidden during this pilot")

    def chunks(self, source):
        self.guard(source)
        expected = self.inventory[source]
        path = self.root / source
        before = path.stat()
        sha, offset, valid_count = hashlib.sha256(), 0, 0
        with path.open("rb") as f:
            raw_header = f.readline()
            sha.update(raw_header)
            if next(csv.reader([raw_header.decode("utf-8-sig").strip()])) != self.features:
                raise ValueError(f"Schema mismatch: {source}")
            while lines := list(islice(f, self.chunk_rows)):
                sha.update(b"".join(lines))
                local, values, invalid = numeric_block(lines, 115)
                valid_count += len(local)
                yield offset + local, values
                offset += len(lines)
        after = path.stat()
        if ((before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
                or sha.hexdigest() != expected["sha256"] or offset != int(expected["row_count"])
                or valid_count != int(expected["valid_rows"])):
            raise ValueError(f"Source provenance/count changed: {source}")
        self.accesses.append(dict(source_file=source, role=self.manifest["devices"][source.split("/")[0]],
                                  sha256=sha.hexdigest(), valid_rows=valid_count, raw_rows=offset))
        self.record_access()

    def record_access(self):
        write_json(self.output / "data_access_log.json",
                   dict(test_features_read=any(r["role"] == "test" for r in self.accesses), reads=self.accesses))

    @staticmethod
    def append(cache, offset, values, indices, entry, file_id, device_id):
        n = len(values)
        if not n:
            return offset
        end = offset + n
        cache["x"][offset:end] = values.astype(np.float32)
        cache["classes"][offset:end] = CLASSES.index(entry["class_id"])
        cache["devices"][offset:end] = device_id
        cache["file_id"][offset:end] = file_id
        cache["row_index"][offset:end] = indices
        cache["hash64"][offset:end] = fingerprints(values, "<f8")
        cache["hash32"][offset:end] = fingerprints(values, "<f4")
        return end

    def train_caches(self):
        uses = ("rf_train", "ae_fit", "ae_stop")
        entries = [e for e in self.manifest["entries"] if e["role"] == "train" and e["use"] in uses]
        caches = {u: create_cache(self.output / "cache" / u, sum(e["count"] for e in entries if e["use"] == u)) for u in uses}
        offsets = {u: 0 for u in uses}
        for source in sorted({e["source_file"] for e in entries}):
            groups = [e for e in entries if e["source_file"] == source]
            selections = {e["use"]: self.arrays[e["rows_key"]] for e in groups}
            for indices, values in self.chunks(source):
                for entry in groups:
                    u = entry["use"]
                    selected = selections[u]
                    at = np.searchsorted(selected, indices)
                    mask = at < len(selected)
                    mask[mask] &= selected[at[mask]] == indices[mask]
                    offsets[u] = self.append(caches[u], offsets[u], values[mask], indices[mask], entry,
                                             self.inventory[source]["file_id"], self.devices.index(entry["device_id"]))
            print(f"Train cache: {source}", flush=True)
        for u in uses:
            if offsets[u] != len(caches[u]["x"]):
                raise ValueError(f"Selected row identities no longer match: {u}")
            for array in caches[u].values():
                array.flush()
        return {u: load_cache(self.output / "cache" / u) for u in uses}

    def validation_cache(self, role):
        if role not in ("validation_model", "validation_threshold"):
            raise PermissionError("Only validation roles can be cached by this pilot")
        entries = [e for e in self.manifest["entries"] if e["role"] == role]
        cache = create_cache(self.output / "cache" / role, sum(e["count"] for e in entries))
        offset = 0
        for entry in entries:
            source = entry["source_file"]
            for indices, values in self.chunks(source):
                offset = self.append(cache, offset, values, indices, entry,
                                     self.inventory[source]["file_id"], self.devices.index(entry["device_id"]))
        if offset != len(cache["x"]):
            raise ValueError("Validation coverage changed")
        for array in cache.values():
            array.flush()
        return load_cache(self.output / "cache" / role)
