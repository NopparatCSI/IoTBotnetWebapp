"""Independent A05 admission; no candidate capability or engine imports."""
import json,os
from pathlib import Path
from reference_admission import digest,check
HERE=Path(__file__).resolve().parent;PARENT=HERE.parent/'common_ipv4_real_feasibility_2026-11-03_v1'
def verify_reference_window(path,pinned,expected_sources,role='DEVELOPMENT_FEASIBILITY_ONLY',fixture=False):
    check(role=='DEVELOPMENT_FEASIBILITY_ONLY','ROLE_DENIED');check(digest(path)==pinned,'MANIFEST_SHA')
    m=json.loads(Path(path).read_bytes());a=json.loads((HERE/'AUTHORIZATION_A05.json').read_bytes())
    check(m['role']==role and m['training_ready'] is False and m['blind_CONFIRM_eligible'] is False and m['download'] is False,'ROLE_DENIED')
    sources=m['sources'];check(sources==expected_sources and len(sources)>0 and len(set(s['scenario'] for s in sources))==len(sources) and all(s['scenario'] in a['allowed_scenarios'] for s in sources),'SOURCE_WHITELIST')
    check(m['schema_sha256']==a['schema_sha256'] and m['label_profile']=='indexed_x_1based_v1','SCHEMA_BINDING_ERROR');check(m['epoch_mode']=='COLD_START_PER_FIXED_WINDOW','EPOCH_MODE')
    check(m['clock_policy_sha256']==digest(HERE.parents[1]/'deliverables/packet_clock_policy_2026-11-03_v1/CLOCK_POLICY.json'),'POLICY_BINDING_ERROR')
    bound=json.loads((HERE/'ADMISSION_MANIFEST.json').read_bytes())['resource_bounds'];limits=m['resource_bounds']
    check(set(limits)==set(bound) and all(type(v)is int and 0<v<=bound[k] for k,v in limits.items()),'LIMIT_CONFIG_ERROR')
    if fixture:
        check('PAIR_RECEIVER_TEST_WORK' in os.environ,'FIXTURE_DENIED');work=Path(os.environ['PAIR_RECEIVER_TEST_WORK']).resolve();check(Path(path).resolve().is_relative_to(work),'FIXTURE_DENIED')
    else:
        check(digest(PARENT/'SOFTWARE_MANIFEST.json')==a['parent_manifest_sha256'],'PARENT_SHA');seal=json.loads((PARENT/'SOFTWARE_MANIFEST.json').read_bytes())
        for n in ('A05_PROPOSAL.json','ADMISSION_MANIFEST.json','actual/attempt_002/ATTEMPT_RECEIPT.json'):check(digest(PARENT/n)==seal['files'][n],'PARENT_SHA')
        check(digest(PARENT/'A05_PROPOSAL.json')==a['proposal_sha256'],'PROPOSAL_SHA')
        p=json.loads((PARENT/'A05_PROPOSAL.json').read_bytes());base=json.loads((PARENT/'ADMISSION_MANIFEST.json').read_bytes());previous=json.loads((PARENT/'actual/attempt_002/ATTEMPT_RECEIPT.json').read_bytes())
        check(previous['status']=='ALL_THREE_B42_FEASIBILITY_PASS','PARENT_SCOPE_GATE')
        wanted=[{'scenario':r['scenario'],'role':role,'files':r['source_files'],'original_files':s['original_files'],'raw_start':r['raw_start'],'raw_end':r['raw_end'],'raw_count':r['raw_count'],'full_count':c['full_count']} for r,s,c in zip(p['ranges'],base['sources'],previous['scopes'])]
        check(pinned==a['manifest_sha256'] and sources==wanted and limits==base['resource_bounds'] and m['parent_scope_receipt_sha256']==digest(PARENT/'actual/attempt_002/ATTEMPT_RECEIPT.json'),'MANIFEST_BINDING_ERROR')
    seen=set()
    for s in sources:
        check(all(type(s[k])is int for k in ('raw_start','raw_end','raw_count','full_count')),'WINDOW_RANGE')
        check(0<s['raw_start']<=s['raw_end']<=s['full_count']<=16000000 and s['raw_end']-s['raw_start']+1==s['raw_count'] and s['raw_count']<=50000,'WINDOW_RANGE')
        check(s['role']==role and len(s['files'])==2,'ROLE_DENIED')
        for i,v in enumerate(s['files']):
            location=Path(v['path']).resolve();check(location not in seen,'DUPLICATE_SOURCE');seen.add(location)
            if fixture:check(location.is_relative_to(work),'FIXTURE_DENIED')
            cap=limits['capture_bytes_per_source'] if i==0 else limits['label_bytes_per_source'];check(type(v['bytes'])is int and 0<v['bytes']<=cap,'SOURCE_LIMIT')
            check(location.stat().st_size==v['bytes'] and digest(location)==v['sha256'],'SOURCE_SHA')
    return m
