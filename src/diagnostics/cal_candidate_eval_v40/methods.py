"""Reuse the frozen V37 metric/guard semantics; never search a threshold."""
import numpy as np
from src.experiments.rf_group_holdout_v24.metrics import summarize as legacy_summarize
from src.experiments.rf_benign_coverage_v37.methods import assess,combine
from .schema import CLASSES,META,COMPARISONS

def validate(frame):
    y=np.asarray(frame['classes']);n=len(y)
    if y.ndim!=1 or not n or y.dtype.kind not in 'iu' or np.any((y<0)|(y>10)):raise ValueError('Canonical class IDs required')
    for key in (*META,'scores','closed_set','candidate_class'):
        if np.asarray(frame[key]).shape!=y.shape:raise ValueError('Aligned cached metadata/heads required')
    s=np.asarray(frame['scores'])
    if s.dtype!=np.float64 or not np.isfinite(s).all() or np.any((s<0)|(s>1)):raise ValueError('Finite cached float64 scores required')
    for key in ('closed_set','candidate_class'):
        a=np.asarray(frame[key]);lo=1 if key=='candidate_class' else 0
        if a.dtype.kind not in 'iu' or np.any((a<lo)|(a>10)):raise ValueError('Invalid cached class head')
    if set(frame['blocks'][y==0].tolist())!=set(range(5)):raise ValueError('All original benign EVAL blocks required')

def metrics(frame,cut):
    validate(frame)
    if not isinstance(cut,(float,np.floating)) or not np.isfinite(cut) or cut<0:raise ValueError('Frozen finite cutoff required')
    return legacy_summarize(frame,frame['scores'],frame['closed_set'],frame['candidate_class'],float(cut))

def validate_pair(a,b):
    for k in META:
        if not np.array_equal(a[k],b[k]):raise ValueError('Paired EVAL metadata changed: '+k)

def decisions(records):
    by={(r['fold_id'],r['method']):r for r in records};folds=sorted({r['fold_id'] for r in records})
    if len(by)!=len(records) or len(records)!=len(folds)*5:raise ValueError('Exactly five distinct routes per fold required')
    paired={}
    for comparison,control in COMPARISONS.items():
        paired[comparison]=[]
        for fold in folds:
            for arm,method in [('control',control),('coverage','candidate40')]:
                r=by[fold,method];paired[comparison].append(dict(fold_id=fold,evaluation_device=r['evaluation_device'],
                    arm=arm,threshold=r['threshold'],metrics=r['metrics']))
    assessments={name:assess(rows) for name,rows in paired.items()}
    return paired,assessments,combine(assessments)

def within_model_changes(frame,before_cut,after_cut,fold,device):
    if after_cut<before_cut:raise ValueError('CAL candidate must not lower the original minimum')
    before=frame['scores']>=before_cut;after=frame['scores']>=after_cut
    if np.any(after&~before):raise ArithmeticError('Increasing a frozen cut created new alerts')
    rows=[]
    for i in np.flatnonzero(before!=after):
        cls=int(frame['classes'][i])
        rows.append(dict(fold_id=fold,device=device,class_id=CLASSES[cls],file_id=int(frame['file_id'][i]),
            raw_row_id_0based=int(frame['row_index'][i]),group_id=int(frame['group_id'][i]),score=float(frame['scores'][i]),
            original_cut=float(before_cut),candidate_cut=float(after_cut),event='FP_removed' if cls==0 else 'TP_lost'))
    return rows
