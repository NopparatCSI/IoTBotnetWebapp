"""P1-only access barrier and exclusive, hash-verified stage storage."""
from pathlib import Path
import hashlib
import json


def file_sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_environment(expected_runtime, actual_runtime, bindings):
    if expected_runtime != actual_runtime:
        raise ValueError("Frozen runtime mismatch")
    for path, expected in bindings.items():
        if file_sha(path) != expected:
            raise ValueError("Frozen input/code hash mismatch: " + str(path))


class AccessGate:
    """This implementation stage deliberately has no capability to open real FIT."""
    def __init__(self):
        self.events = []

    def request(self, role, *, synthetic, cuts_frozen=False, operation="features"):
        if role not in {"FIT", "CAL", "EVAL"}:
            raise ValueError("Unknown data role")
        if not synthetic:
            self.events.append(dict(role=role, action="denied", reason="P1_synthetic_only"))
            raise PermissionError("P1 cannot access real FIT/CAL/EVAL; a P2 revision is required")
        if operation == "selector" and role != "FIT":
            raise PermissionError("CAL/EVAL may not enter selector")
        if operation == "calibrate" and role != "CAL":
            raise PermissionError("Only source CAL may calibrate")
        if role == "EVAL" and not cuts_frozen:
            raise PermissionError("Freeze CAL cuts before EVAL features/scoring")
        if operation not in {"selector", "calibrate", "features", "score"}:
            raise ValueError("Unknown operation")
        self.events.append(dict(role=role, action="synthetic_allowed", operation=operation))

    def load(self, role, callback, *, synthetic, cuts_frozen=False, operation="features"):
        self.request(role, synthetic=synthetic, cuts_frozen=cuts_frozen, operation=operation)
        return callback()


def create_stage(path, workspace, *, resume=False, lock_sha=None):
    path, workspace = Path(path).resolve(), Path(workspace).resolve()
    if path == workspace or not path.is_relative_to(workspace):
        raise ValueError("Stage must be inside intended workspace")
    if not path.exists():
        if resume:
            raise FileNotFoundError("No sealed stage to resume")
        path.mkdir(parents=True, exist_ok=False)
        return path
    if not resume:
        raise FileExistsError("Existing stage preserved")
    manifest_path = path / "completion.json"
    if not manifest_path.is_file():
        raise ValueError("Partial stage preserved; cannot resume")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["lock_sha"] != lock_sha:
        raise ValueError("Stage lock changed")
    actual = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    if actual != set(manifest["files"]) | {"completion.json"}:
        raise ValueError("Unexpected or missing stage files")
    for relative, expected in manifest["files"].items():
        target = (path / relative).resolve()
        if not target.is_relative_to(path) or file_sha(target) != expected:
            raise ValueError("Stage artifact mismatch")
    return path


def seal_stage(path, lock_sha):
    path = Path(path).resolve()
    files = {}
    for p in sorted(path.rglob("*")):
        if p.is_symlink():
            raise ValueError("Stage artifacts may not be symlinks")
        if p.is_file():
            files[p.relative_to(path).as_posix()] = file_sha(p)
    with (path / "completion.json").open("x", encoding="utf-8") as stream:
        json.dump(dict(lock_sha=lock_sha, files=files), stream, sort_keys=True, indent=2)

