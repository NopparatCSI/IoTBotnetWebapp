"""Source-bound capability for a fixed absolute raw range; no feature formula changes."""
import hashlib,os
from dataclasses import dataclass
from pathlib import Path
from common_contract import HERE,need,read,sha,hexsha,canonical,bindings
FEAS='DEVELOPMENT_FEASIBILITY_ONLY'
PARENT=HERE.parent/'common_ipv4_real_feasibility_2026-11-03_v1'
def code_hash():return hashlib.sha256(canonical(bindings())).hexdigest()
def window_shape(s):
    need(all(type(s[k])is int for k in ('raw_start','raw_end','raw_count','full_count')),'WINDOW_RANGE')
    need(1<=s['raw_start']<=s['raw_end']<=s['full_count']<=16000000 and s['raw_count']==s['raw_end']-s['raw_start']+1 and 0<s['raw_count']<=50000,'WINDOW_RANGE')
def trusted(auth):
    need(sha(PARENT/'SOFTWARE_MANIFEST.json')==auth['parent_manifest_sha256'],'PARENT_SHA');seal=read(PARENT/'SOFTWARE_MANIFEST.json')
    for name in ('A05_PROPOSAL.json','ADMISSION_MANIFEST.json','actual/attempt_002/ATTEMPT_RECEIPT.json'):need(sha(PARENT/name)==seal['files'][name],'PARENT_SHA')
    need(sha(PARENT/'A05_PROPOSAL.json')==auth['proposal_sha256'],'PROPOSAL_SHA')
    p=read(PARENT/'A05_PROPOSAL.json');base=read(PARENT/'ADMISSION_MANIFEST.json');scope=read(PARENT/'actual/attempt_002/ATTEMPT_RECEIPT.json')
    need(scope['status']=='ALL_THREE_B42_FEASIBILITY_PASS','PARENT_SCOPE_GATE')
    sources=[dict(scenario=r['scenario'],role=FEAS,files=r['source_files'],original_files=s['original_files'],raw_start=r['raw_start'],raw_end=r['raw_end'],raw_count=r['raw_count'],full_count=a['full_count']) for r,s,a in zip(p['ranges'],base['sources'],scope['scopes'])]
    return sources,base['resource_bounds'],sha(PARENT/'actual/attempt_002/ATTEMPT_RECEIPT.json')

@dataclass(frozen=True)
class RangeGrant:
    manifest_path:str
    manifest_sha:str
    scenario:str
    capture_sha:str
    labels_sha:str
    raw_start:int
    raw_end:int
    count:int
    schema_sha:str
    clock_sha:str
    code_sha:str
    fixture:bool
    @property
    def epoch(self):return (self.scenario,'interface0','capture_clock',f'a05_cold_raw{self.raw_start}_{self.raw_end}',self.capture_sha)
    def binding(self):return dict(self.__dict__,role=FEAS,epoch_mode='COLD_START_PER_FIXED_WINDOW')
    def validate(self,role,epoch):
        auth=read(HERE/'AUTHORIZATION_A05.json');need(role==FEAS and tuple(epoch)==self.epoch,'GRANT_EPOCH_ERROR')
        need(type(self.fixture)is bool and self.code_sha==code_hash() and sha(self.manifest_path)==self.manifest_sha,'GRANT_BINDING_ERROR')
        m=read(self.manifest_path);s=next((v for v in m['sources'] if v['scenario']==self.scenario),None)
        need(s is not None and self.scenario in auth['allowed_scenarios'] and m['role']==FEAS and s['role']==FEAS,'GRANT_BINDING_ERROR')
        window_shape(s)
        need((self.raw_start,self.raw_end,self.count)==(s['raw_start'],s['raw_end'],s['raw_count']),'GRANT_BINDING_ERROR')
        need(self.capture_sha==s['files'][0]['sha256'] and self.labels_sha==s['files'][1]['sha256'],'GRANT_BINDING_ERROR')
        need(self.schema_sha==m['schema_sha256']==auth['schema_sha256'] and self.clock_sha==m['clock_policy_sha256'],'GRANT_BINDING_ERROR')
        need(m['epoch_mode']=='COLD_START_PER_FIXED_WINDOW' and m['training_ready'] is False and m['blind_CONFIRM_eligible'] is False,'GRANT_BINDING_ERROR')
        if self.fixture:
            need('PAIR_RECEIVER_TEST_WORK' in os.environ and Path(self.manifest_path).resolve().is_relative_to(Path(os.environ['PAIR_RECEIVER_TEST_WORK']).resolve()),'GRANT_FIXTURE_ERROR')
        else:need(self.manifest_sha==auth['manifest_sha256'] and self.count==50000,'GRANT_BINDING_ERROR')
    def check_event(self,raw,seq):need(self.raw_start<=raw<=self.raw_end and 1<=seq<=self.count,'WINDOW_EVENT_RANGE')

def verify_window(path,pinned,expected_sources,*,role=FEAS,fixture=False):
    need(role==FEAS,'ROLE_DENIED');need(hexsha(pinned) and sha(path)==pinned,'MANIFEST_SHA')
    m=read(path);auth=read(HERE/'AUTHORIZATION_A05.json')
    need(m['role']==FEAS and m['training_ready'] is False and m['blind_CONFIRM_eligible'] is False and m['download'] is False,'ROLE_DENIED')
    need(m['sources']==expected_sources and len(m['sources'])>0 and len({s['scenario'] for s in m['sources']})==len(m['sources']) and all(s['scenario'] in auth['allowed_scenarios'] for s in m['sources']),'SOURCE_WHITELIST')
    need(m['schema_sha256']==auth['schema_sha256'] and m['label_profile']=='indexed_x_1based_v1','SCHEMA_BINDING_ERROR')
    need(m['epoch_mode']=='COLD_START_PER_FIXED_WINDOW','EPOCH_MODE')
    need(m['clock_policy_sha256']==sha(HERE.parents[1]/'deliverables/packet_clock_policy_2026-11-03_v1/CLOCK_POLICY.json'),'POLICY_BINDING_ERROR')
    approved=read(HERE/'ADMISSION_MANIFEST.json')['resource_bounds'];lim=m['resource_bounds']
    need(set(lim)==set(approved) and all(type(v)is int and 0<v<=approved[k] for k,v in lim.items()),'LIMIT_CONFIG_ERROR')
    if fixture:
        need('PAIR_RECEIVER_TEST_WORK' in os.environ,'FIXTURE_DENIED');work=Path(os.environ['PAIR_RECEIVER_TEST_WORK']).resolve();need(Path(path).resolve().is_relative_to(work),'FIXTURE_DENIED')
    else:
        sources,bounds,scope_sha=trusted(auth)
        need(pinned==auth['manifest_sha256'] and m['sources']==sources and lim==bounds and m['parent_scope_receipt_sha256']==scope_sha,'MANIFEST_BINDING_ERROR')
    visited=set()
    for s in m['sources']:
        window_shape(s);need(s['role']==FEAS and len(s['files'])==2,'ROLE_DENIED')
        for i,v in enumerate(s['files']):
            p=Path(v['path']).resolve();need(p not in visited,'DUPLICATE_SOURCE');visited.add(p)
            if fixture:need(p.is_relative_to(work),'FIXTURE_DENIED')
            cap=lim['capture_bytes_per_source' if i==0 else 'label_bytes_per_source'];need(type(v['bytes'])is int and 0<v['bytes']<=cap,'SOURCE_LIMIT')
            need(hexsha(v['sha256']) and p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],'SOURCE_SHA')
    grants=[RangeGrant(str(Path(path).resolve()),pinned,s['scenario'],s['files'][0]['sha256'],s['files'][1]['sha256'],s['raw_start'],s['raw_end'],s['raw_count'],m['schema_sha256'],m['clock_policy_sha256'],code_hash(),fixture) for s in m['sources']]
    for g in grants:g.validate(role,g.epoch)
    return m,grants
