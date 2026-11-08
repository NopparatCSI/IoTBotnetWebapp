"""List/counter reference for the selector, without production heaps/helpers."""
from collections import Counter,defaultdict
import hashlib
import numpy as np


def independent(f):
    table=defaultdict(Counter);totals=Counter()
    for g,y in zip(f['group_id'],f['classes']):table[int(g)][int(y)]+=1;totals[int(y)]+=1
    roles={};attack={c:[] for c in range(1,11)};anchors=set();bad=[]
    def rank(g):return hashlib.sha256(('v47|seed44|group|'+str(g)).encode()).hexdigest()
    for g,ys in table.items():
        if set(ys)=={0}:
            b=int(hashlib.sha256(('v46|seed44|group|'+str(g)).encode()).hexdigest(),16)%5;roles[g]=b if b<2 else 2
        else:
            roles[g]=2
            if 0 in ys:bad.append('Normal/attack mixed group:'+str(g));continue
            for c in ys:attack[c].append(g)
            if any(n*2>totals[c] for c,n in ys.items()):anchors.add(g)
    ns={c:len(gs) for c,gs in attack.items()};quotas={c:max(20,(len(gs)+4)//5) for c,gs in attack.items()};dev=Counter();selected=set();trace=[]
    for c in range(1,11):
        if ns[c]-quotas[c]<20:bad.append(f'class{c}:cannot keep20INNER_FIT andquota{quotas[c]}MODEL_DEV')
        if len(set(attack[c])-anchors)<quotas[c]:bad.append(f'class{c}:insufficient non-anchor groups')
    pure={c:sorted((g for g in gs if g not in anchors and len(table[g])==1),key=lambda g:(rank(g),g)) for c,gs in attack.items()};positions=Counter()
    multiple={c:[g for g in gs if g not in anchors and len(table[g])>1] for c,gs in attack.items()}
    if not bad:
        while any(dev[c]<quotas[c] for c in range(1,11)):
            c=sorted((c for c in range(1,11) if dev[c]<quotas[c]),key=lambda c:(ns[c],c))[0];candidates=[]
            while positions[c]<len(pure[c]) and pure[c][positions[c]] in selected:positions[c]+=1
            if positions[c]<len(pure[c]):candidates.append(pure[c][positions[c]])
            candidates.extend(g for g in multiple[c] if g not in selected)
            legal=[g for g in candidates if all(ns[k]-dev[k]-1>=20 for k in table[g])]
            if not legal:bad.append('Greedy exhausted atclass'+str(c));break
            gain=lambda g:sum(dev[k]<quotas[k] for k in table[g])
            chosen=min(legal,key=lambda g:(-gain(g),rank(g),g));n_gain=gain(chosen);roles[chosen]=1;selected.add(chosen)
            for k in table[chosen]:dev[k]+=1
            trace.append(dict(step=len(trace),requested_class=c,group_id=chosen,label_set=sorted(table[chosen]),gain=n_gain,rank_hex=rank(chosen)))
    return np.array([roles[int(g)] for g in f['group_id']],np.uint8),dict(anchors=sorted(anchors),quotas=quotas,dev=dict(dev),trace=trace,failures=bad)


def verify_assignment(f,roles,allocation):
    other,result=independent(f);np.testing.assert_array_equal(roles,other)
    assert allocation['anchor_groups']==result['anchors'] and allocation['MODEL_DEV_quotas']==result['quotas']
    assert allocation['trace']==result['trace'] and allocation['failures']==result['failures']
    return dict(status='passed',rows=len(roles),groups=len(set(map(int,f['group_id']))),trace_steps=len(result['trace']))
