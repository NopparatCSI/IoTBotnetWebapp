import os,unittest
from pathlib import Path
from dataclasses import replace
from common_contract import HERE,read,save,sha,Fault
from admission_continuous import admit,validate_manifest,FEAS
from reference_continuous_admission import verify
from fixture_common import record
from replay_continuous import replay
from raw_packet_reader import records
import test_a04 as fixtures

class BridgeTests(unittest.TestCase):
    def setUp(self):self.root=Path(os.environ['PAIR_RECEIVER_TEST_WORK'])/self._testMethodName;self.root.mkdir()
    def fixture(self,start=2,end=4):
        _,b,c,l=fixtures.A04Tests.fixture(self,[record(1,0),record(2,1),record(3,2),record(4,3)],[0,1,0,1]);s=b['sources'][0];s.update(raw_start=start,raw_end=end,full_count=4)
        m=read(HERE/'BOUNDED_MANIFEST.json');m['sources']=[s];p=self.root/'continuous_manifest.json';save(p,m);return p,m,c,l
    def changed(self,p,m):p.write_text(__import__('json').dumps(m),encoding='utf-8')
    def both_deny(self,p,why):
        for fn in (validate_manifest,verify):
            with self.assertRaisesRegex((Fault,ValueError),why):fn(p,sha(p),fixture=True)
    def grant(self,p):
        self.assertEqual(validate_manifest(p,sha(p),fixture=True),verify(p,sha(p),fixture=True));return admit(p,sha(p),fixture=True)[0]
    def test_I01_role_before_IO(self):
        for fn in (validate_manifest,verify):
            for role in ('FIT','DEV','CAL','CONFIRM'):
                with self.assertRaisesRegex((Fault,ValueError),'ROLE_DENIED'):fn(self.root/'missing','0'*64,role=role)
    def test_I02_manifest_pin_and_fixture(self):
        p,m,c,l=self.fixture()
        for fn in (validate_manifest,verify):
            with self.assertRaisesRegex((Fault,ValueError),'MANIFEST_SHA'):fn(p,'0'*64,fixture=True)
            with self.assertRaisesRegex((Fault,ValueError),'MANIFEST_BINDING_ERROR'):fn(p,sha(p))
    def test_I03_range_and_schema(self):
        p,m,c,l=self.fixture();m['sources'][0]['raw_start']=0;self.changed(p,m);self.both_deny(p,'WINDOW_RANGE')
        m['sources'][0]['raw_start']=2;m['schema_sha256']='0'*64;self.changed(p,m);self.both_deny(p,'SCHEMA_POLICY_BINDING')
    def test_I04_source_hash_and_whitelist(self):
        p,m,c,l=self.fixture();s=m['sources'][0];s['scenario']='unopened';self.changed(p,m);self.both_deny(p,'SOURCE_WHITELIST')
        s['scenario']='OS Scan';self.changed(p,m);c.write_bytes(c.read_bytes()+b'x');self.both_deny(p,'SOURCE_SHA')
    def test_I05_grant_and_event_range(self):
        p,m,c,l=self.fixture();g=self.grant(p)
        with self.assertRaisesRegex(Fault,'GRANT_BINDING_ERROR'):replace(g,raw_start=1).validate(FEAS,replace(g,raw_start=1).epoch)
        with self.assertRaisesRegex(Fault,'WINDOW_EVENT_RANGE'):g.check_event(1,1)
        with self.assertRaisesRegex(Fault,'WINDOW_EVENT_RANGE'):g.check_event(2,4)
    def test_I06_exact_range_and_label_join(self):
        p,m,c,l=self.fixture(start=2,end=3);g=self.grant(p);seen=[]
        def guard(path,**kw):
            for r in records(path,**kw):
                self.assertLessEqual(r['ordinal'],3);seen.append(r['ordinal']);yield r
        r=replay(c,l,self.root/'out',g,reader=guard);self.assertEqual(seen,[1,2,3]);self.assertEqual(r['rows'],2);self.assertEqual(r['attack_vectors'],1);self.assertEqual(r['ordering']['retained_order_receipts'],0)
    def test_I07_full_offline_restart_retries(self):
        p,m,c,l=self.fixture();g=self.grant(p)
        with self.assertRaisesRegex(InterruptedError,'SIMULATED'):replay(c,l,self.root/'out',g,stop_after_commit=1)
        r=replay(c,l,self.root/'out',g);self.assertEqual(r['engine']['ledger_rows'],3);self.assertEqual(r['rows'],3);self.assertEqual(r['attack_vectors'],2)
    def test_I08_caps_and_holdout_denial(self):
        p,m,c,l=self.fixture();m['max_rows_per_audit']=200002;self.changed(p,m);self.both_deny(p,'LIMIT_CONFIG_ERROR')
        m['max_rows_per_audit']=200001;m['blind_CONFIRM_eligible']=True;self.changed(p,m);self.both_deny(p,'ROLE_DENIED')
