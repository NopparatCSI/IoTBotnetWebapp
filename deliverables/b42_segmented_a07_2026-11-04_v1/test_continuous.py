import itertools,json,os,sqlite3,unittest,zlib
from dataclasses import replace
from fractions import Fraction as Q
from pathlib import Path
from unittest.mock import patch
from common_contract import Fault,read,save,sha,bindings
from continuous42 import ContinuousLedger,Crash,unpack
from fixture_common import EPOCH,event,record
from audit_continuous import audit

class ContinuousTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ['PAIR_RECEIVER_TEST_WORK'])/self._testMethodName;self.root.mkdir();self.open=[]
    def tearDown(self):
        for x in self.open:
            try:x.close()
            except sqlite3.ProgrammingError:pass
    def ledger(self,name='state.sqlite',**kw):
        x=ContinuousLedger(self.root/name,EPOCH,**kw);self.open.append(x);return x
    def e(self,n,t=None,**kw):return event(record(n,n if t is None else t,**kw))
    def assert_fault(self,code,fn):
        with self.assertRaisesRegex(Fault,code):fn()
    def fill(self,x,count,dense=False,begin=1):
        for start in range(begin,count+1,512):
            items=[]
            for n in range(start,min(start+512,count+1)):
                e=self.e(n,Q(n,10000 if dense else 100),src=0x0a000001+n%4,dst=0x0a000010+n%7,total=60+8*(n%5),proto=6 if n%3 else 17)
                items.append((e,n%2,None))
            x.submit_many(items)
    def test_C01_role_and_limits_before_IO(self):
        self.assert_fault('ROLE_DENIED',lambda:self.ledger(role='FIT'));self.assertFalse((self.root/'state.sqlite').exists())
        self.assert_fault('LIMIT_CONFIG_ERROR',lambda:self.ledger(batch_limit=513))
    def test_C02_basic_independent(self):
        x=self.ledger();self.fill(x,40);self.assertEqual(audit(x.path)['scalars'],40*42)
    def test_C03_receipts_evicted_history_retained(self):
        x=self.ledger();self.fill(x,100);s=x.summary();self.assertEqual(s['in_memory_receipts'],0);self.assertEqual(s['peak_kernel_receipts'],1);self.assertEqual(s['active_events'],100)
    def test_C04_old_retry_exact(self):
        x=self.ledger();a=x.submit(self.e(1));x.submit(self.e(2));h=x.state_hash();self.assertEqual(x.submit(self.e(1)),a);self.assertEqual(h,x.state_hash());self.assertEqual(x.last_seq,2)
    def test_C05_record_conflict_atomic(self):
        x=self.ledger();x.submit(self.e(1));h=x.state_hash();self.assert_fault('RECORD_CONFLICT',lambda:x.submit(self.e(1,total=80)));self.assertEqual(h,x.state_hash())
    def test_C06_label_conflict(self):
        x=self.ledger();x.submit(self.e(1),label=0);self.assert_fault('LABEL_CONFLICT',lambda:x.submit(self.e(1),label=1));self.assertEqual(x.last_seq,1)
    def test_C07_gap_rolls_back_whole_batch(self):
        x=self.ledger();self.assert_fault('ORDINAL_GAP',lambda:x.submit_many([(self.e(1),0,None),(self.e(3),0,None)]));self.assertEqual(x.last_seq,0);self.assertEqual(len(x.kernel.active),0)
    def test_C08_bad_event_epoch_time(self):
        x=self.ledger();self.assert_fault('EVENT_SCHEMA_ERROR',lambda:x.submit(replace(self.e(1),timestamp=1.0)))
        self.assert_fault('EPOCH_ERROR',lambda:x.submit(replace(self.e(1),epoch=(*EPOCH[:3],'other',EPOCH[4]))))
        x.submit(self.e(1,2));self.assert_fault('TIME_ERROR',lambda:x.submit(self.e(2,1)))
    def test_C09_unavailable_not_benign(self):
        x=self.ledger();a=x.submit(self.e(1,0,ethertype=0x0806));b=x.submit(self.e(2,1,cap=15));self.assertIsNone(a['vector']);self.assertIsNone(b['vector']);self.assertEqual(a['ml_availability'],'UNAVAILABLE_INPUT')
    def test_C10_labels_do_not_change_features(self):
        a=self.ledger('a.sqlite');b=self.ledger('b.sqlite')
        for n in range(1,6):self.assertEqual(a.submit(self.e(n),label=n%2),b.submit(self.e(n),label=1-n%2))
        self.assertEqual(a.state_hash(),b.state_hash())
    def test_C11_warmup_anchor_not_reset(self):
        x=self.ledger();self.assertTrue(x.submit(self.e(1,0))['warmup']);self.assertFalse(x.submit(self.e(2,90))['warmup']);self.assertEqual(x.kernel.first_time,Q(0));self.assertEqual(len(x.kernel.active),1)
    def test_C12_reopen_without_checkpoint(self):
        x=self.ledger();self.fill(x,35);h=x.state_hash();x.close();y=self.ledger();self.assertEqual(h,y.state_hash());self.assertEqual(y.last_seq,35)
    def test_C13_old_anchor_tail(self):
        x=self.ledger();x.submit(self.e(1));p=self.root/'cp.json';h=x.checkpoint(p);x.submit(self.e(2));state=x.state_hash();x.close();y=self.ledger(checkpoint=(p,h));self.assertEqual(y.state_hash(),state)
    def test_C14_crash_before_commit(self):
        x=self.ledger()
        with self.assertRaises(Crash):x.submit(self.e(1),crash='after_process_before_commit')
        self.assertEqual(x.last_seq,0);self.assertEqual(x.submit(self.e(1))['vector'][6],1.)
    def test_C15_crash_after_commit_before_ack(self):
        x=self.ledger()
        with self.assertRaises(Crash):x.submit(self.e(1),crash='after_commit_before_ack')
        x.close();y=self.ledger();h=y.state_hash();y.submit(self.e(1));self.assertEqual(y.last_seq,1);self.assertEqual(y.state_hash(),h)
    def test_C16_stale_writer_recovers(self):
        x=self.ledger();y=self.ledger();x.submit(self.e(1));self.assert_fault('STALE_WRITER',lambda:y.submit(self.e(2)));self.assertEqual(y.last_seq,1);y.submit(self.e(2));self.assertEqual(y.last_seq,2)
    def test_K01_binding_change(self):
        x=self.ledger();x.close();self.assert_fault('BINDING_ERROR',lambda:self.ledger(max_events=2))
        with patch('continuous42.bindings',return_value=dict(changed='runtime/schema/code')):self.assert_fault('BINDING_ERROR',lambda:self.ledger())
    def test_K02_checkpoint_SHA(self):
        x=self.ledger();h=x.checkpoint(self.root/'cp.json');x.close();self.assert_fault('HASH_MISMATCH',lambda:self.ledger(checkpoint=(self.root/'cp.json','0'*64)))
    def test_K03_checkpoint_prefix_missing(self):
        x=self.ledger();x.submit(self.e(1));h=x.checkpoint(self.root/'cp.json');x.db.execute('DELETE FROM records');x.db.execute("UPDATE meta SET value='0' WHERE key='last_seq'");x.db.commit();x.close();self.assert_fault('CHECKPOINT_PREFIX_MISSING',lambda:self.ledger(checkpoint=(self.root/'cp.json',h)))
    def test_K04_ledger_tamper(self):
        x=self.ledger();x.submit(self.e(1),label=0);x.db.execute('UPDATE records SET label=1');x.db.commit();x.close();self.assert_fault('LEDGER_CHAIN_ERROR',lambda:self.ledger())
    def test_K05_terminal_resource_across_restart(self):
        x=self.ledger(max_events=1);x.submit(self.e(1));self.assertEqual(x.submit(self.e(2))['reason'],'RESOURCE_LIMIT');x.close();y=self.ledger(max_events=1);self.assertEqual(y.submit(self.e(3,1000))['reason'],'EPOCH_FAULTED');self.assertEqual(y.last_seq,3)
    def test_K06_numeric_terminal(self):
        x=self.ledger(integer_limit=100);self.assertEqual(x.submit(self.e(1))['reason'],'NUMERIC_LIMIT');self.assertEqual(x.submit(self.e(2))['reason'],'EPOCH_FAULTED')
    def test_K07_SQLite_quota_rollback(self):
        x=self.ledger(max_storage_bytes=65536);caught=False
        for n in range(1,201):
            try:x.submit(self.e(n))
            except Fault as f:self.assertEqual(f.code,'STORAGE_LIMIT');caught=True;break
        self.assertTrue(caught);self.assertLess(x.last_seq,200);self.assertEqual(x.summary()['ledger_rows'],x.last_seq)
    def test_K08_bounded_decompression(self):
        for b in [zlib.compress(b'a'*20000),zlib.compress(b'{}')+b'junk',b'broken',zlib.compress(b'not json')]:self.assert_fault('LEDGER_PAYLOAD_ERROR',lambda:unpack(b))
    def test_L01_100001_restart_boundary(self):
        x=self.ledger();self.fill(x,49999);p=self.root/'cp.json';h=x.checkpoint(p);x.close();x=self.ledger(checkpoint=(p,h));self.fill(x,100001,begin=50000);summary=x.summary();x.close();y=self.ledger(checkpoint=(p,h));self.assertEqual(y.summary()['state_sha256'],summary['state_sha256']);self.assertEqual(y.last_seq,100001)
        self.assertEqual(y.summary()['active_events'],6000);self.assertEqual(y.summary()['peak_kernel_receipts'],1)
        result=audit(y.path);self.assertEqual(result['scalars'],4200042);save(self.root/'LONG_RESULT.json',dict(audit=result,engine=y.summary()))
    def test_L02_50001_dense_history(self):
        x=self.ledger();self.fill(x,50001,dense=True);self.assertEqual(x.summary()['active_events'],50001);self.assertEqual(x.summary()['peak_kernel_receipts'],1);r=audit(x.path);save(self.root/'LONG_RESULT.json',dict(audit=r,engine=x.summary()))
    def test_L03_out_of_order_label_join(self):
        from reorderer import Config,Packet,Reorderer
        from replay_window import packet_dict
        from common_ipv4 import parse
        cfg=Config(domain=EPOCH[:4],capture=EPOCH[4],schema_sha='0'*64,policy_sha='0'*64,scope='raw_prefix_50000_engineering');o=Reorderer(cfg);x=self.ledger();out=[]
        for r in [record(1,Q(100,100)),record(2,Q(99,100)),record(3,Q(102,100))]:out.extend(o.push(Packet.parse(packet_dict(r,parse(r),cfg))))
        out.extend(o.finish(3,3,'PREFIX_END'));labels={1:0,2:1,3:0}
        from common42 import Event
        for r in out:x.submit(Event.make(r['emission_seq'],r['raw'],r['time'],r['packet_sha'],EPOCH,dict(r['metadata'])),label=labels[r['raw']],context={'order':r})
        self.assertEqual([r['raw'] for r in x.iter_rows()],[2,1,3]);self.assertEqual(audit(x.path,expected_labels=labels)['rows'],3)
    def test_L04_context_conflict_and_label_schema(self):
        x=self.ledger();self.assert_fault('LABEL_SCHEMA_ERROR',lambda:x.submit(self.e(1),label=True));self.assert_fault('CONTEXT_SCHEMA_ERROR',lambda:x.submit(self.e(1),context=[]));x.submit(self.e(1),context={'raw':1});self.assert_fault('RECORD_CONFLICT',lambda:x.submit(self.e(1),context={'raw':2}))
    def test_L05_batch_sizes_equal(self):
        a=self.ledger('a.sqlite');b=self.ledger('b.sqlite');items=[(self.e(n),None,None) for n in range(1,41)]
        a.submit_many(items)
        for e,l,c in items:b.submit(e)
        self.assertEqual(a.state_hash(),b.state_hash());self.assertEqual(a.chain,b.chain)
    def test_L06_expiry_and_population_std(self):
        x=self.ledger()
        for n,(t,size) in enumerate([(0,60),(0,80),(1,100),(10,90),(60,65),(130,60)],1):x.submit(self.e(n,t,total=size))
        self.assertEqual(audit(x.path)['scalars'],252);self.assertEqual(len(x.kernel.active),1)
    def test_L07_independent_tamper_detection(self):
        x=self.ledger();x.submit(self.e(1),label=0);x.db.execute('UPDATE records SET label=1');x.db.commit()
        with self.assertRaisesRegex(AssertionError,'AUDIT_CHAIN'):audit(x.path)
    def test_L08_records_batches_checkpoint_budget(self):
        x=self.ledger(max_records=1);x.submit(self.e(1));self.assert_fault('RECORD_LIMIT',lambda:x.submit(self.e(2)));self.assert_fault('OUTPUT_LIMIT',lambda:x.checkpoint(self.root/'cp.json',byte_limit=1));self.assertFalse((self.root/'cp.json').exists())
        seen=[]
        def many():
            for n in itertools.count(1):seen.append(n);yield (self.e(n),None,None)
        self.assert_fault('BATCH_LIMIT',lambda:x.submit_many(many()));self.assertEqual(len(seen),513)
