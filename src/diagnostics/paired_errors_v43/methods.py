from collections import Counter
import numpy as np

META = ('file_id', 'row_index', 'classes', 'devices', 'group_id', 'blocks')
CLASSES = ['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp',
           'mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']


def validate(f):
    n=len(f['classes'])
    if not n: raise ValueError('Empty cohort')
    for k in (*META,'scores','closed_set','candidate_class'):
        if f[k].shape != (n,): raise ValueError('Invalid shape: '+k)
        if k!='scores' and f[k].dtype.kind not in 'iu': raise ValueError('Integer metadata/head required')
    for k in ('classes','closed_set'):
        if np.any(f[k]<0) or np.any(f[k]>10): raise ValueError('Invalid class')
    if np.any(f['candidate_class']<1) or np.any(f['candidate_class']>10): raise ValueError('Invalid candidate head')
    if not np.isfinite(f['scores']).all() or np.any(f['scores']<0) or np.any(f['scores']>1): raise ValueError('Invalid scores')
    if any(np.any(f[k]<0) for k in ('file_id','row_index','group_id','devices','blocks')): raise ValueError('Negative identity')
    if len(np.unique(np.rec.fromarrays([f['file_id'],f['row_index']])))!=n: raise ValueError('Duplicate raw row')


def aligned(a,b):
    validate(a);validate(b)
    for k in META:
        if not np.array_equal(a[k],b[k]): raise ValueError('Paired identity differs: '+k)


def transitions(a,b,ca,cb):
    aligned(a,b)
    if not all(np.isfinite(c) and 0<=c<=1 for c in (ca,cb)): raise ValueError('Invalid cut')
    old=a['scores']>=ca;new=b['scores']>=cb;benign=a['classes']==0
    out=np.empty(len(old),dtype='<U16')
    for name,mask in [('persistent_FP',benign&old&new),('new_FP',benign&~old&new),
                      ('resolved_FP',benign&old&~new),('both_correct',benign&~old&~new),
                      ('persistent_FN',~benign&~old&~new),('new_FN',~benign&old&~new),
                      ('recovered_FN',~benign&~old&new),('both_detected',~benign&old&new)]: out[mask]=name
    return out


def summarize(a,b,ca,cb):
    ts=transitions(a,b,ca,cb);table=[]
    for cls in np.unique(a['classes']):
        for state in sorted(set(ts[a['classes']==cls])):
            m=(a['classes']==cls)&(ts==state);row=dict(class_id=CLASSES[int(cls)],transition=state,
                rows=int(m.sum()),patterns=int(len(np.unique(a['group_id'][m]))))
            for label,f,cut in [('v36',a,ca),('v42',b,cb)]:
                dist=f['scores'][m]-cut
                row[label+'_closed_heads']=dict(sorted(Counter(CLASSES[int(x)] for x in f['closed_set'][m]).items()))
                row[label+'_candidate_heads']=dict(sorted(Counter(CLASSES[int(x)] for x in f['candidate_class'][m]).items()))
                row[label+'_margin_min']=float(np.min(dist));row[label+'_margin_median']=float(np.median(dist))
                row[label+'_margin_max']=float(np.max(dist));row[label+'_near_cut_001']=int(np.sum(np.abs(dist)<=.01))
            table.append(row)
    return ts,table
