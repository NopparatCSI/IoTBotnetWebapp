"""Authorized A04 only. Test-bound full scope first, then bounded feature prefixes."""
import argparse,ctypes,json,re,shutil,socket,time,traceback
from pathlib import Path
from common_contract import HERE,read,save,sha,need
from admission_a04 import verify,FEAS
from reference_admission import verify_reference
from scope_a04 import scan
from scope_reference_a04 import check_source
from replay_prefix import prefix

def used(out):return sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
def peak_memory():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ['PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage']]
    p=PMC();p.cb=ctypes.sizeof(p);kernel=ctypes.WinDLL('kernel32');kernel.GetCurrentProcess.restype=wintypes.HANDLE
    api=ctypes.WinDLL('psapi').GetProcessMemoryInfo;api.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD];api.restype=wintypes.BOOL
    if not api(kernel.GetCurrentProcess(),ctypes.byref(p),p.cb):raise ctypes.WinError()
    return dict(peak_working_set_bytes=p.PeakWorkingSetSize,peak_private_commit_bytes=p.PeakPagefileUsage)

def gate(tests_path):
    t=read(tests_path)
    need((t['status'],t['tests_run'],t['new_a04_cases'],t['inherited_common_cases'],t['inherited_ordering_cases'],t['failures'],t['errors'],t['skipped'])==('SYNTHETIC_SOFTWARE_PASS',98,24,32,42,0,0,0),'TEST_GATE')
    need(not t['guard_denials'] and t['source_unchanged'] and not t['budget_exceeded'],'TEST_GATE')
    for key in ('source_bindings','frozen_bindings'):
        for name,h in t[key].items():need(sha(HERE/name)==h,'TEST_SOURCE_DRIFT',name)
    return t

def main():
    p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--tests',required=True);a=p.parse_args()
    need(all(re.fullmatch(r'attempt_\d{3}',v) for v in (a.attempt,a.tests)),'ATTEMPT_NAME')
    tests_path=HERE/'test_evidence'/a.tests/'receipt.json';tests=gate(tests_path)
    out=HERE/'actual'/a.attempt;out.mkdir(parents=True,exist_ok=False);(out/'source').mkdir()
    for f in HERE.glob('*.py'):(out/'source'/f.name).write_bytes(f.read_bytes())
    for name in tests['frozen_bindings']:(out/'source'/name).write_bytes((HERE/name).read_bytes())
    start=time.monotonic();scopes=[];prefixes=[];status='FAILED_RETAINED';error=None;network_attempts=[]
    orig=socket.socket.connect;origcreate=socket.create_connection
    def deny(*args,**kwargs):network_attempts.append('DENIED');raise PermissionError('A04_NETWORK_DENIED')
    def progress(source,phase,n):print(json.dumps(dict(source=source,phase=phase,raw=n,elapsed_seconds=round(time.monotonic()-start,1),**peak_memory())),flush=True)
    try:
        socket.socket.connect=deny;socket.create_connection=deny
        auth=read(HERE/'AUTHORIZATION.json');path=HERE/'ADMISSION_MANIFEST.json';manifest=read(path)
        need(all(auth[k] is True for k in ['no_download','no_training','no_predict','no_CAL','no_CONFIRMeval','no_live','no_web_activation']),'AUTHORIZATION')
        m,grants=verify(path,auth['manifest_sha256'],manifest['sources']);need(m==verify_reference(path,auth['manifest_sha256'],manifest['sources']),'ADMISSION_DISAGREEMENT')
        limits=m['resource_bounds'];budget=limits['total_output_bytes_per_attempt'];need(shutil.disk_usage(HERE).free>=limits['free_space_before_start_min'],'FREE_SPACE_LIMIT')
        for source in m['sources']:
            for item in source['original_files']:need(Path(item['path']).stat().st_size==item['bytes'] and sha(item['path'])==item['sha256'],'ORIGINAL_SOURCE_SHA')
        save(out/'EXECUTION_LOCK.json',dict(test_receipt_sha256=sha(tests_path),manifest_sha256=sha(path),authorization_sha256=sha(HERE/'AUTHORIZATION.json'),
            source_bindings=tests['source_bindings'],source_role=FEAS,selection='raw1..50000 fixed before ordering',full_scope_before_any_features=True,new_models=0,new_predictions=0,new_CAL=0))
        # No feature extraction on any source until all three full audits pass independently.
        for source in m['sources']:
            name=source['scenario'];folder=out/name.replace(' ','_');folder.mkdir();cap,lab=[s['path'] for s in source['files']]
            c=scan(cap,lab,folder/'candidate_segments.jsonl',maximum=limits['raw_records_per_capture'],output_limit=budget-used(out)-65536,progress=lambda n:progress(name,'scope_candidate',n),label_profile=m['label_profile'])
            save(folder/'CANDIDATE_SCOPE.json',c);progress(name,'scope_candidate_done',c['processed_prefix_records'])
            r=check_source(cap,lab,folder/'reference_segments.jsonl',maximum=limits['raw_records_per_capture'],output_limit=budget-used(out)-65536,progress=lambda n:progress(name,'scope_reference',n),label_profile=m['label_profile'])
            save(folder/'REFERENCE_SCOPE.json',r)
            need(c==r and sha(folder/'candidate_segments.jsonl')==sha(folder/'reference_segments.jsonl'),'INDEPENDENT_SCOPE_DISAGREEMENT',name)
            need(c['status']=='STRUCTURAL_SCOPE_PASS','SCOPE_STOP',name+': '+str(c['error']));scopes.append(dict(scenario=name,**c));progress(name,'scope_pass',c['full_count'])
        for source,g,s in zip(m['sources'],grants,scopes):
            name=source['scenario'];cap,lab=[x['path'] for x in source['files']]
            result=prefix(cap,lab,out/name.replace(' ','_')/'prefix',g,full_count=s['full_count'],output_limit=budget-used(out)-1048576,progress=lambda phase,n:progress(name,phase,n))
            prefixes.append(dict(scenario=name,**result));need(used(out)<=budget-65536,'OUTPUT_LIMIT');progress(name,'prefix_pass',result['raw_selected'])
        for source in m['sources']:
            for item in source['files']+source['original_files']:need(sha(item['path'])==item['sha256'],'POST_SOURCE_SHA')
        gate(tests_path);need(not network_attempts,'NETWORK_ATTEMPT');status='ALL_THREE_B42_FEASIBILITY_PASS'
    except (Exception,KeyboardInterrupt) as e:
        error=type(e).__name__+': '+str(e);(out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
    finally:
        socket.socket.connect=orig;socket.create_connection=origcreate
    receipt=dict(status=status,error=error,scopes=scopes,prefixes=prefixes,elapsed_seconds=round(time.monotonic()-start,2),**peak_memory(),output_bytes_before_receipt=used(out),
        output_budget=1073741824,role=FEAS,training_ready=False,blind_CONFIRM_eligible=False,normal_CAL_verified=False,publisher_byte_identity='UNVERIFIED',
        new_models=0,new_predictions=0,new_CAL=0,network_attempts=network_attempts,source_SHA_unchanged=status=='ALL_THREE_B42_FEASIBILITY_PASS',test_attempt=a.tests)
    save(out/'ATTEMPT_RECEIPT.json',receipt)
    text=f'A04 {a.attempt}: {status}. Full scope completed {len(scopes)}/3, feature prefixes {len(prefixes)}/3. Error: {error}. Role DEVELOPMENT_FEASIBILITY_ONLY; excluded blind CONFIRM. No training, predictions, CAL, downloads or live service. Source snapshots and all partial evidence retained.'
    for filename,title in [('HISTORYCHAT_TH.md','Historychat'),('SUMMARY_SIMPLE_TH.md','SummarySimple')]:
        (out/filename).write_text('# '+title+' — A04 '+a.attempt+'\n\n'+text+'\n',encoding='utf-8')
    need(used(out)<=1073741824,'OUTPUT_LIMIT');print(json.dumps({k:v for k,v in receipt.items() if k not in ('scopes','prefixes')},ensure_ascii=False),flush=True)
    return 0 if status=='ALL_THREE_B42_FEASIBILITY_PASS' else 1
if __name__=='__main__':raise SystemExit(main())
