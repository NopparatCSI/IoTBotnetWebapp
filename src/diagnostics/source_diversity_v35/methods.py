import numpy as np


def partition(y, old_score, new_score, old_cut, new_cut):
    y=np.asarray(y);a=np.asarray(old_score);b=np.asarray(new_score)
    if y.ndim!=1 or y.shape!=a.shape or a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Aligned labels and finite scores required')
    old=a>=old_cut;new=b>=new_cut;normal=y==0
    return dict(FP=normal&new,TN=normal&~new,stable_TN=normal&~old&~new,
                persistent_FP=normal&old&new,new_FP=normal&~old&new,resolved_FP=normal&old&~new,
                lost_attack=(y>0)&old&~new,recovered_attack=(y>0)&~old&new,
                persistent_FN=(y>0)&~old&~new,retained_TP=(y>0)&old&new)


def matched_controls(fp, tn, blocks):
    out=np.zeros(len(fp),bool)
    for block in range(5):
        n=int(np.sum(fp&(blocks==block)));pool=np.flatnonzero(tn&(blocks==block))
        if len(pool)<n:raise ValueError('Insufficient fixed block-matched controls')
        at=np.random.default_rng([44,35,block]).choice(pool,n,replace=False);out[at]=True
    return out


def attack_control(frame, position, retained, used):
    pool=np.flatnonzero(retained&(frame['classes']==frame['classes'][position]))
    pool=np.array([p for p in pool if int(p) not in used],np.int64)
    if not len(pool):raise ValueError('No unused retained TP of the same class')
    same=pool[frame['blocks'][pool]==frame['blocks'][position]]
    within=bool(len(same));pool=same if within else pool
    order=np.lexsort((frame['row_index'][pool],np.abs(frame['row_index'][pool]-frame['row_index'][position])))
    return int(pool[order[0]]),within


def loss_attribution(new_score, original_cut, new_cut):
    if not np.isfinite(new_score) or new_score>=new_cut:raise ValueError('An actual new-model missed attack is required')
    return 'score_below_original_cut' if new_score<original_cut else 'alert_at_original_cut_but_missed_at_new_cut'
