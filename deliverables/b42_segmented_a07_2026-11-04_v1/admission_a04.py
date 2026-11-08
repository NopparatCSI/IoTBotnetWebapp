"""Role/source/schema/clock admission and bounded per-source feature capabilities."""
from dataclasses import dataclass
from pathlib import Path
import hashlib,os
from common_contract import HERE,ROLE,Fault,need,sha,read,canonical,bindings,hexsha
FEAS='DEVELOPMENT_FEASIBILITY_ONLY'
def epoch_for(scenario,capture_sha):return (scenario,'interface0','capture_clock','a04_prefix_epoch',capture_sha)
def code_hash():return hashlib.sha256(canonical(bindings())).hexdigest()
@dataclass(frozen=True)
class Grant:
    manifest_path:str
    manifest_sha:str
    scenario:str
    capture_sha:str
    labels_sha:str
    prefix_limit:int
    schema_sha:str
    clock_sha:str
    code_sha:str
    fixture:bool
    @property
    def epoch(self):return epoch_for(self.scenario,self.capture_sha)
    def binding(self):return dict(manifest_path=self.manifest_path,manifest_sha=self.manifest_sha,scenario=self.scenario,capture_sha=self.capture_sha,labels_sha=self.labels_sha,
        prefix_limit=self.prefix_limit,schema_sha=self.schema_sha,clock_sha=self.clock_sha,code_sha=self.code_sha,fixture=self.fixture,role=FEAS)
    def validate(self,role,epoch):
        auth=read(HERE/'AUTHORIZATION.json')
        need(role==FEAS and tuple(epoch)==self.epoch,'GRANT_EPOCH_ERROR')
        need(self.scenario in auth['allowed_scenarios'] and self.schema_sha==auth['schema_sha256'] and self.code_sha==code_hash(),'GRANT_BINDING_ERROR')
        need(0<self.prefix_limit<=50000 and sha(self.manifest_path)==self.manifest_sha,'GRANT_BINDING_ERROR')
        m=read(self.manifest_path);source=next((s for s in m['sources'] if s['scenario']==self.scenario),None)
        need(type(self.fixture)is bool and source is not None and source['role']==FEAS,'GRANT_BINDING_ERROR')
        need(m['prefix_raw_limit']==self.prefix_limit and m['schema_sha256']==self.schema_sha and m['clock_policy_sha256']==self.clock_sha,'GRANT_BINDING_ERROR')
        need(source['files'][0]['sha256']==self.capture_sha and source['files'][1]['sha256']==self.labels_sha,'GRANT_BINDING_ERROR')
        if self.fixture:
            need('PAIR_RECEIVER_TEST_WORK' in os.environ and Path(self.manifest_path).resolve().is_relative_to(Path(os.environ['PAIR_RECEIVER_TEST_WORK']).resolve()),'GRANT_FIXTURE_ERROR')
        else:need(self.manifest_sha==auth['manifest_sha256'] and self.prefix_limit==50000,'GRANT_BINDING_ERROR')
    def check_event(self,raw,seq):need(0<raw<=self.prefix_limit and 0<seq<=self.prefix_limit,'PREFIX_LIMIT')

def verify(path,expected_sha,expected_sources,*,role=FEAS,fixture=False):
    need(role==FEAS,'ROLE_DENIED')
    need(hexsha(expected_sha) and sha(path)==expected_sha,'MANIFEST_SHA')
    m=read(path);auth=read(HERE/'AUTHORIZATION.json')
    need(m['role']==FEAS and m['training_ready'] is False and m['blind_CONFIRM_eligible'] is False and m['download'] is False,'ROLE_DENIED')
    need(m['sources']==expected_sources and {s['scenario'] for s in m['sources']}.issubset(set(auth['allowed_scenarios'])),'SOURCE_WHITELIST')
    need(m['schema_sha256']==auth['schema_sha256'] and m['label_profile']=='indexed_x_1based_v1','SCHEMA_BINDING_ERROR')
    policy=HERE.parents[1]/'deliverables/packet_clock_policy_2026-11-03_v1/CLOCK_POLICY.json'
    need(m['clock_policy_sha256']==sha(policy),'POLICY_BINDING_ERROR')
    approved=read(HERE.parents[1]/'deliverables/common_ipv4_features_2026-11-03_v1/A04_PROPOSAL.json')['resource_bounds']
    lim=m['resource_bounds'];need(set(lim)==set(approved) and all(type(v)is int and 0<v<=approved[k] for k,v in lim.items()),'LIMIT_CONFIG_ERROR')
    need(type(m['prefix_raw_limit'])is int and 0<m['prefix_raw_limit']<=50000,'PREFIX_LIMIT')
    if fixture:
        need('PAIR_RECEIVER_TEST_WORK' in os.environ,'FIXTURE_DENIED');work=Path(os.environ['PAIR_RECEIVER_TEST_WORK']).resolve()
        need(Path(path).resolve().is_relative_to(work),'FIXTURE_DENIED')
    else:
        need(expected_sha==auth['manifest_sha256'] and m['prefix_raw_limit']==50000 and lim==approved,'MANIFEST_BINDING_ERROR')
        proposal_path=HERE.parents[1]/'deliverables/common_ipv4_features_2026-11-03_v1/A04_PROPOSAL.json'
        need(sha(proposal_path)==auth['proposal_sha256'],'PROPOSAL_SHA')
        p=read(proposal_path)
        trusted=[dict(scenario=s['scenario'],role=FEAS,files=s['existing_immutable_copies'],original_files=s['original_files']) for s in p['sources']]
        need(expected_sources==trusted,'SOURCE_WHITELIST')
    visited=set()
    for source in m['sources']:
        need(source['role']==FEAS and len(source['files'])==2,'ROLE_DENIED')
        for i,item in enumerate(source['files']):
            p=Path(item['path']).resolve();need(str(p) not in visited,'DUPLICATE_SOURCE');visited.add(str(p))
            if fixture:need(p.is_relative_to(work),'FIXTURE_DENIED')
            bound=lim['capture_bytes_per_source' if i==0 else 'label_bytes_per_source']
            need(type(item['bytes'])is int and 0<item['bytes']<=bound,'SOURCE_LIMIT')
            need(hexsha(item['sha256']) and p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],'SOURCE_SHA')
    grants=[Grant(str(Path(path).resolve()),expected_sha,s['scenario'],s['files'][0]['sha256'],s['files'][1]['sha256'],m['prefix_raw_limit'],m['schema_sha256'],m['clock_policy_sha256'],code_hash(),fixture) for s in m['sources']]
    for g in grants:g.validate(role,g.epoch)
    return m,grants
