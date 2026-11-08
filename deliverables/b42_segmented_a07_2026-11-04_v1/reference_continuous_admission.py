"""Separate metadata/hash whitelist implementation; no candidate admission import."""
import hashlib,json,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
def get(p):return json.loads(Path(p).read_text('utf-8'))
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def verify(path,pinned,*,role='DEVELOPMENT_FEASIBILITY_ONLY',fixture=False):
    if role!='DEVELOPMENT_FEASIBILITY_ONLY':raise ValueError('ROLE_DENIED')
    if digest(path)!=pinned:raise ValueError('MANIFEST_SHA')
    m=get(path);a=get(HERE/'AUTHORIZATION_CONTINUOUS.json')
    if m['role']!=role or m['training_ready']is not False or m['blind_CONFIRM_eligible']is not False:raise ValueError('ROLE_DENIED')
    policy=HERE.parents[1]/'deliverables/packet_clock_policy_2026-11-03_v1/CLOCK_POLICY.json'
    if (m['schema_sha256'],m['clock_policy_sha256'])!=(a['schema_sha256'],digest(policy)):raise ValueError('SCHEMA_POLICY_BINDING')
    if m['epoch_mode']!='COLD_START_PER_FIXED_WINDOW' or m['max_rows_per_audit']!=200001 or m['output_budget']!=1073741824:raise ValueError('LIMIT_CONFIG_ERROR')
    work=Path(os.environ.get('PAIR_RECEIVER_TEST_WORK','__absent__')).resolve()
    if fixture:
        if 'PAIR_RECEIVER_TEST_WORK'not in os.environ or not Path(path).resolve().is_relative_to(work):raise ValueError('FIXTURE_DENIED')
    elif pinned!=a['bounded_manifest_sha256']:raise ValueError('MANIFEST_BINDING_ERROR')
    base=get(HERE/'WINDOW_MANIFEST.json')['sources'];names=[]
    for s in m['sources']:
        if s['scenario']not in [x['scenario']for x in base] or s['scenario']in names:raise ValueError('SOURCE_WHITELIST')
        names.append(s['scenario']);b=next(x for x in base if x['scenario']==s['scenario'])
        v=[s[k]for k in ['raw_start','raw_end','full_count']]
        if not all(type(x)is int for x in v) or not 1<=v[0]<=v[1]<=v[2]<=16000000 or v[1]-v[0]+1>200001:raise ValueError('WINDOW_RANGE')
        if s['role']!=role or len(s['files'])!=2:raise ValueError('ROLE_DENIED')
        if not fixture and (s['files']!=b['files'] or v[2]!=b['full_count']):raise ValueError('SOURCE_WHITELIST')
        for i,f in enumerate(s['files']):
            p=Path(f['path']).resolve()
            if fixture and not p.is_relative_to(work):raise ValueError('FIXTURE_DENIED')
            if p.stat().st_size!=f['bytes'] or f['bytes']>(1073741824 if i==0 else 134217728) or digest(p)!=f['sha256']:raise ValueError('SOURCE_SHA')
    if not names:raise ValueError('SOURCE_WHITELIST')
    return m
