"""Exclusive output creation and content-addressed, finite JSON records."""
from pathlib import Path
import hashlib
import json
import platform
import numpy as np


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def read_record(path):
    data = read_json(path)
    if digest({k: v for k, v in data.items() if k != 'sha256'}) != data.get('sha256'):
        raise ValueError('Record digest mismatch: ' + str(path))
    return data


def write_json(path, value, sealed=False):
    data = dict(value) if sealed else value
    if sealed:
        data.pop('sha256', None); data['sha256'] = digest(data)
    text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(text)
    return data


def write_npz(path, **arrays):
    with Path(path).open('xb') as stream:
        np.savez_compressed(stream, **arrays)


def safe_path(root, relative):
    root = Path(root).resolve(); p = Path(relative)
    if p.is_absolute() or '..' in p.parts or not p.parts:
        raise ValueError('Expected a workspace-relative allowlisted path')
    target = (root / p).resolve()
    if not target.is_relative_to(root) or target == root:
        raise ValueError('Path escaped project root')
    return target


def runtime():
    return dict(python=platform.python_version(), numpy=np.__version__)
