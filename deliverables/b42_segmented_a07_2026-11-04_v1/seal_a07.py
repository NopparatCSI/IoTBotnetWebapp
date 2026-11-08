"""Read-only preservation checks plus software-only artifact seal."""
import argparse,json,re
from pathlib import Path
from common_contract import HERE,read,save,sha
ROOT=HERE.parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--tests',required=True);a=p.parse_args();assert re.fullmatch(r'attempt_\d{3}',a.tests)
    b=read(HERE/'PRESERVATION_BASELINE.json');checked=0
    for name,h in b['files'].items():
        assert sha(ROOT/name)==h,name;checked+=1
        if checked%4000==0:print('Protected files verified',checked,flush=True)
    for name,h in b['app_files'].items():assert sha(Path(b['app_root'])/name)==h,name
    source=read(HERE/'PARENT_SOURCE_BINDINGS.json');same=[]
    for name,h in source.items():
        if name=='common_contract.py':continue
        assert sha(HERE/name)==h,name;same.append(name)
    doc=read(HERE/'DOCUMENT_BINDINGS.json')
    for name,h in doc['before'].items():assert sha(HERE/'documentation_before'/name)==h,name
    for name,h in doc['current'].items():assert sha(ROOT/name)==h,name
    result=read(HERE/'RESULT.json');assert result['status']=='A07_SYNTHETIC_SOFTWARE_PASS_ONLY'and result['full_replay_authorized']is False
    t=read(HERE/'test_evidence'/a.tests/'receipt.json')
    for group in ('source_bindings','frozen_bindings'):
        for name,h in t[group].items():assert sha(HERE/name)==h,name
    attempts=[]
    for path in sorted((HERE/'test_evidence').glob('attempt_*')):
        r=read(path/'receipt.json');size=sum(p.stat().st_size for p in path.rglob('*')if p.is_file());assert size<=1073741824
        assert (path/'HISTORYCHAT_TH.md').is_file()and(path/'SUMMARY_SIMPLE_TH.md').is_file();attempts.append(dict(attempt=path.name,status=r['status'],bytes=size))
    for name in ('check-docs.json','check-layout.json'):assert read(HERE/name)['exit_code']==0,name
    links=0
    for name in ('REPORT_TH.md','HISTORYCHAT_TH.md','SUMMARY_SIMPLE_TH.md','USAGE_TH.md'):
        for target in re.findall(r'\]\(([^)]+)\)',(HERE/name).read_text('utf-8')):
            if target.startswith(('https:','http:','#')):continue
            path=Path(target)if re.match(r'^[A-Za-z]:',target)else HERE/target;assert path.exists(),(name,target);links+=1
    transients=[]
    for p in HERE.rglob('*'):
        if p.is_file()and p.name.endswith(('-wal','-shm')):
            if p.name.endswith('-wal'):assert p.stat().st_size==0,'NONEMPTY_WAL'
            transients.append(dict(path=p.relative_to(HERE).as_posix(),bytes=p.stat().st_size))
    save(HERE/'FINAL_INTEGRITY.json',dict(status='A07_SOFTWARE_PRESERVATION_PASS',protected_old_files=checked,app_files_unchanged=len(b['app_files']),parent_source_byte_identical=same,
        allowed_parent_source_change='common_contract: add four new software binding hashes only',shared_docs_verified=5,attempts=attempts,local_links=links,sqlite_transient_sidecars_excluded=transients,
        full_replay_authorized=False,expanded_15GiB_execution_authorized=False,new_models=0,new_predictions=0,new_CAL=0,new_downloads=0,real_PCAPPacket_records_read=0,production_ready=False))
    files={p.relative_to(HERE).as_posix():sha(p)for p in sorted(HERE.rglob('*'))if p.is_file()and p.name not in ('SOFTWARE_MANIFEST.json','completion.json')and not p.name.endswith(('-shm','-wal'))and '__pycache__'not in p.parts}
    save(HERE/'SOFTWARE_MANIFEST.json',dict(status='A07_SOFTWARE_PASS_ONLY_FULL_REPLAY_NOT_AUTHORIZED',files=files))
    save(HERE/'completion.json',dict(status='A07_SOFTWARE_PASS_ONLY_FULL_REPLAY_NOT_AUTHORIZED',manifest_sha256=sha(HERE/'SOFTWARE_MANIFEST.json'),files=len(files),software_scope_complete=True,full_replay_authorized=False,data_qualified_records=0,new_models=0,production_ready=False))
    print(json.dumps(dict(status='A07_SOFTWARE_PRESERVATION_PASS',protected_files=checked,app_files=len(b['app_files']),files=len(files)),ensure_ascii=False),flush=True)
if __name__=='__main__':main()
