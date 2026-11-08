import numpy as np
from src.common import CLASSES
from src.calibrate_thresholds import threshold_json


def measured(classes,alert,mask=None):
    classes=np.asarray(classes);alert=np.asarray(alert,dtype=bool)
    if mask is not None:classes=classes[mask];alert=alert[mask]
    support=np.bincount(classes,minlength=11);positive=np.bincount(classes[alert],minlength=11)
    return from_counts(support,positive)


def from_counts(support,positive):
    support=np.asarray(support,dtype=np.int64);positive=np.asarray(positive,dtype=np.int64)
    if support.shape!=(11,) or positive.shape!=(11,) or np.any(positive<0) or np.any(positive>support):raise ValueError('Invalid class counts')
    tp,fp,tn,fn=int(positive[1:].sum()),int(positive[0]),int(support[0]-positive[0]),int((support-positive)[1:].sum())
    div=lambda a,b:a/b if b else None
    recalls=[positive[i]/support[i] for i in range(1,11) if support[i]]
    return dict(rows=int(support.sum()),TP=tp,FP=fp,TN=tn,FN=fn,fpr=div(fp,fp+tn),recall=div(tp,tp+fn),precision=div(tp,tp+fp),f1=div(2*tp,2*tp+fp+fn),
        macro_attack_recall=float(np.mean(recalls)) if recalls else None,absent_classes=[CLASSES[i] for i in range(11) if not support[i]],
        per_class={c:dict(support=int(support[i]),alerts=int(positive[i]),alert_rate=div(int(positive[i]),int(support[i]))) for i,c in enumerate(CLASSES)})


def ae_attribution(rf,ae,classes,e1,e3):
    baseline=rf>=float(e1['rf_threshold']);rf3=rf>=float(e3['rf_threshold']);ae3=ae>=float(e3['ae_threshold']);joint=rf3|ae3
    values={name:measured(classes,pred) for name,pred in [('E1_RF',baseline),('RF_at_E3_cutoff',rf3),('OR_at_E3_pair',joint),('AE_only_increment',ae3&~rf3)]}
    # An increment is an alert subset, not an entire decision rule: report support and class alerts only.
    increment=values.pop('AE_only_increment')
    deltas={}
    for k in ('TP','FP'):
        shift=values['RF_at_E3_cutoff'][k]-values['E1_RF'][k];added=values['OR_at_E3_pair'][k]-values['RF_at_E3_cutoff'][k]
        net=values['OR_at_E3_pair'][k]-values['E1_RF'][k]
        if added<0 or shift+added!=net:raise AssertionError('AE attribution identity failed')
        deltas[k]=dict(RF_cutoff_shift=shift,AE_increment_at_fixed_RF=added,net_OR_vs_E1=net)
    quadrants={name:measured(classes,mask)['per_class'] for name,mask in [('both',rf3&ae3),('RF_only',rf3&~ae3),('AE_only',~rf3&ae3),('neither',~rf3&~ae3)]}
    for cls in CLASSES:
        if sum(q[cls]['alerts'] for q in quadrants.values())!=increment['per_class'][cls]['support']:raise AssertionError('Alert quadrants do not partition rows')
    return dict(metrics=values,deltas=deltas,quadrants=quadrants,RF_cutoff_E1=e1['rf_threshold'],RF_cutoff_fixed=e3['rf_threshold'],AE_cutoff_fixed=e3['ae_threshold'])


def neighboring_probes(calibration_scores,cutoff,sorted_unique=False):
    scores=np.asarray(calibration_scores,dtype=np.float64) if sorted_unique else np.unique(np.asarray(calibration_scores,dtype=np.float64));cutoff=float(cutoff)
    if not len(scores) or not np.isfinite(scores).all():raise ValueError('Calibration-only finite score support required')
    below=scores[scores<cutoff];included=scores[scores>=cutoff]
    probes=[]
    for n in (2,1):
        if len(below)>=n:probes.append(dict(probe=f'relax_{n}_score_groups',cutoff=float(below[-n]),boundary_score=float(below[-n])))
    probes.append(dict(probe='frozen',cutoff=cutoff,boundary_score=None))
    for n in (1,2):
        if len(included)>=n:probes.append(dict(probe=f'strict_{n}_score_groups',cutoff=float(np.nextafter(included[n-1],np.inf)),boundary_score=float(included[n-1])))
    return probes


class TailCounts:
    """Exact threshold counts, including ties and a fixed positive OR component."""
    def __init__(self,score,classes,fixed=None):
        self.support=np.bincount(classes,minlength=11);fixed=np.zeros(len(score),dtype=bool) if fixed is None else np.asarray(fixed,dtype=bool)
        self.fixed=np.bincount(classes[fixed],minlength=11)
        self.sorted=[np.sort(score[(classes==i)&~fixed]) if self.support[i] else np.empty(0) for i in range(11)]

    def evaluate(self,cutoff):
        positive=self.fixed+np.array([len(a)-np.searchsorted(a,float(cutoff),side='left') for a in self.sorted])
        return from_counts(self.support,positive)


def subgroup_metrics(classes,predictions,matches):
    result={name:measured(classes,predictions,mask) for name,mask in [('all',np.ones(len(classes),dtype=bool)),('matched',matches),('unmatched',~matches)]}
    for key in ('rows','TP','FP','TN','FN'):
        if result['matched'][key]+result['unmatched'][key]!=result['all'][key]:raise AssertionError('Overlap subgroup counts do not sum to all rows')
    return result


def json_probe(probe):return {k:threshold_json(v) if k in ('cutoff','boundary_score') and v is not None else v for k,v in probe.items()}


def subgroup_record(context,arm,precision,reference,method,subgroup,metrics):
    return dict(context,arm=arm,budget=.01,fingerprint_precision=precision,reference=reference,method=method,subgroup=subgroup,**metrics)
