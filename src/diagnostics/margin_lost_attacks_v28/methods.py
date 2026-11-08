import numpy as np


def lost_mask(frame, old_cut, margin_cut):
    return (frame['classes'] > 0) & (frame['attack_sum'] >= old_cut) & (frame['benign_margin'] < margin_cut)


def control_position(frame, position, old_cut, margin_cut, used):
    """Same device/class, prefer same block; closest old score, then file/raw ID."""
    eligible = ((frame['classes'] == frame['classes'][position]) &
                (frame['attack_sum'] >= old_cut) & (frame['benign_margin'] >= margin_cut))
    eligible[list(used)] = False
    at = np.flatnonzero(eligible)
    if not len(at):
        raise ValueError('No retained-TP control in the same class')
    same = at[frame['blocks'][at] == frame['blocks'][position]]
    pool = same if len(same) else at
    order = np.lexsort((frame['row_index'][pool], frame['file_id'][pool],
                        np.abs(frame['attack_sum'][pool] - frame['attack_sum'][position])))
    return int(pool[order[0]]), bool(len(same))


def probability_facts(p, true_class):
    p = np.asarray(p, dtype=float)
    if p.shape != (11,) or not np.isfinite(p).all() or (p < 0).any() or abs(p.sum()-1) > 1e-12:
        raise ValueError('Eleven valid class probabilities required')
    if not 1 <= true_class <= 10:
        raise ValueError('Attack class required')
    order = np.argsort(-p, kind='stable'); attack = p[1:]
    return dict(P_benign=float(p[0]), attack_sum=float(1-p[0]),
                top_attack_class=int(np.argmax(attack)+1), top_attack_probability=float(attack.max()),
                signed_margin=float(attack.max()-p[0]),
                other_attack_mass=float(attack.sum()-attack.max()),
                true_class_probability=float(p[true_class]),
                true_class_competition_rank=int(1+np.sum(p > p[true_class])),
                closed_set=int(order[0]), top_three_classes=list(map(int, order[:3])))


def first_per_group(groups):
    return np.unique(groups, return_index=True)[1]
