"""Minimum-feasible group-stress cuts with an explicit real-data execution gate."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import numpy as np

_REAL_ALLOWED=ContextVar('real_CAL_cut_search_allowed',default=False)
_REAL_CALLS=ContextVar('real_CAL_cut_search_calls',default=0)


@contextmanager
def calibration_scope():
    token=_REAL_ALLOWED.set(True)
    try:yield
    finally:_REAL_ALLOWED.reset(token)


def real_search_calls():return _REAL_CALLS.get()


@dataclass(frozen=True)
class Block:
    source: str
    block: int
    groups: np.ndarray
    counts: np.ndarray
    scores: np.ndarray
    provenance: str


def make_block(source,block,groups,scores,provenance='synthetic'):
    g=np.asarray(groups);s=np.asarray(scores)
    if g.ndim!=1 or not len(g) or g.dtype.kind not in 'iu' or np.any(g<0):raise ValueError('Nonnegative integer row group IDs required')
    if np.any(g>np.iinfo(np.int64).max):raise ValueError('Group ID exceeds supported integer range')
    if s.shape!=g.shape or s.dtype!=np.float64 or not np.isfinite(s).all() or np.any((s<0)|(s>1)):raise ValueError('Aligned finite float64 scores in [0,1] required')
    if isinstance(block,(bool,np.bool_)) or not isinstance(block,(int,np.integer)) or not 0<=block<5:raise ValueError('Block must be an integer 0..4')
    if provenance not in ('synthetic','frozen_CAL'):raise ValueError('Unknown input provenance')
    unique,first,counts=np.unique(g,return_index=True,return_counts=True)
    order=np.argsort(g,kind='stable');same=g[order][1:]==g[order][:-1]
    if not np.all(s[order][1:][same]==s[order][:-1][same]):raise ValueError('Scores differ within input group')
    arrays=[unique.astype(np.int64),counts.astype(np.int64),s[first].copy()]
    for array in arrays:array.setflags(write=False)
    return Block(str(source),int(block),*arrays,provenance)


def validate(block):
    n=int(block.counts.sum())
    if n<1000:raise ValueError('Original CAL block support below 1000; stress cannot repair support')
    return n


def search_gate(block):
    validate(block)
    if block.provenance=='frozen_CAL':
        if not _REAL_ALLOWED.get():raise RuntimeError('Real CAL cut search is disabled outside the explicit calibrate stage')
        _REAL_CALLS.set(_REAL_CALLS.get()+1)


def budget(n):
    n=np.asarray(n)
    if n.dtype.kind not in 'iu' or np.any(n<0):raise ValueError('Nonnegative integer support required')
    result=np.floor(.01*n+1e-12).astype(np.int64)
    return int(result) if result.ndim==0 else result


def constraint_counts(block,cut):
    n=validate(block)
    if not isinstance(cut,(float,np.floating)) or not np.isfinite(cut) or cut<0:raise ValueError('Finite nonnegative cutoff required')
    alert=block.scores>=cut;fp=int(block.counts[alert].sum());base_budget=budget(n)
    stress_n=n+block.counts;stress_budget=budget(stress_n);stress_fp=fp+block.counts*alert
    return dict(rows=n,FP=fp,budget=base_budget,nominal_pass=fp<=base_budget,
                stress_rows=stress_n,stress_FP=stress_fp,stress_budget=stress_budget,
                stress_pass=stress_fp<=stress_budget,
                feasible=bool(fp<=base_budget and np.all(stress_fp<=stress_budget)))


def solve_block(block):
    search_gate(block)
    levels=np.unique(block.scores);cuts=np.nextafter(levels,np.inf)
    lo=0;hi=len(cuts)-1
    if not constraint_counts(block,float(cuts[hi]))['feasible']:raise ArithmeticError('No feasible level; preserve and stop')
    while lo<hi:
        mid=(lo+hi)//2
        if constraint_counts(block,float(cuts[mid]))['feasible']:hi=mid
        else:lo=mid+1
    cut=float(cuts[lo]);result=constraint_counts(block,cut)
    previous=float(cuts[lo-1]) if lo else None
    if previous is not None and constraint_counts(block,previous)['feasible']:raise ArithmeticError('Chosen cutoff is not minimal')
    return dict(source=block.source,block=block.block,rows=result['rows'],group_count=len(block.groups),
                boundary=float(levels[lo]),cut=cut,nominal_FP=result['FP'],nominal_budget=result['budget'],
                previous_level=previous,previous_level_feasible=False if previous is not None else None,
                present_group_stresses=len(block.groups),all_present_stresses_pass=bool(result['stress_pass'].all()))


def check_grid(blocks):
    if len(blocks)!=20:raise ValueError('Exactly 20 blocks required')
    sources={b.source for b in blocks}
    if len(sources)!=4 or len({(b.source,b.block) for b in blocks})!=20:raise ValueError('Exactly four distinct sources/five blocks each required')
    if any({b.block for b in blocks if b.source==s}!=set(range(5)) for s in sources):raise ValueError('Incomplete block grid')
    g=np.concatenate([b.groups for b in blocks]);s=np.concatenate([b.scores for b in blocks]);order=np.argsort(g,kind='stable')
    same=g[order][1:]==g[order][:-1]
    if not np.all(s[order][1:][same]==s[order][:-1][same]):raise ValueError('One global group has conflicting scores across sources/blocks')


def solve_fold(blocks,baseline_cut):
    check_grid(blocks)
    # Validate every block first; do not silently solve a partial eligible fold.
    for b in blocks:validate(b)
    solved=[solve_block(b) for b in blocks];cut=max(b['cut'] for b in solved)
    if cut<baseline_cut:raise ArithmeticError('Nominal constraints cannot produce a cut below the old minimum')
    return dict(cut=cut,baseline_cut=float(baseline_cut),delta=cut-baseline_cut,
                unchanged=cut==baseline_cut,blocks=solved,
                binding_blocks=[[b['source'],b['block']] for b in solved if b['cut']==cut])
