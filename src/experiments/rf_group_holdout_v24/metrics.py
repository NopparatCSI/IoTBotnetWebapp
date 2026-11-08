import numpy as np
from src.common import CLASSES
from measurements_v1.metrics import measured
from rf_inner_device_v4.methods import present_f1, integer_loss_guard

TARGETS = ('gafgyt_tcp', 'gafgyt_udp', 'mirai_udpplain')

def collapse(frame, scores, closed, candidate):
    """One vote per exact global group within this evaluation device."""
    groups, first, inverse = np.unique(frame['group_id'], return_index=True, return_inverse=True)
    for value in (frame['classes'], scores, closed, candidate):
        np.testing.assert_array_equal(np.asarray(value), np.asarray(value)[first][inverse])
    return first

def summarize(frame, scores, closed, candidate, cutoff):
    y = frame['classes']; alert = scores >= cutoff
    def pack(at):
        yy = y[at]
        return dict(detection=measured(yy, alert[at]),
                    closed_types=present_f1(yy, closed[at]),
                    gated_types=present_f1(yy, np.where(alert[at], candidate[at], 0).astype(np.uint8)))
    first = collapse(frame, scores, closed, candidate)
    blocks = []
    for b in range(5):
        s = (y == 0) & (frame['blocks'] == b)
        if not s.any():
            raise ValueError('Missing benign evaluation block')
        blocks.append(dict(block=b, normal_rows=int(s.sum()), FP=int(np.sum(alert & s)),
                           FPR=float(np.mean(alert[s]))))
    return dict(row_weighted=pack(np.arange(len(y))), pattern_weighted=pack(first),
                rows=len(y), global_groups_within_device=len(first), normal_blocks=blocks)

def decide(records):
    devices = sorted({r['evaluation_device'] for r in records})
    by = {(r['arm'], r['evaluation_device']): r for r in records}
    if len(records) != 2 * len(devices):
        raise ValueError('Exactly paired arms per route required')
    checks = dict(absolute_device_FPR=True, absolute_block_FPR=True,
                  per_class_attack_recall=True, macro_attack_recall=True,
                  present_type_macro_F1=True, useful=True)
    failures = []; class_rates = {a: {} for a in ('uniform10k', 'coverage10k')}
    target_values = {a: [] for a in class_rates}; fprs = {a: [] for a in class_rates}
    support = {c: [] for c in TARGETS}
    for dev in devices:
        u = by[('uniform10k', dev)]['metrics']; c = by[('coverage10k', dev)]['metrics']
        um = u['row_weighted']['detection']; cm = c['row_weighted']['detection']
        checks['absolute_device_FPR'] &= cm['fpr'] <= .012
        checks['absolute_block_FPR'] &= max(r['FPR'] for r in c['normal_blocks']) <= .02
        checks['useful'] &= cm['macro_attack_recall'] is not None and cm['macro_attack_recall'] > 0
        checks['present_type_macro_F1'] &= (
            u['row_weighted']['closed_types']['present_class_macro_f1'] -
            c['row_weighted']['closed_types']['present_class_macro_f1'] <= .01 + 1e-12)
        for cls in CLASSES[1:]:
            before = um['per_class'][cls]; after = cm['per_class'][cls]
            if before['support'] != after['support']:
                raise ValueError('Paired evaluation support changed')
            n = before['support']
            if n:
                ok = integer_loss_guard(before['alerts'], after['alerts'], n)
                checks['per_class_attack_recall'] &= ok
                if not ok:
                    failures.append(dict(device=dev, class_id=cls, support=n,
                                         before=before['alerts'], after=after['alerts']))
                for arm, m in [('uniform10k', before), ('coverage10k', after)]:
                    class_rates[arm].setdefault(cls, []).append(m['alert_rate'])
                    if cls in TARGETS and n >= 20:
                        target_values[arm].append(m['alert_rate'])
                if cls in TARGETS and n >= 20:
                    support[cls].append(dev)
        fprs['uniform10k'].append(um['fpr']); fprs['coverage10k'].append(cm['fpr'])
    objectives = {}
    for arm in class_rates:
        objectives[arm] = dict(
            worst_supported_target_recall=min(target_values[arm]) if target_values[arm] else None,
            class_balanced_device_balanced_macro_attack_recall=float(np.mean(
                [np.mean(v) for v in class_rates[arm].values()])),
            mean_device_FPR=float(np.mean(fprs[arm])))
    u, c = objectives['uniform10k'], objectives['coverage10k']
    checks['macro_attack_recall'] = (u['class_balanced_device_balanced_macro_attack_recall'] -
                                   c['class_balanced_device_balanced_macro_attack_recall'] <= .001 + 1e-12)
    def key(o):
        return (o['worst_supported_target_recall'],
                o['class_balanced_device_balanced_macro_attack_recall'], -o['mean_device_FPR'])
    improved = False
    for before, after in zip(key(u), key(c)):
        if before is None or after is None:
            break
        if abs(after - before) > 1e-12:
            improved = after > before
            break
    passed = all(checks.values())
    return dict(pilot_guards={k: bool(v) for k, v in checks.items()},
                pilot_guards_passed=bool(passed), objective_improved=bool(improved),
                objectives=objectives, class_guard_failures=failures,
                preferred_pilot_arm='coverage10k' if passed and improved else 'uniform10k',
                recommend_full_comparison=bool(passed and improved),
                pilot_target_support_devices={c: len(v) for c, v in support.items()},
                pilot_multidevice_target_coverage_complete=all(len(v) >= 2 for v in support.values()),
                full_5device_qualification_evaluated=False, current_reference_changed=False,
                deployable_selection=False)

def bootstrap(bundles, replicates=2000):
    """Shared global group multiplicities across arms AND devices; class-stratified."""
    bundles = sorted(bundles, key=lambda b: b['device'])
    results = []; draws_out = {}
    for cls in (0, 4, 5, 7, 10):
        active = [b for b in bundles if np.any(b['frame']['classes'] == cls)]
        if not active:
            continue
        groups = np.unique(np.concatenate([b['frame']['group_id'][b['frame']['classes'] == cls]
                                            for b in active]))
        n, d = len(groups), len(active)
        den = np.zeros((d, n)); num = np.zeros((2, d, n))
        for j, b in enumerate(active):
            sel = b['frame']['classes'] == cls
            at = np.searchsorted(groups, b['frame']['group_id'][sel])
            np.add.at(den[j], at, 1)
            for arm in range(2):
                alert = b['scores'][arm][sel] >= b['cutoffs'][arm]
                np.add.at(num[arm, j], at, alert.astype(float))
        presence = (den > 0).astype(float)
        pattern_num = np.divide(num, den[None], out=np.zeros_like(num), where=den[None] > 0)
        assert np.isin(pattern_num, [0., 1.]).all()
        rng = np.random.default_rng([44, 24, 2400, cls])
        samples = {k: [] for k in ('row_weighted', 'pattern_weighted')}
        inputs = [('row_weighted', den, num), ('pattern_weighted', presence, pattern_num)]
        points = {}
        for name, denominator, numerator in inputs:
            rates = numerator.sum(2) / denominator.sum(1)[None]
            delta = rates[1] - rates[0]
            points[name] = np.r_[delta.mean(), delta]
        for start in range(0, replicates, 50):
            multiplicity = rng.multinomial(n, np.full(n, 1/n), size=min(50, replicates-start))
            for name, denominator, numerator in inputs:
                dd = multiplicity @ denominator.T
                pp = (multiplicity @ numerator.reshape(2*d, n).T).reshape(-1, 2, d)
                rates = np.divide(pp, dd[:, None], out=np.full_like(pp, np.nan),
                                  where=dd[:, None] > 0)
                delta = rates[:, 1] - rates[:, 0]
                samples[name].append(np.c_[np.nanmean(delta, axis=1), delta])
        for name in samples:
            values = np.concatenate(samples[name])
            draws_out[f'class_{cls}_{name}'] = values
            for j, device in enumerate(['mean_present_devices'] + [b['device'] for b in active]):
                v = values[:, j]; v = v[np.isfinite(v)]
                lo, hi = np.quantile(v, [.025, .975])
                results.append(dict(class_id=CLASSES[cls], metric='FPR' if cls == 0 else 'attack_recall',
                                    weighting=name, device=device, global_groups=n,
                                    delta_coverage_minus_uniform=float(points[name][j]),
                                    CI95_lower=float(lo), CI95_upper=float(hi),
                                    replicates=replicates, valid_replicates=len(v),
                                    shared_group_multiplicities_across_arms_and_devices=True,
                                    conditional_on_fixed_models_thresholds_and_split=True))
    return results, draws_out
