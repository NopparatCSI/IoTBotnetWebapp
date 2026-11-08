"""Descriptive calculations at frozen cuts; no RNG or threshold selection."""
import numpy as np


def describe(values):
    values = np.asarray(values, dtype=np.float64)
    if values.ndim != 1 or not np.isfinite(values).all():raise ValueError('Finite vector required')
    q = np.quantile(values, [.025,.25,.5,.75,.975], method='linear').tolist() if len(values)>=2 else None
    return dict(count=len(values), quantiles=q, mean=float(values.mean()) if len(values) else None,
                minimum=float(values.min()) if len(values) else None, maximum=float(values.max()) if len(values) else None)


def group_table(groups, scores):
    g=np.asarray(groups);s=np.asarray(scores,dtype=np.float64)
    if g.ndim!=1 or not len(g) or g.shape!=s.shape or g.dtype.kind not in 'iu' or np.any(g<0):raise ValueError('Aligned integer group IDs required')
    if not np.isfinite(s).all() or np.any((s<0)|(s>1)):raise ValueError('Finite unit-interval scores required')
    unique, first, counts=np.unique(g,return_index=True,return_counts=True)
    order=np.argsort(g,kind='stable');same=g[order][1:]==g[order][:-1]
    if not np.all(s[order][1:][same]==s[order][:-1][same]):raise ValueError('Scores inconsistent within group')
    return unique,counts,s[first]


def mass_summary(counts):
    c=np.asarray(counts,dtype=np.int64);n=int(c.sum())
    return dict(rows=n,groups=len(c),largest_group_rows=int(c.max(initial=0)),
                max_group_share=float(c.max(initial=0)/n) if n else None,
                G_eff=float(n*n/np.sum(c.astype(np.float64)**2)) if n else None)


def duplicate_feasibility(groups,counts,scores,cut,total_rows,original_fp):
    """Add one copy of each original group, at the EXISTING cut only."""
    g=np.asarray(groups);c=np.asarray(counts,dtype=np.int64);s=np.asarray(scores)
    if g.shape!=c.shape or c.shape!=s.shape or np.any(c<=0):raise ValueError('Positive aligned group counts required')
    if int(c.sum())!=int(total_rows) or int(c[s>=cut].sum())!=int(original_fp):raise ValueError('Original row/FP counts inconsistent with groups')
    budgets=np.floor(.01*(int(total_rows)+c)+1e-12).astype(np.int64)
    stressed_fp=int(original_fp)+c*(s>=cut)
    excess=stressed_fp-budgets
    fragile=[]
    for i in np.flatnonzero(excess>0):
        fragile.append(dict(group_id=int(g[i]),original_group_rows=int(c[i]),score=float(s[i]),
                            stressed_rows=int(total_rows+c[i]),stressed_FP=int(stressed_fp[i]),
                            stressed_budget=int(budgets[i]),excess_rows=int(excess[i])))
    fragile.sort(key=lambda x:(-x['excess_rows'],-x['original_group_rows'],-x['score'],x['group_id']))
    return dict(groups_checked=len(g),fragile_groups=len(fragile),max_excess_rows=max((x['excess_rows'] for x in fragile),default=0),top5=fragile[:5],all_fragile=fragile)


def frozen_profile(groups,scores,boundary,block_cut,fold_cut):
    g,c,s=group_table(groups,scores);n=int(c.sum());fp=int(c[s>=block_cut].sum())
    budget=int(np.floor(.01*n+1e-12))
    if n<1000 or fp>budget:raise ValueError('Frozen original block is not feasible')
    return dict(original_rows=n,original_budget=budget,original_FP=fp,
                all_groups=mass_summary(c),boundary_score=float(boundary),block_cut=float(block_cut),fold_cut=float(fold_cut),
                tail_at_boundary=mass_summary(c[s>=boundary]),alerts_at_block_cut=mass_summary(c[s>=block_cut]),
                alerts_at_fold_cut=mass_summary(c[s>=fold_cut]),boundary_ties=mass_summary(c[s==boundary]),
                local_cut_duplicate_stress=duplicate_feasibility(g,c,s,block_cut,n,fp),
                official_fold_cut_duplicate_stress=duplicate_feasibility(g,c,s,fold_cut,n,int(c[s>=fold_cut].sum())))


def weighted_tail(multiplicities,positions,counts,scores,cut):
    w=np.asarray(multiplicities);p=np.asarray(positions);c=np.asarray(counts,dtype=np.int64);s=np.asarray(scores)
    if w.ndim!=2 or w.dtype.kind not in 'iu' or np.any(w<0):raise ValueError('Integer draw matrix required')
    if not (p.shape==c.shape==s.shape) or p.dtype.kind not in 'iu' or np.any(c<=0) or np.any(p<0) or np.any(p>=w.shape[1]):raise ValueError('Group alignment/range mismatch')
    at=s>=cut
    return w[:,p[at]].astype(np.int64)@c[at]


def margin_summary(tail,rows,stored_cuts,valid,original_fp,original_budget,original_cut):
    t=np.asarray(tail,dtype=np.int64);n=np.asarray(rows,dtype=np.int64);cuts=np.asarray(stored_cuts,dtype=np.float64);valid=np.asarray(valid,dtype=bool)
    if not (t.shape==n.shape==cuts.shape==valid.shape):raise ValueError('Aligned attempt vectors required')
    if np.any((t<0)|(t>n)) or not np.array_equal(valid,n>=1000):raise ValueError('Tail/support consistency failed')
    b=np.floor(.01*n+1e-12).astype(np.int64);margin=t-b
    identity=(cuts[valid]>original_cut)==(margin[valid]>0)
    if not np.all(identity):raise ValueError('Stored cut increase and frozen-cut exceedance disagree')
    if not np.array_equal(margin-(original_fp-original_budget),(t-original_fp)-(b-original_budget)):
        raise ArithmeticError('Margin decomposition failed')
    return dict(attempts=len(t),valid_blocks=int(valid.sum()),invalid_blocks=int((~valid).sum()),
                cut_raised=int((cuts[valid]>original_cut).sum()),cut_raise_identity_checks=int(valid.sum()),
                original_tail_excess_at_fixed_budget=int((t>original_budget).sum()),
                budget_shrunk=int((b<original_budget).sum()),
                current_exceedance_valid=int((margin[valid]>0).sum()),
                exceedance_needs_budget_contraction_valid=int(((margin>0)&(t<=original_budget)&valid).sum()),
                tail_rows=describe(t),tail_change=describe(t-original_fp),budget_change=describe(b-original_budget),
                margin=describe(margin),margin_identity_checks=len(t))


def binding_variance(cuts,binding_sets):
    x=np.asarray(cuts,dtype=np.float64)
    if len(x)!=len(binding_sets) or not np.isfinite(x).all():raise ValueError('Finite paired cuts and bindings required')
    if not len(x):return dict(valid=0,exact_binding_sets=0,total_variance=None,between_fraction=None,within_fraction=None,classes=[])
    groups={}
    for i,bindings in enumerate(binding_sets):
        key=tuple(sorted((str(s),int(b)) for s,b in bindings))
        if not key or len(key)!=len(set(key)):raise ValueError('Exact nonempty unique binding set required')
        groups.setdefault(key,[]).append(i)
    mean=float(x.mean());total=float(np.mean((x-mean)**2));between=within=0.;classes=[]
    for key,indices in sorted(groups.items()):
        values=x[indices];m=float(values.mean());var=float(np.mean((values-m)**2));p=len(indices)/len(x)
        between+=p*(m-mean)**2;within+=p*var
        classes.append(dict(bindings=[list(k) for k in key],count=len(indices),frequency=p,cut=describe(values),variance=var))
    if not np.isclose(total,between+within,rtol=1e-11,atol=1e-15):raise ArithmeticError('Variance partition failed')
    classes.sort(key=lambda r:(-r['count'],str(r['bindings'])))
    return dict(valid=len(x),exact_binding_sets=len(groups),largest_set_frequency=classes[0]['frequency'],
                total_variance=total,between_variance=between,within_variance=within,
                between_fraction=between/total if total else None,within_fraction=within/total if total else None,classes=classes)
