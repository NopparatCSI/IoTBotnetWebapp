"""Independent descending-rank and summary checks, including original all-ones cuts."""
import ast
import math
from pathlib import Path
import numpy as np
from .inputs import require
from .storage import read_json


def exact(a, b):
    if a is None or b is None:
        require(a is b, 'Null/numeric mismatch')
    else:
        require(float(a).hex() == float(b).hex(), 'Float bits differ')


def independent_block(block, multiplicities, result):
    # Descending expanded rank budget (0-based), without ascending searchsorted.
    weights = np.asarray(multiplicities, dtype=np.int64)[block.row_group_sorted]
    n = int(weights.sum())
    require(result['rows'] == n and result['valid'] == (n >= 1000), 'Independent support mismatch')
    selected = np.asarray(multiplicities)[block.group_positions] > 0
    require(result['original_rows_selected'] == int(block.group_counts[selected].sum()), 'Selected original rows mismatch')
    require(result['groups_selected'] == int(selected.sum()), 'Selected group count mismatch')
    mass = np.asarray(multiplicities, dtype=np.int64)[block.group_positions] * block.group_counts
    expected_eff = n * n / float(np.sum(mass.astype(np.float64) ** 2)) if n else None
    if n:
        require(math.isclose(result['G_eff'], expected_eff, rel_tol=1e-14), 'Concentration mismatch')
        require(result['max_group_row_share'] == int(mass.max()) / n, 'Largest-group share mismatch')
    else:
        require(result['G_eff'] is None and result['max_group_row_share'] is None, 'Empty support summaries must be null')
    if n < 1000:
        require(result['reason'] == 'support_below_1000', 'Invalid support reason')
        require(all(result[k] is None for k in ('cut', 'boundary', 'budget', 'weighted_FP')), 'Invalid block cannot have a cut')
        return
    budget = int(math.floor(.01 * n + 1e-12))
    descending = np.cumsum(weights[::-1], dtype=np.int64)
    index = int(np.flatnonzero(descending > budget)[0])
    boundary = float(block.scores_sorted[::-1][index])
    cut = float(np.nextafter(boundary, math.inf))
    fp = int(np.dot(weights, block.scores_sorted >= cut))
    exact(result['boundary'], boundary); exact(result['cut'], cut)
    require(result['budget'] == budget and result['weighted_FP'] == fp <= budget, 'Independent FP budget mismatch')


def audit_pair(fold, weights, pair):
    valid_masks = []
    for version in ('V36', 'V37'):
        data = pair[version]; blocks = fold.blocks[version]
        require(len(data['blocks']) == 20, 'Incomplete attempt block records')
        for block, result in zip(blocks, data['blocks']):
            require((block.source, block.block) == (result['source'], result['block']), 'Block order changed')
            independent_block(block, weights, result)
        mask = [b['valid'] for b in data['blocks']]; valid_masks.append(mask)
        require(data['valid'] == all(mask), 'Full-fold validity mismatch')
        if all(mask):
            cut = max(b['cut'] for b in data['blocks']); exact(data['cut'], cut)
            expected = [[b['source'], b['block']] for b in data['blocks'] if b['cut'] == cut]
            require(data['bindings'] == expected, 'Exact binding set mismatch')
            for block, result in zip(blocks, data['blocks']):
                w = np.asarray(weights)[block.row_group_sorted]
                require(int(np.dot(w.astype(np.int64), block.scores_sorted >= cut)) <= result['budget'], 'Fold cut violates a block budget')
        else:
            require(data['cut'] is None and data['bindings'] is None, 'Invalid fold must have null cut/bindings')
    require(valid_masks[0] == valid_masks[1] and pair['valid'] == all(valid_masks[0]), 'Paired validity mismatch')
    exact(pair['delta'], pair['V37']['cut'] - pair['V36']['cut'] if pair['valid'] else None)


def baseline(folds, root):
    from .methods import paired_result
    frozen = read_json(Path(root) / 'results/cal_transfer_v38/source_CAL_block_summary.json')
    expected = {(x['version'], x['fold_id'], x['source_device'], x['block']): x for x in frozen}
    require(len(expected) == 120, 'Expected 120 frozen CAL block statistics')
    reports = []
    for fold in folds:
        weights = np.ones(len(fold.universe), dtype=np.uint32)
        pair = paired_result(fold.blocks['V36'], fold.blocks['V37'], weights, -1)
        audit_pair(fold, weights, pair)
        for version in ('V36', 'V37'):
            original = fold.original_cuts[version]
            exact(pair[version]['cut'], original['threshold'])
            require({tuple(b) for b in pair[version]['bindings']} == {
                (b['device'], b['block']) for b in original['binding_constraints']}, 'Original binding constraints changed')
            for block in pair[version]['blocks']:
                old = expected[version, fold.name, block['source'], block['block']]
                exact(block['boundary'], old['boundary']); exact(block['cut'], old['diagnostic_cut'])
                require(block['rows'] == old['rows'] and block['budget'] == old['budget'], 'Frozen block counts changed')
        reports.append(dict(fold_id=fold.name, **pair))
    return reports


def manual_quantiles(values):
    s = sorted(values)
    if len(s) < 2:
        return None
    answer = []
    for q in (.025, .25, .5, .75, .975):
        h = (len(s) - 1) * q; i = int(math.floor(h)); j = int(math.ceil(h))
        answer.append(s[i] + (s[j] - s[i]) * (h - i))
    return answer


def audit_summary(attempts, summary):
    valid = [a for a in attempts if a['valid']]
    require(summary['valid'] == len(valid) and summary['invalid'] == len(attempts) - len(valid), 'Summary denominator mismatch')
    for version in ('V36', 'V37', 'paired_delta'):
        values = [a['delta'] if version == 'paired_delta' else a[version]['cut'] for a in valid]
        actual = summary['paired_delta'] if version == 'paired_delta' else summary[version]['cut']
        expected = manual_quantiles(values)
        if expected is None:
            require(actual['quantiles'] is None and actual['interval_95'] is None, '0/1 valid draws cannot produce quantiles')
        else:
            require(np.allclose(actual['quantiles'], expected, rtol=1e-14, atol=1e-15), 'Independent quantile mismatch')
        if version == 'paired_delta':
            continue
        binding = summary[version]['binding']
        require(binding['denominator_valid_attempts'] == len(valid), 'Binding denominator mismatch')
        credits = {}; hits = {}; sources = {}
        for a in valid:
            keys = [tuple(k) for k in a[version]['bindings']]
            for key in keys:
                hits[key] = hits.get(key, 0) + 1; credits[key] = credits.get(key, 0) + 1 / len(keys)
            for source in {k[0] for k in keys}:
                sources[source] = sources.get(source, 0) + 1
        for row in binding['blocks']:
            key = row['source'], row['block']
            require(row['any_binding_count'] == hits.get(key, 0), 'Binding count mismatch')
            require(math.isclose(row['fractional_credit'], credits.get(key, 0), abs_tol=1e-12), 'Fractional tie credit mismatch')
        if valid:
            require(math.isclose(sum(x['fractional_frequency'] for x in binding['sources']), 1.0, abs_tol=1e-12), 'Source credits must sum to one')
        for row in binding['sources']:
            require(row['any_binding_count'] == sources.get(row['source'], 0), 'Source any-binding mismatch')


def source_safety(source_folder):
    checked = 0
    for path in Path(source_folder).glob('*.py'):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = node.func.attr if isinstance(node.func, ast.Attribute) else node.func.id if isinstance(node.func, ast.Name) else ''
                require(name not in {'fit', 'predict', 'predict_proba', 'decision_function'}, 'Model training/inference call forbidden')
            if isinstance(node, ast.Import):
                require(all(v.name.split('.')[0] not in {'sklearn', 'joblib', 'pickle'} for v in node.names), 'Model loader import forbidden')
            if isinstance(node, ast.ImportFrom):
                module = node.module or ''
                require(not any(v in module for v in ('cal_transfer_v38', 'rf_benign_coverage_v37', 'rf_benign_diversity_v36', 'sklearn', 'joblib', 'pickle')), 'Parent evaluation/model helper import forbidden')
        checked += 1
    return checked
