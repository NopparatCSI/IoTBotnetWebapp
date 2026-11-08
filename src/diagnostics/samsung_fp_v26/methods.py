import numpy as np

def masks(scores,classes,closed,threshold,old_threshold):
    if threshold<old_threshold:raise ValueError('Persistent-FP diagnostic requires monotonic frozen cutoffs')
    normal=np.asarray(classes)==0;s=np.asarray(scores);closed=np.asarray(closed)
    fp=normal&(s>=threshold);tn=normal&(s<threshold)
    return dict(FP=fp,TN_all=tn,resolved_FP=normal&(s>=old_threshold)&(s<threshold),stable_TN=normal&(s<old_threshold),FP_closed_benign=fp&(closed==0),FP_closed_attack=fp&(closed!=0))

def matched_tn(fp,tn,blocks):
    out=np.zeros(len(fp),bool)
    for b in range(5):
        n=int(np.sum(fp&(blocks==b)));pool=np.flatnonzero(tn&(blocks==b))
        if len(pool)<n:raise ValueError('Insufficient TN for prespecified block matching')
        at=np.random.default_rng([44,26,b]).choice(pool,n,replace=False);out[at]=True
    return out

def unique_positions(groups):return np.unique(groups,return_index=True)[1]

def quantiles(values):
    a=np.asarray(values)
    if not len(a):return dict(n=0,min=None,q01=None,q25=None,median=None,q75=None,q99=None,max=None)
    q=np.quantile(a,[0,.01,.25,.5,.75,.99,1])
    return dict(n=len(a),**{k:float(v) for k,v in zip(('min','q01','q25','median','q75','q99','max'),q)})

def rank_biserial(a,b):
    a=np.asarray(a);b=np.sort(np.asarray(b))
    if not len(a) or not len(b):return None
    ranks=np.searchsorted(b,a,'left')+np.searchsorted(b,a,'right')
    return float(ranks.sum()/(len(a)*len(b))-1)

def feature_profiles(a,b,active,names,selected,full,cal,basis):
    from src.diagnostics.feature_coverage_v20.methods import percentile_transform
    pa=percentile_transform(a,active,basis);pb=percentile_transform(b,active,basis);rows=[]
    for k,j in enumerate(active):
        qa=quantiles(a[:,j]);qb=quantiles(b[:,j]);signed=rank_biserial(a[:,j],b[:,j])
        rows.append(dict(feature_index=int(j),feature=names[j],group_rows=len(a),control_rows=len(b),group_median=qa['median'],control_median=qb['median'],group_q25=qa['q25'],group_q75=qa['q75'],control_q25=qb['q25'],control_q75=qb['q75'],signed_rank_biserial=signed,abs_rank_biserial=abs(signed),group_zero_fraction=float(np.mean(a[:,j]==0)),control_zero_fraction=float(np.mean(b[:,j]==0)),group_FIT_percentile_median=float(np.median(pa[:,k])),control_FIT_percentile_median=float(np.median(pb[:,k])),selected_FIT_benign_median=float(np.median(selected[:,j])),full_FIT_benign_median=float(np.median(full[:,j])),CAL_median=float(np.median(cal[:,j])),small_group=min(len(a),len(b))<20,association_only=True))
    order=sorted(range(len(rows)),key=lambda i:(-rows[i]['abs_rank_biserial'],rows[i]['feature_index']))
    for rank,i in enumerate(order,1):rows[i]['rank']=rank if min(len(a),len(b))>=20 else None
    return rows

def row_runs(raw_ids):
    raw=np.sort(np.asarray(raw_ids,np.int64))
    if not len(raw):return []
    starts=np.r_[0,np.flatnonzero(np.diff(raw)!=1)+1];ends=np.r_[starts[1:],len(raw)]
    return [dict(raw_row_start=int(raw[s]),raw_row_end=int(raw[e-1]),rows=int(e-s)) for s,e in zip(starts,ends)]
