import numpy as np
from src.experiments.rf_group_holdout_v24.metrics import decide


def assess(records):
    """Use the existing guards; require mean FPR reduction and target support."""
    mapping = {'source2': 'uniform10k', 'source4': 'coverage10k'}
    if any(r['arm'] not in mapping for r in records):
        raise ValueError('Paired source2/source4 arms required')
    result = decide([dict(r, arm=mapping[r['arm']]) for r in records])
    objectives = {arm: result['objectives'][mapped] for arm, mapped in mapping.items()}
    reduced = objectives['source4']['mean_device_FPR'] < objectives['source2']['mean_device_FPR'] - 1e-12
    targets = ('gafgyt_tcp', 'gafgyt_udp', 'mirai_scan', 'mirai_udpplain')
    coverage = {c: len({r['evaluation_device'] for r in records if r['arm'] == 'source4'
                       and r['metrics']['row_weighted']['detection']['per_class'][c]['support'] >= 20}) for c in targets}
    support = all(n >= 2 for n in coverage.values())
    return dict(guards=result['pilot_guards'], all_guards_passed=result['pilot_guards_passed'],
                class_guard_failures=result['class_guard_failures'], objectives=objectives,
                mean_FPR_reduced=bool(reduced), target_support_devices=coverage,
                minimum_two_devices_per_target_passed=bool(support),
                passed=bool(result['pilot_guards_passed'] and reduced and support))


def combine(primary, practical):
    passed = bool(primary['passed'] and practical['passed'])
    return dict(primary_comparison='source4_CAL4_vs_source2_CAL4',
                practical_comparison='source4_CAL4_vs_source2_V30_CAL2',
                primary_passed=bool(primary['passed']), practical_passed=bool(practical['passed']),
                candidate_eligible_for_multiseed_validation=passed, confirmation_run=False,
                current_reference_changed=False, new_method_promoted=False, production_ready=False)


def validate_pair(a, b):
    for k in ('classes', 'devices', 'file_id', 'row_index', 'group_id', 'blocks'):
        np.testing.assert_array_equal(a[k], b[k])

