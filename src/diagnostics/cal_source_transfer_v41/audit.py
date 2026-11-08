"""Independent Counter-based ranks and row-loop partition counts."""
from collections import Counter
import math
import numpy as np
from .schema import STRATA,COUNTS,RATES

def close(a,b):
    if a is None or b is None:
        if a is not b:raise ArithmeticError('Null rate differs')
    elif not math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-14):raise ArithmeticError('Rate differs')

def audit_block(scores,actual):
    catalog=Counter(map(float,scores));n=sum(catalog.values());budget=int(math.floor(.01*n+1e-12))
    if n<1000:raise ValueError('Original support below 1000')
    tail=0;boundary=None
    for level in sorted(catalog,reverse=True):
        tail+=catalog[level]
        if tail>budget:boundary=level;break
    cut=float(np.nextafter(boundary,np.inf));fp=sum(count for s,count in catalog.items() if s>=cut)
    if (actual['rows'],actual['budget'],actual['FP_at_reproduced_block_cut'])!=(n,budget,fp):raise ArithmeticError('Independent block counts differ')
    if actual['boundary'].hex()!=boundary.hex() or actual['diagnostic_cut'].hex()!=cut.hex():raise ArithmeticError('Independent rank cut differs')
    lower=[s for s in catalog if s<boundary]
    if lower:
        previous=float(np.nextafter(max(lower),np.inf))
        if sum(count for s,count in catalog.items() if s>=previous)<=budget:raise ArithmeticError('Block cut is not minimal')
    return cut

def audit_partition(frame,remaining_frames,cut,rows):
    remaining={int(g) for f in remaining_frames for g in f['group_id']}
    boxes={(b,s):dict(n=0,fp=0,groups=set(),positive=set()) for b in (-1,0,1,2,3,4) for s in STRATA}
    for g,s,b in zip(frame['group_id'],frame['scores'],frame['blocks']):
        g=int(g);b=int(b);positive=float(s)>=cut;stratum='shared' if g in remaining else 'source_specific'
        for scope in (-1,b):
            for name in ('all',stratum):
                box=boxes[scope,name];box['n']+=1;box['fp']+=int(positive);box['groups'].add(g)
                if positive:box['positive'].add(g)
    indexed={(r['block'],r['stratum']):r for r in rows}
    if len(rows)!=18 or set(indexed)!=set(boxes):raise ArithmeticError('Missing/duplicate partition rows')
    for key,box in boxes.items():
        actual=indexed[key];n=box['n'];ng=len(box['groups']);fp=box['fp'];pfp=len(box['positive'])
        if tuple(actual[k] for k in COUNTS)!=(n,ng,fp,pfp):raise ArithmeticError('Independent partition counts differ')
        close(actual['FPR'],fp/n if n else None);close(actual['pattern_FPR'],pfp/ng if ng else None)
        if actual['empty']!=(n==0) or actual['low_support']!=(n<1000):raise ArithmeticError('Independent support flags differ')

def audit_deltas(partitions,paired):
    source={(r['version'],r['fold_id'],r['excluded_CAL_source'],r['block'],r['stratum']):r for r in partitions}
    expected={k[1:] for k in source};seen=set()
    for d in paired:
        key=(d['fold_id'],d['excluded_CAL_source'],d['block'],d['stratum'])
        if key in seen:raise ArithmeticError('Duplicate paired delta')
        seen.add(key);a=source['V36',*key];b=source['V37',*key]
        for k in ('N_rows','N_groups','empty','low_support'):
            if d[k]!=a[k] or d[k]!=b[k]:raise ArithmeticError('Paired supports differ')
        for k in ('FP','pattern_FP',*RATES):
            close(d['V36_'+k],a[k]);close(d['V37_'+k],b[k]);close(d['delta_'+k],b[k]-a[k] if a[k] is not None else None)
    if seen!=expected:raise ArithmeticError('Missing paired deltas')
