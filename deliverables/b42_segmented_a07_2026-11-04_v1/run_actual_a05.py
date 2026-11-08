"""A05 approved fixed windows only, gated on synthetic validation and sealed A04 scope."""
import argparse,json,re,shutil,socket,time,traceback
from common_contract import HERE,read,save,sha,need
from admission_a05 import verify_window,FEAS
from reference_window_admission import verify_reference_window
from replay_window import window
from run_actual_a04 import peak_memory,used

def gate(path):
    t=read(path)
    need((t['status'],t['tests_run'],t['new_a05_cases'],t['new_a04_cases'],t['inherited_common_cases'],t['inherited_ordering_cases'],t['failures'],t['errors'],t['skipped'])==('SYNTHETIC_SOFTWARE_PASS',122,24,24,32,42,0,0,0),'TEST_GATE')
    need(not t['guard_denials'] and t['source_unchanged'] and not t['budget_exceeded'],'TEST_GATE')
    for k in ('source_bindings','frozen_bindings'):
        for name,h in t[k].items():need(sha(HERE/name)==h,'TEST_SOURCE_DRIFT',name)
    return t
def main():
    p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--tests',required=True);a=p.parse_args()
    need(all(re.fullmatch(r'attempt_\d{3}',v) for v in (a.attempt,a.tests)),'ATTEMPT_NAME')
    tests_path=HERE/'test_evidence'/a.tests/'receipt.json';tests=gate(tests_path)
    out=HERE/'actual'/a.attempt;out.mkdir(parents=True,exist_ok=False);(out/'source').mkdir()
    for f in HERE.glob('*.py'):(out/'source'/f.name).write_bytes(f.read_bytes())
    for n in tests['frozen_bindings']:(out/'source'/n).write_bytes((HERE/n).read_bytes())
    start=time.monotonic();results=[];status='FAILED_RETAINED';error=None;network_attempts=[];budget=1073741824
    original=socket.socket.connect;original_create=socket.create_connection
    def deny(*args,**kw):network_attempts.append('DENIED');raise PermissionError('A05_NETWORK_DENIED')
    with (out/'progress.jsonl').open('xb') as log:
        def progress(source,phase,n):
            value=dict(source=source,phase=phase,ordinal_or_window_position=n,elapsed_seconds=round(time.monotonic()-start,1),**peak_memory())
            data=(json.dumps(value)+'\n').encode();need(used(out)+len(data)<=budget-65536,'OUTPUT_LIMIT');log.write(data);log.flush();print(data.decode().rstrip(),flush=True)
        try:
            socket.socket.connect=deny;socket.create_connection=deny
            auth=read(HERE/'AUTHORIZATION_A05.json');path=HERE/'WINDOW_MANIFEST.json';m=read(path)
            need(all(auth[k] is True for k in ('no_download','no_training','no_predict','no_CAL','no_CONFIRMeval','no_live','no_web_activation','no_formula_change')),'AUTHORIZATION')
            m,grants=verify_window(path,auth['manifest_sha256'],m['sources']);need(m==verify_reference_window(path,auth['manifest_sha256'],m['sources']),'ADMISSION_DISAGREEMENT')
            need(shutil.disk_usage(HERE).free>=m['resource_bounds']['free_space_before_start_min'],'FREE_SPACE_LIMIT')
            for source in m['sources']:
                for v in source['original_files']:need(sha(v['path'])==v['sha256'],'ORIGINAL_SOURCE_SHA')
            save(out/'EXECUTION_LOCK.json',dict(test_receipt_sha256=sha(tests_path),manifest_sha256=sha(path),authorization_sha256=sha(HERE/'AUTHORIZATION_A05.json'),source_bindings=tests['source_bindings'],
                parent_scope_receipt_sha256=m['parent_scope_receipt_sha256'],ranges=[dict(scenario=s['scenario'],raw_start=s['raw_start'],raw_end=s['raw_end']) for s in m['sources']],
                source_role=FEAS,cold_start_per_window=True,no_before_start_feature_context=True,no_training=True,no_predict=True,no_CAL=True,no_CONFIRMeval=True))
            for s,g in zip(m['sources'],grants):
                name=s['scenario'];cap,lab=[v['path'] for v in s['files']]
                r=window(cap,lab,out/name.replace(' ','_'),g,full_count=s['full_count'],output_limit=budget-used(out)-1048576,progress=lambda phase,n:progress(name,phase,n))
                results.append(dict(scenario=name,**r));need(r['attack_feature_validation'] and r['attack_vectors']>0,'NO_SUPPORTED_ATTACK_VECTOR')
                need(used(out)<=budget-65536,'OUTPUT_LIMIT');progress(name,'window_pass',r['raw_selected'])
            for s in m['sources']:
                for v in s['files']+s['original_files']:need(sha(v['path'])==v['sha256'],'POST_SOURCE_SHA')
            gate(tests_path);need(not network_attempts,'NETWORK_ATTEMPT');status='ALL_THREE_ATTACK_WINDOW_FEASIBILITY_PASS'
        except (Exception,KeyboardInterrupt) as e:
            error=type(e).__name__+': '+str(e);(out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        finally:socket.socket.connect=original;socket.create_connection=original_create
    receipt=dict(status=status,error=error,windows=results,elapsed_seconds=round(time.monotonic()-start,2),**peak_memory(),output_bytes_before_receipt=used(out),output_budget=budget,
        role=FEAS,epoch_mode='COLD_START_PER_FIXED_WINDOW',full_capture_state_parity_claimed=False,training_ready=False,blind_CONFIRM_eligible=False,normal_CAL_verified=False,
        new_models=0,new_predictions=0,new_CAL=0,new_downloads=0,network_attempts=network_attempts,source_SHA_unchanged=status=='ALL_THREE_ATTACK_WINDOW_FEASIBILITY_PASS',test_attempt=a.tests)
    save(out/'ATTEMPT_RECEIPT.json',receipt)
    text=f'A05 {a.attempt}: {status} ตรวจครบ {len(results)}/3 ช่วงแบบเริ่มสถานะใหม่ต่อช่วง ข้อผิดพลาด: {error} เป็น DEVELOPMENT_FEASIBILITY_ONLY กันออกblindCONFIRM ไม่ใช่คุณภาพโมเดล ไม่มีฝึก/predict/CAL/download/live เก็บ source/frozen/progress/partial outputs ทั้งหมด'
    for name,title in [('HISTORYCHAT_TH.md','Historychat'),('SUMMARY_SIMPLE_TH.md','SummarySimple')]:
        (out/name).write_text('# '+title+' — A05 '+a.attempt+'\n\n'+text+'\n',encoding='utf-8')
    need(used(out)<=budget,'OUTPUT_LIMIT');print(json.dumps({k:v for k,v in receipt.items() if k!='windows'},ensure_ascii=False),flush=True)
    return 0 if status=='ALL_THREE_ATTACK_WINDOW_FEASIBILITY_PASS' else 1
if __name__=='__main__':raise SystemExit(main())
