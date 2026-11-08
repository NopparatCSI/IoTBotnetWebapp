"""Development access first; held-out test opens only after a verified seal."""
from pathlib import PurePosixPath

from .benchmark_protocol import check_seal, sha256
from .common import read_json
from .pilot_data import PilotData, create_cache, load_cache


class BenchmarkData(PilotData):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._seal = None
        self._artifacts = None

    def unlock_test(self, artifacts, seal):
        check_seal(artifacts, seal)
        context = read_json(artifacts / "run_context.json")
        if (context["split_manifest_sha256"] != self.manifest["sha256"]
                or context["devices"] != self.manifest["devices"]
                or context["fold_id"] != self.manifest["fold_id"]
                or context["seed"] != self.manifest["seed"]
                or context["row_manifest_sha256"] != sha256(self.arrays.zip.filename)):
            raise ValueError("Frozen artifacts belong to different row identities/fold/seed")
        self._artifacts, self._seal = artifacts, seal

    def guard(self, source):
        path = PurePosixPath(source)
        if path.is_absolute() or ".." in path.parts or "\\" in source or source not in self.inventory:
            raise ValueError("Unknown or unsafe source path")
        if self.manifest["devices"][path.parts[0]] == "test":
            if self._seal is None:
                raise PermissionError("Held-out test cannot open before model/threshold seal")
            check_seal(self._artifacts, self._seal)

    def test_cache(self):
        entries = [e for e in self.manifest["entries"] if e["role"] == "test"]
        # Check permissions before allocating cache or opening a test CSV.
        for entry in entries:
            self.guard(entry["source_file"])
        cache = create_cache(self.output / "cache" / "test", sum(e["count"] for e in entries))
        offset = 0
        for entry in entries:
            source = entry["source_file"]
            for indices, values in self.chunks(source):
                offset = self.append(cache, offset, values, indices, entry,
                                     self.inventory[source]["file_id"], self.devices.index(entry["device_id"]))
        if offset != len(cache["x"]):
            raise ValueError("Test coverage differs from frozen manifest")
        check_seal(self._artifacts, self._seal)
        for array in cache.values():
            array.flush()
        return load_cache(self.output / "cache" / "test")
