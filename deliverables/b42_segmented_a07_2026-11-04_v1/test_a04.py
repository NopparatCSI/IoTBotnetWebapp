import hashlib,json,math,os,random,unittest
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch
from common_contract import HERE,read,save,sha,Fault,canonical
from admission_a04 import verify,FEAS
from reference_admission import verify_reference
from fixture_common import record,event,EPOCH,frame
from fixture_factory import pcap,pcapng
from common42 import Engine
from common42_reference import reference_event
from indexed_reference import IndexedReference,brute_vector,probes
from scope_a04 import scan
from scope_reference_a04 import check_source
from replay_prefix import prefix,selected,Budget,reference_labels

class A04Tests(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ['PAIR_RECEIVER_TEST_WORK'])/self._testMethodName;self.root.mkdir()
    def fixture(self,rs=None,values=None,n=None,ng=False):
        rs=rs or [record(1,0),record(2,F(1,1000)),record(3,1)]
        values=values or [0]*len(rs);cap=self.root/'capture.bin';lab=self.root/'labels.csv'
        cap.write_bytes((pcapng if ng else pcap)([(r['time'],r['data'],r['origlen']) for r in rs]))
        lab.write_bytes(b'"","x"\n'+b''.join(b'"'+str(i).encode()+b'",'+str(v).encode()+b'\n' for i,v in enumerate(values,1)))
        m=read(HERE/'ADMISSION_MANIFEST.json');m['prefix_raw_limit']=n or len(rs)
        m['sources']=[dict(scenario='OS Scan',role=FEAS,files=[dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in (cap,lab)],original_files=[])]
        path=self.root/'manifest.json';save(path,m);return path,m,cap,lab
    def admit(self,path,m):
        a,grants=verify(path,sha(path),m['sources'],fixture=True)
        self.assertEqual(a,verify_reference(path,sha(path),m['sources'],fixture=True));return grants[0]
    def deny_both(self,path,m,code,**kw):
        for fn in (verify,verify_reference):
            with self.assertRaisesRegex((Fault,ValueError),code):fn(path,sha(path),m['sources'],fixture=True,**kw)
    def revised(self,path,m):
        path.unlink();save(path,m)  # disposable synthetic work only; no historical artifact is removed.
    def audit(self,rs,values=None,n=None,ng=False):
        path,m,cap,lab=self.fixture(rs,values,n,ng);g=self.admit(path,m)
        a=scan(cap,lab,self.root/'segments.jsonl',label_profile='indexed_x_1based_v1')
        b=check_source(cap,lab,self.root/'reference_segments.jsonl',label_profile='indexed_x_1based_v1')
        self.assertEqual(a,b);self.assertEqual(a['status'],'STRUCTURAL_SCOPE_PASS')
        from common_ipv4 import parse
        expected={}
        for r,v in zip(rs,values or [0]*len(rs)):
            if parse(r).get('is_fragment')==1:
                k='eligible_fragment_label'+str(v);expected[k]=expected.get(k,0)+1
        self.assertEqual(a['eligible_fragments_by_label'],expected)
        r=prefix(cap,lab,self.root/'prefix',g,full_count=a['full_count']);self.assertEqual(r['status'],'REAL_PREFIX_PARITY_PASS');return r
    def vectors(self,rs):
        events=[reference_event(r,i,r['ordinal'],EPOCH) for i,r in enumerate(rs,1)];ref=IndexedReference(events);engine=Engine(EPOCH)
        for i,r in enumerate(rs):
            actual=engine.process(event(r,i+1)).serial();expected=ref.result(i);brute=brute_vector(events,i)
            self.assertEqual({k:v for k,v in actual.items() if k!='vector'},{k:v for k,v in expected.items() if k!='vector'})
            self.assertEqual(expected['vector'],brute)
            if brute is None:self.assertIsNone(actual['vector'])
            else:
                for x,y in zip(actual['vector'],brute):self.assertLessEqual(abs(x-y),1e-10+1e-12*abs(y))
        return ref
    def test_D01_role_before_open(self):
        for fn in (verify,verify_reference):
            with self.assertRaisesRegex((Fault,ValueError),'ROLE_DENIED'):fn(self.root/'missing','0'*64,[],role='FIT')
    def test_D02_manifest_pin(self):
        p,m,_,_=self.fixture()
        for fn in (verify,verify_reference):
            with self.assertRaisesRegex((Fault,ValueError),'MANIFEST_SHA'):fn(p,'0'*64,m['sources'],fixture=True)
    def test_D03_source_drift(self):
        p,m,c,l=self.fixture();c.write_bytes(c.read_bytes()+b'x');self.deny_both(p,m,'SOURCE_SHA')
    def test_D04_caps_schema_policy(self):
        p,m,_,_=self.fixture();original=json.loads(json.dumps(m))
        for key,value,code in [('schema_sha256','0'*64,'SCHEMA_BINDING_ERROR'),('clock_policy_sha256','0'*64,'POLICY_BINDING_ERROR'),('prefix_raw_limit',50001,'PREFIX_LIMIT')]:
            m=json.loads(json.dumps(original));m[key]=value;self.revised(p,m);self.deny_both(p,m,code)
        m=original;m['resource_bounds']['capture_bytes_per_source']=2**40;self.revised(p,m);self.deny_both(p,m,'LIMIT_CONFIG_ERROR')
    def test_D05_grant_forgery(self):
        p,m,_,_=self.fixture();g=self.admit(p,m)
        with self.assertRaisesRegex(Fault,'GRANT_EPOCH_ERROR'):Engine(EPOCH,role=FEAS,grant=g)
        with self.assertRaisesRegex(Fault,'GRANT_BINDING_ERROR'):Engine(replace(g,capture_sha='0'*64).epoch,role=FEAS,grant=replace(g,capture_sha='0'*64))
        with self.assertRaisesRegex(Fault,'ROLE_DENIED'):Engine(g.epoch,role=FEAS)
    def test_D06_restore_binding(self):
        p,m,_,_=self.fixture();g=self.admit(p,m);e=Engine(g.epoch,role=FEAS,grant=g);e.process(event(record(),epoch=g.epoch));cp=self.root/'cp.json';h=e.checkpoint(cp)
        with self.assertRaisesRegex(Fault,'GRANT_BINDING_ERROR'):Engine.restore(cp,h,epoch=g.epoch,role=FEAS,grant=replace(g,labels_sha='0'*64))
        with self.assertRaisesRegex(Fault,'HASH_MISMATCH'):Engine.restore(cp,'0'*64,epoch=g.epoch,role=FEAS,grant=g)
    def test_D07_strict_labels(self):
        p,m,c,l=self.fixture()
        for data,code in [(b'0\n','LABEL_HEADER'),(b'"","x"\n"2",0\n','LABEL_INDEX'),(b'"","x"\n1,0\n','LABEL_SCHEMA')]:
            l.write_bytes(data)
            for it in (lambda:list(__import__('scope_a04').labels(l,'indexed_x_1based_v1')),lambda:list(reference_labels(l))):
                with self.assertRaisesRegex(Exception,code):it()
        l.write_bytes(b'"","x"\n"1",0\n');a=scan(c,l,self.root/'short.jsonl',label_profile='indexed_x_1based_v1');b=check_source(c,l,self.root/'shortref.jsonl',label_profile='indexed_x_1based_v1');self.assertEqual(a,b);self.assertEqual(a['error'],'SHORT_LABELS')
    def test_D08_scope_stops(self):
        p,m,c,l=self.fixture([record(1,1),record(2,0),record(3,2)])
        for opts in ({},{'maximum':1},{'output_limit':1}):
            tag=str(len(list(self.root.glob('s*.jsonl'))));a=scan(c,l,self.root/('s'+tag+'.jsonl'),label_profile='indexed_x_1based_v1',**opts);b=check_source(c,l,self.root/('r'+tag+'.jsonl'),label_profile='indexed_x_1based_v1',**opts)
            self.assertEqual(a,b);self.assertEqual(a['status'],'STOPPED_RETAINED')
    def test_D09_no_lookahead(self):
        def source():
            yield 1;yield 2;raise AssertionError('requested n+1')
        self.assertEqual(list(selected(source(),2)),[1,2])
    def test_D10_fixture_bounds_overwrite(self):
        p,m,_,_=self.fixture();m['sources'][0]['files'][0]['path']=str(HERE/'FEATURE_SCHEMA.json');self.revised(p,m);self.deny_both(p,m,'FIXTURE_DENIED')
        budget=Budget(1)
        with (self.root/'b').open('xb') as f:
            budget.write(f,b'a')
            with self.assertRaisesRegex(Fault,'OUTPUT_LIMIT'):budget.write(f,b'b')
        with self.assertRaises(FileExistsError):save(p,{})
    def test_I01_hand_contexts(self):self.vectors([record(1,0,src=1,dst=2),record(2,F(1,10),src=2,dst=1),record(3,F(2,10),src=1,dst=3)])
    def test_I02_boundaries_ties(self):self.vectors([record(i+1,t) for i,t in enumerate([0,0,F(1,2),1,10,60,61])])
    def test_I03_unique_dest_and_protocol(self):self.vectors([record(i+1,F(i,4),src=1,dst=[2,3,2,3,4][i],proto=6 if i%2 else 17) for i in range(5)])
    def test_I04_warmup_anchor(self):
        ref=self.vectors([record(1,0,ethertype=0x806),record(2,20,data=b'x'),record(3,30),record(4,90)])
        self.assertEqual(ref.result(3)['ml_availability'],'NO_MODEL_CONNECTED')
    def test_I05_exact_std(self):
        ref=self.vectors([record(1,0,total=65535,cap=34,origlen=65549),record(2,F(1,2),total=65534,cap=34,origlen=65548)])
        self.assertEqual(ref.vector(1)[9],.5)
    def test_I06_future_isolation(self):
        rs=[record(1,0),record(2,0),record(3,100,total=200)];a=self.vectors(rs[:2]);b=self.vectors(rs)
        self.assertEqual(a.result(1),b.result(1));self.assertEqual(probes(50000),set(range(1,65))|set(range(257,50001,257))|{50000})
    def test_I07_seed_random(self):
        rng=random.Random(20261103);t=F(0);rs=[]
        for i in range(200):
            t+=F(rng.randrange(0,100),20);rs.append(record(i+1,t,src=rng.randrange(1,6),dst=rng.randrange(6,15),proto=rng.choice([6,17]),total=rng.randrange(40,200),offset=rng.choice([0,8])))
        self.vectors(rs)
    def test_I08_grant_retry_checkpoint(self):
        p,m,_,_=self.fixture();g=self.admit(p,m);e=Engine(g.epoch,role=FEAS,grant=g);ev=event(record(),epoch=g.epoch);a=e.process(ev);self.assertEqual(e.process(ev),a)
        cp=self.root/'cp.json';h=e.checkpoint(cp);r=Engine.restore(cp,h,epoch=g.epoch,role=FEAS,grant=g);self.assertEqual(canonical(e.snapshot()),canonical(r.snapshot()))
        with self.assertRaisesRegex(Fault,'PREFIX_LIMIT'):r.process(event(record(4,1),seq=2,epoch=g.epoch))
    def test_P01_pcapng_pipeline(self):
        r=self.audit([record(1,0),record(2,1,offset=8),record(3,61)],[0,1,0],ng=True);self.assertEqual(r['scalar_comparisons'],126)
    def test_P02_fragments_scope(self):
        r=self.audit([record(1,0,mf=1),record(2,1,offset=8),record(3,2,total=61,mf=1)])
        self.assertEqual(r['scope_counts'],{'eligible_common_ipv4':2,'invalid':1})
        from raw_packet_reader import network_metadata
        self.assertEqual(network_metadata(record(1,0,mf=1))['parse_status'],'unsupported')
    def test_P03_prefix_cut(self):
        r=self.audit([record(1,0),record(2,1),record(3,2)],[0,0,1],n=2);self.assertEqual(r['raw_selected'],2);self.assertEqual(r['prefix_labels'],{'0':2})
    def test_P04_reorder_raw_labels(self):
        r=self.audit([record(1,1),record(2,F(999,1000)),record(3,2)],[0,1,0]);self.assertEqual(r['ordering']['reordered_positions'],2);self.assertEqual(r['prefix_labels'],{'0':2,'1':1})
    def test_P05_unavailable_and_warmup(self):
        r=self.audit([record(1,0,ethertype=0x806),record(2,1,cap=34,origlen=74),record(3,61)])
        self.assertEqual(r['availability'],{'UNAVAILABLE_INPUT':1,'UNAVAILABLE_WARMUP':1,'NO_MODEL_CONNECTED':1})
    def test_P06_label_permutation(self):
        p,m,c,l=self.fixture(values=[0,1,0]);g=self.admit(p,m);a=prefix(c,l,self.root/'a',g,full_count=3)
        # A separate admitted fixture has different label hash but identical feature data.
        other=self.root/'permutation';other.mkdir();old=self.root;self.root=other
        p,m,c,l=self.fixture(values=[1,0,1]);g=self.admit(p,m);b=prefix(c,l,self.root/'b',g,full_count=3);self.root=old
        self.assertEqual(a['files']['features.f64le']['sha256'],b['files']['features.f64le']['sha256']);self.assertNotEqual(a['prefix_labels'],b['prefix_labels'])
