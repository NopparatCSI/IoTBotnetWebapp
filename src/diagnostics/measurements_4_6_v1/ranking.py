import numpy as np


def ranking(labels, scores):
    """Exact tied-score ROC and non-interpolated average precision."""
    y=np.asarray(labels,dtype=bool);s=np.asarray(scores,dtype=np.float64)
    if y.ndim!=1 or s.shape!=y.shape or not np.isfinite(s).all():raise ValueError('Aligned finite scores required')
    n1=int(y.sum());n0=len(y)-n1
    if not n1 or not n0:return dict(rows=len(y),positive_rows=n1,negative_rows=n0,auc=None,AP=None,balanced_AP=None,low_fpr_mean_TPR=None),None
    order=np.argsort(-s,kind='stable');sy=y[order];ss=s[order]
    ends=np.r_[np.flatnonzero(np.diff(ss)!=0),len(s)-1]
    tp=np.r_[0,np.cumsum(sy,dtype=np.int64)[ends]];fp=np.r_[0,ends+1-tp[1:]]
    tpr=tp/n1;fpr=fp/n0;precision=np.divide(tp,tp+fp,out=np.ones(len(tp)),where=tp+fp>0)
    bp=np.divide(tpr,tpr+fpr,out=np.ones(len(tp)),where=tpr+fpr>0)
    auc=float(np.trapz(tpr,fpr));ap=float(np.sum(np.diff(tpr)*precision[1:]));balanced=float(np.sum(np.diff(tpr)*bp[1:]))
    cap=.01;keep=fpr<cap;x=np.r_[fpr[keep],cap];z=np.r_[tpr[keep],np.interp(cap,fpr,tpr)]
    low=float(np.trapz(z,x)/cap)
    values=dict(rows=len(y),positive_rows=n1,negative_rows=n0,prevalence=n1/len(y),auc=auc,AP=ap,balanced_AP=balanced,low_fpr_mean_TPR=low,score_groups=len(ends))
    curve=dict(threshold=np.r_[np.inf,ss[ends]],TP=tp,FP=fp,FPR=fpr,TPR=tpr,precision=precision,balanced_precision=bp)
    return values,curve
