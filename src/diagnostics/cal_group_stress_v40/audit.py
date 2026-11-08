"""Independent descending-rank constraint cuts and global stress verification."""
import math
import numpy as np
from .methods import validate,search_gate,check_grid


def exact(a,b):
    if float(a).hex()!=float(b).hex():raise ArithmeticError('Float bits differ')


def descending_constraint_cuts(block):
    """Compute each nominal/one-group cut by weighted descending rank.

    This does not call the binary feasibility solver or its budget helper.
    """
    search_gate(block);n=validate(block)
    levels=np.unique(block.scores)[::-1]
    level_index=np.searchsorted(-levels,-block.scores)
    masses=np.zeros(len(levels),dtype=np.int64);np.add.at(masses,level_index,block.counts)
    cumulative=np.cumsum(masses,dtype=np.int64)
    base_budget=int(math.floor(.01*n+1e-12))
    nominal_boundary=float(levels[int(np.flatnonzero(cumulative>base_budget)[0])])
    nominal=float(np.nextafter(nominal_boundary,math.inf))
    result=[]
    for index,count in zip(level_index,block.counts):
        k=int(math.floor(.01*(n+int(count))+1e-12))
        above=int(cumulative[index-1]) if index else 0
        through=int(cumulative[index])+int(count)
        if k<above:
            boundary=float(levels[int(np.flatnonzero(cumulative>k)[0])])
        elif k<through:
            boundary=float(levels[index])
        else:
            boundary=float(levels[int(np.flatnonzero(cumulative>k-int(count))[0])])
        result.append(float(np.nextafter(boundary,math.inf)))
    return nominal,np.array(result,dtype=np.float64)


def audit_block(block,solved,universe):
    nominal,group_cuts=descending_constraint_cuts(block)
    robust=max(nominal,float(group_cuts.max()))
    exact(robust,solved['cut']);exact(float(np.nextafter(solved['boundary'],np.inf)),solved['cut'])
    n=int(block.counts.sum());fp=int(block.counts[block.scores>=solved['cut']].sum())
    if (solved['rows'],solved['group_count'],solved['nominal_FP'],solved['nominal_budget'])!=(n,len(block.groups),fp,n//100):raise ArithmeticError('Block support/FP/budget report differs')
    if not solved['all_present_stresses_pass']:raise ArithmeticError('Missing stress proof')
    if not set(block.groups.tolist()).issubset(set(np.asarray(universe).tolist())):raise ValueError('Group outside fold universe')
    present=np.array(universe)[np.isin(universe,block.groups)]
    absent=np.array(universe)[~np.isin(universe,block.groups)]
    if len(present)!=len(block.groups):raise ValueError('Universe must have unique group IDs')
    # Absent groups have exactly the nominal constraint, never an omitted case.
    return dict(nominal_constraint_cut=nominal,nominal_binding=nominal==robust,
                present_stress_binding_groups=block.groups[group_cuts==robust].tolist(),
                absent_stress_binding_count=len(absent) if nominal==robust else 0,
                absent_stresses_equivalent_to_nominal=len(absent),
                stress_cut_catalog=[dict(group_id=int(g),original_group_rows=int(count),individual_constraint_cut=float(c),binding=bool(c==robust),
                    stressed_rows=n+int(count),stress_FP_at_block_cut=fp+int(count)*int(score>=robust),stress_budget=(n+int(count))//100)
                    for g,count,score,c in zip(block.groups,block.counts,block.scores,group_cuts)])


def audit_fold(blocks,universe,solved):
    check_grid(blocks);u=np.asarray(universe)
    if u.ndim!=1 or u.dtype.kind not in 'iu' or np.any(u<0) or not np.array_equal(u,np.unique(u)):raise ValueError('Sorted unique global group universe required')
    audits=[];cut=solved['cut'];nominal_checks=0;global_stress_checks=0
    for block,result in zip(blocks,solved['blocks']):
        if (block.source,block.block)!=(result['source'],result['block']):raise ArithmeticError('Block alignment differs')
        a=audit_block(block,result,u);n=int(block.counts.sum());fp=int(block.counts[block.scores>=cut].sum())
        if fp>n//100:raise ArithmeticError('Fold cutoff fails a nominal block budget')
        # One vector spans the SAME global g across each block. Absent g has count zero.
        counts=np.zeros(len(u),np.int64);scores=np.zeros(len(u),np.float64)
        positions=np.searchsorted(u,block.groups);counts[positions]=block.counts;scores[positions]=block.scores
        stress_fp=fp+counts*(scores>=cut);budgets=(n+counts)//100
        if np.any(stress_fp>budgets):raise ArithmeticError('Fold cutoff fails a globally coupled group stress')
        for row,position in zip(a['stress_cut_catalog'],positions):
            row['fold_cut_stress_FP']=int(stress_fp[position]);row['fold_cut_stress_budget']=int(budgets[position])
        global_stress_checks+=len(u);nominal_checks+=1
        a.update(source=block.source,block=block.block,fold_cut_nominal_FP=fp,fold_cut_nominal_budget=n//100,
                 fold_cut_all_global_stresses_pass=True)
        audits.append(a)
    exact(cut,max(x['cut'] for x in solved['blocks']))
    expected=[[x['source'],x['block']] for x in solved['blocks'] if x['cut']==cut]
    if solved['binding_blocks']!=expected:raise ArithmeticError('Exact binding block set differs')
    return dict(nominal_checks=nominal_checks,global_stress_block_constraints_checked=global_stress_checks,blocks=audits)
