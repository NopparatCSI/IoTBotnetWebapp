from collections import Counter,defaultdict
import hashlib,heapq
import numpy as np

NAMES=('PROXY_CAL','MODEL_DEV','INNER_FIT')
CLASSES=['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']
def rank(g):return hashlib.sha256(('v47|seed44|group|'+str(int(g))).encode()).digest()
def normal_role(g):
    v=int.from_bytes(hashlib.sha256(('v46|seed44|group|'+str(int(g))).encode()).digest(),'big')%5
    return v if v<2 else 2


def records(f):
    if any(np.asarray(f[k]).ndim!=1 or np.asarray(f[k]).dtype.kind not in 'iu' for k in ('classes','group_id','devices')):raise ValueError('Integer aligned metadata')
    if len({len(f[k]) for k in ('classes','group_id','devices')})!=1 or not len(f['classes']):raise ValueError('Nonempty aligned metadata')
    if np.any(f['classes']<0) or np.any(f['classes']>10) or np.any(f['group_id']<0) or np.any(f['devices']<0):raise ValueError('Invalid class/identity')
    table=defaultdict(Counter)
    for gid,y in zip(f['group_id'],f['classes']):table[int(gid)][int(y)]+=1
    return dict(table)


def select(f):
    table=records(f);totals=Counter(map(int,f['classes']));byclass={c:{g for g,ys in table.items() if c in ys and 0 not in ys} for c in range(1,11)}
    sizes={c:len(gs) for c,gs in byclass.items()};quotas={c:max(20,(n+4)//5) for c,n in sizes.items()}
    anchors={g for g,ys in table.items() if 0 not in ys and any(2*count>totals[c] for c,count in ys.items())}
    roles={g:normal_role(g) if set(ys)=={0} else 2 for g,ys in table.items()};selected=set();dev=Counter();trace=[];failures=[]
    for g,ys in table.items():
        if 0 in ys and len(ys)>1:failures.append('Normal/attack mixed group:'+str(g))
    for c in range(1,11):
        if sizes[c]-quotas[c]<20:failures.append(f'class{c}:cannot keep20INNER_FIT andquota{quotas[c]}MODEL_DEV')
        if len(byclass[c]-anchors)<quotas[c]:failures.append(f'class{c}:insufficient non-anchor groups')
    # Priority entries hold an upper bound on current missing-label gain; stale entries are requeued.
    heaps={c:[(-len(table[g]),rank(g),g) for g in gs-anchors] for c,gs in byclass.items()}
    for h in heaps.values():heapq.heapify(h)
    if not failures:
        while any(dev[c]<quotas[c] for c in range(1,11)):
            c=min((c for c in range(1,11) if dev[c]<quotas[c]),key=lambda c:(sizes[c],c));chosen=None
            while heaps[c]:
                old_gain,r,g=heapq.heappop(heaps[c])
                if g in selected:continue
                if any(sizes[k]-dev[k]-1<20 for k in table[g]):continue
                gain=sum(dev[k]<quotas[k] for k in table[g])
                if -old_gain!=gain:heapq.heappush(heaps[c],(-gain,r,g));continue
                chosen=g;break
            if chosen is None:failures.append('Greedy exhausted atclass'+str(c));break
            selected.add(chosen);roles[chosen]=1
            for k in table[chosen]:dev[k]+=1
            trace.append(dict(step=len(trace),requested_class=c,group_id=chosen,label_set=sorted(table[chosen]),gain=gain,rank_hex=rank(chosen).hex()))
    assigned=np.array([roles[int(g)] for g in f['group_id']],np.uint8)
    return assigned,dict(class_group_totals=sizes,MODEL_DEV_quotas=quotas,actual_attack_DEV_groups={c:dev[c] for c in range(1,11)},
        anchor_groups=sorted(anchors),failures=failures,trace=trace)


def assess(f,roles,allocation,sources):
    table=records(f);counts=[];normal=[];failures=list(allocation['failures']);mixed=[];anchors=[]
    full=Counter(map(int,f['classes']))
    group_roles=defaultdict(set)
    for gid,role in zip(f['group_id'],roles):group_roles[int(gid)].add(int(role))
    for code,name in enumerate(NAMES):
        for cls in range(11):
            mask=(roles==code)&(f['classes']==cls)
            counts.append(dict(role=name,class_id=CLASSES[cls],rows=int(mask.sum()),groups=int(len(np.unique(f['group_id'][mask])))))
        for d in sources:
            mask=(roles==code)&(f['classes']==0)&(f['devices']==d)
            normal.append(dict(role=name,device_code=int(d),rows=int(mask.sum()),groups=int(len(np.unique(f['group_id'][mask])))))
    for g,ys in table.items():
        actual=group_roles[g]
        if len(actual)!=1:failures.append('Group leaked:'+str(g))
        role=next(iter(actual))
        if len(ys)>1:mixed.append(dict(group_id=g,local_role=NAMES[role],class_rows={CLASSES[c]:n for c,n in sorted(ys.items())},type_error_rows_lower_bound=sum(ys.values())-max(ys.values())))
        if g in allocation['anchor_groups']:
            anchors.append(dict(group_id=g,role=NAMES[role],class_rows={CLASSES[c]:n for c,n in sorted(ys.items())}))
            if role!=2:failures.append('Anchor moved:'+str(g))
        if role==0 and set(ys)!={0}:failures.append('Non-normal PROXY_CAL')
    for r in counts:
        cls=CLASSES.index(r['class_id'])
        if r['role'] in ('INNER_FIT','MODEL_DEV') and r['groups']<20:failures.append(r['role']+':'+r['class_id']+':groups<20')
        if r['role']=='INNER_FIT' and 2*r['rows']<full[cls]:failures.append('INNER_FITclassmass<50%:'+r['class_id'])
        if r['role']=='MODEL_DEV' and cls and r['groups']<allocation['MODEL_DEV_quotas'][cls]:failures.append('Classquota missing:'+str(cls))
    for code,name in enumerate(NAMES[:2]):
        mask=(roles==code)&(f['classes']==0)
        if int(mask.sum())<500 or len(np.unique(f['group_id'][mask]))<200:failures.append(name+':normal support<500rows/200groups')
        for r in normal:
            if r['role']==name and r['groups']<100:failures.append(name+':normal sourcegroups<100 device'+str(r['device_code']))
    return dict(feasible=not failures,failures=failures,class_support=counts,normal_source_support=normal,mixed_attack_groups=mixed,
        anchor_details=anchors,role_rows={name:int(np.sum(roles==i)) for i,name in enumerate(NAMES)},
        type_error_rows_lower_bound={name:sum(r['type_error_rows_lower_bound'] for r in mixed if r['local_role']==name) for name in NAMES})
