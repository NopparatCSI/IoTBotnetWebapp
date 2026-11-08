import numpy as np

FIT,CALIBRATION,EVALUATION=0,1,2
ROLE_NAMES=('fit','calibration','evaluation')

def apportion(n,weights):
    if not isinstance(n,(int,np.integer)) or n<0:raise ValueError('Nonnegative integer group count required')
    w=np.asarray(weights,float)
    if w.shape!=(3,) or np.any(w<0) or not np.isclose(w.sum(),1):raise ValueError('Three probabilities summing to one required')
    exact=n*w;out=np.floor(exact).astype(np.int64);left=int(n-out.sum());order=np.lexsort((np.arange(3),-(exact-out)));out[order[:left]]+=1;assert out.sum()==n
    return out

def assign_roles(label_masks,anchors,seed=44):
    label_masks=np.asarray(label_masks);anchors=np.asarray(anchors,bool)
    if label_masks.ndim!=1 or anchors.shape!=label_masks.shape or np.any(label_masks<1) or np.any(label_masks>2047):raise ValueError('Aligned nonempty label memberships required')
    role=np.full(len(label_masks),255,np.uint8);role[anchors]=FIT;strata=[]
    for bitmask in np.unique(label_masks):
        at=np.flatnonzero((label_masks==bitmask)&~anchors);weights=(.2,.4,.4) if int(bitmask)&1 else (.75,0.,.25);counts=apportion(len(at),weights);order=np.random.default_rng([int(seed),23,int(bitmask)]).permutation(at);cursor=0
        for code,n in enumerate(counts):role[order[cursor:cursor+n]]=code;cursor+=int(n)
        strata.append(dict(label_mask=int(bitmask),groups_total=int(np.sum(label_masks==bitmask)),anchor_groups=int(np.sum((label_masks==bitmask)&anchors)),remaining_groups=len(at),weights=list(weights),remaining_group_counts=counts.tolist()))
    assert np.isin(role,[0,1,2]).all() and np.all(role[anchors]==FIT)
    return role,strata

def group_index(file_hashes,classes,devices):
    if not len(file_hashes) or not(len(file_hashes)==len(classes)==len(devices)):raise ValueError('Aligned source files/classes/devices required')
    if any(np.asarray(h).ndim!=1 or len(h)==0 for h in file_hashes):raise ValueError('Nonempty hash vectors required')
    hashes=np.concatenate(file_hashes);unique,inverse,counts=np.unique(hashes,return_inverse=True,return_counts=True);inverse=inverse.astype(np.uint32);labels=np.zeros(len(unique),np.uint16);device_masks=np.zeros(len(unique),np.uint8);anchors=np.zeros(len(unique),bool);source_anchors=[];offsets=np.r_[0,np.cumsum([len(h) for h in file_hashes])]
    for i,(cls,device) in enumerate(zip(classes,devices)):
        if not 0<=int(cls)<=10 or not 0<=int(device)<5:raise ValueError('Canonical class and original-train device codes required')
        ids=inverse[offsets[i]:offsets[i+1]];np.bitwise_or.at(labels,ids,np.uint16(1<<int(cls)));np.bitwise_or.at(device_masks,ids,np.uint8(1<<int(device)));u,n=np.unique(ids,return_counts=True);j=int(np.argmax(n));gid=int(u[j]);anchors[gid]=True;source_anchors.append(dict(file_position=i,group_id=gid,source_rows=len(ids),source_unique_groups=len(u),anchor_rows_in_source=int(n[j]),anchor_fraction=float(n[j]/len(ids))))
    role,strata=assign_roles(labels,anchors)
    return dict(hashes=unique,inverse=inverse,row_counts=counts,label_masks=labels,device_masks=device_masks,anchors=anchors,role=role,source_anchors=source_anchors,offsets=offsets,strata=strata)

def fit_positions(roles):
    roles=np.asarray(roles)
    if roles.ndim!=1 or roles.dtype.kind not in 'iu' or not np.isin(roles,[0,1,2]).all():raise ValueError('Canonical global role codes required')
    return np.flatnonzero(roles==FIT)

def rank_blocks(roles):
    roles=np.asarray(roles);fit_positions(roles);out=np.full(len(roles),255,np.uint8)
    for code in (CALIBRATION,EVALUATION):
        at=np.flatnonzero(roles==code)
        if len(at):out[at]=np.minimum(np.arange(len(at))*5//len(at),4).astype(np.uint8)
    return out

def eligibility(route_rows):
    targets=('gafgyt_tcp','gafgyt_udp','mirai_udpplain');bydev={r['evaluation_device']:r for r in route_rows};coverage={}
    for cls in targets:
        values={d:r['evaluation_attack_rows'][cls] for d,r in bydev.items()};coverage[cls]=dict(rows_no_rotation_repeat=sum(values.values()),held_devices_support20=sum(n>=20 for n in values.values()),device_rows=values,passes=sum(n>=20 for n in values.values())>=2)
    benign_cal=all(r['calibration_min_benign_block_rows']>=1000 for r in route_rows);benign_eval=all(r['evaluation_min_benign_block_rows']>=1000 for r in route_rows);fit_min=all(r['minimum_fit_file_budget']>=1000 for r in route_rows);cap=all(r['all_attack_files_have_10k_budget'] for r in route_rows);coverage_ok=all(r['passes'] for r in coverage.values())
    feasible=benign_cal and benign_eval and fit_min and cap and coverage_ok
    return dict(status='group_design_feasible_for_separate_training_protocol' if feasible else 'group_design_has_support_or_budget_limitations',coverage=coverage,source_calibration_5blocks_min1000=benign_cal,evaluation_5blocks_min1000=benign_eval,minimum_fit_file_rows1000=fit_min,requested_attack_cap10k_feasible=cap,target_coverage_sufficient=coverage_ok,design_feasible=feasible,fit_authorized=False,new_models=0,new_predictions=0)
