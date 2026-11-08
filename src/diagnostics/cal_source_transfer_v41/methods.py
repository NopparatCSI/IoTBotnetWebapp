"""Reproduce historical cuts for audit, then describe fixed-cut CAL partitions."""
import numpy as np
from .schema import META,STRATA,COUNTS,RATES

def require(ok,message):
    if not ok:raise ValueError(message)

def validate_frame(frame):
    s=np.asarray(frame['scores']);require(s.ndim==1 and len(s)>0 and s.dtype==np.float64,'Cached float64 score vector required')
    require(np.isfinite(s).all() and np.all((s>=0)&(s<=1)),'Finite scores in [0,1] required')
    require(all(np.asarray(frame[k]).shape==s.shape for k in META),'Aligned metadata required')
    require(frame['classes'].dtype.kind in 'iu' and np.all(frame['classes']==0),'Benign CAL only')
    for k in ('group_id','blocks','file_id','row_index'):require(frame[k].dtype.kind in 'iu' and np.all(frame[k]>=0),'Nonnegative integer metadata required: '+k)
    require(set(frame['blocks'].tolist())==set(range(5)),'Exactly five original CAL blocks required')

def validate_pair(a,b):
    for k in META:require(np.array_equal(a[k],b[k]),'Paired metadata differs: '+k)

def validate_groups(frames):
    g=np.concatenate([f['group_id'] for f in frames]);s=np.concatenate([f['scores'] for f in frames])
    order=np.argsort(g,kind='stable');same=g[order][1:]==g[order][:-1]
    require(np.all(s[order][1:][same]==s[order][:-1][same]),'One model/fold/group has inconsistent scores')

def reproduce_block_cut(scores):
    """Verify the exact historical order statistic; never select a new policy."""
    s=np.asarray(scores);require(s.ndim==1 and s.dtype==np.float64 and np.isfinite(s).all() and np.all((s>=0)&(s<=1)),'Finite float64 block scores required')
    n=len(s);require(n>=1000,'Original CAL block below 1000 rows')
    budget=int(np.floor(.01*n+1e-12));boundary=float(np.sort(s)[n-budget-1]);cut=float(np.nextafter(boundary,np.inf))
    fp=int(np.count_nonzero(s>=cut));require(fp<=budget,'Historical CAL budget violated')
    return dict(rows=n,budget=budget,boundary=boundary,diagnostic_cut=cut,FP_at_reproduced_block_cut=fp)

def retained_cut(block_cuts,excluded,sources):
    require(len(sources)==4 and len(set(sources))==4 and excluded in sources,'Four original sources and one excluded source required')
    expected={(s,b) for s in sources for b in range(5)};require(set(block_cuts)==expected,'Exactly twenty original block cuts required')
    values=[block_cuts[s,b] for s in sources if s!=excluded for b in range(5)]
    cut=float(max(values));require(np.isfinite(cut),'Finite historical cut required');return cut

def partition_metrics(frame,remaining_groups,cut):
    require(np.isfinite(cut),'Finite frozen diagnostic cut required')
    s=frame['scores'];g=frame['group_id'];shared=np.isin(g,remaining_groups);out=[]
    for block in (-1,0,1,2,3,4):
        scope=np.ones(len(s),dtype=bool) if block==-1 else frame['blocks']==block
        for stratum in STRATA:
            mask=scope if stratum=='all' else scope&(shared if stratum=='shared' else ~shared)
            ids=np.flatnonzero(mask);groups=g[ids];_,first=np.unique(groups,return_index=True)
            n=len(ids);ng=len(first);fp=int(np.count_nonzero(s[ids]>=cut));pfp=int(np.count_nonzero(s[ids[first]]>=cut))
            out.append(dict(block=block,stratum=stratum,N_rows=n,N_groups=ng,FP=fp,FPR=fp/n if n else None,
                pattern_FP=pfp,pattern_FPR=pfp/ng if ng else None,empty=n==0,low_support=n<1000))
    verify_identities(out);return out

def verify_identities(rows):
    require(len(rows)==18 and len({(r['block'],r['stratum']) for r in rows})==18,'All six scopes and three strata required')
    for block in (-1,0,1,2,3,4):
        a,u,v=[next(r for r in rows if r['block']==block and r['stratum']==s) for s in STRATA]
        for key in COUNTS:require(a[key]==u[key]+v[key],'Partition count identity differs: '+key)
        require(a['N_rows']>0,'Original source/block must be nonempty')
        require(a['FPR']==(u['FP']+v['FP'])/a['N_rows'],'Weighted FPR identity differs')

def paired_deltas(rows):
    indexed={};groups={}
    for r in rows:
        key=(r['fold_id'],r['excluded_CAL_source'],r['block'],r['stratum']);k=(r['version'],*key)
        require(k not in indexed,'Duplicate partition row');indexed[k]=r;groups[key]=True
    out=[]
    for fold,source,block,stratum in sorted(groups):
        key=(fold,source,block,stratum);require(all((v,*key) in indexed for v in ('V36','V37')),'Both paired models required')
        a,b=[indexed[v,*key] for v in ('V36','V37')]
        require(all(a[k]==b[k] for k in ('N_rows','N_groups','empty','low_support')),'Paired partition supports differ')
        d=dict(fold_id=fold,excluded_CAL_source=source,block=block,stratum=stratum,N_rows=a['N_rows'],N_groups=a['N_groups'],empty=a['empty'],low_support=a['low_support'])
        for k in ('FP','pattern_FP',*RATES):d['V36_'+k]=a[k];d['V37_'+k]=b[k];d['delta_'+k]=None if a[k] is None else b[k]-a[k]
        out.append(d)
    return out
