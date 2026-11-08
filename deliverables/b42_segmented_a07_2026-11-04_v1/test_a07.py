import ast,hashlib,json,os,random,sqlite3,subprocess,sys,unittest,zlib
from dataclasses import replace
from fractions import Fraction as Q
from pathlib import Path
from unittest.mock import patch
from common_contract import HERE,Fault,read,save,sha,canonical
from common42 import Event,Engine
from fixture_common import EPOCH,event,record
from common42_reference import reference_event
from indexed_reference import IndexedReference
from segmented_ledger import SegmentedLedger,Crash
from stream_reference import StreamingReference
from stream_audit import audit,payload

class A07Tests(unittest.TestCase):
    def setUp(self):self.root=Path(os.environ['PAIR_RECEIVER_TEST_WORK'])/('a07_'+self._testMethodName);self.root.mkdir();self.open=[]
    def tearDown(self):
        for x in self.open:x.close()
    def ledger(self,name='ledger',**kw):
        x=SegmentedLedger(self.root/name,EPOCH,**kw);self.open.append(x);return x
    def e(self,n,t=None,raw=None,**kw):return event(record(raw or n,n if t is None else t,**kw),seq=n,raw=raw or n)
    def fault(self,code,fn):
        with self.assertRaisesRegex(Fault,code):fn()
    def fixture_record(self,n,dense=False):return record(n,Q(n,10000 if dense else 100),src=0x0a000001+n%4,dst=0x0a000010+n%7,total=60+8*(n%5),proto=6 if n%3 else 17)
    def fill(self,x,end,begin=1,dense=False):
        start=begin
        while start<=end:
            remaining=x.part_rows-(x.parts[-1]['rows']if x.parts and not x.parts[-1]['sealed']else 0)
            n=min(512,x.batch_limit,remaining or x.part_rows,end-start+1)
            x.submit_many([(event(self.fixture_record(i,dense)),i%2,None)for i in range(start,start+n)]);start+=n
    def expected(self,n,dense=False):
        for i in range(1,n+1):yield dict(event=reference_event(self.fixture_record(i,dense),i,i,EPOCH),label=i%2,context=None)
    def checked(self,x,expected=None,**kw):
        binding=x.binding;path=x.path;x.close();return audit(path,binding,expected,**kw)
    def test_S01_role_epoch_limits_before_IO(self):
        for role in ('FIT','DEV','CAL','CONFIRM','DEVELOPMENT_FEASIBILITY_ONLY'):self.fault('ROLE_DENIED',lambda:self.ledger(role=role))
        self.assertFalse((self.root/'ledger').exists());self.fault('EPOCH_ERROR',lambda:SegmentedLedger(self.root/'bad',('bad',)));self.assertFalse((self.root/'bad').exists())
        self.fault('LIMIT_CONFIG_ERROR',lambda:self.ledger(part_rows=1));self.fault('LIMIT_CONFIG_ERROR',lambda:self.ledger(max_total_bytes=15*1073741824))
    def test_S02_basic_independent(self):
        x=self.ledger();self.fill(x,40);r=self.checked(x,self.expected(40));self.assertEqual(r['scalars'],1680);self.assertEqual(r['max_absolute_error'],0.)
    def test_S03_sealed_bytes_and_chain(self):
        x=self.ledger(part_rows=2,batch_limit=2)
        for n in range(1,4):x.submit(self.e(n))
        p=x.parts[0]['path'];h=sha(p)
        for n in range(4,9):x.submit(self.e(n))
        self.assertEqual(sha(p),h);self.assertEqual(x.summary()['part_rows'],[2,2,2,2]);exported=list(x.iter_rows());self.assertEqual([r['emission_seq']for r in exported],list(range(1,9)));self.assertEqual([r['event']for r in exported],[self.e(n).serial()for n in range(1,9)]);self.assertEqual(self.checked(x)['parts'],4)
    def test_S04_warmup_history_across_parts(self):
        x=self.ledger(part_rows=1,batch_limit=1);a=x.submit(self.e(1,0));b=x.submit(self.e(2,1,total=80));c=x.submit(self.e(3,61));self.assertTrue(a['warmup']);self.assertEqual(b['vector'][30],2.);self.assertFalse(c['warmup']);self.assertEqual(x.kernel.first_time,Q(0));self.checked(x)
    def test_S05_old_retry_nonmonotone_raw(self):
        x=self.ledger(part_rows=1,batch_limit=1);a=x.submit(self.e(1,1,raw=9),label=1);x.submit(self.e(2,2,raw=2));h=x.state_hash();self.assertEqual(x.submit(self.e(1,1,raw=9),label=1),a);self.assertEqual(h,x.state_hash());self.assertEqual(x.last_seq,2);self.checked(x)
    def test_S06_conflicts(self):
        x=self.ledger(part_rows=1,batch_limit=1);x.submit(self.e(1),label=0,context={'index':1});x.submit(self.e(2));h=x.state_hash()
        self.fault('LABEL_CONFLICT',lambda:x.submit(self.e(1),label=1,context={'index':1}));self.fault('RECORD_CONFLICT',lambda:x.submit(self.e(1),label=0,context={'index':2}));self.assertEqual(h,x.state_hash())
    def test_S07_batch_gap_atomic(self):
        x=self.ledger(part_rows=3,batch_limit=3);x.submit(self.e(1));h=x.state_hash();self.fault('ORDINAL_GAP',lambda:x.submit_many([(self.e(2),None,None),(self.e(4),None,None)]));self.assertEqual(x.last_seq,1);self.assertEqual(h,x.state_hash());x.submit_many([(self.e(1),None,None),(self.e(2),None,None)]);self.assertEqual(x.last_seq,2)
    def test_S08_batch_retry_dedup_and_cap(self):
        x=self.ledger(part_rows=2,batch_limit=2);e=self.e(1);r=x.submit_many([(e,None,None),(e,None,None)]);self.assertEqual(r[0],r[1]);self.assertEqual(x.last_seq,1);self.fault('BATCH_LIMIT',lambda:x.submit_many([(e,None,None)]*3))
    def test_S09_reopen_old_checkpoint_tail(self):
        kw=dict(part_rows=2,batch_limit=2);x=self.ledger(**kw);x.submit(self.e(1));p=self.root/'cp.json';h=x.checkpoint(p)
        for n in range(2,8):x.submit(self.e(n))
        state=x.state_hash();x.close();y=self.ledger(checkpoint=(p,h),**kw);self.assertEqual(state,y.state_hash());self.assertEqual(y.last_seq,7);self.checked(y,checkpoint=(p,h))
    def crash_roll(self,stage):
        kw=dict(part_rows=2,batch_limit=2);x=self.ledger(**kw);x.submit(self.e(1));x.submit(self.e(2))
        with self.assertRaises(Crash):x.submit(self.e(3),crash=stage)
        x.close();y=self.ledger(**kw);self.assertEqual(y.last_seq,2);y.submit(self.e(3));self.assertEqual(self.checked(y)['rows'],3)
    def test_S10_crash_after_seal(self):self.crash_roll('after_seal_before_new_part')
    def test_S11_crash_before_header_commit(self):self.crash_roll('before_part_header_commit')
    def test_S12_crash_after_header_before_publish(self):self.crash_roll('after_part_header_before_publish')
    def test_S13_crash_after_publish(self):self.crash_roll('after_publish_before_first_commit')
    def test_S14_crash_before_commit(self):
        x=self.ledger()
        with self.assertRaises(Crash):x.submit(self.e(1),crash='after_process_before_commit')
        self.assertEqual(x.last_seq,0);self.assertEqual(x.submit(self.e(1))['vector'][6],1.)
    def test_S15_crash_after_commit_before_ACK(self):
        x=self.ledger()
        with self.assertRaises(Crash):x.submit(self.e(1),crash='after_commit_before_ack')
        x.close();y=self.ledger();self.assertEqual(y.last_seq,1);h=y.state_hash();y.submit(self.e(1));self.assertEqual(h,y.state_hash())
    def test_S16_writer_and_auditor_lock(self):
        x=self.ledger();self.fault('SINGLE_WRITER',lambda:self.ledger())
        with self.assertRaisesRegex(ValueError,'AUDIT_ACTIVE_WRITER'):audit(x.path,x.binding)
        x.close();self.checked(self.ledger())
    def test_S17_part_and_record_limits(self):
        x=self.ledger(part_rows=1,batch_limit=1,max_parts=1);x.submit(self.e(1));self.fault('PART_LIMIT',lambda:x.submit(self.e(2)));self.assertEqual(x.last_seq,1)
        y=self.ledger('records',max_records=1);y.submit(self.e(1));self.fault('RECORD_LIMIT',lambda:y.submit(self.e(2)));self.assertEqual(y.last_seq,1)
    def test_S18_SQLITE_FULL_rollover(self):
        x=self.ledger(part_bytes=65536,part_rows=1000,batch_limit=1)
        for n in range(1,201):
            x.submit(self.e(n))
            if len(x.parts)>1:break
        self.assertGreater(len(x.parts),1);self.assertTrue(all(p['path'].stat().st_size<=65536 for p in x.parts));self.checked(x)
    def test_S19_total_quota_no_ACK(self):
        x=self.ledger(part_bytes=65536,part_rows=1000,batch_limit=1,max_total_bytes=262144);caught=False
        for n in range(1,501):
            before=x.last_seq
            try:x.submit(self.e(n))
            except Fault as e:self.assertEqual(e.code,'STORAGE_LIMIT');self.assertEqual(x.last_seq,before);caught=True;break
        self.assertTrue(caught);self.assertLessEqual(x.used(),262144);self.checked(x)
    def test_S20_part_binding_and_previous_hash(self):
        x=self.ledger(part_rows=1,batch_limit=1);x.submit(self.e(1));x.submit(self.e(2));path=x.parts[0]['path'];x.close()
        db=sqlite3.connect(path);db.execute("UPDATE meta SET value='1' WHERE key='index'");db.commit();db.close()
        self.fault('PART_LINK_ERROR',lambda:self.ledger(part_rows=1,batch_limit=1))
    def test_S21_chain_tamper_both_checks(self):
        x=self.ledger();x.submit(self.e(1),label=0);binding=x.binding;p=x.parts[-1]['path'];x.close();db=sqlite3.connect(p);db.execute('UPDATE records SET label=1');db.commit();db.close()
        self.fault('LEDGER_CHAIN_ERROR',lambda:self.ledger())
        with self.assertRaisesRegex(AssertionError,'AUDIT_CHAIN'):audit(self.root/'ledger',binding)
    def test_S22_missing_part_and_external_anchor(self):
        x=self.ledger(part_rows=1,batch_limit=1);x.submit(self.e(1));x.submit(self.e(2));p=self.root/'cp.json';h=x.checkpoint(p);last=x.parts[-1]['path'];x.close();last.rename(self.root/'retained_missing_tail.sqlite')
        self.fault('CHECKPOINT_PREFIX_MISSING',lambda:self.ledger(part_rows=1,batch_limit=1,checkpoint=(p,h)))
    def test_S23_checkpoint_SHA_state_binding(self):
        x=self.ledger();x.submit(self.e(1));p=self.root/'cp.json';h=x.checkpoint(p);x.close();self.fault('HASH_MISMATCH',lambda:self.ledger(checkpoint=(p,'0'*64)))
        v=read(p);v['state_sha256']='0'*64;p.write_bytes(canonical(v));self.fault('CHECKPOINT_STATE_ERROR',lambda:self.ledger(checkpoint=(p,sha(p))))
    def test_S24_terminal_faults_cross_parts(self):
        for name,limits,reason in [('resource',dict(max_events=1),'RESOURCE_LIMIT'),('numeric',dict(integer_limit=100),'NUMERIC_LIMIT')]:
            x=self.ledger(name,part_rows=1,batch_limit=1,**limits);a=x.submit(self.e(1));b=x.submit(self.e(2));self.assertEqual((b if name=='resource'else a)['reason'],reason);x.submit(self.e(3,1000));self.assertEqual(x.terminal,reason);self.checked(x)
    def test_R01_oracle_against_indexed_and_brute(self):
        rng=random.Random(707);events=[];t=Q(0);oracle=StreamingReference(EPOCH)
        for n in range(1,401):
            t+=Q(rng.randrange(0,40),100);r=record(n,t,src=0x0a000001+n%3,dst=0x0a000010+n%5,total=60+8*rng.randrange(10),proto=6 if n%4 else 17,offset=8 if n%7==0 else 0);events.append(reference_event(r,n,n,EPOCH))
        indexed=IndexedReference(events)
        for i,e in enumerate(events):
            result=oracle.process(e);self.assertEqual(result,indexed.result(i))
            if i%31==0:self.assertEqual(result['vector'],oracle.direct_vector(e))
    def test_R02_boundaries_ties_population_std(self):
        es=[self.e(i,t,total=size).serial()for i,(t,size)in enumerate([(0,60),(0,80),(1,100),(10,90),(60,65),(61,60)],1)];ref=IndexedReference(es);o=StreamingReference(EPOCH)
        for i,e in enumerate(es):self.assertEqual(o.process(e),ref.result(i))
    def test_R03_source_and_protocol_pair_keys(self):
        es=[self.e(1,0,proto=6).serial(),self.e(2,1,proto=17).serial(),self.e(3,2,src=0x0a000002,dst=0x0a000001,proto=6).serial()];o=StreamingReference(EPOCH);i=IndexedReference(es)
        for n,e in enumerate(es):self.assertEqual(o.process(e),i.result(n))
    def test_R04_expire_on_unsupported_keep_warmup(self):
        o=StreamingReference(EPOCH);o.process(self.e(1,0).serial());r=o.process(self.e(2,90,ethertype=0x0806).serial());self.assertEqual(o.summary()['retained_events'],0);self.assertFalse(r['warmup']);self.assertFalse(o.process(self.e(3,100).serial())['warmup'])
    def test_R05_fragments_labels_and_input_states(self):
        x=self.ledger('a');y=self.ledger('b');es=[self.e(1,0,mf=1),self.e(2,1,offset=8),self.e(3,2,ethertype=0x0806),self.e(4,3,cap=15)]
        for n,e in enumerate(es):self.assertEqual(x.submit(e,label=n%2),y.submit(e,label=1-n%2))
        self.assertEqual(self.checked(x)['scalars'],84);self.checked(y)
    def test_R06_context_churn_memory_bound(self):
        o=StreamingReference(EPOCH,max_events=10,max_keys=4)
        for n in range(1,5001):o.process(self.e(n,n*61,src=n,dst=n+10000).serial())
        s=o.summary();self.assertEqual(s['retained_events'],1);self.assertEqual(s['peak_retained_events'],1);self.assertEqual(s['context_keys'],2)
    def test_R07_reference_limit_semantics(self):
        for config in [dict(max_events=1),dict(max_keys=1),dict(integer_limit=100)]:
            x=self.ledger(str(next(iter(config))),**config)
            for n in range(1,4):x.submit(self.e(n,Q(n,10)))
            self.checked(x)
    def test_R08_auditor_expected_stream_and_read_only(self):
        x=self.ledger();self.fill(x,20);binding=x.binding;path=x.path;x.close();before={p.name:sha(p)for p in path.iterdir()if p.is_file()};r=audit(path,binding,self.expected(20));self.assertTrue(r['expected_stream_verified']);self.assertEqual(before,{p.name:sha(p)for p in path.iterdir()if p.is_file()})
        wrong=list(self.expected(20));wrong[0]['label']=1-wrong[0]['label']
        with self.assertRaisesRegex(AssertionError,'AUDIT_EXPECTED_STREAM'):audit(path,binding,wrong)
    def test_L01_150001_multiple_parts_restart(self):
        kw=dict(part_rows=25000);x=self.ledger(**kw);self.fill(x,49999);p=self.root/'cp.json';h=x.checkpoint(p);x.close();x=self.ledger(checkpoint=(p,h),**kw);self.fill(x,150001,begin=50000);s=x.summary();x.close();y=self.ledger(checkpoint=(p,h),**kw);self.assertEqual(y.state_hash(),s['state_sha256']);self.assertEqual(y.last_seq,150001);self.assertGreaterEqual(len(y.parts),7);self.assertEqual(y.summary()['in_memory_receipts'],0)
        r=self.checked(y,self.expected(150001),checkpoint=(p,h));self.assertEqual(r['scalars'],6300042);self.assertEqual(r['oracle']['peak_retained_events'],6000);save(self.root/'LONG_RESULT.json',dict(engine=s,audit=r))
    def test_L02_50001_dense_history_preserved(self):
        x=self.ledger(part_rows=10000);self.fill(x,50001,dense=True);s=x.summary();self.assertEqual(s['active_events'],50001);r=self.checked(x,self.expected(50001,True));self.assertEqual(r['oracle']['retained_events'],50001);self.assertEqual(r['scalars'],2100042);save(self.root/'LONG_RESULT.json',dict(engine=s,audit=r))
    def test_L03_real_process_exit_recovery(self):
        stages=['after_seal_before_new_part','before_part_header_commit','after_part_header_before_publish','after_publish_before_first_commit','after_process_before_commit','after_commit_before_ack','spill']
        evidence=[]
        for n,stage in enumerate(stages):
            root=self.root/f'kill_{n}';p=subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'crash_worker_a07.py'),str(root),stage],capture_output=True,text=True,encoding='utf-8',timeout=60);self.assertEqual(p.returncode,83,p.stderr)
            x=self.ledger(f'kill_{n}',**({}if stage=='spill'else dict(part_rows=2,batch_limit=2)));self.assertEqual(x.last_seq,3 if stage=='after_commit_before_ack'else 2);recovered=x.last_seq;x.submit(self.e(3));result=self.checked(x);self.assertEqual(result['rows'],3);evidence.append(dict(stage=stage,process_exit_code=p.returncode,recovered_committed_rows=recovered,rows_after_retry=result['rows'],audit_status=result['status']))
        save(self.root/'PROCESS_EXIT_RESULTS.json',evidence)
    def test_L04_100001_streaming_vs_indexed(self):
        events=[reference_event(self.fixture_record(n),n,n,EPOCH)for n in range(1,100002)];ref=IndexedReference(events);o=StreamingReference(EPOCH)
        for i,e in enumerate(events):self.assertEqual(o.process(e),ref.result(i))
        self.assertEqual(o.summary()['retained_events'],6000);self.assertLessEqual(o.summary()['peak_allocated_context_events'],24000);save(self.root/'ORACLE_RESULT.json',dict(rows=len(events),scalars=len(events)*42,oracle=o.summary()))
    def test_L05_cross_part_duplicate_identity(self):
        x=self.ledger(part_rows=1,batch_limit=1);x.submit(self.e(1));x.submit(self.e(2));binding=x.binding;p=x.parts[-1]['path'];x.close();db=sqlite3.connect(p);db.execute('UPDATE records SET raw=1');db.commit();db.close()
        self.fault('DUPLICATE_RAW',lambda:self.ledger(part_rows=1,batch_limit=1))
        with self.assertRaisesRegex(AssertionError,'AUDIT_DUPLICATE_RAW'):audit(self.root/'ledger',binding)
    def test_L06_reordered_raw_labels_across_parts(self):
        x=self.ledger(part_rows=1,batch_limit=1);es=[self.e(1,Q(99,100),raw=2),self.e(2,1,raw=1),self.e(3,Q(102,100),raw=3)];labs={1:0,2:1,3:0};expected=[]
        for e in es:
            lab=labs[e.raw_ordinal];ctx={'absolute_raw':e.raw_ordinal};x.submit(e,label=lab,context=ctx);expected.append(dict(event=e.serial(),label=lab,context=ctx))
        self.assertEqual(self.checked(x,expected)['rows'],3)
    def test_L07_independence_formula_and_runtime_binding(self):
        for name in ('stream_reference.py','stream_audit.py'):
            tree=ast.parse((HERE/name).read_text('utf-8'));imports=[n.module for n in ast.walk(tree)if isinstance(n,ast.ImportFrom)];self.assertFalse({'common42','continuous42','segmented_ledger','common_ipv4'}&set(imports))
        parent=read(HERE/'PARENT_SOURCE_BINDINGS.json')
        for name in ('common42.py','common_ipv4.py','common42_reference.py','indexed_reference.py','reorderer.py','independent_order.py'):self.assertEqual(sha(HERE/name),parent[name])
        x=self.ledger();x.submit(self.e(1));x.close();self.fault('BINDING_ERROR',lambda:self.ledger(max_events=2))
    def test_L08_decompression_iterator_and_checkpoint_limits(self):
        for b in (zlib.compress(b'a'*20000),zlib.compress(b'{}')+b'extra',b'broken'):
            with self.assertRaises((AssertionError,zlib.error)):payload(b)
        x=self.ledger(part_rows=2,batch_limit=2);seen=[]
        def items():
            for n in range(1,1000):seen.append(n);yield(self.e(n),None,None)
        self.fault('BATCH_LIMIT',lambda:x.submit_many(items()));self.assertEqual(len(seen),3);self.fault('OUTPUT_LIMIT',lambda:x.checkpoint(self.root/'bad.json',byte_limit=1));self.assertFalse((self.root/'bad.json').exists())
