import hashlib
from collections import defaultdict
import numpy as np

NAMES=('PROXY_CAL','MODEL_DEV','INNER_FIT')
CLASSES=['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']


def bucket(group_id):
    if not isinstance(group_id,(int,np.integer)) or int(group_id)<0:raise ValueError('Nonnegative integer global group')
    value=int.from_bytes(hashlib.sha256(('v46|seed44|group|'+str(int(group_id))).encode('utf-8')).digest(),'big')%5
    return value if value<2 else 2


def assign(groups):
    g=np.asarray(groups)
    if g.ndim!=1 or g.dtype.kind not in 'iu' or np.any(g<0) or not len(g):raise ValueError('Nonempty integer groups')
    unique,inverse=np.unique(g,return_inverse=True);codes=np.array([bucket(v) for v in unique],np.uint8)
    return codes[inverse]


def partition_indices(roles):
    r=np.asarray(roles)
    if r.ndim!=1 or r.dtype.kind not in 'iu' or not set(np.unique(r))<=set(range(3)):raise ValueError('Only local role codes0/1/2')
    return {name:np.flatnonzero(r==i).astype(np.int64) for i,name in enumerate(NAMES)}


def subset_weights(weights,indices):
    w=np.asarray(weights);idx=np.asarray(indices)
    if w.ndim!=1 or w.dtype!=np.float64 or not np.isfinite(w).all() or np.any(w<=0):raise ValueError('Frozen positivefloat64weights')
    if idx.ndim!=1 or idx.dtype.kind not in 'iu' or np.any(idx<0) or np.any(idx>=len(w)):raise ValueError('Valid row positions')
    return np.ascontiguousarray(w[idx])


def summarize(f,roles,source_codes):
    if roles.shape!=f['classes'].shape or not set(np.unique(roles))<=set(range(3)):raise ValueError('Invalid local roles')
    mixed=defaultdict(set)
    for g,y in zip(f['group_id'],f['classes']):mixed[int(g)].add(int(y))
    inconsistent=[g for g,ys in mixed.items() if len(ys)>1]
    rows=[];source=[]
    for code,name in enumerate(NAMES):
        for cls in range(11):
            at=(roles==code)&(f['classes']==cls)
            rows.append(dict(role=name,class_id=CLASSES[cls],rows=int(at.sum()),groups=int(len(np.unique(f['group_id'][at])))))
        for d in source_codes:
            at=(roles==code)&(f['classes']==0)&(f['devices']==d)
            source.append(dict(role=name,device_code=int(d),benign_rows=int(at.sum()),benign_groups=int(len(np.unique(f['group_id'][at])))))
    errors=[]
    for role in ('INNER_FIT','MODEL_DEV'):
        for r in rows:
            if r['role']==role and r['groups']<20:errors.append(f"{role}:{r['class_id']}:groups={r['groups']}<20")
    for code,name in enumerate(NAMES[:2]):
        at=(roles==code)&(f['classes']==0);n=int(at.sum());g=len(np.unique(f['group_id'][at]))
        if n<500 or g<200:errors.append(f'{name}:normal support rows={n},groups={g} below500/200')
        for r in source:
            if r['role']==name and r['benign_groups']<100:errors.append(f"{name}:device{r['device_code']}:benign_groups={r['benign_groups']}<100")
    for i in range(3):
        for j in range(i+1,3):
            if np.intersect1d(f['group_id'][roles==i],f['group_id'][roles==j]).size:errors.append('Cross-role group overlap')
    if inconsistent:errors.append('Mixed-label groups:'+str(len(inconsistent)))
    return dict(feasible=not errors,failures=errors,class_support=rows,source_benign_support=source,mixed_label_groups=len(inconsistent),
        role_rows={name:int(np.sum(roles==i)) for i,name in enumerate(NAMES)})
