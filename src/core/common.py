from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ["benign", "gafgyt_combo", "gafgyt_junk", "gafgyt_scan", "gafgyt_tcp",
           "gafgyt_udp", "mirai_ack", "mirai_scan", "mirai_syn", "mirai_udp", "mirai_udpplain"]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_csv(path, records, fields=None):
    records = list(records)
    fields = fields or (list(records[0]) if records else [])
    with Path(path).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def file_identity(path, root):
    relative = path.relative_to(root)
    parts = relative.parts
    if len(parts) == 2 and parts[1] == "benign_traffic.csv":
        family, attack_type, class_id = "benign", "benign", "benign"
    elif len(parts) == 3 and parts[1] in ("gafgyt_attacks", "mirai_attacks"):
        family, attack_type = parts[1].removesuffix("_attacks"), path.stem
        class_id = f"{family}_{attack_type}"
    else:
        raise ValueError(f"Unexpected dataset path: {relative}")
    if class_id not in CLASSES:
        raise ValueError(f"Unknown class: {class_id}")
    return dict(device_id=parts[0], source_file=relative.as_posix(), label=int(class_id != "benign"),
                attack_family=family, attack_type=attack_type, class_id=class_id)


def validate_splits(records, devices):
    folds = sorted({r["fold_id"] for r in records})
    if len(folds) != len(devices):
        raise ValueError("Expected one outer fold per device")
    test_devices = []
    for fold in folds:
        rows = [r for r in records if r["fold_id"] == fold]
        names = [r["device"] for r in rows]
        if len(names) != len(set(names)) or set(names) != set(devices):
            raise ValueError(f"Overlapping/missing/extra devices in {fold}")
        expected = dict(train=len(devices) - 3, validation_model=1, validation_threshold=1, test=1)
        actual = {role: sum(r["role"] == role for r in rows) for role in expected}
        if actual != expected or any(r["role"] not in expected for r in rows):
            raise ValueError(f"Invalid role counts in {fold}: {actual}")
        test_devices += [r["device"] for r in rows if r["role"] == "test"]
    if set(test_devices) != set(devices):
        raise ValueError("Each device must occur as test exactly once")
    return folds


def valid_indices(row):
    invalid = np.load(row["invalid_indices_path"], allow_pickle=False)
    mask = np.ones(int(row["row_count"]), dtype=bool)
    mask[invalid] = False
    return np.flatnonzero(mask)
