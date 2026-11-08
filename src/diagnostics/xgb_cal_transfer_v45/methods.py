from collections import Counter
import numpy as np

META=('file_id','row_index','classes','devices','group_id','blocks')
FIELDS=(*META,'scores','closed_set','candidate_class','candidate_score','class_margin')
CLASSES=['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']
QS=(.5,.9,.95,.99,.999,1.)
QN=('q50','q90','q95','q99','q999','maximum')


def validate(f,role):
    if role not in ('CAL','EVAL'):raise PermissionError('Only cached CAL/EVAL scores')
    n=len(f['scores'])
    if not n:raise ValueError('Empty score cohort')
    for key in FIELDS:
        x=f[key]
        if x.shape!=(n,):raise ValueError('Bad shape: '+key)
        if key in (*META,'closed_set','candidate_class') and x.dtype.kind not in 'iu':raise ValueError('Integer identity/head required')
        if not np.isfinite(x).all():raise ValueError('Nonfinite field')
    for key in ('scores','candidate_score','class_margin'):
        if np.any(f[key]<0) or np.any(f[key]>1):raise ValueError('Score/head range')
    if f['scores'].dtype!=np.float64:raise ValueError('Frozen scorefloat64 required')
    for key in (*META,'closed_set'):
        if np.any(f[key]<0):raise ValueError('Negative identity/class')
    if np.any(f['classes']>10) or np.any(f['closed_set']>10) or np.any(f['candidate_class']<1) or np.any(f['candidate_class']>10):raise ValueError('Class range')
    if set(np.unique(f['blocks']))!=set(range(5)):raise ValueError('Five declared blocks required')
    if role=='CAL' and np.any(f['classes']!=0):raise PermissionError('CAL must be normal only')
    if len(np.unique(np.rec.fromarrays([f['file_id'],f['row_index']])))!=n:raise ValueError('Duplicate raw rows')
    pbenign=1.-f['scores'];closed_normal=f['closed_set']==0
    eps=4*np.finfo(np.float64).eps  # 1-(1-Pbenign) may lose a final binary digit.
    if np.any(pbenign[closed_normal]+eps<f['candidate_score'][closed_normal]) or np.any(pbenign[~closed_normal]-eps>f['candidate_score'][~closed_normal]):raise ValueError('Head/benign-score relation changed')
    if not np.array_equal(f['closed_set'][~closed_normal],f['candidate_class'][~closed_normal]):raise ValueError('Closed/candidate head mismatch')
    if np.any(f['class_margin']>f['candidate_score']):raise ValueError('Invalid attack margin')


def paired(a,b):
    for key in META:
        if not np.array_equal(a[key],b[key]):raise ValueError('Paired identity mismatch: '+key)


def quantiles(values):
    s=np.asarray(values,np.float64)
    if s.ndim!=1 or not np.isfinite(s).all():raise ValueError('Finite score vector required')
    if not len(s):return {k:None for k in QN}
    ordered=np.sort(s);out={}
    for key,p in zip(QN,QS):
        at=(len(s)-1)*p;lo=int(np.floor(at));hi=int(np.ceil(at));fraction=at-lo
        out[key]=float(ordered[lo]+(ordered[hi]-ordered[lo])*fraction)
    return out


def collapse(f):
    _,first,inverse=np.unique(f['group_id'],return_index=True,return_inverse=True)
    for key in ('classes','scores','closed_set','candidate_class','candidate_score','class_margin'):
        if not np.array_equal(f[key],f[key][first][inverse]):raise ValueError('Same input group differs: '+key)
    return {k:v[first] for k,v in f.items()}


def concatenate(frames):return {key:np.concatenate([f[key] for f in frames]) for key in FIELDS}
def subset(f,mask):return {k:v[mask] for k,v in f.items()}


def describe(f,cut):
    n=len(f['scores']);s=f['scores'];alert=s>=cut;fp=s[alert];margins=fp-cut
    return dict(rows=n,FP=int(alert.sum()),FPR=float(alert.mean()) if n else None,score_quantiles=quantiles(s),
        closed_heads=dict(sorted(Counter(CLASSES[int(x)] for x in f['closed_set']).items())),
        candidate_heads=dict(sorted(Counter(CLASSES[int(x)] for x in f['candidate_class']).items())),
        FP_closed_heads=dict(sorted(Counter(CLASSES[int(x)] for x in f['closed_set'][alert]).items())),
        FP_candidate_heads=dict(sorted(Counter(CLASSES[int(x)] for x in f['candidate_class'][alert]).items())),
        FP_score_ge_05=int(np.sum(fp>=.5)),FP_score_quantiles=quantiles(fp),FP_margin_quantiles=quantiles(margins),
        FP_margin_0_to_001=int(np.sum(margins<=.01)),FP_margin_001_to_01=int(np.sum((margins>.01)&(margins<=.1))),FP_margin_gt_01=int(np.sum(margins>.1)))


def tail_support(cal,held,cut):
    reference=np.sort(cal['scores']);q=quantiles(reference);scores=held['scores'];fp=scores[scores>=cut]
    at_least=len(reference)-np.searchsorted(reference,fp,side='left')
    return dict(CAL_rows=len(reference),held_FP=len(fp),CAL_quantiles=q,
        FP_above_CAL_max=int(np.sum(fp>q['maximum'])),FP_above_CAL_q99=int(np.sum(fp>q['q99'])),FP_above_CAL_q999=int(np.sum(fp>q['q999'])),
        CAL_at_least_FP_score_min=int(at_least.min()) if len(fp) else None,
        CAL_at_least_FP_score_median=float(np.median(at_least)) if len(fp) else None,
        CAL_at_least_FP_score_max=int(at_least.max()) if len(fp) else None)


def calibration(frames,official):
    sources=sorted(frames);rows=[]
    if len(sources)!=4:raise ValueError('Four CAL sources required')
    for si,source in enumerate(sources):
        f=frames[source];validate(f,'CAL')
        for block in range(5):
            s=f['scores'][f['blocks']==block];n=len(s)
            if n<1000:raise ValueError('CAL block support below 1000')
            budget=n//100;boundary=float(np.sort(s)[n-budget-1]);cut=float(np.nextafter(boundary,np.inf))
            rows.append(dict(device=source,source_block=block,block=5*si+block,rows=n,budget=budget,boundary=boundary,
                cutoff=cut,FP_at_block_cut=int(np.sum(s>=cut)),FP_at_official_cut=int(np.sum(s>=official))))
    if official!=max(x['cutoff'] for x in rows):raise ValueError('Official CAL max-block cut differs')
    if any(x['FP_at_official_cut']>x['budget'] or x['FP_at_block_cut']>x['budget'] for x in rows):raise ValueError('CAL FP budget exceeded')
    return rows,[dict(device=x['device'],block=x['source_block']) for x in rows if x['cutoff']==official]


def transitions(a,b,ca,cb):
    paired(a,b);normal=a['classes']==0;ra=a['scores']>=ca;xb=b['scores']>=cb
    out=np.empty(len(ra),dtype='<U18')
    for name,mask in [('shared_FP',normal&ra&xb),('new_XGB_FP',normal&~ra&xb),('resolved_RF_FP',normal&ra&~xb),('both_correct',normal&~ra&~xb),
                      ('shared_FN',~normal&~ra&~xb),('new_XGB_FN',~normal&ra&~xb),('recovered_RF_FN',~normal&~ra&xb),('both_detected',~normal&ra&xb)]:out[mask]=name
    return out
