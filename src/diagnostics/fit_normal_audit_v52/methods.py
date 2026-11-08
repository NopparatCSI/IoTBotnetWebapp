import math
from collections import Counter
import numpy as np
from scipy.spatial.distance import cdist

def normal_features(f,x,allowed):
    if x.ndim!=2 or x.shape!=(len(f['classes']),115) or x.dtype!=np.float32 or not np.isfinite(x).all():raise ValueError('Finite115float32')
    if np.any(f['classes']!=0) or not set(np.unique(f['devices']))<=set(allowed):raise PermissionError('SourceFITnormalonly')
    return x[:,30:].astype(np.float64)

def transform(inner):
    if inner.ndim!=2 or inner.shape[1]!=85 or len(inner)<2 or not np.isfinite(inner).all():raise ValueError('INNERnormal85reference')
    med=np.median(inner,axis=0);q=np.quantile(inner,[.25,.75],axis=0);iqr=q[1]-q[0];scale=np.where(iqr>0,iqr,1.)
    return med,scale,iqr

def nearest(query,reference,qgroups,rgroups,qdevices,rdevices,exclude_group=False):
    if query.ndim!=2 or reference.ndim!=2 or query.shape[1]!=reference.shape[1] or not len(reference) or not np.isfinite(query).all() or not np.isfinite(reference).all():raise ValueError('Finite aligned distance matrices')
    out=[]
    for start in range(0,len(query),128):
        distances=cdist(query[start:start+128],reference,metric='sqeuclidean')/query.shape[1]
        for local,row in enumerate(distances):
            i=start+local;eligible=np.ones(len(reference),bool)
            if exclude_group:eligible &= rgroups!=qgroups[i]
            own=eligible&(rdevices==qdevices[i])
            if not eligible.any() or not own.any():raise ValueError('No independent neighbor/source')
            globalrow=np.where(eligible,row,np.inf);sourcerow=np.where(own,row,np.inf);a=int(np.argmin(globalrow));b=int(np.argmin(sourcerow))
            out.append(dict(global_index=a,source_index=b,global_distance=float(np.sqrt(row[a])),source_distance=float(np.sqrt(row[b]))))
    return out

def nearest_ref(q,reference,qgroup,rgroups,qdevice,rdevices,exclude_group):
    dist=np.sum((reference-q)**2,axis=1)/len(q);eligible=[i for i,g in enumerate(rgroups) if not exclude_group or int(g)!=int(qgroup)];own=[i for i in eligible if int(rdevices[i])==int(qdevice)]
    if not eligible or not own:raise ValueError('No scalar/reference neighbor')
    a=min(eligible,key=lambda i:float(dist[i]));b=min(own,key=lambda i:float(dist[i]))
    return dict(global_index=a,source_index=b,global_distance=math.sqrt(float(dist[a])),source_distance=math.sqrt(float(dist[b])))

def mass(y,g,w):
    if w.dtype!=np.float64 or y.shape!=w.shape or g.shape!=w.shape or not np.isfinite(w).all() or np.any(w<=0):raise ValueError('Frozen positiveweights')
    return {str(c):dict(rows=int(np.sum(y==c)),groups=len(np.unique(g[y==c])),weight_mass=float(w[y==c].sum())) for c in range(11)}

def mass_ref(y,g,w):
    counts=Counter(map(int,y));groups={c:set() for c in range(11)};weights={c:[] for c in range(11)}
    for c,group,weight in zip(y,g,w):groups[int(c)].add(int(group));weights[int(c)].append(float(weight))
    return {str(c):dict(rows=counts[c],groups=len(groups[c]),weight_mass=math.fsum(weights[c])) for c in range(11)}
