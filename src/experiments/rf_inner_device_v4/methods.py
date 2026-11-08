from collections import defaultdict
import numpy as np
from src.common import CLASSES
from src.multiclass import multiclass_metrics
from multidevice_v1.calibration import exact
from measurements_v1.metrics import measured

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')


def calibration_cutoff(scores,blocks,minimum=1000):
    scores=np.asarray(scores);blocks=np.asarray(blocks)
    if scores.ndim!=1 or blocks.shape!=scores.shape or not np.isfinite(scores).all() or np.any(scores<0) or np.any(scores>1):raise ValueError('Finite aligned benign scores required')
    cuts=[];groups=[]
    for b in np.unique(blocks):
        v=scores[blocks==b]
        if len(v)<minimum:raise ValueError('Insufficient benign calibration group; do not lower minimum')
        cuts.append(exact(v,.01))
    if set(map(int,np.unique(blocks)))!=set(range(5)):raise ValueError('Five inner calibration blocks required')
    cut=max(cuts)
    for b in np.unique(blocks):
        v=scores[blocks==b];fp=int(np.sum(v>=cut));budget=int(np.floor(.01*len(v)+1e-12));groups.append(dict(block=int(b),normal_rows=len(v),FP=fp,FP_budget=budget))
        if fp>budget:raise AssertionError('Inner calibration constraint violated')
    return cut,groups


def present_f1(y,pred):
    full=multiclass_metrics(y,pred);a=np.array(full['confusion_matrix']);n=a.sum(1);den=a.sum(0)+n;f=np.divide(2*a.diagonal(),den,out=np.zeros(11),where=den>0);present=n>0
    return dict(canonical=full,present_class_macro_f1=float(f[present].mean()),present_classes=[CLASSES[i] for i in np.flatnonzero(present)],absent_classes=[CLASSES[i] for i in np.flatnonzero(~present)])


def evaluated(frame,scores,cut,matches,types=None):
    pred=scores>=cut;all_m=measured(frame['classes'],pred);novel=measured(frame['classes'],pred,~matches);block=[]
    for b in range(5):
        mask=(frame['classes']==0)&(frame['blocks']==b);n=int(mask.sum())
        if not n:raise ValueError('Missing evaluated normal block')
        block.append(dict(block=b,normal_rows=n,FP=int(np.sum(pred&mask)),FPR=float(np.mean(pred[mask]))))
    return dict(overall=all_m,unmatched=novel,normal_blocks=block,types=present_f1(frame['classes'],types['closed_set']) if types is not None else None)


def integer_loss_guard(before,after,support,limit=.01):
    if support<=0:return None
    return int(before)-int(after)<=int(np.floor(limit*support+1e-12))


def choose(records):
    byfamily={f:{r['evaluation_device']:r for r in records if r['family']==f} for f in ('baseline','weighted')}
    if set(byfamily['baseline'])!=set(byfamily['weighted']) or len(byfamily['baseline'])!=5:raise ValueError('All five paired device evaluations required')
    checks=dict(absolute_block_FPR=True,absolute_device_FPR=True,overall_class_recall=True,unmatched_class_recall=True,type_macro_F1=True,useful=True,target_coverage=True,overall_macro_recall=True)
    present=defaultdict(lambda:{'baseline':[],'weighted':[]});novel=defaultdict(lambda:{'baseline':[],'weighted':[]});targets={c:[] for c in TARGETS};class_failures=[]
    for d,b in byfamily['baseline'].items():
        w=byfamily['weighted'][d];checks['absolute_block_FPR'] &= max(q['FPR'] for q in w['metrics']['normal_blocks'])<=.02;checks['absolute_device_FPR'] &= w['metrics']['overall']['fpr']<=.012;checks['useful'] &= w['metrics']['overall']['macro_attack_recall'] is not None and w['metrics']['overall']['macro_attack_recall']>0
        if b['metrics']['types'] is not None:checks['type_macro_F1'] &= b['metrics']['types']['present_class_macro_f1']-w['metrics']['types']['present_class_macro_f1']<=.01
        for c in CLASSES[1:]:
            bp=b['metrics']['overall']['per_class'][c];wp=w['metrics']['overall']['per_class'][c]
            if bp['support']!=wp['support']:raise ValueError('Evaluation class support changed')
            if bp['support']:
                present[c]['baseline'].append(bp['alert_rate']);present[c]['weighted'].append(wp['alert_rate']);ok=integer_loss_guard(bp['alerts'],wp['alerts'],bp['support']);checks['overall_class_recall'] &= ok
                if not ok:class_failures.append(dict(device=d,class_id=c,subgroup='all',support=bp['support'],before=bp['alerts'],after=wp['alerts']))
            bn=b['metrics']['unmatched']['per_class'][c];wn=w['metrics']['unmatched']['per_class'][c]
            if bn['support']!=wn['support']:raise ValueError('Inner-reference unmatched support changed')
            if bn['support']>=20:
                novel[c]['baseline'].append(bn['alert_rate']);novel[c]['weighted'].append(wn['alert_rate']);ok=integer_loss_guard(bn['alerts'],wn['alerts'],bn['support']);checks['unmatched_class_recall'] &= ok
                if c in targets:targets[c].append(d)
                if not ok:class_failures.append(dict(device=d,class_id=c,subgroup='unmatched',support=bn['support'],before=bn['alerts'],after=wn['alerts']))
    macro={f:float(np.mean([np.mean(v[f]) for v in present.values() if v[f]])) for f in ('baseline','weighted')};checks['overall_macro_recall']=macro['baseline']-macro['weighted']<=.001
    checks['target_coverage']=all(len(targets[c])>=2 for c in TARGETS)
    objectives={}
    for f in ('baseline','weighted'):
        target_values=[value for c in TARGETS for value in novel[c][f]]
        objectives[f]=dict(worst_target_recall=min(target_values) if target_values else None,novel_macro_recall=float(np.mean([np.mean(v[f]) for v in novel.values() if v[f]])) if any(v[f] for v in novel.values()) else None,overall_supported_macro_recall=macro[f])
    a,b=objectives['baseline'],objectives['weighted'];better=False
    if a['worst_target_recall'] is not None and b['worst_target_recall'] is not None:
        better=b['worst_target_recall']>a['worst_target_recall']+1e-12 or (abs(b['worst_target_recall']-a['worst_target_recall'])<=1e-12 and b['novel_macro_recall']>a['novel_macro_recall']+1e-12)
    return dict(selected_family='weighted' if all(checks.values()) and better else 'baseline',guards={k:bool(v) for k,v in checks.items()},objective_improved=bool(better),objectives=objectives,target_coverage={c:len(v) for c,v in targets.items()},class_guard_failures=class_failures,
        selection_input='inner original-train-device heldouts only',VM_or_outer_metrics_used_for_family_choice=False)
