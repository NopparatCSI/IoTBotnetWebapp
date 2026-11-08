"""Scalar reference; independent counting paths for new50 products."""
from collections import Counter,defaultdict
import math
from src.diagnostics.xgb_cal_transfer_v45.audit import describe_ref,tail_ref,equal

def profile_ref(f,cut):
    result=describe_ref(f,cut);groups={};fp=Counter()
    for g,s in zip(f['group_id'],f['scores']):
        g=int(g);groups.setdefault(g,float(s))
        if float(s)>=cut:fp[g]+=1
    result.update(groups=len(groups),FP_groups=sum(s>=cut for s in groups.values()),pattern_FPR=sum(s>=cut for s in groups.values())/len(groups) if groups else None,
        repeated_FP_rows=sum(fp.values())-len(fp),largest_FP_group_rows=max(fp.values(),default=0),
        FP_groups_ranked=[dict(group_id=g,rows=n) for g,n in sorted(fp.items(),key=lambda r:(-r[1],r[0]))])
    return result

def calibration_ref(f,cut):
    s=sorted(map(float,f['scores']),reverse=True);n=len(s);boundary=s[n//100]
    if cut!=math.nextafter(boundary,math.inf):raise ValueError('Scalar calibration mismatch')
    return dict(rows=n,budget=n//100,boundary=boundary,threshold=cut,FP=sum(x>=cut for x in s))

def cases_ref(a,b,cut3,cut6):
    rows=[];meta=('file_id','row_index','classes','devices','group_id','blocks')
    for i,y in enumerate(a['classes']):
        new=float(a['scores'][i])>=cut3;old=float(b['scores'][i])>=cut6
        if y==0:
            state={(True,True):'shared_FP',(True,False):'new_depth3_FP',(False,True):'resolved_depth3_FP',(False,False):'both_normal'}[new,old]
        else:
            state={(False,False):'shared_FN',(False,True):'new_depth3_FN',(True,False):'recovered_depth3_FN',(True,True):'both_detected'}[new,old]
        if state in ('both_normal','both_detected'):continue
        case={k:int(a[k][i]) for k in meta};case['state']=state
        for d,f,cut in [(3,a,cut3),(6,b,cut6)]:
            case[str(d)]=dict(score=float(f['scores'][i]),cut=cut,margin=float(f['scores'][i])-cut,closed_set=int(f['closed_set'][i]),
                candidate_class=int(f['candidate_class'][i]),candidate_score=float(f['candidate_score'][i]),class_margin=float(f['class_margin'][i]))
        rows.append(case)
    return rows

def closed_pairs_ref(f,names):
    counts=Counter();groups=defaultdict(set)
    for y,p,g in zip(f['classes'],f['closed_set'],f['group_id']):
        if y==p:continue
        key=int(y),int(p);counts[key]+=1;groups[key].add(int(g))
    return [dict(actual_class=names[y],predicted_class=names[p],rows=n,groups=len(groups[y,p])) for (y,p),n in sorted(counts.items(),key=lambda r:(-r[1],r[0]))]
