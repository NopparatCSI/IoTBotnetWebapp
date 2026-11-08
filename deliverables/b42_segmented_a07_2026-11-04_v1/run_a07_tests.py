"""Append-only 202-case synthetic qualification with raw-data/network access guards."""
import argparse,builtins,hashlib,io,json,os,re,socket,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def size(p):return sum(x.stat().st_size for x in p.rglob('*') if x.is_file())
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);a=p.parse_args();assert re.fullmatch(r'attempt_\d{3}',a.attempt)
    out=HERE/'test_evidence'/a.attempt;out.mkdir(parents=True,exist_ok=False);(out/'work').mkdir();(out/'source').mkdir()
    source={}
    for f in HERE.glob('*.py'):(out/'source'/f.name).write_bytes(f.read_bytes());source[f.name]=digest(f)
    frozen={}
    for name in ['FEATURE_SCHEMA.json','AUTHORIZATION.json','APPROVED_TEST_PLAN.json','APPROVED_HEADER_CONTRACT_TH.md','ADMISSION_MANIFEST.json','A04_TEST_PLAN.json','A05_TEST_PLAN.json','AUTHORIZATION_A05.json','WINDOW_MANIFEST.json','A04_SOURCE_BINDINGS.json','INHERITED_SOURCE_BINDINGS.json','AUTHORIZATION_CONTINUOUS.json','CONTINUOUS_TEST_PLAN.json','PROTOCOL_TH.md','BOUNDED_MANIFEST.json','BOUNDED_REPLAY_PROTOCOL_TH.md','AUTHORIZATION_A07.json','A07_TEST_PLAN.json','A07_PROTOCOL_TH.md','PARENT_SOURCE_BINDINGS.json']:
        f=HERE/name;(out/'source'/name).write_bytes(f.read_bytes());frozen[name]=digest(f)
    authorization=json.loads((HERE/'AUTHORIZATION.json').read_text('utf-8'))
    assert authorization['source_role']=='DEVELOPMENT_FEASIBILITY_ONLY' and authorization['output_bytes_per_attempt_max']==1073741824
    assert digest(HERE/'FEATURE_SCHEMA.json')==authorization['schema_sha256']
    os.environ['PAIR_RECEIVER_TEST_WORK']=str(out/'work')
    attempts=[];original_open=builtins.open;original_io=io.open;original_connect=socket.socket.connect;original_create=socket.create_connection
    def checked_open(fn):
        def guarded(file,mode='r',*args,**kwargs):
            if isinstance(file,(str,bytes,os.PathLike)):
                path=Path(os.fsdecode(file)).resolve();normalized=str(path).lower().replace('\\','/');inside=path.is_relative_to((out/'work').resolve())
                is_write=any(x in mode for x in 'wax+')
                if is_write and not path.is_relative_to(out.resolve()):attempts.append(dict(kind='WRITE_OUTSIDE_ATTEMPT',path=str(path)));raise PermissionError('SYNTHETIC_WRITE_GUARD')
                if not inside and ('/datasetsiotbotnet/' in normalized or '/extracted_dataset/' in normalized or path.suffix.lower() in {'.pcap','.pcapng','.f64le','.npy','.npz','.csv','.bin','.pkl','.joblib','.gz','.xz','.rar','.zip'}):
                    attempts.append(dict(kind='REAL_DATA_OPEN_DENIED',path=str(path)));raise PermissionError('SYNTHETIC_DATA_GUARD')
            return fn(file,mode,*args,**kwargs)
        return guarded
    def denied_network(*args,**kwargs):attempts.append(dict(kind='NETWORK_DENIED'));raise PermissionError('SYNTHETIC_NETWORK_GUARD')
    budget=authorization['output_bytes_per_attempt_max']
    class Result(unittest.TextTestResult):
        outcomes={};budget_exceeded=False;peak_bytes=0
        def addSuccess(self,t):self.outcomes[t.id()]='PASS';super().addSuccess(t)
        def addFailure(self,t,e):self.outcomes[t.id()]='FAIL';super().addFailure(t,e)
        def addError(self,t,e):self.outcomes[t.id()]='ERROR';super().addError(t,e)
        def addSkip(self,t,why):self.outcomes[t.id()]='SKIP';super().addSkip(t,why)
        def stopTest(self,t):
            self.peak_bytes=max(self.peak_bytes,size(out))
            if self.peak_bytes>budget:self.budget_exceeded=True;self.stop()
            super().stopTest(t)
    try:
        builtins.open=checked_open(original_open);io.open=checked_open(original_io);socket.socket.connect=denied_network;socket.create_connection=denied_network
        import test_common42,test_order,test_a04,test_a05,test_continuous,test_continuous_bridge,test_a07
        suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in [test_common42,test_order,test_a04,test_a05,test_continuous_bridge,test_continuous,test_a07])
        with (out/'unittest.txt').open('x',encoding='utf-8') as f:result=unittest.TextTestRunner(stream=f,verbosity=2,resultclass=Result).run(suite)
    finally:
        builtins.open=original_open;io.open=original_io;socket.socket.connect=original_connect;socket.create_connection=original_create
    unchanged=all(digest(HERE/name)==h for name,h in source.items()) and all(digest(HERE/name)==h for name,h in frozen.items())
    new_cases=sum(name.startswith('test_common42.') for name in result.outcomes);old_cases=sum(name.startswith('test_order.') for name in result.outcomes)
    a04_cases=sum(name.startswith('test_a04.') for name in result.outcomes)
    a05_cases=sum(name.startswith('test_a05.') for name in result.outcomes)
    bridge_cases=sum(name.startswith('test_continuous_bridge.') for name in result.outcomes)
    ok=result.wasSuccessful() and not result.skipped and not attempts and unchanged and not result.budget_exceeded and result.testsRun==202 and sum(name.startswith('test_a07.')for name in result.outcomes)==40 and bridge_cases==8 and sum(name.startswith('test_continuous.') for name in result.outcomes)==32 and new_cases==32 and old_cases==42 and a04_cases==24 and a05_cases==24
    receipt=dict(status='SYNTHETIC_SOFTWARE_PASS' if ok else 'FAILED_RETAINED',tests_run=result.testsRun,a07_cases=sum(name.startswith('test_a07.')for name in result.outcomes),bridge_cases=bridge_cases,continuous_cases=sum(name.startswith('test_continuous.') for name in result.outcomes),new_a05_cases=a05_cases,new_a04_cases=a04_cases,inherited_common_cases=new_cases,inherited_ordering_cases=old_cases,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),returncode=0 if ok else 1,source_bindings=source,frozen_bindings=frozen,
        source_unchanged=unchanged,outcomes=result.outcomes,guard_denials=attempts,output_bytes_before_receipt=size(out),output_budget=budget,budget_exceeded=result.budget_exceeded,
        role='SYNTHETIC_ONLY',real_PCAPPacket_records_read=0,real_label_rows_read=0,dataset_downloads=0,new_models=0,new_predictions=0,new_CAL=0)
    (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    text=f'Attempt {a.attempt}: {receipt["status"]}; {result.testsRun} cases ({a05_cases} A05 + {a04_cases} A04 + {new_cases} common + {old_cases} ordering), failures={receipt["failures"]}, errors={receipt["errors"]}, skipped={receipt["skipped"]}. Synthetic only. A07 software-only; no full replay authorization, real data, model or CAL. Source snapshot and full logs retained.'
    for name,title in [('HISTORYCHAT_TH.md','Historychat'),('SUMMARY_SIMPLE_TH.md','SummarySimple')]:
        (out/name).write_text('# '+title+' — A07 software only '+a.attempt+'\n\n'+text+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ['source_bindings','frozen_bindings','outcomes']}))
    if not ok:print((out/'unittest.txt').read_text('utf-8')[-18000:])
    return receipt['returncode']
if __name__=='__main__':raise SystemExit(main())
