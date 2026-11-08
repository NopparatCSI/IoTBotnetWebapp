"""Isolated API and durable-workflow checks, including genuine saved-model inference."""
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

APP=Path(__file__).resolve().parents[1]
TEST_DATA=APP/'.localdata'/('test-console-'+next(tempfile._get_candidate_names()))
os.environ['SENTINEL_CONSOLE_DATA']=str(TEST_DATA)
os.environ['SENTINEL_DATA_DIR']=str(TEST_DATA/'legacy')
os.environ['SENTINEL_CONSOLE_NO_QUEUE']='1'
from fastapi.testclient import TestClient
from backend.app import app
from backend.common import RF_PYTHON
from backend.console.store import db,dump,now,uid,FEATURES,REGISTRY

class ConsoleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(app,headers={'X-Sentinel-Local':'1'})
        cls.client.post('/api/v1/auth/setup',json={'username':'qa_admin','password':'test-only-password'})
        result=cls.client.post('/api/v1/auth/login',json={'username':'qa_admin','password':'test-only-password'})
        assert result.status_code==200,result.text
        cls.admin=result.json()
        for username,role in [('qa_analyst','analyst'),('qa_other','analyst'),('qa_viewer','viewer')]:
            assert cls.client.post('/api/v1/users',json={'username':username,'password':'test-only-password','role':role}).status_code==201
        cls.users={}
        for username in ['qa_analyst','qa_other','qa_viewer']:
            client=TestClient(app,headers={'X-Sentinel-Local':'1'})
            assert client.post('/api/v1/auth/login',json={'username':username,'password':'test-only-password'}).status_code==200
            cls.users[username]=client
    def csv(self,rows=3,value=0,columns=None):
        stream=io.StringIO(newline='');w=csv.writer(stream);w.writerow(columns or FEATURES);w.writerows([[value]*115 for _ in range(rows)])
        return stream.getvalue().encode()
    def dataset(self,client=None,rows=3):
        r=(client or self.client).post('/api/v1/datasets?filename=synthetic.csv&source=synthetic',content=self.csv(rows))
        self.assertEqual(r.status_code,201,r.text);return r.json()
    def job(self,client=None,compare=True,rows=3):
        client=client or self.client;d=self.dataset(client,rows)
        ids=[b['id'] for b in REGISTRY['bundles'] if b['fold']=='inner_00' and (compare or b['family']=='RF36')]
        body=dict(dataset_id=d['id'],mode='comparison' if compare else 'primary',bundle_ids=ids,idempotency_key=uid())
        r=client.post('/api/v1/analyses',json=body);self.assertEqual(r.status_code,201,r.text)
        return r.json(),body
    def finish(self,job):
        for r in job['runs']:
            token=uid()
            with db() as c:
                c.execute("UPDATE runs SET status='running',claim=?,attempt=1 WHERE id=?",(token,r['id']))
                c.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?)',(token,r['id'],1,'running',now(),None,None))
            done=subprocess.run([str(RF_PYTHON),'-B','-m','backend.console.worker',r['id'],token],cwd=APP,capture_output=True,text=True,encoding='utf-8',timeout=150)
            self.assertEqual(done.returncode,0,done.stderr)
    def test_01_auth_and_roles(self):
        guest=TestClient(app)
        self.assertEqual(guest.get('/api/v1/analyses').status_code,401)
        self.assertEqual(self.client.post('/api/v1/auth/setup',json={'username':'again','password':'test-only-password'}).status_code,409)
        viewer=self.users['qa_viewer']
        self.assertEqual(viewer.post('/api/v1/datasets?filename=x.csv',content=self.csv()).status_code,403)
        self.assertEqual(self.users['qa_analyst'].get('/api/v1/audit').status_code,403)
        malformed=self.client.post('/api/v1/auth/login',json={'username':'x','password':'x','extra':1})
        self.assertEqual(malformed.status_code,422)
        self.assertIn('request_id',malformed.json())
        self.assertTrue(all('input' not in e for e in malformed.json()['field_errors']))
    def test_02_validation(self):
        for raw in [self.csv(value='nan'),self.csv(value='inf'),self.csv(value='1e39'),self.csv(rows=0),self.csv(columns=FEATURES[:-1]+['label']),self.csv(columns=FEATURES[:-1]+[FEATURES[0]])]:
            r=self.client.post('/api/v1/datasets?filename=x.csv',content=raw)
            self.assertEqual(r.status_code,422,r.text)
        self.assertEqual(self.client.post('/api/v1/datasets?filename=x.csv',content=self.csv(rows=1001)).status_code,422)
        self.assertEqual(self.client.post('/api/v1/datasets?filename=x.csv',content=b'x'*(8*1024*1024+1)).status_code,413)
        reordered=self.csv(columns=list(reversed(FEATURES)))
        self.assertEqual(self.client.post('/api/v1/datasets?filename=x.csv',content=reordered).status_code,201)
        valid_json=json.dumps(dict(columns=FEATURES,rows=[[0]*115])).encode()
        self.assertEqual(self.client.post('/api/v1/datasets?filename=x.json',content=valid_json).status_code,201)
        duplicate=b'{"columns":[],"columns":[],"rows":[]}'
        self.assertEqual(self.client.post('/api/v1/datasets?filename=x.json',content=duplicate).status_code,422)
    def test_03_idempotency_and_access(self):
        client=self.users['qa_analyst'];job,body=self.job(client)
        repeat=client.post('/api/v1/analyses',json=body)
        self.assertEqual(repeat.json()['id'],job['id'])
        changed={**body,'mode':'primary','bundle_ids':[body['bundle_ids'][0]]}
        self.assertEqual(client.post('/api/v1/analyses',json=changed).status_code,409)
        self.assertEqual(self.users['qa_other'].get('/api/v1/analyses/'+job['id']).status_code,404)
        self.assertEqual(self.users['qa_other'].get('/api/v1/datasets/'+job['dataset_id']).status_code,404)
        with db() as c: c.execute("UPDATE users SET site='other-site' WHERE username='qa_other'")
        self.assertEqual(self.users['qa_other'].get('/api/v1/analyses/'+job['id']).status_code,404)
    def test_04_real_three_model_flow(self):
        job,_=self.job(rows=5);self.finish(job)
        final=self.client.get('/api/v1/analyses/'+job['id']).json()
        self.assertEqual(final['status'],'completed');self.assertEqual(final['complete_models'],3)
        rows=self.client.get('/api/v1/analyses/'+job['id']+'/rows').json()['items']
        self.assertEqual([r['row_index'] for r in rows],list(range(1,6)))
        self.assertTrue(all(r['complete'] for r in rows))
        self.assertEqual(len({p['attack_score'] for r in rows for f,p in r['models'].items() if f=='RF36'}),1)
        self.assertTrue(all(r['source']=='synthetic' for r in rows))
        self.assertTrue(all(r['type_agreement_when_alerting'] is None for r in rows))
        self.assertNotIn('event_time',json.dumps(rows));self.assertNotIn('accuracy',json.dumps(rows).lower())
        rep=self.client.post('/api/v1/reports',json={'analysis_id':job['id']})
        self.assertEqual(rep.status_code,201,rep.text)
        report_id=rep.json()['id']
        output=self.client.get('/api/v1/reports/'+report_id+'/download')
        self.assertEqual(output.status_code,200);self.assertIsNone(output.json()['metrics'])
        self.assertEqual(self.users['qa_analyst'].get('/api/v1/reports/'+report_id+'/download').status_code,404)
        with db() as c: c.execute("UPDATE reports SET expires_at='2000-01-01T00:00:00+00:00' WHERE id=?",(report_id,))
        self.assertEqual(self.client.get('/api/v1/reports/'+report_id+'/download').status_code,410)
        with db() as c:
            before=c.execute('SELECT COUNT(*) FROM predictions').fetchone()[0]
            run=final['runs'][1];c.execute("UPDATE runs SET status='failed',error='injected failure' WHERE id=?",(run['id'],))
        partial=self.client.get('/api/v1/analyses/'+job['id']).json()
        self.assertEqual(partial['status'],'partial');self.assertTrue(partial['primary_available'])
        incomplete=self.client.get('/api/v1/analyses/'+job['id']+'/rows').json()['items']
        self.assertTrue(all(r['models']['RF44'] is None and r['alert_disagreement'] is None for r in incomplete))
        self.assertEqual(self.client.post('/api/v1/runs/'+run['id']+'/retry').status_code,200)
        self.finish(dict(runs=[run]))
        with db() as c: self.assertEqual(c.execute('SELECT COUNT(*) FROM predictions').fetchone()[0],before)
        with db() as c: c.execute("UPDATE runs SET status='failed' WHERE id=?",(final['runs'][0]['id'],))
        failed=self.client.get('/api/v1/analyses/'+job['id']).json()
        self.assertFalse(failed['primary_available']);self.assertEqual(failed['status'],'failed')
    def test_05_cancel_and_revision(self):
        job,_=self.job(compare=False)
        self.assertEqual(self.client.post('/api/v1/analyses/'+job['id']+'/cancel').status_code,200)
        self.assertEqual(self.client.get('/api/v1/analyses/'+job['id']).json()['status'],'cancelled')
        identifier=uid()
        with db() as c: c.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES(?,?,1,'open',?)",(identifier,job['id'],now()))
        body=dict(expected_revision=0,state='closed',disposition=None,assignee=None,note='synthetic workflow test',runbook_checks=['check_source'])
        self.assertEqual(self.client.patch('/api/v1/review-queue/'+identifier,json=body).status_code,422)
        body['disposition']='uncertain'
        saved=self.client.patch('/api/v1/review-queue/'+identifier,json=body)
        self.assertEqual(saved.status_code,200,saved.text);self.assertEqual(saved.json()['revision'],1)
        self.assertEqual(self.client.patch('/api/v1/review-queue/'+identifier,json=body).status_code,409)
        self.assertEqual(len(self.client.get('/api/v1/review-queue/'+identifier).json()['events']),1)
    def test_06_primary_change_immutable(self):
        job,_=self.job(compare=False);old=job['runs'][0]['snapshot']
        b=next(b for b in REGISTRY['bundles'] if b['family']=='RF36' and b['fold']=='inner_02')
        body=dict(bundle_id=b['id'],expected_revision=0,reason='local configuration test')
        self.assertEqual(self.client.put('/api/v1/models/primary',json=body).status_code,200)
        self.assertEqual(self.client.put('/api/v1/models/primary',json=body).status_code,409)
        self.assertEqual(self.client.get('/api/v1/analyses/'+job['id']).json()['runs'][0]['snapshot'],old)

    def test_07_queue_checkpoint_and_fencing(self):
        from backend.console.queue import tick
        with db() as c: c.execute("UPDATE runs SET status='cancelled' WHERE status='queued'")
        job,_=self.job(compare=False,rows=201)
        tick()
        final=self.client.get('/api/v1/analyses/'+job['id']).json()
        self.assertEqual(final['status'],'completed',str(final))
        run=final['runs'][0]
        with db() as c:
            before=[dict(r) for r in c.execute('SELECT * FROM predictions WHERE run_id=? AND row_index<=100 ORDER BY row_index',(run['id'],))]
            c.execute('DELETE FROM predictions WHERE run_id=? AND row_index>100',(run['id'],))
            c.execute("UPDATE runs SET status='failed',completed_rows=100 WHERE id=?",(run['id'],))
        self.assertEqual(self.client.post('/api/v1/runs/'+run['id']+'/retry').status_code,200)
        tick()
        with db() as c:
            self.assertEqual([dict(r) for r in c.execute('SELECT * FROM predictions WHERE run_id=? AND row_index<=100 ORDER BY row_index',(run['id'],))],before)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM predictions WHERE run_id=?',(run['id'],)).fetchone()[0],201)
            self.assertEqual(c.execute('SELECT attempt FROM runs WHERE id=?',(run['id'],)).fetchone()[0],2)
        # An obsolete worker token cannot commit a third attempt or alter completed rows.
        done=subprocess.run([str(RF_PYTHON),'-B','-m','backend.console.worker',run['id'],'obsolete-token'],cwd=APP,capture_output=True,timeout=60)
        self.assertEqual(done.returncode,0)
        self.assertEqual(self.client.get('/api/v1/analyses/'+job['id']).json()['runs'][0]['completed_rows'],201)
        stale=uid()
        with db() as c:
            c.execute("UPDATE runs SET status='running',claim=?,attempt=3,updated_at='2000-01-01T00:00:00+00:00' WHERE id=?",(stale,run['id']))
            c.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?)',(stale,run['id'],3,'running','2000-01-01T00:00:00+00:00',None,None))
        tick()
        with db() as c:
            self.assertEqual(c.execute('SELECT status FROM attempts WHERE id=?',(stale,)).fetchone()[0],'interrupted')
            self.assertEqual(c.execute('SELECT attempt FROM runs WHERE id=?',(run['id'],)).fetchone()[0],4)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM predictions WHERE run_id=?',(run['id'],)).fetchone()[0],201)
    def test_08_corrupt_input_abstains(self):
        job,_=self.job(compare=False)
        (TEST_DATA/'datasets'/(job['dataset_id']+'.json')).write_text('[[0]]','utf-8')
        run=job['runs'][0];token=uid()
        with db() as c:
            c.execute("UPDATE runs SET status='running',claim=?,attempt=1 WHERE id=?",(token,run['id']))
            c.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?)',(token,run['id'],1,'running',now(),None,None))
        done=subprocess.run([str(RF_PYTHON),'-B','-m','backend.console.worker',run['id'],token],cwd=APP,capture_output=True,timeout=60)
        self.assertNotEqual(done.returncode,0)
        final=self.client.get('/api/v1/analyses/'+job['id']).json()
        self.assertEqual(final['status'],'failed');self.assertIsNone(final['alert_rows'])
        rows=self.client.get('/api/v1/analyses/'+job['id']+'/rows').json()['items']
        self.assertTrue(all(r['models']['RF36'] is None for r in rows))
    def test_09_explicit_read_access_and_revocation(self):
        job,_=self.job(compare=False)
        viewer=self.users['qa_viewer']
        viewer_id=viewer.get('/api/v1/auth/me').json()['id']
        self.assertEqual(viewer.get('/api/v1/analyses/'+job['id']).status_code,404)
        self.assertEqual(self.client.post('/api/v1/analyses/'+job['id']+'/readers',json={'user_id':viewer_id}).status_code,200)
        self.assertEqual(viewer.get('/api/v1/analyses/'+job['id']).status_code,200)
        self.assertIn(job['id'],[j['id'] for j in viewer.get('/api/v1/analyses').json()['items']])
        self.assertEqual(viewer.post('/api/v1/analyses/'+job['id']+'/cancel').status_code,403)
        analyst=self.users['qa_analyst'];analyst_id=analyst.get('/api/v1/auth/me').json()['id']
        self.client.post('/api/v1/analyses/'+job['id']+'/readers',json={'user_id':analyst_id})
        self.assertEqual(analyst.get('/api/v1/analyses/'+job['id']).status_code,200)
        self.assertEqual(analyst.post('/api/v1/analyses/'+job['id']+'/cancel').status_code,403)
        self.assertEqual(self.client.delete('/api/v1/analyses/'+job['id']+'/readers/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get('/api/v1/analyses/'+job['id']).status_code,404)
    def test_10_origin_and_failure_envelope(self):
        request=TestClient(app)
        blocked=request.post('/api/v1/auth/login',json={'username':'qa_admin','password':'test-only-password'})
        self.assertEqual(blocked.status_code,403);self.assertEqual(blocked.json()['code'],'LOCAL_HEADER_REQUIRED')
        origin=self.client.post('/api/v1/auth/login',headers={'Origin':'https://other.example'},json={'username':'qa_admin','password':'test-only-password'})
        self.assertEqual(origin.status_code,403);self.assertEqual(origin.json()['code'],'ORIGIN_FORBIDDEN')

if __name__=='__main__': unittest.main(verbosity=2)
