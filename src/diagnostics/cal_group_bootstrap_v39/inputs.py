"""Explicit source-CAL allowlist. Never import a parent evaluation/model loader."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import numpy as np
from .storage import read_record, read_json, safe_path, sha256, runtime
from .methods import make_block

ROOT = Path(__file__).resolve().parents[3]
PREP = 'results/cal_group_bootstrap_v39/preparation'
META = ('classes', 'devices', 'file_id', 'row_index', 'group_id', 'blocks')
VERSIONS = {'V36': ('rf_benign_diversity_v36', 'hybrid'), 'V37': ('rf_benign_coverage_v37', 'coverage')}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def preparation(root=ROOT):
    root = Path(root)
    plan = read_record(root / PREP / 'protocol_plan.json')
    inventory = read_record(root / PREP / 'input_inventory.json')
    snapshot = read_record(root / PREP / 'preservation_snapshot.json')
    for name in ('protocol', 'input_inventory', 'preservation_snapshot'):
        require(sha256(safe_path(root, plan[name + '_path'])) == plan[name + '_sha256'], 'Preparation binding changed: ' + name)
    require(runtime() == plan['runtime_to_lock'], 'Runtime changed; preserve this edition and create a revision first')
    require((plan['latest_trained_version'], plan['latest_completed_diagnostic'], plan['reference_parent_version']) == (37, 38, 10), 'Version status changed')
    require(plan['resampling']['attempts_per_fold'] == 5000 and plan['support']['minimum_replicated_rows_per_block'] == 1000, 'Locked policy changed')
    frozen = read_json(root / 'results/cal_transfer_v38/diagnostic_lock.json')
    require(plan['folds'] == frozen['folds'], 'Fold/source eligibility changed')
    return plan, inventory, snapshot


def verify_preserved(snapshot, root=ROOT):
    for name, expected in snapshot['files'].items():
        # Parent records also bind installed runtime sources by absolute path.
        path = Path(name) if Path(name).is_absolute() else safe_path(root, name)
        require(sha256(path) == expected, 'Protected parent file changed: ' + name)
    return len(snapshot['files'])


def score_allowlist(plan, inventory):
    expected = {}
    for spec in plan['folds']:
        require(len(spec['calibration_devices']) == 4 and len(set(spec['calibration_devices'])) == 4, 'Four distinct sources required')
        held = spec['evaluation_devices']
        for source in spec['calibration_devices']:
            require(source not in held, 'Held source is forbidden')
            for version, (folder, arm) in VERSIONS.items():
                name = f"results/{folder}/scores/{spec['fold_id']}/{arm}/{source}/CAL/scores.npz"
                expected[name] = (version, spec['fold_id'], source)
    units = inventory['score_inputs']
    require(len(units) == len(expected) == 24, 'Exactly 24 source CAL bundles required')
    require(len({u['path'] for u in units}) == 24, 'Duplicate score input')
    for u in units:
        require(u['role'] == 'CAL' and expected.get(u['path']) == (u['version'], u['fold_id'], u['source_device']), 'Non-allowlisted or held/EVAL score input')
    return {u['path']: u['sha256'] for u in units}


class CALAccess:
    def __init__(self, root, bindings):
        self.root = Path(root); self.bindings = dict(bindings); self.loaded = []

    def npz(self, name, keys):
        require(name in self.bindings, 'Input is not allowlisted: ' + name)
        path = safe_path(self.root, name)
        require(sha256(path) == self.bindings[name], 'Input SHA mismatch: ' + name)
        with np.load(path, allow_pickle=False) as data:
            result = {k: data[k].copy() for k in keys}
        require(sha256(path) == self.bindings[name], 'Input changed while loading: ' + name)
        self.loaded.append(name)
        return result


@dataclass
class FoldData:
    name: str
    index: int
    held: str
    universe: np.ndarray
    blocks: dict
    original_cuts: dict


def load_cal(root=ROOT):
    plan, inventory, snapshot = preparation(root)
    bindings = score_allowlist(plan, inventory)
    metadata = {u['path']: u['sha256'] for u in inventory['metadata_inputs']}
    allowed_metadata = {'results/pattern_holdout_v23/groups/groups.npz'}
    sources = {s for f in plan['folds'] for s in f['calibration_devices']}
    allowed_metadata.update(f'results/rf_benign_coverage_v37/cohorts/{s}/CAL/{n}'
                            for s in sources for n in ('rows.npz', 'identity.json'))
    require(set(metadata) == allowed_metadata, 'Non-CAL metadata allowlist changed')
    access = CALAccess(root, {**bindings, **metadata})
    roles = access.npz('results/pattern_holdout_v23/groups/groups.npz', ['role'])['role']
    cohorts = {s: access.npz(f'results/rf_benign_coverage_v37/cohorts/{s}/CAL/rows.npz', META) for s in sources}
    for u in inventory['frozen_context_inputs'] + inventory['metadata_inputs']:
        require(sha256(safe_path(root, u['path'])) == u['sha256'], 'Context/metadata SHA mismatch')
    cuts = {v: read_json(Path(root) / f'results/{folder}/cutoffs.json') for v, (folder, _) in VERSIONS.items()}
    folds = []
    for index, spec in enumerate(plan['folds']):
        name = spec['fold_id']; frames = {}; group_parts = []
        require(name == f'inner_{index:02d}', 'Unexpected fold order')
        for source in spec['calibration_devices']:
            for version, (folder, arm) in VERSIONS.items():
                path = f'results/{folder}/scores/{name}/{arm}/{source}/CAL/scores.npz'
                f = access.npz(path, [*META, 'scores'])
                s = f['scores']; g = f['group_id']
                require(s.ndim == 1 and len(s) > 0 and s.dtype == np.float64 and np.isfinite(s).all() and np.all((s >= 0) & (s <= 1)), 'Invalid cached scores')
                require(all(f[k].shape == s.shape for k in META), 'Metadata shape mismatch')
                require(g.dtype.kind in 'iu' and np.all(g >= 0) and np.all(g < len(roles)), 'Invalid group ID')
                require(np.all(roles[g] == 1) and np.all(f['classes'] == 0), 'Only benign CAL-role input allowed')
                require(set(f['blocks'].tolist()) == set(range(5)), 'Missing CAL block')
                for k in META:
                    require(np.array_equal(f[k], cohorts[source][k]), 'Cached score/cohort alignment mismatch: ' + k)
                frames[version, source] = f
                if version == 'V36':
                    group_parts.append(g)
                else:
                    for k in META:
                        require(np.array_equal(f[k], frames['V36', source][k]), 'Paired metadata mismatch: ' + k)
        universe = np.unique(np.concatenate(group_parts)).astype('<i8')
        expected = next(f for f in inventory['fold_inventory'] if f['fold_id'] == name)
        require(hashlib.sha256(universe.tobytes()).hexdigest() == expected['sorted_group_ids_int64_le_sha256'], 'Source-only group universe changed')
        blocks = {}; originals = {}
        for version in VERSIONS:
            all_g = np.concatenate([frames[version, s]['group_id'] for s in spec['calibration_devices']])
            all_s = np.concatenate([frames[version, s]['scores'] for s in spec['calibration_devices']])
            order = np.argsort(all_g, kind='stable'); same = all_g[order][1:] == all_g[order][:-1]
            require(np.all(all_s[order][1:][same] == all_s[order][:-1][same]), 'Scores differ inside one model/fold group')
            blocks[version] = []
            for source in spec['calibration_devices']:
                f = frames[version, source]; positions = np.searchsorted(universe, f['group_id'])
                for block in range(5):
                    at = f['blocks'] == block
                    blocks[version].append(make_block(source, block, positions[at], f['scores'][at]))
            original = next(c for c in cuts[version] if c['fold_id'] == name)
            require(sorted(original['source_devices']) == sorted(spec['calibration_devices']), 'Original cut sources changed')
            originals[version] = original
        folds.append(FoldData(name, index, spec['evaluation_devices'][0], universe, blocks, originals))
    return plan, inventory, snapshot, folds, access.loaded
