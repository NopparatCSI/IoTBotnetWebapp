import numpy as np
from measurements_v1.metrics import measured
from src.calibrate_thresholds import select_single
from src.common import CLASSES


def pattern_weights(hashes,files):
    hashes=np.asarray(hashes);files=np.asarray(files)
    if hashes.ndim!=1 or files.shape!=hashes.shape or not len(files):raise ValueError('Actual training hashes/file IDs required')
    weights=np.empty(len(files),dtype=np.float64);summary=[]
    for file in np.unique(files):
        at=np.flatnonzero(files==file);unique,inverse,counts=np.unique(hashes[at],return_inverse=True,return_counts=True);raw=counts[inverse].astype(float)**(-.5)
        lo,hi=0.,4./float(raw.min())
        for _ in range(80):
            mid=(lo+hi)/2
            if np.clip(mid*raw,.25,4.).mean()<1:lo=mid
            else:hi=mid
        w=np.clip((lo+hi)/2*raw,.25,4.)
        if abs(w.mean()-1)>1e-12 or np.any(w<.25) or np.any(w>4):raise AssertionError('Weight normalization/bounds failed')
        weights[at]=w;summary.append(dict(file_id=int(file),rows=len(at),unique_patterns=len(unique),maximum_multiplicity=int(counts.max()),minimum_weight=float(w.min()),maximum_weight=float(w.max()),sum_weights=float(w.sum()),clipped_low_rows=int(np.sum(w==.25)),clipped_high_rows=int(np.sum(w==4.))))
    return weights,summary


def selection_metrics(scores,labels,matches,type_f1=None):
    point,_=select_single(scores,labels,'RF',.01);pred=np.asarray(scores)>=float(point['threshold']);all_metrics=measured(labels,pred);novel=measured(labels,pred,~np.asarray(matches,dtype=bool))
    supported=[c for c in CLASSES[1:] if novel['per_class'][c]['support']>=20];target=[c for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain') if c in supported]
    return dict(provisional_threshold=point['threshold'],overall=all_metrics,unmatched=novel,supported_unmatched_classes=supported,supported_target_classes=target,
        unmatched_macro_recall=float(np.mean([novel['per_class'][c]['alert_rate'] for c in supported])) if supported else None,
        worst_target_recall=min(novel['per_class'][c]['alert_rate'] for c in target) if target else None,type_macro_f1=type_f1)


def choose_model(baseline,weighted):
    common=sorted(set(baseline['supported_unmatched_classes'])&set(weighted['supported_unmatched_classes']));targets=sorted(set(baseline['supported_target_classes'])&set(weighted['supported_target_classes']))
    for c in CLASSES:
        if baseline['unmatched']['per_class'][c]['support']!=weighted['unmatched']['per_class'][c]['support']:raise ValueError('Candidate subgroup support changed')
    overall_drop=baseline['overall']['macro_attack_recall']-weighted['overall']['macro_attack_recall'];class_drop=max(baseline['overall']['per_class'][c]['alert_rate']-weighted['overall']['per_class'][c]['alert_rate'] for c in CLASSES[1:] if baseline['overall']['per_class'][c]['support'])
    novel_drop=max((baseline['unmatched']['per_class'][c]['alert_rate']-weighted['unmatched']['per_class'][c]['alert_rate'] for c in common),default=None)
    f1drop=baseline['type_macro_f1']-weighted['type_macro_f1'] if baseline['type_macro_f1'] is not None else None
    guards=dict(overall_macro_recall=overall_drop<=.001,all_class_recall=class_drop<=.01,unmatched_class_recall=novel_drop is not None and novel_drop<=.01,type_macro_f1=f1drop is None or f1drop<=.01,useful=weighted['overall']['macro_attack_recall']>0,supported_target=bool(targets))
    better=False
    if targets and common:
        bmin=min(baseline['unmatched']['per_class'][c]['alert_rate'] for c in targets);wmin=min(weighted['unmatched']['per_class'][c]['alert_rate'] for c in targets)
        bmacro=np.mean([baseline['unmatched']['per_class'][c]['alert_rate'] for c in common]);wmacro=np.mean([weighted['unmatched']['per_class'][c]['alert_rate'] for c in common])
        better=wmin>bmin+1e-12 or (abs(wmin-bmin)<=1e-12 and wmacro>bmacro+1e-12)
    selected='weighted' if all(guards.values()) and better else 'baseline'
    return dict(selected_variant=selected,guards=guards,novel_objective_improved=bool(better),overall_macro_drop=overall_drop,maximum_class_drop=class_drop,maximum_unmatched_class_drop=novel_drop,type_macro_f1_drop=f1drop,
        selection_role='validation_model_only',threshold_devices_used=False)
