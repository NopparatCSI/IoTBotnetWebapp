from pathlib import Path
from collections import defaultdict
import numpy as np
from src.experiments.xgb_depth_proxy_v48.common import META,arrsha,sha,put
from src.experiments.xgb_depth_proxy_v48.learner import parameters
from src.experiments.rf_benign_density_coverage_v42_p2.loader import fingerprints


def create(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True);rng=np.random.default_rng(44);labels=[];devices=[];roles=[];gids=[];group=0
    for role,n in [(2,1200),(0,500),(1,500)]:
        for i in range(n):labels.append(0);devices.append(i%4);roles.append(role);gids.append(group);group+=1
    for role,n in [(2,100),(1,20)]:
        starts={}
        for c in range(1,11):
            for i in range(n):starts[c,i]=len(labels);labels.append(c);devices.append(i%2);roles.append(role);gids.append(group);group+=1
        if role==1:
            for i in (0,1):gids[starts[5,i]]=gids[starts[4,i]]
    y=np.array(labels,np.uint8);d=np.array(devices,np.uint8);local=np.array(roles,np.uint8);g=np.array(gids,np.int64);n=len(y)
    x=rng.normal(0,.05,(n,115)).astype(np.float32);x[:,30]=y.astype(np.float32)
    _,first,inverse=np.unique(g,return_index=True,return_inverse=True);x=x[first][inverse]
    hashes=np.zeros(group,dtype='V16');masked=x.copy();masked[:,:30]=0
    for gid,h in zip(g,fingerprints(masked)):hashes[gid]=h
    (root/'groups').mkdir();np.savez_compressed(root/'groups/groups.npz',role=np.zeros(group,np.uint8),hashes=hashes)
    entries={'groups/groups.npz':dict(sha256=sha(root/'groups/groups.npz'),kind='metadata_npz',allowed_keys=['role','hashes'])};inventory=[]
    f=dict(classes=y,devices=d,group_id=g,blocks=np.arange(n,dtype=np.uint8)%5,file_id=np.zeros(n,np.int64),row_index=np.zeros(n,np.int64))
    for fid,(dev,cls) in enumerate(sorted(set(zip(map(int,d),map(int,y))))):
        take=np.flatnonzero((d==dev)&(y==cls));f['file_id'][take]=fid;f['row_index'][take]=np.arange(len(take));folder=root/f'files/f{fid}';folder.mkdir(parents=True)
        np.save(folder/'x.npy',x[take]);np.save(folder/'cache_rows.npy',np.arange(len(take),dtype=np.int64))
        np.savez_compressed(folder/'assignment.npz',row_index=np.arange(len(take),dtype=np.int64),group_id=g[take],role=np.zeros(len(take),np.uint8),block=f['blocks'][take])
        rel=lambda p:p.relative_to(root).as_posix()
        for name,kind,keys in [('x.npy','FIT_row_scoped_feature_cache',[]),('cache_rows.npy','metadata_npy',[]),('assignment.npz','metadata_npz',['row_index','group_id','role','block'])]:
            path=folder/name;entries[rel(path)]=dict(sha256=sha(path),kind=kind,allowed_keys=keys)
        inventory.append(dict(file_id=fid,device_id='S'+str(dev),class_index=cls,feature_path=rel(folder/'x.npy'),cache_rows_path=rel(folder/'cache_rows.npy'),assignment_path=rel(folder/'assignment.npz')))
    manifest=dict(entries=entries,inventory=inventory,device_codes=['S0','S1','S2','S3'],original_train_devices=['S0','S1','S2','S3'],groups_path='groups/groups.npz')
    put(root/'manifest.json',manifest);np.savez_compressed(root/'rows.npz',**f)
    counts=np.bincount(y,minlength=11);w=(len(y)/(11.*counts))[y].astype(np.float32).astype(np.float64);np.save(root/'full_weights.npy',w)
    payload={'local_roles':local};parts={}
    for code,name in enumerate(('PROXY_CAL','MODEL_DEV','INNER_FIT')):
        idx=np.flatnonzero(local==code).astype(np.int64);payload[name+'_indices']=idx;payload[name+'_weights']=w[idx];parts[name]=dict(rows=len(idx),indices_sha256=arrsha(idx),weights_sha256=arrsha(w[idx]))
    np.savez_compressed(root/'partitions.npz',**payload)
    samples=[];folds=[]
    for i in range(3):
        fold='inner_'+str(i).zfill(2);folds.append(dict(fold_id=fold,fit_devices=['S0','S1','S2','S3']))
        samples.append(dict(fold_id=fold,rows_path='rows.npz',rows_sha256=sha(root/'rows.npz'),partition_path='partitions.npz',partition_sha256=sha(root/'partitions.npz'),
            full_weights_path='full_weights.npy',full_weights_sha256=sha(root/'full_weights.npy'),local_roles_sha256=arrsha(local),partitions=parts))
    return dict(mode='synthetic',rounds=3,folds=folds,samples=samples,parameters={str(k):parameters(k) for k in (3,6)},dataset_manifest_path='manifest.json',dataset_manifest_sha256=sha(root/'manifest.json'))
