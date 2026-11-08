import numpy as np
from src.common import CLASSES
from src.experiments.rf_learning_curve_v16.run import inputs
from rf_inner_device_v4.data import Features
from multidevice_v1.data import identity_digest
from rf_group_mask_v10.run import array_sha
from .common import META, load_npz

def load_x(frame, features=None):
    inventory, manifest = inputs()
    info = {r['file_id']: r for r in inventory}
    own = features is None
    if own:
        features = Features()
    try:
        x = np.empty((len(frame['classes']), 115), np.float32)
        for file_id in np.unique(frame['file_id']):
            r = info[int(file_id)]
            sel = frame['file_id'] == file_id
            x[sel] = features.selected(manifest, r['source_file'], int(file_id),
                                       frame['row_index'][sel], 'train')
        return x
    finally:
        if own:
            features.close()

def append(parts, record, assignment, positions, device_codes):
    n = len(positions)
    parts['classes'].append(np.full(n, CLASSES.index(record['class_id']), np.uint8))
    parts['devices'].append(np.full(n, device_codes.index(record['device_id']), np.uint8))
    parts['file_id'].append(np.full(n, record['file_id'], np.uint16))
    parts['row_index'].append(assignment['row_index'][positions])
    parts['group_id'].append(assignment['group_id'][positions])
    parts['blocks'].append(assignment['block'][positions])

def joined(parts):
    return {k: np.concatenate(parts[k]) for k in META}

def identity(frame, features=None):
    x = load_x(frame, features)
    result = dict(rows=len(frame['classes']), identity_sha256=identity_digest(frame),
                  raw_feature_sha256=array_sha(x), groups=len(np.unique(frame['group_id'])),
                  class_counts={c: int(np.sum(frame['classes'] == i))
                                for i, c in enumerate(CLASSES)})
    return result
