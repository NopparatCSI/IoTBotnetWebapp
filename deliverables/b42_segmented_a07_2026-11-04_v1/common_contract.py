"""Frozen A03 synthetic-only profile, I/O and error contract."""
import hashlib,json,platform,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SCHEMA=HERE/'FEATURE_SCHEMA.json'
ROLE='SYNTHETIC_ONLY'
class Fault(Exception):
    def __init__(self,code,detail=''):self.code=code;super().__init__(code+(': '+detail if detail else ''))
def need(ok,code,detail=''):
    if not ok:raise Fault(code,detail)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8'))
def save(p,v):
    with Path(p).open('xb') as f:f.write(canonical(v)+b'\n')
def epoch_ok(e):return isinstance(e,(tuple,list)) and len(e)==5 and all(type(x)is str and x for x in e) and hexsha(e[4])
def hexsha(v):return type(v)is str and len(v)==64 and all(c in '0123456789abcdef' for c in v)
def bindings():
    names=['common_contract.py','common_ipv4.py','common42.py','common42_reference.py','synthetic_pipeline.py','reorderer.py','independent_order.py','admission_a04.py','reference_admission.py','indexed_reference.py','scope_a04.py','scope_reference_a04.py','replay_prefix.py']
    names+=['admission_a05.py','reference_window_admission.py','reference_window.py','replay_window.py']
    names+=['continuous42.py','audit_continuous.py']
    names+=['admission_continuous.py','reference_continuous_admission.py','replay_continuous.py']
    names+=['ledger_lock.py','segmented_ledger.py','stream_reference.py','stream_audit.py']
    result={name:sha(HERE/name) for name in names}
    result['schema']=sha(SCHEMA)
    result['clock_policy']=sha(HERE.parents[1]/'deliverables/packet_clock_policy_2026-11-03_v1/CLOCK_POLICY.json')
    result['runtime']=hashlib.sha256(canonical(dict(python=sys.version,executable=str(Path(sys.executable).resolve()),implementation=platform.python_implementation()))).hexdigest()
    return result
def check_schema(path=SCHEMA,expected_sha=None):
    approved=read(HERE/'AUTHORIZATION.json')['schema_sha256']
    need(expected_sha in (None,approved) and sha(path)==approved,'SCHEMA_BINDING_ERROR')
    m=read(path)
    need(m['profile_id']=='b_ipv4_common42_draft_v1' and m['feature_count']==42 and len(m['features'])==42,'SCHEMA_BINDING_ERROR')
    return approved
def authorize_role(role,epoch,grant):
    if role==ROLE:
        need(grant is None,'ROLE_DENIED');return None
    from admission_a04 import Grant,FEAS
    from admission_a05 import RangeGrant
    from admission_continuous import ContinuousGrant
    need(role==FEAS and isinstance(grant,(Grant,RangeGrant,ContinuousGrant)),'ROLE_DENIED')
    grant.validate(role,epoch);return grant.binding()
