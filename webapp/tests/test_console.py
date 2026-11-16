"""Isolated API and durable-workflow checks, including genuine saved-model inference."""
import csv
import io
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

APP=Path(__file__).resolve().parents[1]
TEST_DATA=APP/'.localdata'/('test-console-'+next(tempfile._get_candidate_names()))
os.environ['SENTINEL_CONSOLE_DATA']=str(TEST_DATA)
os.environ['SENTINEL_DATA_DIR']=str(TEST_DATA/'legacy')
os.environ['SENTINEL_CONSOLE_NO_QUEUE']='1'
os.environ['SENTINEL_BOOTSTRAP_TOKEN']='test-only-bootstrap-token-not-for-production'
from fastapi.testclient import TestClient
from backend.app import app
from backend.common import RF_PYTHON
from backend.console.store import db,dump,now,uid,FEATURES,REGISTRY
from backend.console import notifications
from backend.console.phase1_schema import migrate
from backend.console import report_exports

class ConsoleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(app,headers={'X-Sentinel-Local':'1'})
        cls.setup_headers={'X-Sentinel-Bootstrap':os.environ['SENTINEL_BOOTSTRAP_TOKEN']}
        response=cls.client.post('/api/v1/auth/setup',headers=cls.setup_headers,json={'username':'qa_admin','password':'test-only-password'})
        assert response.status_code==200,response.text
        result=cls.client.post('/api/v1/auth/login',json={'username':'qa_admin','password':'test-only-password'})
        assert result.status_code==200,result.text
        cls.admin=result.json()
        fold=next(b['id'] for b in REGISTRY['bundles'] if b['family']=='RF36' and b['fold']=='inner_00')
        assert cls.client.put('/api/v1/models/primary',json={'bundle_id':fold,'expected_revision':0,'reason':'test profile'}).status_code==200
        for username,role in [('qa_analyst','analyst'),('qa_other','analyst'),('qa_viewer','viewer'),('qa_ml','ml_maintainer')]:
            assert cls.client.post('/api/v1/users',json={'username':username,'password':'test-only-password','role':role}).status_code==201
        cls.users={}
        for username in ['qa_analyst','qa_other','qa_viewer','qa_ml']:
            client=TestClient(app,headers={'X-Sentinel-Local':'1'})
            assert client.post('/api/v1/auth/login',json={'username':username,'password':'test-only-password'}).status_code==200
            assert client.post('/api/v1/auth/password',json={'current_password':'test-only-password','new_password':'test-personal-password'}).status_code==200
            assert client.post('/api/v1/auth/login',json={'username':username,'password':'test-personal-password'}).status_code==200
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
        body=dict(dataset_id=d['id'],mode='comparison' if compare else 'primary',bundle_ids=ids if compare else [],idempotency_key=uid())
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
        self.assertEqual(self.client.post('/api/v1/auth/setup',json={'username':'again','password':'test-only-password'}).status_code,404)
        self.assertEqual(self.client.post('/api/v1/auth/setup',headers=self.setup_headers,json={'username':'again','password':'test-only-password'}).status_code,409)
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
        client=self.users['qa_analyst'];job,body=self.job(client,compare=False)
        repeat=client.post('/api/v1/analyses',json=body)
        self.assertEqual(repeat.json()['id'],job['id'])
        changed={**body,'bundle_ids':[job['primary_bundle']]}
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
        current=self.client.get('/api/v1/models').json()['primary']
        body=dict(bundle_id=b['id'],expected_revision=current['revision'],reason='local configuration test')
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

    def test_11_guest_and_legacy_boundaries(self):
        guest=TestClient(app,headers={'X-Sentinel-Local':'1'})
        for path in ('models','health','evaluations/historical','users','reports','comparison-options','examples/template.csv'):
            with self.subTest(path=path):
                self.assertEqual(guest.get('/api/v1/'+path).status_code,401)
        for method,path in [('GET','/api/jobs'),('GET','/api/jobs/demo/export'),('POST','/api/files'),('DELETE','/api/jobs/demo')]:
            self.assertEqual(guest.request(method,path).status_code,410)
            self.assertEqual(self.client.request(method,path).status_code,410)
        for path in ('/docs','/redoc','/openapi.json'):
            self.assertEqual(guest.get(path).status_code,404)
        self.assertEqual(guest.get('/').status_code,200)
        self.assertEqual(guest.get('/login').status_code,200)
        result=guest.get('/app/ml/models',follow_redirects=False)
        self.assertEqual(result.status_code,303)
        self.assertTrue(result.headers['location'].startswith('/login?next='))
        self.assertEqual(self.client.get('/app/ml/models',follow_redirects=False).status_code,200)

    def test_12_export_grant_and_revocation(self):
        job,_=self.job(compare=False)
        identifier=job['id']
        self.assertEqual(self.client.post(f'/api/v1/analyses/{identifier}/cancel').status_code,200)
        viewer=self.users['qa_viewer']
        viewer_id=viewer.get('/api/v1/auth/me').json()['id']
        prefix=f'/api/v1/analyses/{identifier}'
        self.assertEqual(self.client.post(prefix+'/readers',json={'user_id':viewer_id}).status_code,200)
        self.assertEqual(viewer.get(prefix).status_code,200)
        self.assertEqual(viewer.post('/api/v1/reports',json={'analysis_id':identifier}).status_code,403)
        grant=dict(user_id=viewer_id,reason='isolated export test',days=1)
        self.assertEqual(self.client.put(prefix+'/exporters',json=grant).status_code,200)
        report=viewer.post('/api/v1/reports',json={'analysis_id':identifier})
        self.assertEqual(report.status_code,201,report.text)
        download='/api/v1/reports/'+report.json()['id']+'/download'
        self.assertEqual(viewer.get(download).status_code,200)
        self.assertEqual(self.client.delete(prefix+'/exporters/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get(prefix).status_code,200)
        self.assertEqual(viewer.get(download).status_code,403)
        self.assertEqual(viewer.get('/api/v1/reports').json()['items'],[])
        self.assertEqual(self.client.delete(prefix+'/readers/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get(download).status_code,404)

    def test_13_account_lifecycle_and_session_expiry(self):
        own=self.admin['id']
        self.assertEqual(self.client.patch('/api/v1/users/'+own,json={'expected_revision':0,'role':'viewer','disabled':False}).status_code,409)
        analyst=self.users['qa_analyst']
        target=analyst.get('/api/v1/auth/me').json()['id']
        path='/api/v1/users/'+target
        listed=next(r for r in self.client.get('/api/v1/users').json()['items'] if r['id']==target)
        self.assertEqual(analyst.get('/api/v1/users').status_code,403)
        change={'expected_revision':listed['revision'],'role':'viewer','disabled':True}
        self.assertEqual(self.client.patch(path,json=change).status_code,200)
        self.assertEqual(analyst.get('/api/v1/auth/me').status_code,401)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={'username':'qa_analyst','password':'test-personal-password'}).status_code,401)
        self.assertEqual(self.client.patch(path,json={**change,'expected_revision':listed['revision']+1,'disabled':False}).status_code,200)
        self.assertEqual(self.client.post(path+'/reset-password',json={'temporary_password':'new-test-temporary'}).status_code,200)
        self.assertTrue(analyst.post('/api/v1/auth/login',json={'username':'qa_analyst','password':'new-test-temporary'}).json()['must_change_password'])
        self.assertEqual(analyst.get('/api/v1/analyses').json()['code'],'PASSWORD_CHANGE_REQUIRED')
        self.assertEqual(analyst.post('/api/v1/auth/password',json={'current_password':'new-test-temporary','new_password':'new-test-permanent'}).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={'username':'qa_analyst','password':'new-test-permanent'}).json()['role'],'viewer')
        with db() as c:
            c.execute('UPDATE sessions SET last_seen=0 WHERE user_id=?',(target,))
        self.assertEqual(analyst.get('/api/v1/auth/me').status_code,401)

    def test_14_ml_and_site_scope(self):
        ml=self.users['qa_ml']
        self.assertEqual(ml.get('/api/v1/models').status_code,200)
        self.assertEqual(ml.get('/api/v1/health').status_code,403)
        self.assertEqual(ml.get('/api/v1/users').status_code,403)
        self.assertEqual(ml.put('/api/v1/models/primary',json={'bundle_id':'invalid','expected_revision':0,'reason':'test only'}).status_code,403)
        self.assertEqual(ml.post('/api/v1/datasets?filename=x.csv',content=self.csv()).status_code,403)
        data=ml.post('/api/v1/datasets?filename=x.csv&purpose=comparison',content=self.csv())
        self.assertEqual(data.status_code,201,data.text)
        ids=[b['id'] for b in REGISTRY['bundles'] if b['fold']=='inner_00']
        created=ml.post('/api/v1/analyses',json={'dataset_id':data.json()['id'],'mode':'comparison','bundle_ids':ids,'idempotency_key':uid()})
        self.assertEqual(created.status_code,201,created.text)
        outsider=self.users['qa_other']
        self.assertEqual(outsider.get('/api/v1/analyses/'+created.json()['id']).status_code,404)
        self.assertEqual(outsider.get('/api/v1/analysis-profile').json()['configured'],False)

    def test_15_comparison_dataset_grant(self):
        ml=self.users['qa_ml']
        dataset=self.dataset()['id']
        target=ml.get('/api/v1/auth/me').json()['id']
        ids=[b['id'] for b in REGISTRY['bundles'] if b['fold']=='inner_00']
        body={'dataset_id':dataset,'mode':'comparison','bundle_ids':ids,'idempotency_key':uid()}
        self.assertEqual(ml.post('/api/v1/analyses',json=body).status_code,404)
        path=f'/api/v1/datasets/{dataset}/comparators'
        self.assertEqual(self.client.put(path,json={'user_id':target,'reason':'isolated dataset test','days':1}).status_code,200)
        self.assertIn(dataset,[row['id'] for row in ml.get('/api/v1/comparison-datasets').json()['items']])
        self.assertEqual(ml.post('/api/v1/analyses',json=body).status_code,201)
        self.assertEqual(self.client.delete(path+'/'+target).status_code,200)
        self.assertEqual(ml.post('/api/v1/analyses',json={**body,'idempotency_key':uid()}).status_code,404)

    def test_16_assignee_scope_and_capability(self):
        # Use independent accounts because test 13 intentionally downgraded qa_analyst.
        analyst=TestClient(app,headers={'X-Sentinel-Local':'1'})
        account=self.client.post('/api/v1/users',json={'username':'qa_assignee','password':'qa-temp-assignee','role':'analyst'}).json()['id']
        analyst.post('/api/v1/auth/login',json={'username':'qa_assignee','password':'qa-temp-assignee'})
        self.assertEqual(analyst.post('/api/v1/auth/password',json={'current_password':'qa-temp-assignee','new_password':'qa-new-assignee'}).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={'username':'qa_assignee','password':'qa-new-assignee'}).status_code,200)
        job,_=self.job(compare=False)
        assigned,sibling=uid(),uid()
        with db() as c:
            c.execute("INSERT INTO tasks(id,analysis_id,row_index,state,assignee,updated_at) VALUES(?,?,1,'open',?,?)",(assigned,job['id'],account,now()))
            c.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES(?,?,2,'open',?)",(sibling,job['id'],now()))
        self.assertEqual(analyst.get('/api/v1/review-queue/'+assigned).status_code,200)
        self.assertEqual(analyst.get('/api/v1/review-queue/'+sibling).status_code,404)
        self.assertEqual(analyst.get('/api/v1/review-assignees').status_code,403)
        body={'expected_revision':0,'state':'in_progress','note':'isolated review note','assignee':None}
        self.assertEqual(analyst.patch('/api/v1/review-queue/'+assigned,json=body).status_code,403)
        self.assertEqual(analyst.patch('/api/v1/review-queue/'+assigned,json={**body,'assignee':account}).status_code,200)
        self.assertEqual(self.client.patch('/api/v1/users/'+account,json={
            'expected_revision':1,'role':'analyst','disabled':False,'permissions':['review.assign'],
        }).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={'username':'qa_assignee','password':'qa-new-assignee'}).status_code,200)
        transferred=analyst.patch('/api/v1/review-queue/'+assigned,json={
            **body,'expected_revision':1,'assignee':self.admin['id'],
        })
        self.assertEqual(transferred.status_code,200,transferred.text)
        self.assertEqual(transferred.json(),{'id':assigned,'revision':2,'access_lost':True})
        self.assertEqual(analyst.get('/api/v1/review-queue/'+assigned).status_code,404)
        self.assertEqual(self.client.get('/api/v1/review-queue/'+assigned).json()['assignee'],self.admin['id'])

    def test_17_logout_all_and_absolute_expiry(self):
        first=TestClient(app,headers={'X-Sentinel-Local':'1'})
        second=TestClient(app,headers={'X-Sentinel-Local':'1'})
        login={'username':'qa_ml','password':'test-personal-password'}
        self.assertEqual(first.post('/api/v1/auth/login',json=login).status_code,200)
        self.assertEqual(second.post('/api/v1/auth/login',json=login).status_code,200)
        self.assertGreaterEqual(len(first.get('/api/v1/auth/sessions').json()['items']),2)
        self.assertEqual(first.post('/api/v1/auth/logout-all').status_code,200)
        self.assertEqual(second.get('/api/v1/auth/me').status_code,401)
        target=second.post('/api/v1/auth/login',json=login).json()['id']
        with db() as c:
            c.execute('UPDATE sessions SET expires=0 WHERE user_id=?',(target,))
        self.assertEqual(second.get('/api/v1/auth/me').status_code,401)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS': '1'})
    def test_18_notification_scope_cursor_and_assignment_revision(self):
        prefix = '/api/v1/notifications'
        migrate()
        migrate()
        job, _ = self.job(compare=False)
        task_ids = [uid(), uid()]
        with db() as connection:
            connection.executemany(
                "INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,?,'open',?)",
                [(task_id, job['id'], index, now()) for index, task_id in enumerate(task_ids, 1)],
            )
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM phase1_migrations').fetchone()[0], 7)
        admin = self.admin['id']
        task_path = '/api/v1/review-queue/'
        body = dict(expected_revision=0, state='open', note='isolated assignment test', assignee=admin)
        self.assertEqual(self.client.patch(task_path + task_ids[0], json=body).status_code, 200)
        with db() as connection:
            notifications.enqueue(connection, self.admin['site'], task_ids[0], 1, admin, 'review.assigned')
        self.assertTrue(notifications.dispatch_once())
        self.assertFalse(notifications.dispatch_once())
        first = self.client.get(prefix).json()
        self.assertEqual(first['unread_count'], 1)
        self.assertEqual(first['items'][0]['review_id'], task_ids[0])
        self.assertEqual(self.client.patch(task_path + task_ids[1], json=body).status_code, 200)
        self.assertTrue(notifications.dispatch_once())
        one = self.client.get(prefix + '?limit=1').json()
        self.assertEqual(one['items'][0]['review_id'], task_ids[1])
        self.assertEqual(self.client.get(prefix, params={'limit': 1, 'cursor': one['next_cursor']}).json()['items'][0]['review_id'], task_ids[0])
        through = dict(cursor=first['read_cursor'], idempotency_key=uid())
        self.assertEqual(self.client.post(prefix + '/read-through', json=through).json(), {'changed': 1})
        self.assertEqual(self.client.post(prefix + '/read-through', json=through).json(), {'changed': 1})
        self.assertEqual(self.client.post(prefix + '/read-through', json={**through, 'cursor': one['read_cursor']}).status_code, 409)
        remaining = self.client.get(prefix).json()
        self.assertEqual(remaining['unread_count'], 1)
        notice = remaining['items'][0]['id']
        self.assertEqual(TestClient(app).get(prefix).status_code, 401)
        for outsider in (self.users['qa_viewer'], self.users['qa_other']):
            self.assertEqual(outsider.get(prefix).json()['unread_count'], 0)
            self.assertEqual(outsider.patch(prefix + '/' + notice, json={'read': True}).status_code, 404)
            self.assertEqual(outsider.post(prefix + '/read-through', json=through).status_code, 422)
        self.assertEqual(self.client.patch(prefix + '/' + notice, json={'read': True}).json(), {'changed': 1})
        self.assertEqual(self.client.patch(prefix + '/' + notice, json={'read': True}).json(), {'changed': 0})
        self.assertEqual(self.client.get(task_path + task_ids[1]).json()['state'], 'open')
        self.assertEqual(self.client.patch(task_path + task_ids[1], json={**body, 'expected_revision': 1, 'assignee': None}).status_code, 200)
        self.assertEqual(self.client.patch(prefix + '/' + notice, json={'read': True}).status_code, 404)
        self.assertEqual(len(self.client.get(prefix + '?state=all').json()['items']), 1)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS': '1'})
    def test_19_notification_dispatch_recovers_expired_claim_and_dead_letter(self):
        migrate()
        job, _ = self.job(compare=False)
        task_id = uid()
        admin = self.admin['id']
        with db() as connection:
            connection.execute("INSERT INTO tasks(id,analysis_id,row_index,state,assignee,updated_at) VALUES (?,?,1,'open',?,?)",
                               (task_id, job['id'], admin, now()))
            notifications.enqueue(connection, self.admin['site'], task_id, 0, admin, 'review.assigned')
        event_id, _, abandoned, _ = notifications.claim_delivery(time.time())
        with db() as connection:
            connection.execute("UPDATE notification_outbox SET lease_until=0 WHERE event_id=?", (event_id,))
        with patch.object(notifications, 'publish', side_effect=RuntimeError('fixture private value')):
            for _ in range(notifications.MAX_ATTEMPTS - 1):
                self.assertTrue(notifications.dispatch_once())
                self.assertFalse(notifications.dispatch_once())
                with db() as connection:
                    connection.execute("UPDATE notification_outbox SET next_attempt_at=0 WHERE event_id=?", (event_id,))
        url = '/api/v1/notification-deliveries'
        self.assertEqual(self.users['qa_viewer'].get(url).status_code, 403)
        dead = next(entry for entry in self.client.get(url).json() if entry['event_id'] == event_id)
        self.assertEqual(dead['attempts'], notifications.MAX_ATTEMPTS)
        self.assertEqual(dead['last_error'], 'DELIVERY_FAILED')
        with db() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM notifications WHERE event_id=?", (event_id,)).fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT status FROM notification_delivery_attempts WHERE claim=?", (abandoned,)).fetchone()[0], 'lease_expired')
        self.assertEqual(self.client.post(url + '/' + event_id + '/retry').json(), {'changed': 1})
        self.assertTrue(notifications.dispatch_once())
        with db() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM notifications WHERE event_id=?", (event_id,)).fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM notification_delivery_attempts WHERE event_id=?", (event_id,)).fetchone()[0], notifications.MAX_ATTEMPTS + 1)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS': '1'})
    def test_20_notification_passive_poll_keeps_idle_timestamp(self):
        migrate()
        admin = self.admin['id']
        idle_stamp = time.time() - 90
        with db() as connection:
            connection.execute('UPDATE sessions SET last_seen=? WHERE user_id=?', (idle_stamp, admin))
        self.assertEqual(self.client.get('/api/v1/notifications', headers={'X-Sentinel-Passive': '1'}).status_code, 200)
        with db() as connection:
            self.assertEqual(connection.execute('SELECT last_seen FROM sessions WHERE user_id=?', (admin,)).fetchone()[0], idle_stamp)
        self.assertEqual(self.client.get('/api/v1/notifications').status_code, 200)
        with db() as connection:
            self.assertGreater(connection.execute('SELECT last_seen FROM sessions WHERE user_id=?', (admin,)).fetchone()[0], idle_stamp)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS': '1'})
    def test_21_due_reminders_use_assignment_schedule_and_timezone(self):
        migrate()
        job, _ = self.job(compare=False)
        task_id = uid()
        clock = datetime(2026, 11, 11, 9, tzinfo=timezone(timedelta(hours=7)))
        due = clock + timedelta(minutes=30)
        with db() as connection:
            connection.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,1,'open',?)",
                               (task_id, job['id'], now()))
        url = '/api/v1/review-queue/' + task_id
        body = dict(expected_revision=0, state='open', note='isolated schedule test',
                    assignee=self.admin['id'], due_at=due.isoformat())
        self.assertEqual(self.client.patch(url, json=body).status_code, 200)
        self.assertEqual(notifications.project_reminders(clock - timedelta(seconds=2)), 0)
        self.assertEqual(notifications.project_reminders(clock.astimezone(timezone.utc)), 1)
        self.assertEqual(notifications.project_reminders(clock), 0)
        self.assertEqual(self.client.patch(url, json={**body, 'expected_revision': 1, 'note': 'edited note only'}).status_code, 200)
        self.assertEqual(notifications.project_reminders(clock), 0)
        self.assertEqual(notifications.project_reminders(due + timedelta(seconds=2)), 1)
        self.assertEqual(notifications.project_reminders(due + timedelta(minutes=1)), 0)
        new_due = due + timedelta(days=1)
        self.assertEqual(self.client.patch(url, json={**body, 'expected_revision': 2, 'due_at': new_due.isoformat()}).status_code, 200)
        while notifications.dispatch_once():
            pass
        inbox = '/api/v1/notifications?state=all&limit=50'
        entries = self.client.get(inbox).json()['items']
        self.assertEqual([row['event_type'] for row in entries if row['review_id'] == task_id], ['review.assigned'])
        self.assertEqual(self.client.patch(url, json={**body, 'expected_revision': 3,
            'due_at': new_due.isoformat(), 'state': 'closed', 'disposition': 'uncertain'}).status_code, 200)
        self.assertEqual(notifications.project_reminders(new_due), 0)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1'})
    def test_22_terminal_milestones_and_case_workflow(self):
        migrate()
        job, _ = self.job(compare=False)
        tasks = [uid(), uid()]
        viewer = self.users['qa_viewer']
        with db() as connection:
            connection.executemany("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,?,'open',?)",
                                   [(task, job['id'], row, now()) for row, task in enumerate(tasks, 1)])
            connection.execute("UPDATE runs SET status='failed',attempt=1,updated_at=? WHERE analysis_id=?", (now(),job['id']))
        notifications.project_terminal_analyses()
        self.assertEqual(notifications.project_terminal_analyses(), 0)
        while notifications.dispatch_once():
            pass
        inbox = self.client.get('/api/v1/notifications?state=all&limit=50').json()['items']
        self.assertEqual([item['status'] for item in inbox if item['analysis_id']==job['id']], ['failed'])
        self.assertFalse(any(item['analysis_id']==job['id'] for item in viewer.get('/api/v1/notifications').json()['items']))
        self.assertEqual(self.client.post('/api/v1/runs/'+job['runs'][0]['id']+'/retry').status_code,200)
        self.assertEqual(notifications.project_terminal_analyses(),0)
        with db() as connection:
            connection.execute("UPDATE runs SET status='failed',attempt=2,updated_at=? WHERE analysis_id=?", (now(),job['id']))
        self.assertEqual(notifications.project_terminal_analyses(),1)

        url = '/api/v1/cases'
        payload = dict(title='Synthetic case',description='Related rows',priority='high',priority_reason='Analyst priority',
                       task_ids=tasks,idempotency_key=uid())
        denied = self.client.post(url,json={**payload,'task_ids':[tasks[0],uid()]})
        self.assertEqual(denied.status_code,404,denied.text)
        created = self.client.post(url,json=payload)
        self.assertEqual(created.status_code,201,created.text)
        case = created.json()
        self.assertEqual([item['row_index'] for item in case['tasks']],[1,2])
        self.assertEqual(self.client.post(url,json=payload).json()['id'],case['id'])
        self.assertEqual(self.client.post(url,json={**payload,'idempotency_key':uid()}).status_code,409)
        path = url+'/'+case['id']
        self.assertEqual(viewer.get(path).status_code,404)
        self.assertEqual(self.users['qa_other'].get(path).status_code,404)
        def change(revision,status,**extra):
            return self.client.patch(path,json={'expected_revision':revision,'status':status,'reason':'fixture case state',**extra})
        self.assertEqual(change(0,'closed').status_code,409)
        self.assertEqual(change(0,'in_progress').status_code,200)
        self.assertEqual(change(0,'resolved',resolution_summary='Out of date').status_code,409)
        self.assertEqual(change(1,'resolved').status_code,422)
        self.assertEqual(change(1,'resolved',resolution_summary='Checked context').status_code,200)
        self.assertEqual(change(2,'closed').json()['code'],'REVIEWS_INCOMPLETE')
        for task in tasks:
            update=self.client.patch('/api/v1/review-queue/'+task,json={
                'expected_revision':0,'state':'closed','disposition':'uncertain','note':'Independent review','assignee':None})
            self.assertEqual(update.status_code,200,update.text)
        self.assertEqual(change(2,'closed').status_code,200)
        self.assertEqual(change(3,'closed',title='Cannot edit closed case').status_code,409)
        other=self.client.post(url,json={**payload,'task_ids':[tasks[0]],'idempotency_key':uid()})
        self.assertEqual(other.status_code,201,other.text)
        self.assertEqual(change(3,'in_progress').json()['code'],'TASK_ALREADY_IN_ACTIVE_CASE')
        self.assertEqual(len(self.client.get(path+'/events').json()['items']),4)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1'})
    def test_23_saved_views_revision_scope_and_cursor(self):
        migrate()
        url='/api/v1/saved-views'
        body={'resource':'analyses','name':'Synthetic view','is_default':True,'idempotency_key':uid(),
              'filters':{'query':'synthetic','date_range':'last_7_days'}}
        response=self.client.post(url,json=body)
        self.assertEqual(response.status_code,201,response.text)
        view=response.json()
        path=url+'/'+view['id']
        self.assertEqual(self.users['qa_viewer'].get(path).status_code,404)
        self.assertEqual(self.users['qa_other'].get(path).status_code,404)
        self.assertEqual(self.client.post(url,json={**body,'idempotency_key':uid(),'filters':{'drop table':True}}).status_code,422)
        self.assertEqual(self.client.post(url,json={**body,'idempotency_key':uid(),'filters':{'assignee':'me'}}).status_code,422)
        self.job(compare=False)
        self.job(compare=False)
        search='/api/v1/saved-view-search'
        definition=view['definition'] | {'limit':1}
        first=self.client.post(search,json=definition)
        self.assertEqual(first.status_code,200,first.text)
        cursor=first.json()['next_cursor']
        self.assertTrue(cursor)
        page=self.client.post(search,json={**definition,'cursor':cursor})
        self.assertEqual(page.status_code,200,page.text)
        self.assertNotEqual(page.json()['items'][0]['id'],first.json()['items'][0]['id'])
        self.assertEqual(self.users['qa_viewer'].post(search,json={**definition,'cursor':cursor}).json()['code'],'REFRESH_REQUIRED')
        added,_=self.job(compare=False)
        # Keep the new item inside the cursor's fixed date range even across a wall-clock second.
        with db() as c:
            c.execute('UPDATE analyses SET updated_at=? WHERE id=?',
                      (first.json()['items'][0]['updated_at'],added['id']))
        self.assertEqual(self.client.post(search,json={**definition,'cursor':cursor}).json()['code'],'REFRESH_REQUIRED')
        another=self.client.post(url,json={**body,'name':'Second default','idempotency_key':uid()})
        self.assertEqual(another.status_code,201,another.text)
        self.assertFalse(self.client.get(path).json()['is_default'])
        self.assertEqual(self.client.request('DELETE',path,json={'expected_revision':view['revision']}).status_code,409)
        with db() as connection:
            connection.execute("UPDATE saved_views SET schema_version=0 WHERE id=?",(view['id'],))
        self.assertTrue(self.client.get(path).json()['stale'])
        updated=self.client.patch(path,json=view['definition']|{'name':'Fixed view','expected_revision':1})
        self.assertEqual(updated.status_code,200,updated.text)
        self.assertFalse(updated.json()['stale'])
        self.assertEqual(self.client.request('DELETE',path,json={'expected_revision':2}).status_code,200)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_REPORTS':'1'})
    def test_24_report_snapshot_export_lifecycle_and_revocation(self):
        migrate()
        job, _ = self.job(compare=False)
        self.finish(job)
        analysis=job['id']
        snapshot_url='/api/v1/report-snapshots'
        exports='/api/v1/report-exports'
        body={'source_kind':'analysis','source_id':analysis,'idempotency_key':uid()}
        viewer=self.users['qa_viewer']
        viewer_id=viewer.get('/api/v1/auth/me').json()['id']
        readers='/api/v1/analyses/'+analysis+'/readers'
        grant='/api/v1/analyses/'+analysis+'/exporters'
        self.assertEqual(self.client.post(readers,json={'user_id':viewer_id}).status_code,200)
        self.assertEqual(viewer.post(snapshot_url,json=body).status_code,403)
        source_path='/api/v1/report-sources?source_kind=analysis'
        self.assertNotIn(analysis,[item['id'] for item in viewer.get(source_path).json()['items']])
        self.assertEqual(self.client.put(grant,json={'user_id':viewer_id,'reason':'Synthetic grant','days':1}).status_code,200)
        self.assertIn(analysis,[item['id'] for item in viewer.get(source_path).json()['items']])
        snapshot=viewer.post(snapshot_url,json=body)
        self.assertEqual(snapshot.status_code,201,snapshot.text)
        frozen=snapshot.json()
        self.assertEqual(viewer.post(snapshot_url,json=body).json(),frozen)
        export=viewer.post(exports,json={'snapshot_id':frozen['snapshot_id'],'format':'csv','idempotency_key':uid()})
        self.assertEqual(export.status_code,202,export.text)
        self.assertEqual(export.json()['source_kind'],'analysis')
        self.assertEqual(export.json()['source_title'],job['dataset']['name'])
        path=exports+'/'+export.json()['id']
        self.assertEqual(self.users['qa_other'].get(path+'/download').status_code,404)
        self.assertEqual(viewer.get(path+'/download').status_code,409)
        with patch.object(report_exports,'render_csv',side_effect=OSError('synthetic disk failure')):
            self.assertTrue(report_exports.render_once())
        self.assertEqual(viewer.get(path).json()['status'],'failed')
        self.assertEqual(viewer.post(path+'/retry').status_code,200)
        self.assertTrue(report_exports.render_once())
        download=viewer.get(path+'/download')
        self.assertEqual(download.status_code,200,download.text)
        decoded=list(csv.DictReader(io.StringIO(download.content.decode('utf-8-sig'))))
        self.assertEqual(len(decoded),3)
        original=self.client.get('/api/v1/analyses/'+analysis+'/rows').json()['items']
        self.assertEqual([float(row['attack_score']) for row in decoded],[row['models']['RF36']['attack_score'] for row in original])
        self.assertEqual({row['snapshot_sha256'] for row in decoded},{frozen['sha256']})
        self.assertEqual(self.client.delete(grant+'/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get(path+'/download').status_code,403)
        self.assertEqual(viewer.get(exports).json()['items'],[])
        self.assertEqual(self.client.put(grant,json={'user_id':viewer_id,'reason':'Synthetic grant','days':1}).status_code,200)
        with db() as connection:
            storage=connection.execute("SELECT storage_key FROM private_artifacts WHERE export_id=?",(export.json()['id'],)).fetchone()[0]
        (report_exports.ARTIFACTS / storage).write_bytes(b'incomplete synthetic artifact')
        self.assertEqual(viewer.get(path+'/download').json()['code'],'ARTIFACT_INVALID')
        self.assertEqual(viewer.get(path).json()['status'],'failed')
        self.assertEqual(viewer.post(path+'/retry').status_code,200)
        self.assertTrue(report_exports.render_once())
        self.assertEqual(viewer.get(path+'/download').content,download.content)
        with db() as connection:
            connection.execute("UPDATE report_exports SET expires_at='2000-01-01T00:00:00+00:00' WHERE id=?",(export.json()['id'],))
        self.assertEqual(viewer.get(path+'/download').status_code,410)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1','SENTINEL_PHASE1_REPORTS':'1'})
    def test_25_case_historical_manifest_and_report_visibility(self):
        migrate()
        job_a,_=self.job(compare=False)
        job_b,_=self.job(compare=False)
        task_ids=[uid(),uid()]
        with db() as connection:
            for job,task_id in zip((job_a,job_b),task_ids):
                connection.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,1,'open',?)",
                                   (task_id,job['id'],now()))
                connection.execute("UPDATE runs SET status='failed',attempt=1,updated_at=? WHERE analysis_id=?",(now(),job['id']))
        viewer=self.users['qa_viewer']
        viewer_id=viewer.get('/api/v1/auth/me').json()['id']
        path_a='/api/v1/analyses/'+job_a['id']+'/readers'
        path_b='/api/v1/analyses/'+job_b['id']+'/readers'
        self.assertEqual(self.client.post(path_a,json={'user_id':viewer_id}).status_code,200)
        result=self.client.post('/api/v1/cases',json={
            'title':'Historical synthetic case','description':'Two sources','priority_reason':'Review queue',
            'task_ids':task_ids,'idempotency_key':uid()})
        self.assertEqual(result.status_code,201,result.text)
        identifier=result.json()['id']
        path='/api/v1/cases/'+identifier
        member=path+'/members/'+viewer_id
        payload={'expected_revision':0,'reason':'Synthetic membership','active':True}
        self.assertEqual(viewer.get(path+'/members').status_code,403)
        self.assertNotIn(viewer_id,[item['id'] for item in self.client.get(path+'/members').json()['candidates']])
        self.assertEqual(self.client.put(member,json=payload).status_code,422)
        self.assertEqual(self.client.post(path_b,json={'user_id':viewer_id}).status_code,200)
        self.assertIn(viewer_id,[item['id'] for item in self.client.get(path+'/members').json()['candidates']])
        self.assertEqual(self.client.put(member,json=payload).status_code,200)
        self.assertIn(viewer_id,[item['id'] for item in self.client.get(path+'/members').json()['members']])
        self.assertEqual(viewer.get(path).status_code,200)
        self.assertEqual(self.client.request('DELETE',path+'/tasks/'+task_ids[1],
            json={'expected_revision':1,'reason':'Keep the removed source in history'}).status_code,200)
        snapshot_body={'source_kind':'case','source_id':identifier,'expected_revision':2,'idempotency_key':uid()}
        self.assertEqual(viewer.post('/api/v1/report-snapshots',json=snapshot_body).status_code,403)
        snapshot=self.client.post('/api/v1/report-snapshots',json=snapshot_body)
        self.assertEqual(snapshot.status_code,201,snapshot.text)
        self.assertEqual(self.client.delete(path_b+'/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get(path).status_code,404)
        self.assertEqual(viewer.get(path+'/events').status_code,404)
        scoped=viewer.post('/api/v1/saved-view-search',json={'resource':'cases'})
        self.assertEqual(scoped.status_code,200,scoped.text)
        self.assertNotIn(identifier,[item['id'] for item in scoped.json()['items']])
        if importlib.util.find_spec('fpdf') and importlib.util.find_spec('uharfbuzz'):
            job=self.client.post('/api/v1/report-exports',json={'snapshot_id':snapshot.json()['snapshot_id'],
                'format':'pdf','idempotency_key':uid()})
            self.assertEqual(job.status_code,202,job.text)
            self.assertTrue(report_exports.render_once())
            report_url='/api/v1/report-exports/'+job.json()['id']+'/download'
            pdf=self.client.get(report_url)
            self.assertEqual(pdf.status_code,200,pdf.text if pdf.status_code!=200 else '')
            self.assertTrue(pdf.content.startswith(b'%PDF'))
            self.assertEqual(viewer.get(report_url).status_code,404)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1'})
    def test_26_notification_preferences_are_private_and_apply_to_delivery(self):
        migrate()
        base='/api/v1/notification-preferences'
        self.assertEqual(self.client.patch(base,json={'event_type':'analysis.terminal','enabled':False}).status_code,422)
        updated=self.client.patch(base,json={'event_type':'review.due_soon','enabled':False})
        self.assertEqual(updated.status_code,200,updated.text)
        viewer=self.users['qa_viewer']
        self.assertTrue(next(item for item in viewer.get(base).json() if item['event_type']=='review.due_soon')['enabled'])
        job,_=self.job(compare=False)
        task=uid()
        with db() as connection:
            connection.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,1,'open',?)",
                               (task,job['id'],now()))
        due=(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat()
        result=self.client.patch('/api/v1/review-queue/'+task,json={
            'expected_revision':0,'state':'open','assignee':self.admin['id'],'due_at':due,'note':'Fixture preference'})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(notifications.project_reminders(),1)
        while notifications.dispatch_once():
            pass
        response=self.client.get('/api/v1/notifications?state=all&event_type=review.due_soon')
        self.assertEqual(response.status_code,200,response.text)
        self.assertFalse(any(item['review_id']==task for item in response.json()['items']))
        with db() as connection:
            self.assertEqual(connection.execute("""SELECT o.status FROM notification_outbox o JOIN domain_events e
                ON e.id=o.event_id WHERE e.entity_id=? AND e.event_type='review.due_soon'""",(task,)).fetchone()[0],'suppressed')

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1'})
    def test_27_concurrent_case_task_reservation(self):
        migrate()
        job,_=self.job(compare=False)
        task=uid()
        with db() as connection:
            connection.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,1,'open',?)",
                               (task,job['id'],now()))
        clients=[TestClient(app,headers={'X-Sentinel-Local':'1'}) for _ in range(2)]
        for client in clients:
            login=client.post('/api/v1/auth/login',json={'username':'qa_admin','password':'test-only-password'})
            self.assertEqual(login.status_code,200,login.text)
        payload=dict(title='Concurrency fixture',description='Claim one task',priority_reason='Routine',
                     task_ids=[task])
        def submit(client):
            return client.post('/api/v1/cases',json={**payload,'idempotency_key':uid()})
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(submit,clients))
        self.assertEqual(sorted(result.status_code for result in results),[201,409])
        with db() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM active_case_tasks WHERE task_id=?",(task,)).fetchone()[0],1)
        listed=self.client.get('/api/v1/cases?limit=1').json()
        self.assertTrue(listed['next_cursor'])
        next_page=self.client.get('/api/v1/cases',params={'limit':1,'cursor':listed['next_cursor']})
        self.assertEqual(next_page.status_code,200,next_page.text)
        self.assertNotEqual(listed['items'][0]['id'],next_page.json()['items'][0]['id'])

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_REPORTS':'1'})
    def test_28_revoke_export_during_render(self):
        migrate()
        job,_=self.job(compare=False)
        with db() as connection:
            connection.execute("UPDATE runs SET status='failed',attempt=1,updated_at=? WHERE analysis_id=?",(now(),job['id']))
        viewer=self.users['qa_viewer']
        viewer_id=viewer.get('/api/v1/auth/me').json()['id']
        analysis='/api/v1/analyses/'+job['id']
        grant=analysis+'/exporters'
        self.assertEqual(self.client.post(analysis+'/readers',json={'user_id':viewer_id}).status_code,200)
        self.assertEqual(self.client.put(grant,json={'user_id':viewer_id,'reason':'Synthetic test','days':1}).status_code,200)
        snapshot=viewer.post('/api/v1/report-snapshots',json={'source_kind':'analysis','source_id':job['id'],'idempotency_key':uid()})
        self.assertEqual(snapshot.status_code,201,snapshot.text)
        queued=viewer.post('/api/v1/report-exports',json={'snapshot_id':snapshot.json()['snapshot_id'],
            'format':'csv','idempotency_key':uid()})
        self.assertEqual(queued.status_code,202,queued.text)
        identifier=queued.json()['id']
        real_render=report_exports.render_csv
        def revoke(snapshot,checksum):
            self.assertEqual(self.client.delete(grant+'/'+viewer_id).status_code,200)
            return real_render(snapshot,checksum)
        with patch.object(report_exports,'render_csv',side_effect=revoke):
            self.assertTrue(report_exports.render_once())
        self.assertEqual(viewer.get('/api/v1/report-exports/'+identifier+'/download').status_code,403)
        with db() as connection:
            row=connection.execute("SELECT status,error FROM report_exports WHERE id=?",(identifier,)).fetchone()
            self.assertEqual(tuple(row),('failed','SOURCE_UNAVAILABLE'))
            self.assertIsNone(connection.execute("SELECT 1 FROM private_artifacts WHERE export_id=?",(identifier,)).fetchone())

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1'})
    def test_29_saved_views_absolute_utc_and_my_overdue_scope(self):
        migrate()
        job,_=self.job(compare=False)
        task,other=uid(),uid()
        stamp=datetime.now(timezone.utc)
        deadline=(stamp-timedelta(minutes=2)).isoformat()
        with db() as connection:
            connection.executemany("""INSERT INTO tasks(id,analysis_id,row_index,state,assignee,due_at,updated_at)
                VALUES (?,?,?,'open',?,?,?)""",[(task,job['id'],1,self.admin['id'],deadline,stamp.isoformat()),
                (other,job['id'],2,None,deadline,stamp.isoformat())])
        query={'resource':'reviews','filters':{'assignee':'me','overdue':True,'date_range':'absolute',
               'from_utc':(stamp-timedelta(minutes=1)).isoformat(),'to_utc':(stamp+timedelta(minutes=1)).isoformat()}}
        path='/api/v1/saved-view-search'
        own=self.client.post(path,json=query)
        self.assertEqual(own.status_code,200,own.text)
        self.assertEqual([item['id'] for item in own.json()['items']],[task])
        self.assertEqual(self.users['qa_other'].post(path,json=query).json()['items'],[])
        invalid={**query,'filters':query['filters']|{'from_utc':'2026-11-11T09:00:00+07:00'}}
        self.assertEqual(self.client.post(path,json=invalid).status_code,422)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1','SENTINEL_PHASE1_REPORTS':'1'})
    def test_30_case_csv_freezes_active_warning_rows_and_keeps_source_acl(self):
        migrate()
        job_a,_=self.job(compare=True)
        job_b,_=self.job(compare=False)
        selected, removed, unrelated = uid(), uid(), uid()
        with db() as c:
            for job in (job_a,job_b):
                c.execute("UPDATE runs SET status='failed',attempt=1,updated_at=? WHERE analysis_id=?",(now(),job['id']))
            c.executemany("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,?,'open',?)",[
                (selected,job_a['id'],2,now()), (removed,job_b['id'],2,now()),
                (unrelated,job_a['id'],1,now())])
        result=self.client.post('/api/v1/cases',json={'title':'Scoped case CSV','description':'Synthetic case',
            'priority_reason':'Normal workflow','task_ids':[selected,removed],'idempotency_key':uid()})
        self.assertEqual(result.status_code,201,result.text)
        case=result.json()['id']
        case_path='/api/v1/cases/'+case
        viewer=self.users['qa_viewer']
        viewer_id=viewer.get('/api/v1/auth/me').json()['id']
        sources=['/api/v1/analyses/'+job['id'] for job in (job_a,job_b)]
        for path in sources:
            self.assertEqual(self.client.post(path+'/readers',json={'user_id':viewer_id}).status_code,200)
        member=self.client.put(case_path+'/members/'+viewer_id,json={
            'expected_revision':0,'reason':'Read both sources','active':True})
        self.assertEqual(member.status_code,200,member.text)
        change=self.client.request('DELETE',case_path+'/tasks/'+removed,json={
            'expected_revision':1,'reason':'Historical warning removed'})
        self.assertEqual(change.status_code,200,change.text)
        snapshot_body={'source_kind':'case','source_id':case,'expected_revision':2,'idempotency_key':uid()}
        for path in sources[:1]:
            self.assertEqual(self.client.put(path+'/exporters',json={
                'user_id':viewer_id,'reason':'Synthetic export grant','days':1}).status_code,200)
        self.assertEqual(viewer.post('/api/v1/report-snapshots',json=snapshot_body).status_code,403)
        source_lookup='/api/v1/report-sources'
        params={'source_kind':'case','source_id':case}
        self.assertFalse(viewer.get(case_path).json()['can_export'])
        self.assertEqual(viewer.get(source_lookup,params=params).json()['items'],[])
        self.assertEqual(self.client.put(sources[1]+'/exporters',json={
            'user_id':viewer_id,'reason':'Synthetic historical export grant','days':1}).status_code,200)
        self.assertTrue(viewer.get(case_path).json()['can_export'])
        self.assertEqual([item['id'] for item in viewer.get(source_lookup,params=params).json()['items']],[case])
        snapshot=viewer.post('/api/v1/report-snapshots',json=snapshot_body)
        self.assertEqual(snapshot.status_code,201,snapshot.text)
        added=self.client.post(case_path+'/tasks',json={
            'expected_revision':2,'reason':'Warning added after snapshot','task_ids':[unrelated]})
        self.assertEqual(added.status_code,200,added.text)
        queued=viewer.post('/api/v1/report-exports',json={
            'snapshot_id':snapshot.json()['snapshot_id'],'format':'csv','idempotency_key':uid()})
        self.assertEqual(queued.status_code,202,queued.text)
        self.assertTrue(report_exports.render_once())
        download='/api/v1/report-exports/'+queued.json()['id']+'/download'
        response=viewer.get(download)
        self.assertEqual(response.status_code,200,response.text)
        rows=list(csv.DictReader(io.StringIO(response.content.decode('utf-8-sig'))))
        self.assertEqual({(row['analysis_id'],row['row_index'],row['source_revision']) for row in rows},
                         {(job_a['id'],'2','2')})
        self.assertEqual(sorted(row['model'] for row in rows),['RF36','RF44','XGBoost44'])
        self.assertEqual(self.client.delete(sources[1]+'/exporters/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get(download).status_code,403)
        self.assertEqual(viewer.get(case_path).status_code,200)
        self.assertFalse(viewer.get(case_path).json()['can_export'])
        self.assertEqual(viewer.get(source_lookup,params=params).json()['items'],[])
        self.assertEqual(self.client.delete(sources[1]+'/readers/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get(case_path).status_code,404)
        self.assertEqual(viewer.get(download).status_code,404)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1','SENTINEL_PHASE1_REPORTS':'1'})
    def test_31_legacy_case_csv_requires_new_snapshot_and_preserves_artifact(self):
        migrate()
        job,_=self.job(compare=False)
        task_id=uid()
        with db() as c:
            c.execute("UPDATE runs SET status='failed',attempt=1,updated_at=? WHERE analysis_id=?",(now(),job['id']))
            c.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,2,'open',?)",
                      (task_id,job['id'],now()))
        case=self.client.post('/api/v1/cases',json={'title':'Legacy scope fixture','description':'Synthetic',
            'priority_reason':'Synthetic test','task_ids':[task_id],'idempotency_key':uid()})
        self.assertEqual(case.status_code,201,case.text)
        snapshot=self.client.post('/api/v1/report-snapshots',json={'source_kind':'case','source_id':case.json()['id'],
            'expected_revision':0,'idempotency_key':uid()})
        self.assertEqual(snapshot.status_code,201,snapshot.text)
        snapshot_id=snapshot.json()['snapshot_id']
        path='/api/v1/report-exports'
        body={'snapshot_id':snapshot_id,'format':'csv','idempotency_key':uid()}
        ready=self.client.post(path,json=body)
        self.assertEqual(ready.status_code,202,ready.text)
        self.assertTrue(report_exports.render_once())
        queued=self.client.post(path,json={**body,'idempotency_key':uid()})
        self.assertEqual(queued.status_code,202,queued.text)
        ready_id=ready.json()['id']
        queued_id=queued.json()['id']
        with db() as c:
            c.execute("UPDATE report_snapshots SET case_csv_scope_version=0 WHERE id=?",(snapshot_id,))
            storage=c.execute("SELECT storage_key FROM private_artifacts WHERE export_id=?",(ready_id,)).fetchone()[0]
        file=report_exports.ARTIFACTS/storage
        original=file.read_bytes()
        self.assertEqual(self.client.get(path+'/'+ready_id).json()['status'],'superseded')
        self.assertEqual(self.client.get(path+'/'+ready_id+'/download').json()['code'],'CSV_SCOPE_OUTDATED')
        self.assertEqual(self.client.post(path+'/'+ready_id+'/retry').json()['code'],'CSV_SCOPE_OUTDATED')
        self.assertEqual(self.client.post(path,json=body).json()['code'],'CSV_SCOPE_OUTDATED')
        self.assertTrue(report_exports.render_once())
        with db() as c:
            row=c.execute("SELECT status,error FROM report_exports WHERE id=?",(queued_id,)).fetchone()
            self.assertEqual(tuple(row),('failed','CSV_SCOPE_OUTDATED'))
        self.assertEqual(file.read_bytes(),original)


    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1'})
    def test_32_old_review_and_analysis_are_searchable_with_current_scope(self):
        migrate()
        analyst=TestClient(app,headers={'X-Sentinel-Local':'1'})
        username='qa_old_queue_analyst'
        created_user=self.client.post('/api/v1/users',json={'username':username,'password':'test-temp-old-queue','role':'analyst'})
        self.assertEqual(created_user.status_code,201,created_user.text)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={'username':username,'password':'test-temp-old-queue'}).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/password',json={'current_password':'test-temp-old-queue','new_password':'test-old-queue-personal'}).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={'username':username,'password':'test-old-queue-personal'}).status_code,200)
        viewer=self.users['qa_viewer']
        old_job,_=self.job(analyst,compare=False)
        newer,_=self.job(analyst,compare=False)
        warning_id=uid()
        old='2000-01-01T00:00:00+00:00'
        stamp=now()
        with db() as c:
            c.execute("UPDATE datasets SET name='old-warning-fixture.csv' WHERE id=?",(old_job['dataset_id'],))
            c.execute("UPDATE analyses SET created_at=? WHERE id=?",(old,old_job['id']))
            c.execute("UPDATE runs SET status='failed' WHERE analysis_id=?",(old_job['id'],))
            c.execute("""INSERT INTO tasks(id,analysis_id,row_index,state,due_at,updated_at)
                VALUES (?,?,1,'open',?,?)""",(warning_id,old_job['id'],old,old))
            c.execute("UPDATE datasets SET rows=500 WHERE id=?",(newer['dataset_id'],))
            c.executemany("""INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,?,'closed',?)""",
                          [(uid(),newer['id'],row,stamp) for row in range(1,501)])
            c.executemany("""INSERT INTO analyses
                (id,dataset_id,owner,site,mode,status,primary_bundle,idempotency_key,request_sha,created_at,updated_at)
                SELECT ?,dataset_id,owner,site,mode,'failed',primary_bundle,?,request_sha,?,? FROM analyses WHERE id=?""",
                          [(identifier,identifier,stamp,stamp,newer['id']) for identifier in (uid() for _ in range(101))])
            c.execute("""INSERT INTO runs(id,analysis_id,family,snapshot,status,updated_at)
                SELECT lower(hex(randomblob(16))),a.id,'RF36',r.snapshot,'failed',? FROM analyses a
                JOIN runs r ON r.analysis_id=? WHERE a.dataset_id=? AND a.id<>?""",
                      (stamp,newer['id'],newer['dataset_id'],newer['id']))
        queue='/api/v1/review-queue'
        active=analyst.get(queue,params={'state':'active','limit':8}).json()
        self.assertIn(warning_id,[item['id'] for item in active['items']])
        self.assertGreaterEqual(active['summary']['closed'],500)
        self.assertGreaterEqual(active['summary']['overdue'],1)
        filtered=analyst.get(queue,params={'state':'closed','limit':10,'offset':490}).json()
        self.assertEqual(len(filtered['items']),10)
        picker={'purpose':'case','state':'active','q':'old-warning-fixture'}
        self.assertEqual([item['id'] for item in analyst.get(queue,params=picker).json()['items']],[warning_id])
        self.assertEqual(viewer.get(queue,params=picker).status_code,403)
        self.assertEqual(viewer.get(queue,params={'q':warning_id}).json()['count'],0)
        jobs='/api/v1/analyses'
        self.assertNotIn(old_job['id'],[item['id'] for item in analyst.get(jobs).json()['items']])
        query={'q':'old-warning-fixture','status':'failed'}
        self.assertEqual([item['id'] for item in analyst.get(jobs,params=query).json()['items']],[old_job['id']])
        self.assertEqual(viewer.get(jobs,params=query).json()['count'],0)
        created=analyst.post('/api/v1/cases',json={'title':'Old warning fixture','description':'Keep old warning visible',
            'priority_reason':'QA only','task_ids':[warning_id],'idempotency_key':uid()})
        self.assertEqual(created.status_code,201,created.text)
        self.assertEqual(analyst.get(queue,params=picker).json()['count'],0)


    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1','SENTINEL_PHASE1_REPORTS':'1'})
    def test_33_role_boundaries_and_review_reader_scope(self):
        migrate()
        analyst=TestClient(app,headers={'X-Sentinel-Local':'1'})
        credentials={'username':'qa_matrix_analyst','password':'test-matrix-temporary'}
        self.assertEqual(self.client.post('/api/v1/users',json={**credentials,'role':'analyst'}).status_code,201)
        self.assertEqual(analyst.post('/api/v1/auth/login',json=credentials).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/password',json={
            'current_password':credentials['password'],'new_password':'test-matrix-permanent',
        }).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={**credentials,'password':'test-matrix-permanent'}).status_code,200)
        ml=TestClient(app,headers={'X-Sentinel-Local':'1'})
        self.assertEqual(ml.post('/api/v1/auth/login',json={'username':'qa_ml','password':'test-personal-password'}).status_code,200)
        viewer=self.users['qa_viewer']
        shared=['notifications','cases','report-exports','saved-views?resource=analyses']
        restricted={
            'analysis-profile':{0,1},
            'comparison-options':{0,3},
            'models':{0,3},
            'users':{0},
            'health':{0},
            'notification-deliveries':{0},
        }
        guest=TestClient(app)
        for route in shared:
            self.assertEqual(guest.get('/api/v1/'+route).status_code,401,route)
        for index,client in enumerate((self.client,analyst,viewer,ml)):
            for route in shared:
                self.assertEqual(client.get('/api/v1/'+route).status_code,200,(index,route))
            for route,allowed in restricted.items():
                self.assertEqual(client.get('/api/v1/'+route).status_code,200 if index in allowed else 403,(index,route))
        job,_=self.job(compare=False)
        warning=uid()
        title='qa-reader-role-matrix.csv'
        with db() as c:
            c.execute('UPDATE datasets SET name=? WHERE id=?',(title,job['dataset_id']))
            c.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES(?,?,1,'open',?)",
                      (warning,job['id'],now()))
        review='/api/v1/review-queue'
        search='/api/v1/saved-view-search'
        body={'resource':'reviews','filters':{'query':title}}
        analysis='/api/v1/analyses/'+job['id']
        target=viewer.get('/api/v1/auth/me').json()['id']
        for stage,allowed in enumerate((False,True,False)):
            self.assertEqual(viewer.get(review+'/'+warning).status_code,200 if allowed else 404)
            self.assertEqual(warning in [item['id'] for item in viewer.get(review,params={'q':warning}).json()['items']],allowed)
            self.assertEqual(warning in [item['id'] for item in viewer.post(search,json=body).json()['items']],allowed)
            if allowed:
                self.assertEqual(viewer.patch(review+'/'+warning,json={
                    'expected_revision':0,'state':'open','note':'Read only account',
                }).status_code,403)
                self.assertEqual(self.client.delete(analysis+'/readers/'+target).status_code,200)
            elif stage==0:
                self.assertEqual(self.client.post(analysis+'/readers',json={'user_id':target}).status_code,200)
        analyst_id=analyst.get('/api/v1/auth/me').json()['id']
        self.assertEqual(self.client.patch('/api/v1/users/'+analyst_id,json={
            'expected_revision':1,'role':'analyst','disabled':False,'permissions':['review.assign'],
        }).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={**credentials,'password':'test-matrix-permanent'}).status_code,200)
        self.assertEqual(self.client.post(analysis+'/readers',json={'user_id':analyst_id}).status_code,200)
        created=self.client.post('/api/v1/cases',json={'title':'QA permission matrix','description':'Synthetic permissions',
            'priority_reason':'QA only','task_ids':[warning],'idempotency_key':uid()})
        self.assertEqual(created.status_code,201,created.text)
        case=created.json()['id']
        assignment='/api/v1/cases/'+case+'/assignment'
        self.assertEqual(self.client.put(assignment,json={
            'assignee_id':analyst_id,'expected_revision':0,'reason':'Synthetic delegation',
        }).status_code,200)
        transferred=analyst.put(assignment,json={
            'assignee_id':self.admin['id'],'expected_revision':1,'reason':'Return assignment',
        })
        self.assertEqual(transferred.status_code,200,transferred.text)
        self.assertEqual(transferred.json(),{'id':case,'revision':2,'access_lost':True})
        self.assertEqual(analyst.get('/api/v1/cases/'+case).status_code,404)

    @patch.dict(os.environ, {'SENTINEL_PHASE1_NOTIFICATIONS':'1','SENTINEL_PHASE1_CASES':'1'})
    def test_34_dashboard_full_scope_dates_and_case_grain(self):
        migrate()
        endpoint='/api/v1/dashboard/snapshots'
        job,_=self.job(compare=False,rows=501)
        identifier=job['id']
        before='2025-04-03T16:59:59.999999+00:00'
        start='2025-04-03T17:00:00+00:00'
        end='2025-04-04T17:00:00+00:00'
        with db() as c:
            c.execute('UPDATE analyses SET created_at=? WHERE id=?',(before,identifier))
            c.execute("UPDATE runs SET status='failed' WHERE analysis_id=?",(identifier,))
            tasks=[(uid(),identifier,index,before,before) for index in range(1,502)]
            c.executemany("""INSERT INTO tasks(id,analysis_id,row_index,state,due_at,updated_at)
                VALUES (?,?,?,'open',?,?)""",tasks)
            c.executemany("""INSERT INTO analyses
                (id,dataset_id,owner,site,mode,status,primary_bundle,idempotency_key,request_sha,created_at,updated_at)
                SELECT ?,dataset_id,owner,site,mode,'failed',primary_bundle,?,request_sha,?,? FROM analyses WHERE id=?""",
                [(key,key,stamp,stamp,identifier) for key,stamp in [(uid(),start) for _ in range(101)]+[(uid(),end)]])
            c.execute("""INSERT INTO runs(id,analysis_id,family,snapshot,status,updated_at)
                SELECT lower(hex(randomblob(16))),a.id,'RF36',r.snapshot,'failed',? FROM analyses a
                JOIN runs r ON r.analysis_id=? WHERE a.dataset_id=? AND a.id<>?""",
                (start,identifier,job['dataset_id'],identifier))
        case=self.client.post('/api/v1/cases',json={'title':'Dashboard fixture','description':'Dashboard test case',
            'priority_reason':'Test only','task_ids':[task[0] for task in tasks[:2]],'idempotency_key':uid()})
        self.assertEqual(case.status_code,201,case.text)
        body={'view':'it','date_from':'2025-04-04','date_to':'2025-04-04'}
        response=self.client.post(endpoint,json=body)
        self.assertEqual(response.status_code,201,response.text[:800])
        self.assertEqual(response.headers['Cache-Control'],'no-store')
        data=response.json()
        self.assertEqual(len(data['analyses']),101)
        self.assertEqual({analysis['created_at'] for analysis in data['analyses']},{start})
        self.assertTrue(all(analysis['status']=='failed' for analysis in data['analyses']))
        self.assertEqual({task['id'] for task in data['tasks'] if task['analysis_id']==identifier},
                         {task[0] for task in tasks})
        self.assertTrue(all(task['overdue']==1 for task in data['tasks'] if task['analysis_id']==identifier))
        self.assertEqual(sum(item['id']==case.json()['id'] for item in data['cases']),1)
        viewer=self.users['qa_viewer']
        self.assertEqual(viewer.get(endpoint+'/'+data['id']).status_code,404)
        scoped=viewer.post(endpoint,json=body).json()
        self.assertEqual(scoped['analyses'],[])
        self.assertNotIn(case.json()['id'],[item['id'] for item in scoped['cases']])

    def test_35_dashboard_file_frozen_results_and_current_acl(self):
        endpoint='/api/v1/dashboard/snapshots'
        job,_=self.job(rows=10)
        identifier=job['id']
        analyst=TestClient(app,headers={'X-Sentinel-Local':'1'})
        credentials={'username':'qa_dashboard_analyst','password':'test-dash-temp-only'}
        self.assertEqual(self.client.post('/api/v1/users',json={**credentials,'role':'analyst'}).status_code,201)
        self.assertEqual(analyst.post('/api/v1/auth/login',json=credentials).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/password',json={
            'current_password':credentials['password'],'new_password':'test-dash-personal-only',
        }).status_code,200)
        self.assertEqual(analyst.post('/api/v1/auth/login',json={**credentials,'password':'test-dash-personal-only'}).status_code,200)
        analyst_id=analyst.get('/api/v1/auth/me').json()['id']
        viewer=self.users['qa_viewer']
        viewer_id=viewer.get('/api/v1/auth/me').json()['id']
        ml=TestClient(app,headers={'X-Sentinel-Local':'1'})
        self.assertEqual(ml.post('/api/v1/auth/login',json={
            'username':'qa_ml','password':'test-personal-password',
        }).status_code,200)
        run=job['runs'][0]
        scores=[0.0,0.2,0.4,0.6,0.8,1.0,0.1,0.3]
        with db() as c:
            c.execute("UPDATE runs SET status='failed' WHERE analysis_id=?",(identifier,))
            c.execute("UPDATE runs SET status='completed',completed_rows=8 WHERE id=?",(run['id'],))
            for index,score in enumerate(scores,1):
                alert=index in (4,5,6)
                payload={'attack_score':score,'is_alert':alert,'threshold':0.6,
                         'attack_candidate_class_id':1,'gated_label':('Fixture A' if index!=6 else 'Fixture B') if alert else 'Benign'}
                c.execute('INSERT INTO predictions(run_id,row_index,payload) VALUES (?,?,?)',(run['id'],index,dump(payload)))
            first,second=uid(),uid()
            c.execute("INSERT INTO tasks(id,analysis_id,row_index,state,assignee,updated_at) VALUES (?,?,4,'open',?,?)",
                      (first,identifier,analyst_id,now()))
            c.execute("INSERT INTO tasks(id,analysis_id,row_index,state,updated_at) VALUES (?,?,5,'open',?)",
                      (second,identifier,now()))
        body={'view':'analysis','analysis_id':identifier}
        self.assertEqual(TestClient(app,headers={'X-Sentinel-Local':'1'}).post(endpoint,json=body).status_code,401)
        self.assertEqual(ml.post(endpoint,json=body).status_code,404)
        self.assertEqual(viewer.post(endpoint,json=body).status_code,404)
        assigned=analyst.post(endpoint,json=body)
        self.assertEqual(assigned.status_code,201,assigned.text[:800])
        self.assertEqual([row['task']['id'] for row in assigned.json()['rows'] if row['task']],[first])
        grant='/api/v1/analyses/'+identifier+'/readers'
        self.assertEqual(self.client.post(grant,json={'user_id':viewer_id}).status_code,200)
        frozen=viewer.post(endpoint,json=body)
        self.assertEqual(frozen.status_code,201,frozen.text[:800])
        data=frozen.json()
        self.assertFalse(data['analysis']['can_export'])
        cells=[row['models']['RF36'] for row in data['rows']]
        self.assertEqual(len(cells),10)
        self.assertEqual(sum(cell is None for cell in cells),2)
        self.assertEqual(sum(cell['is_alert'] for cell in cells if cell),3)
        self.assertEqual(cells[3]['attack_score'],cells[3]['threshold'])
        self.assertTrue(all(row['models']['RF44'] is None for row in data['rows']))
        path=endpoint+'/'+data['id']
        viewer_session=TestClient(app,headers={'X-Sentinel-Local':'1'})
        self.assertEqual(viewer_session.post('/api/v1/auth/login',json={
            'username':'qa_viewer','password':'test-personal-password',
        }).status_code,200)
        self.assertEqual(viewer_session.get(path).status_code,404)
        with db() as c:
            c.execute("UPDATE tasks SET state='acknowledged' WHERE id=?",(first,))
        self.assertEqual(viewer.get(path).json(),data)
        updated=viewer.post(endpoint,json=body).json()
        self.assertEqual(updated['rows'][3]['task']['state'],'acknowledged')
        self.assertEqual(self.client.delete(grant+'/'+viewer_id).status_code,200)
        self.assertEqual(viewer.get(path).json()['code'],'DASHBOARD_ACCESS_CHANGED')
        self.assertEqual(viewer.get(path).status_code,409)
        with db() as c:
            c.execute("UPDATE tasks SET assignee=NULL WHERE id=?",(first,))
        self.assertEqual(analyst.get(endpoint+'/'+assigned.json()['id'],params={'validate_only':True}).status_code,409)
        with patch('backend.console.dashboard.TTL_SECONDS',0):
            expired=self.client.post(endpoint,json=body).json()['id']
        self.assertEqual(self.client.get(endpoint+'/'+expired).json()['code'],'DASHBOARD_STALE')


if __name__=='__main__': unittest.main(verbosity=2)
