"""Bounded engineering replay gated on the exact final software test snapshot."""
import argparse,json,re,shutil,socket,time,traceback
from pathlib import Path
from common_contract import HERE,read,save,sha,need
from admission_continuous import admit,FEAS
from reference_continuous_admission import verify
from replay_continuous import replay
from run_actual_a04 import peak_memory,used
def gate(p):
    t=read(p);need((t['status'],t['tests_run'],t['continuous_cases'],t['bridge_cases'],t['failures'],t['errors'],t['skipped'])==('SYNTHETIC_SOFTWARE_PASS',162,32,8,0,0,0),'TEST_GATE')
    need(not t['guard_denials'] and not t['budget_exceeded'] and t['source_unchanged'],'TEST_GATE')
    for group in ('source_bindings','frozen_bindings'):
        for n,h in t[group].items():need(sha(HERE/n)==h,'TEST_SOURCE_DRIFT',n)
    return t
def main():
    p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--tests',required=True);a=p.parse_args();need(all(re.fullmatch(r'attempt_\d{3}',n)for n in (a.attempt,a.tests)),'ATTEMPT_NAME')
    tests=HERE/'test_evidence'/a.tests/'receipt.json';t=gate(tests);out=HERE/'actual'/a.attempt;out.mkdir(parents=True,exist_ok=False);(out/'source').mkdir()
    for n in {**t['source_bindings'],**t['frozen_bindings']}:(out/'source'/n).write_bytes((HERE/n).read_bytes())
    begun=time.monotonic();results=[];error=None;status='FAILED_RETAINED';network=[];budget=1073741824;conn=socket.socket.connect;create=socket.create_connection
    def deny(*args,**kw):network.append('DENIED');raise PermissionError('NO_NETWORK')
    with (out/'progress.jsonl').open('xb')as log:
        def progress(s,phase,n):
            v=dict(source=s,phase=phase,position=n,elapsed_seconds=round(time.monotonic()-begun,1),**peak_memory());b=(json.dumps(v)+'\n').encode();need(used(out)+len(b)<budget-2097152,'OUTPUT_LIMIT');log.write(b);log.flush();print(b.decode().rstrip(),flush=True)
        def budget_check():need(used(out)<budget-4194304,'OUTPUT_LIMIT')
        try:
            socket.socket.connect=deny;socket.create_connection=deny
            path=HERE/'BOUNDED_MANIFEST.json';pin=read(HERE/'AUTHORIZATION_CONTINUOUS.json')['bounded_manifest_sha256'];m=verify(path,pin);grants=admit(path,pin)
            need(shutil.disk_usage(HERE).free>=8589934592,'FREE_SPACE_LIMIT')
            for s in m['sources']:
                for f in s['original_files']:need(sha(f['path'])==f['sha256'],'ORIGINAL_SOURCE_SHA')
            save(out/'EXECUTION_LOCK.json',dict(test_receipt_sha256=sha(tests),manifest_sha256=pin,source_bindings=t['source_bindings'],frozen_bindings=t['frozen_bindings'],scope='bounded fixed engineering ranges only'))
            for s,g in zip(m['sources'],grants):
                cap,lab=[f['path']for f in s['files']];budget_check()
                result=replay(cap,lab,out/s['scenario'].replace(' ','_'),g,progress=lambda phase,n:progress(s['scenario'],phase,n),budget_check=budget_check)
                results.append(dict(scenario=s['scenario'],**result));progress(s['scenario'],'bounded_pass',result['rows'])
            for s in m['sources']:
                for f in s['files']+s['original_files']:need(sha(f['path'])==f['sha256'],'POST_SOURCE_SHA')
            gate(tests);need(not network,'NETWORK_ATTEMPT');status='ALL_THREE_BOUNDED_CONTINUOUS_PARITY_PASS'
        except (Exception,KeyboardInterrupt)as e:error=type(e).__name__+': '+str(e);(out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        finally:socket.socket.connect=conn;socket.create_connection=create
    receipt=dict(status=status,error=error,results=results,elapsed_seconds=round(time.monotonic()-begun,2),**peak_memory(),output_bytes_before_receipt=used(out),output_budget=budget,role=FEAS,training_ready=False,full_capture_state_parity_claimed=False,blind_CONFIRM_eligible=False,live_ingress_durability_claimed=False,network_attempts=network,new_models=0,new_predictions=0,new_CAL=0,new_downloads=0,test_attempt=a.tests,source_SHA_unchanged=status=='ALL_THREE_BOUNDED_CONTINUOUS_PARITY_PASS')
    save(out/'ATTEMPT_RECEIPT.json',receipt)
    text=f'B42 continuous {a.attempt}: {status}; ผ่าน{len(results)}/3ช่วง; error={error}; cold state/ช่วง ไม่อ้างfullcapture/production ไม่มีฝึก/predict/CAL/download/live เก็บผลทั้งหมดและsource snapshot'
    for n,title in [('HISTORYCHAT_TH.md','Historychat'),('SUMMARY_SIMPLE_TH.md','SummarySimple')]:
        with (out/n).open('x',encoding='utf-8')as f:f.write('# '+title+'\n\n'+text+'\n')
    need(used(out)<=budget,'OUTPUT_LIMIT');print(json.dumps({k:v for k,v in receipt.items()if k!='results'}),flush=True);return 0 if error is None else 1
if __name__=='__main__':raise SystemExit(main())
