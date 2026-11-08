from bisect import bisect_left,bisect_right
import math
import numpy as np
from src.diagnostics.fit_normal_audit_v52.methods import nearest,nearest_ref,normal_features

VARIANTS=('row_ecdf','group_ecdf')
def features(x):
    x=np.asarray(x)
    if x.ndim!=2 or x.shape[1]!=85 or not np.isfinite(x).all():raise ValueError('Finite85diagnosticfeatures')
    return x

def fit_map(inner,groups,variant):
    x=features(inner)
    if len(x)<2 or groups.shape!=(len(x),) or groups.dtype.kind not in 'iu' or np.any(groups<0) or variant not in VARIANTS:raise ValueError('INNERnormalreference/group/variant')
    _,first,inverse=np.unique(groups,return_index=True,return_inverse=True)
    if not np.array_equal(x,x[first][inverse]):raise ValueError('Sameglobalgroupmusthaveidenticalactivefeatures')
    if variant=='row_ecdf':indices=np.arange(len(x),dtype=np.int64)
    else:_,indices=np.unique(groups,return_index=True)
    if not len(indices):raise ValueError('Emptyfittedmap')
    sorted_values=np.sort(x[indices],axis=0)
    return dict(variant=variant,fit_indices=indices,sorted_values=sorted_values)

def map_values(mapping,query):
    x=features(query);s=mapping['sorted_values'];n=len(s)
    if not n or s.shape[1]!=85 or not np.isfinite(s).all() or np.any(s[1:]<s[:-1]):raise ValueError('Validfittedsortedmap')
    u=np.empty_like(x,dtype=np.float64);lo=np.empty_like(x,dtype=bool);hi=np.empty_like(x,dtype=bool);tied=np.empty_like(x,dtype=bool)
    for j in range(85):
        left=np.searchsorted(s[:,j],x[:,j],side='left');right=np.searchsorted(s[:,j],x[:,j],side='right')
        u[:,j]=(left+right)/(2.*n);lo[:,j]=x[:,j]<s[0,j];hi[:,j]=x[:,j]>s[-1,j];tied[:,j]=(right-left)>1
    constant=s[0]==s[-1];novel=(x!=s[0])&constant
    if not np.isfinite(u).all() or np.any(u<0) or np.any(u>1):raise ValueError('Rankbounds')
    return u,dict(below=lo,above=hi,tied=tied,novel_constant=novel)

def map_ref(inner,groups,variant,query):
    if variant=='row_ecdf':at=list(range(len(inner)))
    elif variant=='group_ecdf':
        first={}
        for i,g in enumerate(groups):first.setdefault(int(g),i)
        at=[first[g] for g in sorted(first)]
    else:raise ValueError('Unknownvariant')
    columns=[sorted(float(inner[i,j]) for i in at) for j in range(85)];n=len(at);out=np.empty_like(query,dtype=np.float64)
    for i,row in enumerate(query):
        for j,value in enumerate(row):
            left=bisect_left(columns[j],float(value));right=bisect_right(columns[j],float(value));out[i,j]=(left+right)/(2*n)
    return out

def bounded_nearest(query,reference,qgroups,rgroups,qdevices,rdevices,exclude_group):
    for x in (query,reference):
        features(x)
        if np.any(x<0) or np.any(x>1):raise ValueError('Ranksmustbeinunitinterval')
    rows=nearest(query,reference,qgroups,rgroups,qdevices,rdevices,exclude_group)
    for r in rows:
        if not 0<=r['global_distance']<=1+1e-12 or not 0<=r['source_distance']<=1+1e-12:raise ValueError('Distancebound')
    return rows

def contributions(q,r):
    if len(q)!=85 or len(r)!=85 or not np.isfinite(q).all() or not np.isfinite(r).all() or np.any(q<0) or np.any(q>1) or np.any(r<0) or np.any(r>1):raise ValueError('Bounded85rankpair')
    squares=(q-r)**2/85.;total=float(squares.sum());largest=float(squares.max())
    if largest>1/85+1e-15 or total>1+1e-12:raise ValueError('Contributionbound')
    order=sorted(range(85),key=lambda j:(-float(squares[j]),j))[:5]
    return dict(rms=math.sqrt(total),max_single_squared_contribution=largest,max_fraction_of_total=largest/total if total else None,
        top_features=[dict(column=j+30,squared_contribution=float(squares[j])) for j in order])
