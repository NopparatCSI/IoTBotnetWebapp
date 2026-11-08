"""Independent count, cutoff and guard checks; no production metric helpers."""
import numpy as np


def calibration_audit(scores,blocks,cutoff,records):
    if len(records)!=20:raise ValueError("Twenty constraints required")
    independent=[]
    for block in range(20):
        values=scores[blocks==block];n=len(values)
        if n<1000:raise ValueError("CAL support cannot be relaxed")
        budget=n//100
        boundary=sorted(map(float,values),reverse=True)[budget]
        cut=float(np.nextafter(boundary,np.inf));independent.append(cut)
        row=next(r for r in records if r["block"]==block)
        if row["cutoff"]!=cut or row["rows"]!=n or row["budget"]!=budget:
            raise ValueError("Independent CAL order statistic differs")
        if np.sum(values>=cutoff)>budget:raise ValueError("CAL final cut exceeds FP budget")
    if max(independent)!=cutoff:raise ValueError("CAL max-block cut differs")
    return dict(status="passed",constraints=20,cut_hex=float(cutoff).hex(),descending_rank_audit=True)


def metric_audit(frame,scores,closed,candidate,cutoff,reported):
    y=frame["classes"];alert=scores>=cutoff
    first=[];seen={}
    for i,g in enumerate(frame["group_id"]):
        key=int(g);signature=(int(y[i]),float(scores[i]),int(closed[i]),int(candidate[i]))
        if key in seen:
            if seen[key]!=signature:raise ValueError("Group decision/label inconsistency")
        else:seen[key]=signature;first.append(i)
    facts={}
    for weighting,at in (("row_weighted",np.arange(len(y))),("pattern_weighted",np.array(first))):
        yy=y[at];aa=alert[at];normal=yy==0
        tp=int(np.sum(~normal&aa));fn=int(np.sum(~normal&~aa));fp=int(np.sum(normal&aa));tn=int(np.sum(normal&~aa))
        m=reported[weighting]["detection"]
        # Frozen detection dictionaries are checked below using their named counts.
        for key,expected in (("TP",tp),("FN",fn),("FP",fp),("TN",tn)):
            if m[key]!=expected:raise ValueError("Detection confusion differs: "+key)
        for cls,name in enumerate(m["per_class"]):
            count=int(np.sum(yy==cls));alerts=int(np.sum(aa&(yy==cls)))
            row=m["per_class"][name]
            if row["support"]!=count or row["alerts"]!=alerts:raise ValueError("Class counts differ")
        for head,pred in (("closed_types",closed[at]),("gated_types",np.where(aa,candidate[at],0))):
            matrix=np.zeros((11,11),np.int64)
            np.add.at(matrix,(yy,pred),1)
            actual=reported[weighting][head]
            if actual["canonical"]["confusion_matrix"]!=matrix.tolist():raise ValueError("Class confusion differs")
            support=matrix.sum(axis=1);denom=support+matrix.sum(axis=0)
            f1=[2*int(matrix[j,j])/int(denom[j]) if denom[j] else 0. for j in range(11)]
            expected=float(np.mean([f1[j] for j in range(11) if support[j]]))
            if abs(actual["present_class_macro_f1"]-expected)>1e-12:raise ValueError("F1 differs")
        facts[weighting]=dict(TP=tp,FN=fn,FP=fp,TN=tn)
    for b in range(5):
        mask=(y==0)&(frame["blocks"]==b);n=int(mask.sum());fp=int(np.sum(alert&mask))
        r=next(v for v in reported["normal_blocks"] if v["block"]==b)
        if (r["normal_rows"],r["FP"])!=(n,fp) or abs(r["FPR"]-fp/n)>1e-12:raise ValueError("Normal block differs")
    return dict(status="passed",counts=facts,rows=len(y),patterns=len(first),normal_blocks=5)


def guard_audit(pairs,assessment):
    by={arm:{r["evaluation_device"]:r["metrics"] for r in pairs if r["arm"]==arm} for arm in ("control","coverage")}
    checks=dict(absolute_device_FPR=True,absolute_block_FPR=True,per_class_attack_recall=True,
                macro_attack_recall=True,present_type_macro_F1=True,useful=True)
    recalls={arm:{} for arm in by};fprs={arm:[] for arm in by};target={c:0 for c in (4,5,7,10)}
    for device in by["control"]:
        b,a=by["control"][device],by["coverage"][device]
        for arm,m in (("control",b),("coverage",a)):
            det=m["row_weighted"]["detection"];fprs[arm].append(det["fpr"])
            for cls,name in enumerate(det["per_class"]):
                if cls and det["per_class"][name]["support"]:
                    row=det["per_class"][name]
                    recalls[arm].setdefault(cls,[]).append(row["alerts"]/row["support"])
        aa=a["row_weighted"]["detection"];bb=b["row_weighted"]["detection"]
        checks["absolute_device_FPR"]&=aa["fpr"]<=.012
        checks["absolute_block_FPR"]&=max(v["FPR"] for v in a["normal_blocks"])<=.02
        checks["present_type_macro_F1"]&=b["row_weighted"]["closed_types"]["present_class_macro_f1"]-a["row_weighted"]["closed_types"]["present_class_macro_f1"]<=.01+1e-12
        checks["useful"]&=aa["macro_attack_recall"] is not None and aa["macro_attack_recall"]>0
        for cls,name in enumerate(aa["per_class"]):
            if not cls:continue
            old,new=bb["per_class"][name],aa["per_class"][name]
            if old["support"]!=new["support"]:raise ValueError("Paired class support differs")
            if new["support"]:
                checks["per_class_attack_recall"]&=old["alerts"]-new["alerts"]<=new["support"]//100
            if cls in target and new["support"]>=20:target[cls]+=1
    macro={arm:float(np.mean([np.mean(v) for v in recalls[arm].values()])) for arm in by}
    checks["macro_attack_recall"]=macro["control"]-macro["coverage"]<=.001+1e-12
    reduced=float(np.mean(fprs["coverage"]))<float(np.mean(fprs["control"]))-1e-12
    passed=all(checks.values()) and reduced and min(target.values())>=2
    if {k:bool(v) for k,v in checks.items()}!=assessment["guards"] or passed!=assessment["passed"]:
        raise ValueError("Independent guards differ")
    return dict(status="passed",passed=bool(passed),mean_FPR_reduced=bool(reduced),guards={k:bool(v) for k,v in checks.items()})
