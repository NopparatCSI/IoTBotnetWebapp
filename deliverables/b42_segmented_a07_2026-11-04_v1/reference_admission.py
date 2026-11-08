"""Independent byte/source/role admission; no candidate admission/engine imports."""
import hashlib,json,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        while True:
            b=f.read(262144)
            if not b:break
            h.update(b)
    return h.hexdigest()
def check(condition,code):
    if not condition:raise ValueError(code)
def verify_reference(path,pinned,expected_sources,role='DEVELOPMENT_FEASIBILITY_ONLY',fixture=False):
    check(role=='DEVELOPMENT_FEASIBILITY_ONLY','ROLE_DENIED')
    check(digest(path)==pinned,'MANIFEST_SHA');m=json.loads(Path(path).read_bytes());auth=json.loads((HERE/'AUTHORIZATION.json').read_bytes())
    check(m['role']==role and m['training_ready'] is False and m['blind_CONFIRM_eligible'] is False and m['download'] is False,'ROLE_DENIED')
    check(m['sources']==expected_sources and all(s['scenario'] in auth['allowed_scenarios'] for s in m['sources']),'SOURCE_WHITELIST')
    check(m['schema_sha256']==auth['schema_sha256'] and m['label_profile']=='indexed_x_1based_v1','SCHEMA_BINDING_ERROR')
    clock=HERE.parents[1]/'deliverables/packet_clock_policy_2026-11-03_v1/CLOCK_POLICY.json'
    check(m['clock_policy_sha256']==digest(clock),'POLICY_BINDING_ERROR')
    proposal_path=HERE.parents[1]/'deliverables/common_ipv4_features_2026-11-03_v1/A04_PROPOSAL.json'
    proposal=json.loads(proposal_path.read_bytes());limits=m['resource_bounds']
    check(set(limits)==set(proposal['resource_bounds']) and all(type(value)is int and 0<value<=proposal['resource_bounds'][key] for key,value in limits.items()),'LIMIT_CONFIG_ERROR')
    check(type(m['prefix_raw_limit'])is int and 0<m['prefix_raw_limit']<=50000,'PREFIX_LIMIT')
    if fixture:
        check('PAIR_RECEIVER_TEST_WORK' in os.environ,'FIXTURE_DENIED');root=Path(os.environ['PAIR_RECEIVER_TEST_WORK']).resolve();check(Path(path).resolve().is_relative_to(root),'FIXTURE_DENIED')
    else:
        check(pinned==auth['manifest_sha256'] and limits==proposal['resource_bounds'] and m['prefix_raw_limit']==50000,'MANIFEST_BINDING_ERROR')
        check(digest(proposal_path)==auth['proposal_sha256'],'PROPOSAL_SHA')
        source_list=[{'scenario':s['scenario'],'role':role,'files':s['existing_immutable_copies'],'original_files':s['original_files']} for s in proposal['sources']]
        check(expected_sources==source_list,'SOURCE_WHITELIST')
    seen=set()
    for source in m['sources']:
        check(source['role']==role and len(source['files'])==2,'ROLE_DENIED')
        for i,item in enumerate(source['files']):
            p=Path(item['path']).resolve();check(p not in seen,'DUPLICATE_SOURCE');seen.add(p)
            if fixture:check(p.is_relative_to(root),'FIXTURE_DENIED')
            cap=limits['capture_bytes_per_source'] if i==0 else limits['label_bytes_per_source']
            check(type(item['bytes'])is int and 0<item['bytes']<=cap,'SOURCE_LIMIT')
            check(p.stat().st_size==item['bytes'] and digest(p)==item['sha256'],'SOURCE_SHA')
    return m
