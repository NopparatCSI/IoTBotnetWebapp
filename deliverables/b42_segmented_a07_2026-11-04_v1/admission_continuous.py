"""Capability only for the preregistered bounded engineering ranges, never ML roles."""
from dataclasses import dataclass
from pathlib import Path
import hashlib,os
from common_contract import HERE,read,sha,need,canonical,bindings
FEAS='DEVELOPMENT_FEASIBILITY_ONLY'
def code_hash():return hashlib.sha256(canonical(bindings())).hexdigest()
def validate_manifest(path,pinned,role=FEAS,fixture=False):
    need(role==FEAS,'ROLE_DENIED');need(sha(path)==pinned,'MANIFEST_SHA');m=read(path);auth=read(HERE/'AUTHORIZATION_CONTINUOUS.json')
    need(m['role']==FEAS and m['training_ready'] is False and m['blind_CONFIRM_eligible'] is False,'ROLE_DENIED')
    need(m['schema_sha256']==auth['schema_sha256'] and m['clock_policy_sha256']==bindings()['clock_policy'],'SCHEMA_POLICY_BINDING')
    need(m['epoch_mode']=='COLD_START_PER_FIXED_WINDOW' and m['max_rows_per_audit']==200001 and m['output_budget']==1073741824,'LIMIT_CONFIG_ERROR')
    if fixture:
        work=os.environ.get('PAIR_RECEIVER_TEST_WORK');need(work and Path(path).resolve().is_relative_to(Path(work).resolve()),'FIXTURE_DENIED')
    else:need(pinned==auth['bounded_manifest_sha256'],'MANIFEST_BINDING_ERROR')
    seen=set();base={s['scenario']:s for s in read(HERE/'WINDOW_MANIFEST.json')['sources']}
    for s in m['sources']:
        need(s['scenario'] in base and s['scenario'] not in seen,'SOURCE_WHITELIST');seen.add(s['scenario'])
        need(all(type(s[k])is int for k in ('raw_start','raw_end','full_count')) and 1<=s['raw_start']<=s['raw_end']<=s['full_count']<=16000000 and s['raw_end']-s['raw_start']+1<=200001,'WINDOW_RANGE')
        need(s['role']==FEAS and len(s['files'])==2,'ROLE_DENIED')
        if not fixture:
            b=base[s['scenario']];need(s['files']==b['files'] and s['full_count']==b['full_count'],'SOURCE_WHITELIST')
        for i,f in enumerate(s['files']):
            p=Path(f['path']).resolve()
            if fixture:need(p.is_relative_to(Path(work).resolve()),'FIXTURE_DENIED')
            need(p.stat().st_size==f['bytes'] and f['bytes']<=(1073741824 if i==0 else 134217728) and sha(p)==f['sha256'],'SOURCE_SHA')
    need(bool(seen),'SOURCE_WHITELIST');return m
@dataclass(frozen=True)
class ContinuousGrant:
    manifest_path:str
    manifest_sha:str
    scenario:str
    capture_sha:str
    labels_sha:str
    raw_start:int
    raw_end:int
    schema_sha:str
    clock_sha:str
    code_sha:str
    fixture:bool=False
    @property
    def count(self):return self.raw_end-self.raw_start+1
    @property
    def epoch(self):return (self.scenario,'interface0','capture_clock',f'continuous_cold_raw{self.raw_start}_{self.raw_end}',self.capture_sha)
    def binding(self):return dict(self.__dict__,role=FEAS,epoch_mode='COLD_START_PER_FIXED_WINDOW')
    def validate(self,role,epoch):
        need(role==FEAS and tuple(epoch)==self.epoch,'GRANT_EPOCH_ERROR');need(self.code_sha==code_hash(),'GRANT_BINDING_ERROR')
        m=validate_manifest(self.manifest_path,self.manifest_sha,role,self.fixture);s=next((s for s in m['sources'] if s['scenario']==self.scenario),None)
        need(s is not None and (s['raw_start'],s['raw_end'],s['files'][0]['sha256'],s['files'][1]['sha256'],m['schema_sha256'],m['clock_policy_sha256'])==(self.raw_start,self.raw_end,self.capture_sha,self.labels_sha,self.schema_sha,self.clock_sha),'GRANT_BINDING_ERROR')
    def check_event(self,raw,seq):need(self.raw_start<=raw<=self.raw_end and 1<=seq<=self.count,'WINDOW_EVENT_RANGE')
def admit(path,pinned,*,role=FEAS,fixture=False):
    m=validate_manifest(path,pinned,role,fixture)
    return [ContinuousGrant(str(Path(path).resolve()),pinned,s['scenario'],s['files'][0]['sha256'],s['files'][1]['sha256'],s['raw_start'],s['raw_end'],m['schema_sha256'],m['clock_policy_sha256'],code_hash(),fixture) for s in m['sources']]
