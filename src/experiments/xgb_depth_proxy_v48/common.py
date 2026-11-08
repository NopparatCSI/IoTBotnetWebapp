from pathlib import Path
import hashlib,json
import numpy as np

META=('file_id','row_index','classes','devices','group_id','blocks')
ROLES=('PROXY_CAL','MODEL_DEV','INNER_FIT')
CLASSES=['benign','gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def arrsha(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def put(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def record(p,x):x=dict(x);x['sha256']=digest(x);put(p,x);return x
def checked_record(p):
    x=read(p)
    if x['sha256']!=digest({k:v for k,v in x.items() if k!='sha256'}):raise ValueError('Canonical seal changed')
    return x
def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def seal(folder):return record(Path(folder)/'completion.json',dict(files={p.relative_to(folder).as_posix():sha(p) for p in sorted(Path(folder).rglob('*')) if p.is_file()}))
def check_seal(folder):
    x=checked_record(Path(folder)/'completion.json')
    for rel,h in x['files'].items():
        if sha(Path(folder)/rel)!=h:raise ValueError('Unit changed: '+rel)
    return x
def paired(a,b):
    for k in META:
        if not np.array_equal(a[k],b[k]):raise ValueError('Paired metadata differs: '+k)
