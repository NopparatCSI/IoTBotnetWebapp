import hashlib,json,math,os,random,sqlite3,tracemalloc,unittest
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from common_contract import Fault,canonical,sha,SCHEMA,read
from common_ipv4 import parse
from common42 import Engine,Event
from common42_reference import parse_reference,BruteOracle,reference_event
from synthetic_pipeline import SyntheticLedger,Crash
from fixture_common import EPOCH,frame,record,event

class CommonTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ['PAIR_RECEIVER_TEST_WORK'])/('common_'+self._testMethodName);self.root.mkdir(parents=True,exist_ok=False)
    def pair(self,r):
        a=parse(r);b=parse_reference(r);self.assertEqual(a,b);return a
    def vectors(self,records,**kwargs):
        engine=Engine(EPOCH,**kwargs);oracle=BruteOracle(EPOCH);results=[]
        for seq,r in enumerate(records,1):
            self.pair(r);a=engine.process(event(r,seq));b=oracle.process(reference_event(r,seq,r['ordinal'],EPOCH));observed=a.serial()
            self.assertEqual({k:v for k,v in observed.items() if k!='vector'},{k:v for k,v in b.items() if k!='vector'})
            if observed['vector'] is None:self.assertIsNone(b['vector'])
            else:
                self.assertEqual(len(observed['vector']),42)
                for i,(x,y) in enumerate(zip(observed['vector'],b['vector'])):
                    self.assertTrue(math.isfinite(x));self.assertLessEqual(abs(x-y),1e-10+1e-12*abs(y),f'seq{seq} col{i}')
            results.append(a)
        return engine,results
    def deny(self,code,fn):
        with self.assertRaisesRegex(Fault,code):fn()
    def test_H01_common_TCP_UDP(self):
        for proto in [6,17]:
            m=self.pair(record(proto=proto));self.assertEqual(m['parse_status'],'eligible_common_ipv4');self.assertEqual(m['is_udp'],int(proto==17));self.assertEqual(m['ip_total_bytes'],60)
        r=dict(record(),interface=1,linktype=1);self.deny('INPUT_DOMAIN_ERROR',lambda:parse(r))
        with self.assertRaisesRegex(ValueError,'INPUT_DOMAIN_ERROR'):parse_reference(r)
    def test_H02_first_fragment(self):
        m=self.pair(record(mf=1,total=60));self.assertEqual((m['is_fragment'],m['more_fragments'],m['fragment_offset_bytes']),(1,1,0))
        _,out=self.vectors([record(mf=1)]);self.assertEqual(out[0].vector[:6],(60.,20.,1.,1.,1.,0.))
    def test_H03_noninitial_and_final(self):
        rs=[record(1,0,offset=8,mf=1),record(2,1,offset=48,mf=0,total=31)]
        for r in rs:self.assertEqual(self.pair(r)['parse_status'],'eligible_common_ipv4')
        self.vectors(rs)
    def test_H04_options_and_truncation(self):
        r=record(header=24,total=64,cap=38,origlen=78);m=self.pair(r)
        self.assertEqual(m['ip_header_bytes'],24);self.assertTrue(m['payload_truncated']);self.vectors([r])
        self.assertEqual(self.pair(record(header=24,total=64,cap=34,origlen=78))['parse_status'],'invalid')
    def test_H05_invalid_common_lengths(self):
        cases=[record(data=b'x'*13),record(data=frame()[:14]),record(total=10),record(cap=34,total=100,origlen=80)]
        b=bytearray(frame());b[14]=0x65;cases.append(record(data=bytes(b)))
        b=bytearray(frame());b[14]=0x44;cases.append(record(data=bytes(b)))
        r=record();r['caplen']+=1;cases.append(r)
        for r in cases:self.assertEqual(self.pair(r)['parse_status'],'invalid')
    def test_H06_fragment_shape_and_boundaries(self):
        for kw in [dict(mf=1,total=61),dict(offset=8,total=20),dict(offset=65512,total=28),dict(offset=65528,total=20)]:
            self.assertEqual(self.pair(record(**kw))['reason'],'fragment_shape')
        self.assertEqual(self.pair(record(offset=65504,total=31))['parse_status'],'eligible_common_ipv4')
        self.vectors([record(offset=65504,total=31)])
    def test_H07_reserved_and_DF(self):
        for kw in [dict(reserved=1),dict(df=1,mf=1),dict(df=1,offset=8)]:self.assertEqual(self.pair(record(**kw))['reason'],'fragment_flags')
        self.assertEqual(self.pair(record(df=1))['parse_status'],'eligible_common_ipv4')
    def test_H08_unsupported(self):
        for kw in [dict(ethertype=0x806),dict(ethertype=0x86dd),dict(proto=1)]:
            r=record(**kw);self.assertEqual(self.pair(r)['parse_status'],'unsupported');_,out=self.vectors([r]);self.assertIsNone(out[0].vector);self.assertEqual(out[0].ml_availability,'UNAVAILABLE_INPUT')
    def test_H09_no_transport_inference(self):
        a=record(offset=8,body=b'A'*40);b=record(offset=8,body=b'B'*40)
        ea,oa=self.vectors([a]);eb,ob=self.vectors([b]);self.assertEqual(oa[0].vector,ob[0].vector)
        meta=self.pair(a);self.assertFalse({'src_port','dst_port','tcp_syn','tcp_ack','tcp_fin','tcp_rst','L4_header_bytes','l4_payload_bytes'}&set(meta));self.assertIs(meta['transport_validated'],False)
        m=self.pair(a);m['tcp_syn']=0
        self.deny('EVENT_SCHEMA_ERROR',lambda:Event.make(1,1,0,'0'*64,EPOCH,m))
    def test_H10_protocol_and_fragment_independence(self):
        rs=[record(1,0,mf=1,ident=8),record(2,1,offset=8,proto=6,ident=99),record(3,2,offset=8,ident=999)]
        _,out=self.vectors(rs);self.assertTrue(all(x.vector is not None for x in out));self.assertEqual(out[1].vector[23],1.)
    def test_H11_raw_identity_label_ledger(self):
        pipe=SyntheticLedger(self.root/'ledger.sqlite',EPOCH)
        rs=[record(10,0),record(20,1,ethertype=0x806),record(30,2,data=b'x')]
        for seq,(r,label) in enumerate(zip(rs,[1,0,1]),1):pipe.submit(event(r,seq),label=label)
        rows=pipe.rows();self.assertEqual([x['raw'] for x in rows],[10,20,30]);self.assertEqual([x['label'] for x in rows],[1,0,1]);self.assertIsNone(rows[1]['result']['vector']);self.assertIsNone(rows[2]['result']['vector']);pipe.close()
    def test_H12_header_eligibility_not_transport_validity(self):
        r=record(total=20,proto=6);m=self.pair(r)
        self.assertEqual(m['parse_status'],'eligible_common_ipv4');self.assertFalse(m['transport_validated']);self.assertFalse(m['checksum_validated']);self.vectors([r])
        r['label']=1
        self.deny('INPUT_SCHEMA_ERROR',lambda:parse(r))
        with self.assertRaisesRegex(ValueError,'INPUT_SCHEMA_ERROR'):parse_reference(r)
    def test_W01_window_boundaries(self):
        _,out=self.vectors([record(i+1,F(t)) for i,t in enumerate([0,1,10,60])])
        self.assertEqual(out[1].vector[6],1.);self.assertEqual(out[2].vector[18],2.);self.assertEqual(out[3].vector[30],3.)
    def test_W02_stable_ties_processed_only(self):
        _,out=self.vectors([record(i,0) for i in range(1,4)])
        self.assertEqual([x.vector[6] for x in out],[1.,2.,3.]);self.assertTrue(all(x.vector[10]==0 for x in out))
    def test_W03_hand_context_counts(self):
        rs=[record(1,0,src=1,dst=2),record(2,F(1,10),src=2,dst=1),record(3,F(2,10),src=1,dst=3),record(4,F(3,10),src=1,dst=2,proto=6)]
        _,out=self.vectors(rs);self.assertEqual(out[1].vector[6],1.);self.assertEqual(out[1].vector[11],2.);self.assertEqual(out[3].vector[6],3.);self.assertEqual(out[3].vector[11],1.);self.assertEqual(out[3].vector[16],2.)
    def test_W04_exact_population_variance(self):
        rs=[record(1,0,total=65535,cap=34,origlen=65549),record(2,F(1,2),total=65534,cap=34,origlen=65548)]
        _,out=self.vectors(rs);self.assertEqual(out[1].vector[8],65534.5);self.assertEqual(out[1].vector[9],.5);self.assertEqual(out[1].vector[14],.5)
    def test_W05_unique_and_fragment_fraction(self):
        _,out=self.vectors([record(1,0,dst=2),record(2,F(1,10),dst=3,offset=8)])
        self.assertEqual(out[1].vector[16],2.);self.assertEqual(out[1].vector[17],.5)
    def test_W06_gap_singleton_tie_expiry(self):
        _,out=self.vectors([record(1,0),record(2,0),record(3,2),record(4,70)])
        self.assertEqual(out[1].vector[10],0.);self.assertEqual(out[2].vector[10],0.);self.assertEqual(out[2].vector[22],2.);self.assertTrue(all(out[-1].vector[k]==0 for k in [10,15,22,27,34,39]))
    def test_W07_fragmented_sequence_oracle(self):
        rs=[record(i,F(i,20),src=i%3,dst=(i+1)%5,proto=6 if i%2 else 17,offset=8 if i%3 else 0,mf=int(i%5==0),total=60+8*(i%3)) for i in range(1,101)]
        self.vectors(rs)
    def test_W08_protocol_source_epoch_isolation(self):
        rs=[record(1,0,src=1,dst=2),record(2,F(1,10),src=1,dst=2,proto=6)]
        engine,out=self.vectors(rs);self.assertEqual(out[1].vector[6],2.);self.assertEqual(out[1].vector[11],1.)
        newepoch=(*EPOCH[:3],'capture_epoch1',EPOCH[4]);other=Engine(newepoch);self.assertEqual(other.process(event(record(),epoch=newepoch)).vector[6],1.)
        before=canonical(engine.snapshot());self.deny('EPOCH_ERROR',lambda:engine.process(event(record(3,1),epoch=newepoch)));self.assertEqual(before,canonical(engine.snapshot()))
    def test_W09_no_labels_or_future_dependence(self):
        rs=[record(1,0),record(2,0,offset=8),record(3,1)]
        _,prefix=self.vectors(rs[:2]);_,full=self.vectors(rs);self.assertEqual([r.serial() for r in prefix],[r.serial() for r in full[:2]])
        a=SyntheticLedger(self.root/'a.sqlite',EPOCH);b=SyntheticLedger(self.root/'b.sqlite',EPOCH)
        for r in rs:
            x=a.submit(event(r),label=r['ordinal']%2);y=b.submit(event(r),label=1-r['ordinal']%2);self.assertEqual(x,y)
        self.assertNotEqual([r['label'] for r in a.rows()],[r['label'] for r in b.rows()])
        for row in a.db.execute('SELECT event FROM records'):self.assertNotIn('label',json.loads(row[0]))
        m=parse(rs[0]);m['label']=1;self.deny('EVENT_SCHEMA_ERROR',lambda:Event.make(1,1,0,'0'*64,EPOCH,m));a.close();b.close()
    def test_W10_preregistered_random_oracle(self):
        rng=random.Random(20261103);stamp=F(0);rs=[]
        for i in range(1,401):
            stamp+=F(rng.choice([0,1,10,999,10000]),1000)
            rs.append(record(i,stamp,src=rng.randrange(5),dst=rng.randrange(7),proto=rng.choice([6,17]),offset=rng.choice([0,8,16]),mf=rng.randrange(2),total=rng.choice([60,68,76,84])))
        self.vectors(rs)
    def test_R01_orderer_bridge(self):
        from reorderer import Reorderer,Config,Packet
        policy=Path(__file__).resolve().parent.parents[1]/'deliverables/packet_clock_policy_2026-11-03_v1/CLOCK_POLICY.json'
        cfg=replace(Config(),domain=EPOCH[:4],capture=EPOCH[4],schema_sha=sha(SCHEMA),policy_sha=sha(policy))
        orderer=Reorderer(cfg);rs=[record(1,0),record(2,F(2,100),offset=8),record(3,F(15,1000),mf=1)]
        output=[]
        for r in rs:
            p=Packet(r['ordinal'],r['time'],hashlib.sha256(r['data']).hexdigest(),r['caplen'],r['origlen'],r['offset'],None,None,tuple(sorted(parse(r).items())),cfg.domain,cfg.capture)
            output.extend(orderer.push(p))
        output.extend(orderer.finish(3,3,'EOF'));self.assertEqual([r['raw'] for r in output],[1,3,2])
        engine=Engine(EPOCH);oracle=BruteOracle(EPOCH);by_raw={r['ordinal']:r for r in rs}
        for row in output:
            e=Event.make(row['emission_seq'],row['raw'],row['time'],row['packet_sha'],EPOCH,dict(row['metadata']))
            self.assertEqual(engine.process(e).serial(),oracle.process(reference_event(by_raw[row['raw']],row['emission_seq'],row['raw'],EPOCH)))
    def test_R02_checkpoint_restore_exact(self):
        rs=[record(i,F(i*15),offset=8 if i%2 else 0) for i in range(1,7)];original,_=self.vectors(rs)
        engine=Engine(EPOCH)
        for r in rs[:3]:engine.process(event(r))
        path=self.root/'checkpoint.json';h=engine.checkpoint(path);restored=Engine.restore(path,h,epoch=EPOCH)
        for r in rs[3:]:restored.process(event(r))
        self.assertEqual(canonical(original.snapshot()),canonical(restored.snapshot()))
        tampered=read(path);tampered['snapshot']['seen'][0]['result']['vector'][0]+=1;p=self.root/'tampered.json';p.write_text(json.dumps(tampered))
        self.deny('CHECKPOINT_STATE_ERROR',lambda:Engine.restore(p,sha(p),epoch=EPOCH))
        self.deny('ROLE_DENIED',lambda:Engine.restore(self.root/'absent','0'*64,epoch=EPOCH,role='FIT'))
    def test_R03_retry_conflict(self):
        engine=Engine(EPOCH);e=event(record());r=engine.process(e);before=canonical(engine.snapshot());self.assertEqual(engine.process(e),r);self.assertEqual(before,canonical(engine.snapshot()))
        self.deny('RECORD_CONFLICT',lambda:engine.process(replace(e,packet_sha256='f'*64)));self.assertEqual(before,canonical(engine.snapshot()))
        pipe=SyntheticLedger(self.root/'retry.sqlite',EPOCH);a=pipe.submit(e,label=1);self.assertEqual(a,pipe.submit(e,label=1));self.assertEqual(len(pipe.rows()),1);self.deny('LABEL_CONFLICT',lambda:pipe.submit(e,label=0));pipe.close()
    def test_R04_equal_bytes_distinct_raw(self):
        _,out=self.vectors([record(1,0),record(2,0)]);self.assertEqual(out[1].vector[6],2.)
    def test_R05_faults_before_history_mutation(self):
        engine=Engine(EPOCH);engine.process(event(record(1,1)));before=canonical(engine.snapshot())
        self.deny('TIME_ERROR',lambda:engine.process(event(record(2,F(1,2)))))
        self.deny('ORDINAL_GAP',lambda:engine.process(event(record(3,2))))
        self.assertEqual(before,canonical(engine.snapshot()))
        pipe=SyntheticLedger(self.root/'late.sqlite',EPOCH);pipe.submit(event(record(1,1)),label=0);r=pipe.submit(event(record(2,0)),label=1)
        self.assertEqual((r['ml_availability'],r['reason']),('UNAVAILABLE_FAULT','TIME_ERROR'));self.assertIsNone(r['vector']);pipe.close()
        self.deny('EVENT_SCHEMA_ERROR',lambda:Event.make(1,1,.1,'0'*64,EPOCH,parse(record())))
        good=event(record(2,2));forged=replace(good,timestamp=2.0)
        self.deny('EVENT_SCHEMA_ERROR',lambda:engine.process(forged));self.assertEqual(before,canonical(engine.snapshot()))
        p=SyntheticLedger(self.root/'forged.sqlite',EPOCH)
        self.deny('EVENT_SCHEMA_ERROR',lambda:p.submit(replace(event(record()),timestamp=0.0),label=1));self.assertEqual(p.rows(),[]);p.close()
    def test_R06_warmup_and_reset(self):
        rs=[record(1,0,data=b'x'),record(2,10),record(3,F(69999,1000)),record(4,70)]
        engine,out=self.vectors(rs);self.assertEqual(engine.first_time,F(10));self.assertEqual(out[2].ml_availability,'UNAVAILABLE_WARMUP');self.assertEqual(out[3].ml_availability,'NO_MODEL_CONNECTED')
        newepoch=(*EPOCH[:3],'reset',EPOCH[4]);reset=Engine(newepoch);self.assertEqual(reset.process(event(record(1,1),epoch=newepoch)).ml_availability,'UNAVAILABLE_WARMUP')
    def test_B01_limits_preflight(self):
        cases=[(dict(max_events=1),[record(1,0),record(2,1)]),(dict(max_keys=2),[record(1,0,src=1,dst=2),record(2,1,src=3,dst=4)]),
               (dict(max_cache=1),[record(1,0),record(2,100)])]
        for config,rs in cases:
            engine=Engine(EPOCH,**config);first=engine.process(event(rs[0]));before=engine.snapshot();self.deny('RESOURCE_LIMIT',lambda:engine.process(event(rs[1])));after=engine.snapshot()
            for key in ['stopped','fault_reason']:before.pop(key);after.pop(key)
            self.assertEqual(canonical(before),canonical(after));self.assertEqual(engine.process(event(rs[0])),first)
        engine=Engine(EPOCH,integer_limit=1000);self.deny('NUMERIC_LIMIT',lambda:engine.process(event(record())));self.assertFalse(engine.sources)
        expiry=Engine(EPOCH,max_events=1,max_keys=2);expiry.process(event(record(1,0)));expiry.process(event(record(2,100,src=3,dst=4)));self.assertEqual(len(expiry.active),1)
    def test_B02_expiry_resources(self):
        engine=Engine(EPOCH);tracemalloc.start()
        for i in range(1,2001):last=engine.process(event(record(i,i)))
        _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        self.assertEqual(len(engine.active),60);self.assertEqual(len(engine.sources)+len(engine.conversations),2);self.assertEqual(last.vector[30],60.)
        self.assertLess(peak,33554432)
        (self.root/'RESOURCE.json').write_text(json.dumps(dict(records=2000,active_events_after_expiry=60,peak_traced_python_bytes=peak,bound=33554432,retry_cache_records=len(engine.seen),retry_cache_limit=50000,not_online_RSS_or_SLA=True)))
    def test_B03_transactional_unscored_and_crashes(self):
        e=event(record())
        for stage in ['after_process_before_commit','after_commit_before_ack']:
            p=self.root/(stage+'.sqlite');pipe=SyntheticLedger(p,EPOCH)
            with self.assertRaises(Crash):pipe.submit(e,label=1,crash=stage)
            pipe.close();pipe=SyntheticLedger(p,EPOCH);self.assertEqual(len(pipe.rows()),int(stage=='after_commit_before_ack'))
            pipe.submit(e,label=1);self.assertEqual(len(pipe.rows()),1);self.assertEqual(pipe.engine.last_seq,1);pipe.close()
        p=self.root/'fault.sqlite';pipe=SyntheticLedger(p,EPOCH,max_events=1);pipe.submit(e,label=0)
        second=pipe.submit(event(record(2,1)),label=1);self.assertIsNone(second['vector']);self.assertEqual(second['reason'],'RESOURCE_LIMIT')
        third=pipe.submit(event(record(3,100)),label=1);self.assertEqual(third['reason'],'EPOCH_FAULTED');pipe.close()
        pipe=SyntheticLedger(p,EPOCH,max_events=1);self.assertEqual([r['label'] for r in pipe.rows()],[0,1,1]);self.assertIsNone(pipe.rows()[2]['result']['vector']);self.assertEqual(pipe.engine.last_seq,1);pipe.close()
    def test_B04_old_artifacts_and_schema_isolation(self):
        here=Path(__file__).resolve().parent
        for name,h in read(here/'INHERITED_SOURCE_BINDINGS.json').items():self.assertEqual(sha(here/name),h)
        old_schema=here.parents[1]/'deliverables/packet_feature_pair_protocol_2026-11-02_v1/FEATURE_SCHEMA.json'
        self.deny('SCHEMA_BINDING_ERROR',lambda:Engine(EPOCH,schema_path=old_schema,schema_sha256=sha(old_schema)))
        for role in ['FIT','DEV','CAL','CONFIRM','ENGINEERING_ONLY']:self.deny('ROLE_DENIED',lambda role=role:Engine(EPOCH,role=role))
        source=(here/'common42_reference.py').read_text('utf-8');self.assertNotIn('from common42 import',source);self.assertNotIn('from common_ipv4 import',source)
