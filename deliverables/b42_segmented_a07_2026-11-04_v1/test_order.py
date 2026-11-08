"""42 preregistered cases, each mapped to an original protocol ID."""
import hashlib,json,os,sqlite3,unittest
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch
from reorderer import Config,Packet,Reorderer,Fault,canonical
from independent_order import Reference,ReferenceFault,check_trace
from durable_session import Session,FeatureConsumer,Crash
from admission import admit,strict_labels,take_prefix
from contracts import digest,Reject,write_json
from fixture_factory import packet,pcap,pcapng
from packet_reader import network_metadata
from raw_packet_reader import records
from raw_reference_reader import reference_records,reference_network
from extractor import Extractor,Event
import feature_oracle
from work_common import SCHEMA,PARENT,SOFTWARE
SCHEMA_SHA=digest(SCHEMA);POLICY_SHA=digest(PARENT/'CLOCK_POLICY.json')
def cfg(**kw):return replace(Config(schema_sha=SCHEMA_SHA,policy_sha=POLICY_SHA),**kw)
def pk(raw,ms,*,c=None,p=None,boot=None,size=74,meta=(),payload=None):
    c=c or cfg();payload=payload or ('packet'+str(raw)).encode()
    return Packet(raw,F(ms)/1000,hashlib.sha256(payload).hexdigest(),size,size,raw*100,p,boot,tuple(sorted(meta)),c.domain,c.capture)
def pe(p):return dict(kind='PACKET',packet=p.serial())
def end(n,kind='EOF'):return dict(kind=kind,count=n,labels_count=n)
def run_trace(events,c=None):
    c=c or cfg();o=Reorderer(c);out=[]
    for e in events:out.extend(o.apply(e))
    check_trace(events,c.serial(),out);return o,out
def feature_rows(out):
    engine=Extractor(('ordered_test','0'*64,'scope'),SCHEMA,SCHEMA_SHA)
    return [engine.process(Event.make(r['emission_seq'],r['time'],r['packet_sha'],dict(r['metadata']))).serial() for r in out]
class OrderTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ['PAIR_RECEIVER_TEST_WORK'])/('order_'+self._testMethodName);self.root.mkdir(parents=True,exist_ok=False)
    def fault(self,code,fn):
        with self.assertRaises(Fault) as cm:fn()
        self.assertEqual(cm.exception.code,code)
    def manifest(self):
        paths=[]
        for name in ['capture','labels']:
            p=self.root/name;p.write_bytes(b'fixture');paths.append(p)
        m=dict(role='ENGINEERING_ONLY',policy_sha=POLICY_SHA,schema_sha=SCHEMA_SHA,sources=[dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p)) for p in paths])
        path=self.root/'manifest.json';write_json(path,m);return path,paths
    def test_I01(self):
        path,paths=self.manifest();r=admit(path,digest(path),role='ENGINEERING_ONLY',expected_paths=paths,expected_policy=POLICY_SHA,expected_schema=SCHEMA_SHA);self.assertEqual(r['role'],'ENGINEERING_ONLY')
    def test_I02(self):
        path,paths=self.manifest()
        for role,h in [('FIT',digest(path)),('CAL',digest(path)),('ENGINEERING_ONLY','0'*64)]:
            with patch('raw_packet_reader.records') as reader:
                with self.assertRaises(Reject):admit(path,h,role=role,expected_paths=paths,expected_policy=POLICY_SHA,expected_schema=SCHEMA_SHA)
                reader.assert_not_called()
        paths[0].write_bytes(b'drift')
        with self.assertRaises(Reject):admit(path,digest(path),role='ENGINEERING_ONLY',expected_paths=paths,expected_policy=POLICY_SHA,expected_schema=SCHEMA_SHA)
    def test_I03(self):
        b=packet();p=self.root/'bad.pcap';p.write_bytes(pcap([(0,b,len(b))])[:-1])
        for parser in [records,reference_records]:
            with self.assertRaises(Exception):list(parser(p))
    def test_I04(self):
        b=packet();p=self.root/'multi.pcapng';p.write_bytes(pcapng([(0,b,len(b))],extra_idb=True))
        for parser in [records,reference_records]:
            with self.assertRaises(Exception):list(parser(p))
        o=Reorderer(cfg());self.fault('DOMAIN_MISMATCH',lambda:o.push(replace(pk(1,0),domain=('other','if','clock','epoch'))))
    def test_O01(self):
        _,out=run_trace([pe(pk(i,i*20)) for i in range(1,5)]+[end(4)]);self.assertEqual([r['raw'] for r in out],[1,2,3,4])
    def test_O02(self):
        _,out=run_trace([pe(pk(i,t)) for i,t in enumerate([100,96,112,105,123],1)]+[end(5)]);self.assertEqual([r['raw'] for r in out],[2,1,4,3,5])
    def test_O03(self):
        o=Reorderer(cfg());self.assertEqual(o.push(pk(1,100)),[]);self.assertEqual(o.push(pk(2,90)),[]);self.assertEqual(o.push(pk(3,101))[0]['raw'],2)
    def test_O04(self):
        for t in [F(89999,1000),89,0]:
            o=Reorderer(cfg());o.push(pk(1,100));before=(o.M,list(o.Q));self.fault('LATE_BEYOND_BOUND',lambda:o.push(pk(2,t)));self.assertEqual((o.M,o.Q),before)
    def test_O05(self):
        _,out=run_trace([pe(pk(i,t)) for i,t in enumerate([100,100,111],1)]+[end(3)]);self.assertEqual([r['raw'] for r in out],[1,2,3])
    def test_O06(self):
        o=Reorderer(cfg());o.push(pk(1,0));self.assertEqual(o.W,-F(1,100));self.fault('TIME_ERROR',lambda:o.push(pk(2,-1)))
    def test_O07(self):
        c=cfg(live=True)
        for t in [100,99]:
            o=Reorderer(c);o.push(pk(1,100,c=c,p=0,boot='B'));o.tick(1000000000,'B');self.fault('LATE_BEYOND_BOUND',lambda:o.push(pk(2,t,c=c,p=1000000001,boot='B')))
    def test_O08(self):
        c=cfg(live=True);o=Reorderer(c);o.push(pk(1,0,c=c,p=0,boot='B'));M=o.M;self.fault('CLOCK_STEP_FORWARD',lambda:o.push(pk(2,2000,c=c,p=1,boot='B')));self.assertEqual(o.M,M)
        o=Reorderer(cfg());o.push(pk(1,0));o.push(pk(2,2000));self.assertEqual(o.M,F(2))
    def test_T01(self):
        c=cfg(live=True);events=[pe(pk(1,100,c=c,p=0,boot='B')),dict(kind='TICK',receive_ns=1000000000,boot='B')];o,out=run_trace(events,c);self.assertEqual(out[0]['flush_reason'],'HOLD_TIMEOUT');self.assertEqual(o.C,F(1,10))
    def test_T02(self):
        c=cfg(live=True);events=[pe(pk(1,100,c=c,p=0,boot='B')),pe(pk(2,100,c=c,p=900000000,boot='B')),dict(kind='TICK',receive_ns=1000000000,boot='B')];_,out=run_trace(events,c);self.assertEqual([r['raw'] for r in out],[1,2])
    def test_T03(self):
        c=cfg(live=True);o=Reorderer(c);o.push(pk(1,0,c=c,p=0,boot='B'));self.assertEqual(o.tick(999999999,'B'),[]);self.assertEqual(len(o.tick(1000000000,'B')),1)
    def test_T04(self):
        c=cfg(live=True)
        for p,boot,code in [(9,'B','CLOCK_REVERSED'),(11,'new','CLOCK_EPOCH_CHANGE')]:
            o=Reorderer(c);o.push(pk(1,0,c=c,p=10,boot='B'));self.fault(code,lambda:o.tick(p,boot))
    def test_T05(self):
        c=cfg(live=True);o=Reorderer(c);o.push(pk(1,100,c=c,p=0,boot='B'));M=o.M;o.tick(1000000000,'B');self.assertEqual(o.M,M);self.assertEqual(o.last_raw,1)
    def test_T06(self):
        o=Reorderer(cfg());p=pk(1,0);o.push(p);self.assertEqual(len(o.finish(1,1)),1);self.assertEqual(o.push(p),[]);self.fault('EPOCH_NOT_RUNNING',lambda:o.push(pk(2,1)))
    def test_T07(self):
        o=Reorderer(cfg());o.push(pk(1,0));self.assertEqual(o.disconnect(),[]);self.assertEqual(o.state,'RUNNING');self.fault('EOF_PROOF_REQUIRED',lambda:o.finish(1,1,'DISCONNECT'))
    def test_T08(self):
        events=[pe(pk(i,t)) for i,t in enumerate([100,96,112],1)]+[end(3)];_,a=run_trace(events);s=Session(self.root/'state.sqlite',cfg())
        for e in events:s.submit(e)
        self.assertEqual(s.outputs(),a);s.close();s=Session(self.root/'state.sqlite',cfg());self.assertEqual(s.outputs(),a);s.close()
        live=cfg(live=True);trace=[pe(pk(1,100,c=live,p=0,boot='B')),pe(pk(2,96,c=live,p=1000000,boot='B')),pe(pk(3,112,c=live,p=2000000,boot='B')),dict(kind='TICK',receive_ns=1002000000,boot='B')]
        expected_engine,expected=run_trace(trace,live);z=Session(self.root/'live.sqlite',live)
        for e in trace:z.submit(e)
        self.assertEqual(z.outputs(),expected);z.close();z=Session(self.root/'live.sqlite',live);self.assertEqual(z.engine.summary(),expected_engine.summary());z.close()
    def test_L01(self):
        labels={1:0,2:1,3:1};_,out=run_trace([pe(pk(i,t)) for i,t in enumerate([100,96,112],1)]+[end(3)]);self.assertEqual([labels[r['raw']] for r in out],[1,0,1])
    def test_L02(self):
        from replay_ordered import encoded
        events=self.feature_trace();_,a=run_trace(events);labels=bytes([0,1,0,1]);one=feature_rows(a);ledger1=[encoded(r,labels) for r in a]
        labels=bytes(1-v for v in labels);_,b=run_trace(events);ledger2=[encoded(r,labels) for r in b]
        self.assertEqual(a,b);self.assertEqual(one,feature_rows(b));self.assertNotEqual([r['label'] for r in ledger1],[r['label'] for r in ledger2])
        for r,z in zip(ledger1,ledger2):self.assertEqual({k:v for k,v in r.items() if k!='label'},{k:v for k,v in z.items() if k!='label'})
        bad=events[0]['packet'].copy();bad['label']=0
        with self.assertRaises(Fault):Packet.parse(bad)
    def test_L03(self):
        for i,data in enumerate([b'\n',b'label\n0\n',b'2\n',b'0,1\n']):
            p=self.root/f'label{i}';p.write_bytes(data)
            with self.assertRaises(Exception):list(strict_labels(p))
        for count in [0,2]:
            o=Reorderer(cfg());o.push(pk(1,0));self.fault('COUNT_MISMATCH',lambda:o.finish(1,count))
    def test_L04(self):
        rows=feature_rows(run_trace(self.feature_trace())[1]);self.assertEqual(len(rows),4);self.assertTrue(any(r['vector'] is None for r in rows));self.assertEqual([r['ordinal'] for r in rows],[1,2,3,4])
    def test_L05(self):
        c=cfg(live=True);o,out=run_trace([pe(pk(1,0,c=c,p=0,boot='B')),dict(kind='TICK',receive_ns=1000000000,boot='B')],c);self.assertTrue(all('label' not in r for r in out))
    def test_L06(self):
        def guarded():
            for i in range(1,50001):yield i
            raise AssertionError('peek beyond prefix')
        self.assertEqual(len(list(take_prefix(guarded()))),50000)
        c=cfg(scope='raw_prefix_50000_engineering');o=Reorderer(c);o.push(pk(1,0,c=c));self.assertEqual(o.finish(1,1,'PREFIX_END')[0]['flush_reason'],'PREFIX_END')
    def test_R01(self):
        o=Reorderer(cfg());p=pk(1,0);o.push(p);self.assertEqual(o.push(p),[]);o.finish(1,1);self.assertEqual(o.push(p),[]);self.assertEqual(o.seq,1)
    def test_R02(self):
        o=Reorderer(cfg());o.push(pk(1,0));self.fault('RECORD_CONFLICT',lambda:o.push(pk(1,1)))
        self.assertEqual(o.summary()['received'],1);self.assertEqual(o.summary()['rejected'],0)
    def test_R03(self):
        a=pk(1,0);b=replace(a,raw=2);_,out=run_trace([pe(a),pe(b),end(2)]);self.assertEqual(len(out),2)
    def test_R04(self):
        o=Reorderer(cfg());self.fault('ORDINAL_GAP',lambda:o.push(pk(2,0)));self.assertIsNone(o.M)
    def test_R05(self):
        c=cfg(live=True);s=Session(self.root/'a.sqlite',c);s.submit(pe(pk(1,100,c=c,p=0,boot='B')));h=s.checkpoint(self.root/'checkpoint.json');s.close()
        z=Session.restore(self.root/'b.sqlite',self.root/'checkpoint.json',h,c);self.assertEqual(z.engine.summary()['pending'],1);z.submit(dict(kind='TICK',receive_ns=1000000000,boot='B'));self.assertEqual(len(z.outputs()),1);z.close()
        with self.assertRaises(Fault):Session.restore(self.root/'bad.sqlite',self.root/'checkpoint.json','0'*64,c)
        d=json.loads((self.root/'checkpoint.json').read_text());d['summary']['pending']=9;(self.root/'tampered.json').write_text(json.dumps(d))
        with self.assertRaises(Fault):Session.restore(self.root/'c.sqlite',self.root/'tampered.json',digest(self.root/'tampered.json'),c)
    def test_R06(self):
        for stage in ['before_WAL','before_outbox','before_commit','after_commit_before_ACK']:
            path=self.root/(stage+'.sqlite');s=Session(path,cfg());event=self.feature_trace()[0]
            with self.assertRaises(Crash):s.submit(event,stage)
            s.close();s=Session(path,cfg());s.submit(event);s.submit(end(1));self.assertEqual(len(s.outputs()),1)
            f=FeatureConsumer(s,SCHEMA,SCHEMA_SHA)
            for featurestage in ['after_feature_process','before_feature_commit','after_feature_commit_before_ACK']:
                if s.db.execute('SELECT COUNT(*) FROM features').fetchone()[0]:break
                with self.assertRaises(Crash):f.consume(featurestage)
            self.assertEqual(len(f.consume()),1);self.assertEqual(len(f.consume()),1);s.close()
    def test_B01(self):
        o=Reorderer(cfg())
        for i in range(1,100001):o.push(pk(i,0,size=1))
        self.assertEqual(len(o.Q),100000);self.fault('BUFFER_LIMIT',lambda:o.push(pk(100001,0,size=1)));self.assertEqual(len(o.Q),100000)
    def test_B02(self):
        o=Reorderer(cfg())
        for i in range(1,5):o.push(pk(i,0,size=16777216))
        self.assertEqual(o.payload,67108864);self.fault('BUFFER_LIMIT',lambda:o.push(pk(5,0,size=1)))
    def test_B03(self):
        for p in [pk(1,0,size=16777217),replace(pk(1,0),origlen=1)]:self.fault('CAPLEN_ERROR',lambda:Reorderer(cfg()).push(p))
    def test_B04(self):
        c=cfg(spool_bytes=1);s=Session(self.root/'spool.sqlite',c);self.fault('SPOOL_LIMIT',lambda:s.submit(pe(pk(1,0,c=c))));self.assertEqual(s.outputs(),[]);s.close();s=Session(self.root/'spool.sqlite',c);self.assertEqual(s.engine.state,'FAULTED');s.close()
        # A fault is a durable boundary: a later smaller event can fit the remaining bytes,
        # but must stay spooled and must not mutate feature order during restart.
        c=cfg(spool_bytes=2000);p=self.root/'boundary.sqlite';s=Session(p,c);s.submit(pe(pk(1,100,c=c)))
        big=pe(pk(2,200,c=c,meta=(('reason','x'*3000),)))
        self.fault('SPOOL_LIMIT',lambda:s.submit(big));r=s.submit(pe(pk(2,200,c=c)));self.assertEqual(r['code'],'SPOOLED_FAULTED')
        before=s.engine.summary();s.close();s=Session(p,c);self.assertEqual(s.outputs(),[]);self.assertEqual(s.engine.summary(),before);s.close()
    def test_B05(self):
        s=Session(self.root/'IO.sqlite',cfg())
        with self.assertRaises(Crash):s.submit(pe(pk(1,0)),'before_WAL')
        self.assertEqual(s.engine.last_raw,0);self.assertEqual(s.db.execute('SELECT COUNT(*) FROM trace').fetchone()[0],0);s.close()
    def test_B06(self):
        a=Reorderer(cfg());self.fault('ORDINAL_GAP',lambda:a.push(pk(2,0)))
        c=cfg(domain=('sensor2','if','clock','capture2'));b=Reorderer(c);b.push(pk(1,0,c=c));self.assertEqual(b.state,'RUNNING')
        engine=Extractor(('new','0'*64,'scope'),SCHEMA,SCHEMA_SHA);meta=self.feature_meta()[0];r=engine.process(Event.make(1,F(0),'0'*64,meta));self.assertTrue(r.warmup)
    def test_F01(self):
        events=self.feature_trace();_,out=run_trace(events);actual=feature_rows(out)
        frames=[packet(ip_length=60),packet(ip_length=100),packet(ethertype=0x0806),packet(protocol=6,truncate=20)]
        inputs=[dict(ordinal=i,time=r['time'],metadata=reference_network(dict(data=frames[r['raw']-1],caplen=len(frames[r['raw']-1]),origlen=len(frames[r['raw']-1])))) for i,r in enumerate(out,1)]
        exact={r['index_0based'] for r in json.loads(SCHEMA.read_text())['features'] if r['comparison']=='exact'}
        self.assertGreater(feature_oracle.compare(actual,feature_oracle.brute(inputs),exact),0)
        times=[0,995,999,1000,1000,9995,10000,10001,59995,60000,60001]
        frame=packet();meta=network_metadata(dict(data=frame,caplen=len(frame),origlen=len(frame)))
        trace=[pe(pk(i,t,size=len(frame),meta=meta.items(),payload=frame)) for i,t in enumerate(times,1)]+[end(len(times))]
        _,ordered=run_trace(trace);actual=feature_rows(ordered)
        refmeta=reference_network(dict(data=frame,caplen=len(frame),origlen=len(frame)))
        refinputs=[dict(ordinal=i,time=r['time'],metadata=refmeta) for i,r in enumerate(ordered,1)]
        self.assertEqual(feature_oracle.compare(actual,feature_oracle.brute(refinputs),exact),43*len(times))
    def test_F02(self):
        events=self.feature_trace();_,out=run_trace(events);s=Session(self.root/'full.sqlite',cfg())
        for e in events[:2]:s.submit(e)
        h=s.checkpoint(self.root/'cp.json');s.close();s=Session.restore(self.root/'resume.sqlite',self.root/'cp.json',h,cfg())
        for e in events[2:]:s.submit(e)
        self.assertEqual(s.outputs(),out);self.assertEqual(feature_rows(out),FeatureConsumer(s,SCHEMA,SCHEMA_SHA).consume());s.close()
    def test_F03(self):
        f=SOFTWARE/'real_pair/attempt_001/pair_check/FAILURE.json';self.assertEqual(json.loads(f.read_text())['code'],'TIME_ERROR')
        self.assertTrue((SOFTWARE/'completion.json').exists());self.assertNotEqual(Path(__file__).parent,SOFTWARE)
    def test_F04(self):
        o,out=run_trace([pe(pk(i,t)) for i,t in enumerate([100,96,112],1)]+[end(3)]);s=o.summary();self.assertEqual(s['received'],s['emitted']+s['pending']+s['rejected'])
        p=self.root/'limit.pcap';b=packet();p.write_bytes(pcap([(0,b,len(b)),(0,b,len(b))]))
        with self.assertRaises(Exception):list(records(p,1))
        o=Reorderer(cfg());o.push(pk(1,0));self.fault('COUNT_MISMATCH',lambda:o.finish(2,2))
    def feature_meta(self):
        frames=[packet(ip_length=60),packet(ip_length=100),packet(ethertype=0x0806),packet(protocol=6,truncate=20)]
        return [network_metadata(dict(data=b,caplen=len(b),origlen=len(b))) for b in frames]
    def feature_trace(self):
        times=[100,96,112,105];frames=[packet(ip_length=60),packet(ip_length=100),packet(ethertype=0x0806),packet(protocol=6,truncate=20)]
        events=[]
        for i,(ms,b,meta) in enumerate(zip(times,frames,self.feature_meta()),1):events.append(pe(pk(i,ms,size=len(b),meta=meta.items(),payload=b)))
        return events+[end(4)]
