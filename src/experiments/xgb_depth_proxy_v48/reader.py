import numpy as np
from src.experiments.rf_benign_density_coverage_v42_p2.loader import BoundReader
from .common import META,ROLES,read,sha,arrsha,load


def authorize(local_role,ready):
    if local_role not in ROLES:raise PermissionError('OfficialCAL/EVAL/unknownrole is not a pilot capability')
    if local_role=='MODEL_DEV' and not ready():raise PermissionError('Six distinct frozen proxycuts required before MODEL_DEVfeatures')


class PilotReader:
    def __init__(self,root,contract,cutproof):
        self.root=root.resolve();self.contract=contract;self.cutproof=cutproof;self.events=[];self.cache={}
        self.manifest=self.checked_json(contract['dataset_manifest_path'],contract['dataset_manifest_sha256'])
        self._backend=BoundReader(self.root,self.manifest)
    def checked(self,path,expected):
        p=(self.root/path).resolve()
        if not p.is_relative_to(self.root):raise PermissionError('Path escaped dataset root')
        if sha(p)!=expected:raise ValueError('Frozen input changed:'+path)
        return p
    def checked_json(self,p,h):return read(self.checked(p,h))
    def get(self,fold_id,local_role):
        authorize(local_role,self.cutproof)
        key=fold_id,local_role
        if key in self.cache:return self.cache[key]
        spec=next((f for f in self.contract['folds'] if f['fold_id']==fold_id),None)
        if spec is None:raise PermissionError('Unknown source fold')
        sample=next(s for s in self.contract['samples'] if s['fold_id']==fold_id)
        f=load(self.checked(sample['rows_path'],sample['rows_sha256']))
        if set(f)!=set(META):raise ValueError('Expected frozen fullFIT identity metadata')
        parts=load(self.checked(sample['partition_path'],sample['partition_sha256']))
        weights=np.load(self.checked(sample['full_weights_path'],sample['full_weights_sha256']),allow_pickle=False)
        roles=parts['local_roles'];n=len(f['classes'])
        if roles.shape!=(n,) or roles.dtype.kind not in 'iu' or set(np.unique(roles))!={0,1,2} or arrsha(roles)!=sample['local_roles_sha256']:raise ValueError('Local role identity changed')
        if weights.shape!=(n,) or weights.dtype!=np.float64 or not np.isfinite(weights).all() or np.any(weights<=0):raise ValueError('Frozen fullweights invalid')
        for code,name in enumerate(ROLES):
            indices=parts[name+'_indices'];w=parts[name+'_weights'];identity=sample['partitions'][name]
            if indices.dtype.kind not in 'iu' or not np.array_equal(indices,np.flatnonzero(roles==code)):raise ValueError('Partition positions differ')
            if len(indices)!=identity['rows'] or arrsha(indices)!=identity['indices_sha256'] or arrsha(w)!=identity['weights_sha256'] or not np.array_equal(w,weights[indices]):raise ValueError('Indices/weights binding changed')
        unique=np.unique(f['group_id'])
        if sum(len(np.unique(f['group_id'][roles==code])) for code in range(3))!=len(unique):raise PermissionError('Globalgroup split acrosslocalroles')
        indices=parts[local_role+'_indices'];frame={k:f[k][indices] for k in META};w=parts[local_role+'_weights'].copy()
        codes=[self.manifest['device_codes'].index(d) for d in spec['fit_devices']]
        if not set(np.unique(frame['devices']))<=set(codes):raise PermissionError('Held/foreign source in pilot')
        if local_role in ('INNER_FIT','MODEL_DEV'):
            if any(len(np.unique(frame['group_id'][frame['classes']==c]))<20 for c in range(11)):raise ValueError('Twentygroups/class required')
        if local_role in ('PROXY_CAL','MODEL_DEV'):
            normal=frame['classes']==0
            if int(normal.sum())<500 or len(np.unique(frame['group_id'][normal]))<200:raise ValueError('Proxy normal support below500/200')
            if any(len(np.unique(frame['group_id'][normal&(frame['devices']==d)]))<100 for d in codes):raise ValueError('Normal100groups/source required')
        if local_role=='PROXY_CAL' and np.any(frame['classes']!=0):raise PermissionError('ProxyCALnormalonly')
        self.events.append(dict(action='local_role_authorized',fold_id=fold_id,local_role=local_role,MODEL_DEV_cutproof=local_role=='MODEL_DEV',rows=len(indices),global_role=0))
        x=self._backend.fit_features(frame,role='FIT')
        for v in [x,w,*frame.values()]:v.flags.writeable=False
        self.cache[key]=(frame,x,w);return self.cache[key]


def calibrate(f,scores,role):
    if role!='PROXY_CAL' or np.any(f['classes']!=0):raise PermissionError('Only localpurebenignPROXY_CAL')
    s=np.asarray(scores)
    if s.ndim!=1 or len(s)!=len(f['classes']) or len(s)<500 or not np.isfinite(s).all() or np.any(s<0) or np.any(s>1):raise ValueError('FiniteproxyCAL >=500rows')
    budget=len(s)//100;boundary=float(np.sort(s)[len(s)-budget-1]);cut=float(np.nextafter(boundary,np.inf))
    return cut,dict(rows=len(s),budget=budget,boundary=boundary,threshold=cut,FP=int(np.sum(s>=cut)))
