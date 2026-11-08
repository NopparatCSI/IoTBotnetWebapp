"""New append-only A07 software branch; the sealed parent is read-only."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PARENT=HERE.parent/'b42_continuous_2026-11-04_v1'
def read(p):return json.loads(Path(p).read_text('utf-8'))
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb')as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def save(p,v):
    with Path(p).open('x',encoding='utf-8')as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def main():
    seal=read(PARENT/'SOFTWARE_MANIFEST.json');assert sha(PARENT/'SOFTWARE_MANIFEST.json')==read(PARENT/'completion.json')['manifest_sha256']
    base=read(PARENT/'PRESERVATION_BASELINE.json');files=dict(base['files'])
    for name,h in seal['files'].items():files[(PARENT/name).relative_to(ROOT).as_posix()]=h
    for name in ['SOFTWARE_MANIFEST.json','completion.json']:files[(PARENT/name).relative_to(ROOT).as_posix()]=sha(PARENT/name)
    for i,(name,h)in enumerate(files.items(),1):
        assert sha(ROOT/name)==h,name
        if i%4000==0:print('Old files verified',i,flush=True)
    save(HERE/'PRESERVATION_BASELINE.json',dict(files=files,app_root=base['app_root'],app_files=base['app_files'],shared_docs_before=read(PARENT/'DOCUMENT_BINDINGS.json')['current']))
    source={}
    for p in PARENT.glob('*.py'):
        if p.name in {'prepare.py','prepare_tests.py','prepare_bounded.py','freeze_bridge_tests.py','finalize_stage.py','check_and_seal.py','review_data_gate.py'}:continue
        assert sha(p)==seal['files'][p.name];(HERE/p.name).write_bytes(p.read_bytes());source[p.name]=sha(p)
    save(HERE/'PARENT_SOURCE_BINDINGS.json',source)
    names=['FEATURE_SCHEMA.json','AUTHORIZATION.json','APPROVED_TEST_PLAN.json','APPROVED_HEADER_CONTRACT_TH.md','ADMISSION_MANIFEST.json','A04_TEST_PLAN.json','A05_TEST_PLAN.json','AUTHORIZATION_A05.json','WINDOW_MANIFEST.json','A04_SOURCE_BINDINGS.json','A05_SOURCE_BINDINGS.json','INHERITED_SOURCE_BINDINGS.json','AUTHORIZATION_CONTINUOUS.json','CONTINUOUS_TEST_PLAN.json','PROTOCOL_TH.md','BOUNDED_MANIFEST.json','BOUNDED_REPLAY_PROTOCOL_TH.md']
    for name in names:
        assert sha(PARENT/name)==seal['files'][name];(HERE/name).write_bytes((PARENT/name).read_bytes())
    for name,h in read(PARENT/'DOCUMENT_BINDINGS.json')['current'].items():
        assert sha(ROOT/name)==h;p=HERE/'documentation_before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
    save(HERE/'AUTHORIZATION_A07.json',dict(id='A07_SOFTWARE_ONLY',user_answer='อนุมัติเฉพาะพัฒนาและทดสอบ',data_answer='ยังไม่มีหลักฐานเพิ่ม',role='SYNTHETIC_ONLY',output_bytes_per_attempt_max=1073741824,full_replay_authorized=False,expanded_15GiB_execution_authorized=False,
        real_packet_or_label_parsing=False,download=False,training=False,predict=False,CAL=False,CONFIRM=False,live=False,web_activation=False,formula_change=False,schema_sha256=sha(HERE/'FEATURE_SCHEMA.json'),parent_manifest_sha256=sha(PARENT/'SOFTWARE_MANIFEST.json')))
    print(json.dumps(dict(status='A07_SYNTHETIC_PREPARED',protected_files=len(files),source_copies=len(source))))
if __name__=='__main__':main()
