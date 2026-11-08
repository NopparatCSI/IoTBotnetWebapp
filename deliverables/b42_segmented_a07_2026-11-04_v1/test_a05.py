import ast,json,os,random,unittest
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch
import test_a04 as fixtures
from common_contract import HERE,read,save,sha,Fault,canonical
from admission_a05 import verify_window,FEAS
from reference_window_admission import verify_reference_window
from replay_window import window
from reference_window import read_window
from common42 import Engine,Event
from fixture_common import record
from raw_packet_reader import records
from raw_reference_reader import reference_records
from reorderer import Config

class A05Tests(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ['PAIR_RECEIVER_TEST_WORK'])/('a05_'+self._testMethodName);self.root.mkdir()
    def fixture(self,rs=None,values=None,start=2,end=None,ng=False):
        rs=rs or [record(1,0),record(2,1),record(3,2)];values=values or [0,1,0]
        _,base,c,l=fixtures.A04Tests.fixture(self,rs,values,ng=ng)
        m=read(HERE/'WINDOW_MANIFEST.json');s=base['sources'][0];s.update(raw_start=start,raw_end=end or len(rs),raw_count=(end or len(rs))-start+1,full_count=len(rs));m['sources']=[s]
        p=self.root/'window.json';save(p,m);return p,m,c,l
    def revised(self,p,m):p.unlink();save(p,m)
    def grant(self,p,m):
        a,gs=verify_window(p,sha(p),m['sources'],fixture=True);self.assertEqual(a,verify_reference_window(p,sha(p),m['sources'],fixture=True));return gs[0]
    def deny(self,p,m,why):
        for fn in (verify_window,verify_reference_window):
            with self.assertRaisesRegex((Fault,ValueError),why):fn(p,sha(p),m['sources'],fixture=True)
    def run_window(self,rs=None,values=None,start=2,end=None,ng=False,**kwargs):
        p,m,c,l=self.fixture(rs,values,start,end,ng);g=self.grant(p,m);r=window(c,l,self.root/'out',g,full_count=m['sources'][0]['full_count'],**kwargs)
        self.assertEqual(r['status'],'REAL_WINDOW_PARITY_PASS');return r,g,c,l
    def cfg(self,g):return Config(domain=g.epoch[:4],capture=g.capture_sha,schema_sha=g.schema_sha,policy_sha=g.clock_sha,scope='raw_prefix_50000_engineering').serial()
    def test_R01_role_before_open(self):
        for fn in (verify_window,verify_reference_window):
            for role in ('FIT','DEV','CAL','CONFIRM','ENGINEERING_ONLY'):
                with self.assertRaisesRegex((Fault,ValueError),'ROLE_DENIED'):fn(self.root/'missing','0'*64,[],role=role)
    def test_R02_manifest_pin(self):
        p,m,_,_=self.fixture()
        for fn in (verify_window,verify_reference_window):
            with self.assertRaisesRegex((Fault,ValueError),'MANIFEST_SHA'):fn(p,'0'*64,m['sources'],fixture=True)
            with self.assertRaisesRegex((Fault,ValueError),'MANIFEST_BINDING_ERROR'):fn(p,sha(p),m['sources'])
    def test_R03_range_bounds(self):
        p,m,_,_=self.fixture();original=json.loads(json.dumps(m))
        for changes in [dict(raw_start=0),dict(raw_end=1),dict(raw_count=1),dict(raw_end=4),dict(raw_start=True),dict(raw_start=1,raw_end=50001,raw_count=50001,full_count=50001)]:
            m=json.loads(json.dumps(original));m['sources'][0].update(changes);self.revised(p,m);self.deny(p,m,'WINDOW_RANGE')
    def test_R04_whitelist_duplicate(self):
        p,m,_,_=self.fixture();original=json.loads(json.dumps(m));m['sources'][0]['scenario']='OTHER';self.revised(p,m);self.deny(p,m,'SOURCE_WHITELIST')
        m=original;other=json.loads(json.dumps(m['sources'][0]));other['scenario']='SYN DoS';m['sources'].append(other);self.revised(p,m);self.deny(p,m,'DUPLICATE_SOURCE')
    def test_R05_source_caps_drift(self):
        p,m,c,_=self.fixture();c.write_bytes(c.read_bytes()+b'x');self.deny(p,m,'SOURCE_SHA')
        m['resource_bounds']['max_engine_retry_cache']=50001;self.revised(p,m);self.deny(p,m,'LIMIT_CONFIG_ERROR')
    def test_R06_schema_clock_epoch(self):
        p,m,_,_=self.fixture();original=json.loads(json.dumps(m))
        for k,v,why in [('schema_sha256','0'*64,'SCHEMA_BINDING_ERROR'),('clock_policy_sha256','0'*64,'POLICY_BINDING_ERROR'),('epoch_mode','FULL_CAPTURE','EPOCH_MODE'),('training_ready',True,'ROLE_DENIED')]:
            m=json.loads(json.dumps(original));m[k]=v;self.revised(p,m);self.deny(p,m,why)
    def test_R07_forged_grant(self):
        p,m,_,_=self.fixture();g=self.grant(p,m)
        for other in (replace(g,raw_start=1),replace(g,labels_sha='0'*64),replace(g,capture_sha='0'*64),replace(g,fixture=False)):
            with self.assertRaisesRegex(Fault,'GRANT_BINDING_ERROR'):Engine(other.epoch,role=FEAS,grant=other)
    def test_R08_restore_mismatch(self):
        _,g,_,_=self.run_window();cp=self.root/'out/checkpoint.json'
        with self.assertRaisesRegex(Fault,'HASH_MISMATCH'):Engine.restore(cp,'0'*64,epoch=g.epoch,role=FEAS,grant=g)
        other=replace(g,raw_start=g.raw_start+1)
        with self.assertRaisesRegex(Fault,'GRANT_BINDING_ERROR'):Engine.restore(cp,sha(cp),epoch=other.epoch,role=FEAS,grant=other)
    def test_S01_no_end_lookahead_both(self):
        p,m,c,l=self.fixture(start=2,end=2);g=self.grant(p,m);seen=[];other=[]
        def guarded(path,**kw):
            for r in records(path,**kw):
                if r['ordinal']>2:raise AssertionError('candidate requested end+1')
                seen.append(r['ordinal']);yield r
        def ref_guard(path,**kw):
            for r in reference_records(path,**kw):
                if r['ordinal']>2:raise AssertionError('reference requested end+1')
                other.append(r['ordinal']);yield r
        window(c,l,self.root/'out',g,full_count=3,reader=guarded)
        read_window(c,l,2,2,self.cfg(g),g.epoch,reader=ref_guard)
        self.assertEqual(seen,[1,2]);self.assertEqual(other,[1,2])
    def test_S02_cold_context(self):
        r,_,_,_=self.run_window([record(1,100,total=1000),record(2,0),record(3,1,total=80)],[1,1,0],start=2)
        import struct
        first=struct.unpack('<42d',(self.root/'out/features.f64le').read_bytes()[:336]);self.assertEqual(first[6],1.);self.assertEqual(first[9],0.);self.assertEqual(first[30],1.);self.assertEqual(r['first_admitted_time'],'0')
    def test_S03_prefix_label_index_still_checked(self):
        p,m,c,l=self.fixture();l.write_bytes(b'"","x"\n"2",0\n"2",1\n"3",0\n');m['sources'][0]['files'][1].update(bytes=l.stat().st_size,sha256=sha(l));self.revised(p,m);g=self.grant(p,m)
        with self.assertRaisesRegex(Exception,'LABEL_INDEX'):window(c,l,self.root/'out',g,full_count=3)
        with self.assertRaisesRegex(Exception,'LABEL_INDEX'):read_window(c,l,2,3,self.cfg(g),g.epoch)
    def test_S04_skip_not_header_parse(self):
        import replay_window,reference_window
        candidate=replay_window.parse;reference=reference_window.parse_reference
        def guarded(fn):
            def check(r):
                self.assertGreaterEqual(r['ordinal'],2);return fn(r)
            return check
        with patch.object(replay_window,'parse',guarded(candidate)),patch.object(reference_window,'parse_reference',guarded(reference)):
            r,_,_,_=self.run_window([record(1,0,data=b'x'),record(2,1),record(3,2)],[0,1,0]);self.assertEqual(r['feature_vectors'],2)
    def test_S05_absolute_labels_after_reorder(self):
        self.run_window([record(1,0),record(2,0),record(3,1),record(4,F(999,1000)),record(5,1)],[0,0,1,0,1],start=3)
        rows=[json.loads(x) for x in (self.root/'out/feature_ledger.jsonl').read_bytes().splitlines()]
        self.assertEqual([x['order']['raw'] for x in rows],[4,3,5]);self.assertEqual([x['order']['window_ordinal'] for x in rows],[2,1,3]);self.assertEqual([x['label'] for x in rows],[0,1,1])
    def test_S06_short_source(self):
        p,m,c,l=self.fixture();m['sources'][0].update(raw_end=4,raw_count=3,full_count=4);self.revised(p,m);g=self.grant(p,m)
        with self.assertRaisesRegex(Fault,'PREFIX_COUNT'):window(c,l,self.root/'out',g,full_count=4)
        with self.assertRaisesRegex(ValueError,'WINDOW_SHORT_SOURCE'):read_window(c,l,2,4,self.cfg(g),g.epoch)
    def test_S07_absolute_event_limits(self):
        p,m,_,_=self.fixture();g=self.grant(p,m)
        for raw,seq in [(1,1),(4,1),(2,3),(2,0)]:
            with self.assertRaisesRegex(Fault,'WINDOW_EVENT_RANGE'):g.check_event(raw,seq)
        g.check_event(3,1)
    def test_S08_late_within_window(self):
        p,m,c,l=self.fixture([record(1,0),record(2,2),record(3,1)],[0,1,0]);g=self.grant(p,m)
        with self.assertRaisesRegex(Exception,'LATE_BEYOND_BOUND'):window(c,l,self.root/'out',g,full_count=3)
        with self.assertRaisesRegex(Exception,'LATE_BEYOND_BOUND'):read_window(c,l,2,3,self.cfg(g),g.epoch)
    def test_N01_attack_mixed_vectors(self):
        r,_,_,_=self.run_window([record(1,0),record(2,1,mf=1),record(3,2,offset=8),record(4,3)],[1,1,0,1],ng=True)
        self.assertEqual(r['window_labels'],{'1':2,'0':1});self.assertEqual(r['attack_vectors'],2);self.assertEqual(r['attack_scalar_comparisons'],84)
    def test_N02_unsupported_invalid(self):
        r,_,_,_=self.run_window([record(1,0),record(2,1,ethertype=0x806),record(3,2,data=b'x')],[0,1,0]);self.assertEqual(r['feature_vectors'],0);self.assertFalse(r['attack_feature_validation']);self.assertEqual(r['availability'],{'UNAVAILABLE_INPUT':2})
    def test_N03_warmup_from_window(self):
        r,_,_,_=self.run_window([record(1,0),record(2,100),record(3,159),record(4,160)],[0,1,1,0]);self.assertEqual(r['availability'],{'UNAVAILABLE_WARMUP':2,'NO_MODEL_CONNECTED':1})
    def test_N04_label_permutation(self):
        a,_,_,_=self.run_window(values=[0,1,0]);old=self.root;self.root=old/'permuted';self.root.mkdir();b,_,_,_=self.run_window(values=[1,0,1]);self.root=old
        self.assertEqual(a['files']['features.f64le']['sha256'],b['files']['features.f64le']['sha256']);self.assertEqual(a['attack_vectors'],b['attack_vectors'])
        self.assertNotEqual((old/'out/feature_ledger.jsonl').read_bytes(),(old/'permuted/out/feature_ledger.jsonl').read_bytes())
    def test_N05_checkpoint_absolute_retry(self):
        r,g,_,_=self.run_window();cp=self.root/'out/checkpoint.json';e=Engine.restore(cp,sha(cp),epoch=g.epoch,role=FEAS,grant=g);before=canonical(e.snapshot())
        ev=Event.decode(read(cp)['snapshot']['seen'][0]['event']);e.process(ev);self.assertEqual(before,canonical(e.snapshot()));self.assertEqual(ev.raw_ordinal,2)
    def test_N06_budget_and_no_overwrite(self):
        p,m,c,l=self.fixture();g=self.grant(p,m)
        with self.assertRaisesRegex(Fault,'OUTPUT_LIMIT'):window(c,l,self.root/'out',g,full_count=3,output_limit=1)
        with self.assertRaises(FileExistsError):window(c,l,self.root/'out',g,full_count=3)
    def test_N07_seed_random(self):
        rng=random.Random(20261103);rs=[];values=[]
        for i in range(160):
            rs.append(record(i+1,F(i//2,10),src=rng.randrange(1,5),dst=rng.randrange(5,10),proto=rng.choice([6,17]),total=rng.randrange(40,200),offset=rng.choice([0,8])));values.append(rng.randrange(2))
        r,_,_,_=self.run_window(rs,values,start=31,end=150);self.assertEqual(r['raw_selected'],120);self.assertGreater(r['attack_vectors'],0)
    def test_N08_formula_unchanged_and_reference_separate(self):
        for name in ['common42.py','common_ipv4.py','common42_reference.py','indexed_reference.py','reorderer.py','independent_order.py','test_a04.py','test_common42.py','test_order.py']:
            self.assertEqual(sha(HERE/name),read(HERE/'A04_SOURCE_BINDINGS.json')[name])
        for name in ('reference_window.py','reference_window_admission.py'):
            tree=ast.parse((HERE/name).read_text('utf-8'))
            imports=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
            self.assertFalse(set(imports)&{'admission_a05','common42','common_ipv4','replay_window','replay_prefix'})
