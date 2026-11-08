"""Scalar reference, independent of vector transition masks."""
from collections import Counter,defaultdict
import statistics


def check(a,b,ca,cb,states,table,classes):
    counts=Counter();groups=defaultdict(set);heads=defaultdict(Counter);margins=defaultdict(list)
    observed=[]
    for i,y in enumerate(a['classes']):
        x=float(a['scores'][i])>=ca;z=float(b['scores'][i])>=cb
        state=({(True,True):'persistent_FP',(False,True):'new_FP',(True,False):'resolved_FP',(False,False):'both_correct'}
               if int(y)==0 else {(False,False):'persistent_FN',(True,False):'new_FN',(False,True):'recovered_FN',(True,True):'both_detected'})[x,z]
        observed.append(state);key=(classes[int(y)],state);counts[key]+=1;groups[key].add(int(a['group_id'][i]))
        for label,f,c in [('v36',a,ca),('v42',b,cb)]:
            heads[key,label,'closed'][classes[int(f['closed_set'][i])]]+=1
            heads[key,label,'candidate'][classes[int(f['candidate_class'][i])]]+=1
            margins[key,label].append(float(f['scores'][i])-c)
    if observed!=list(states): raise ValueError('Independent transition audit failed')
    if len(table)!=len(counts): raise ValueError('Independent slice coverage failed')
    for r in table:
        key=r['class_id'],r['transition']
        assert r['rows']==counts[key] and r['patterns']==len(groups[key])
        for label in ('v36','v42'):
            v=margins[key,label]
            assert r[label+'_closed_heads']==dict(heads[key,label,'closed'])
            assert r[label+'_candidate_heads']==dict(heads[key,label,'candidate'])
            assert r[label+'_margin_min']==min(v) and r[label+'_margin_max']==max(v)
            assert r[label+'_margin_median']==statistics.median(v)
            assert r[label+'_near_cut_001']==sum(abs(x)<=.01 for x in v)
    return dict(rows=len(observed),slices=len(table),all_transitions_groups_heads_margins_verified=True)
