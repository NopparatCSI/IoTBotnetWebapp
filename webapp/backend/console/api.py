from __future__ import annotations
import csv
import hashlib
import hmac
import io
import json
import math
import secrets
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, ConfigDict, Field
from .store import APP, ROOT, DATA, FEATURES, CLASSES, REGISTRY, REGISTRY_SHA, TERMINAL, db, dump, digest, uid, now, audit, bundle, snapshot
from ..common import RF_PYTHON

router = APIRouter(prefix='/api/v1')
ROLES = {'viewer','analyst','admin','ml_maintainer'}
MAX_BYTES = 8 * 1024 * 1024

def fail(status, code, message, fields=None):
    raise HTTPException(status, dict(code=code,message=message,field_errors=fields or [],retryable=status in {429,503}))
class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')
class Credentials(Strict):
    username: str = Field(min_length=3,max_length=80,pattern=r'^[A-Za-z0-9_.@-]+$')
    password: str = Field(min_length=10,max_length=128)
class UserCreate(Credentials):
    role: Literal['viewer','analyst','admin','ml_maintainer'] = 'analyst'
    site: str = Field(default='local-site',min_length=1,max_length=80,pattern=r'^[A-Za-z0-9_.-]+$')
def public_user(r): return {k:r[k] for k in ['id','username','role','site']}
def password_hash(p, salt=None):
    salt = salt or secrets.token_hex(16)
    key=hashlib.scrypt(p.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1,dklen=32)
    return salt+':'+key.hex()
def actor(request: Request):
    token=request.cookies.get('sentinel_session','')
    with db() as c:
        r=c.execute('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND s.expires>? AND u.disabled=0', (hashlib.sha256(token.encode()).hexdigest(),time.time())).fetchone()
    if not r: fail(401,'AUTH_REQUIRED','กรุณาเข้าสู่ระบบเพื่อเข้าถึงข้อมูลส่วนตัว')
    return public_user(r)
def write_user(u=Depends(actor)):
    if u['role'] not in {'analyst','admin'}: fail(403,'ROLE_FORBIDDEN','บัญชีนี้ไม่มีสิทธิ์สร้างงานหรือทบทวนผล')
    return u
def admin(u=Depends(actor)):
    if u['role']!='admin': fail(403,'ROLE_FORBIDDEN','ต้องใช้สิทธิ์ผู้ดูแลระบบ')
    return u
def owned(c, table, identifier, u):
    assert table in {'datasets','analyses','reports'}
    r=c.execute(f'SELECT * FROM {table} WHERE id=? AND site=?', (identifier,u['site'])).fetchone()
    allowed=r and (r['owner']==u['id'] or u['role']=='admin')
    if r and table=='analyses' and not allowed:
        allowed=bool(c.execute('SELECT 1 FROM tasks WHERE analysis_id=? AND assignee=?', (identifier,u['id'])).fetchone())
        if not allowed:
            allowed=bool(c.execute('SELECT 1 FROM analysis_readers WHERE analysis_id=? AND user_id=?',(identifier,u['id'])).fetchone())
    if not allowed: fail(404,'NOT_FOUND','ไม่พบรายการนี้ในขอบเขตสิทธิ์ของคุณ')
    return dict(r)

@router.get('/bootstrap')
def bootstrap():
    with db() as c: count=c.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    return dict(setup_required=count==0, local_only=True)
@router.get('/examples/synthetic-mixed.csv')
def synthetic_example():
    return FileResponse(APP/'examples/synthetic-mixed-inputs.csv',media_type='text/csv; charset=utf-8',filename='synthetic-mixed-inputs.csv',headers={'X-Data-Source':'synthetic'})
@router.post('/auth/setup')
def setup(body: Credentials):
    # Serialized first-account setup. No default credentials and no public signup afterward.
    hashed=password_hash(body.password)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT COUNT(*) FROM users').fetchone()[0]: fail(409,'SETUP_COMPLETE','ตั้งค่าบัญชีแรกแล้ว กรุณาเข้าสู่ระบบ')
        identifier=uid()
        c.execute('INSERT INTO users VALUES(?,?,?,?,?,0,?)', (identifier,body.username,hashed,'admin','local-site',now()))
        audit(c,identifier,'account.bootstrap',identifier)
    return dict(created=True)
@router.post('/auth/login')
def login(body: Credentials, response: Response):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        key='login-rate:'+body.username.lower()
        old=c.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        rate=json.loads(old['value']) if old else dict(start=time.time(),count=0)
        if time.time()-rate['start']>60: rate=dict(start=time.time(),count=0)
        if rate['count']>=8: fail(429,'LOGIN_RATE_LIMIT','ลองเข้าสู่ระบบใหม่หลังจาก 1 นาที')
        rate['count']+=1
        c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(key,dump(rate)))
        r=c.execute('SELECT * FROM users WHERE username=? AND disabled=0',(body.username,)).fetchone()
    salt=r['password'].split(':')[0] if r else '00'*16
    hashed=password_hash(body.password,salt)
    if not r or not hmac.compare_digest(hashed,r['password']):
        with db() as c: audit(c,None,'auth.failed','local-login')
        fail(401,'LOGIN_INVALID','ชื่อบัญชีหรือรหัสผ่านไม่ถูกต้อง')
    token=secrets.token_urlsafe(40)
    with db() as c:
        c.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),r['id'],time.time()+8*3600))
        audit(c,r['id'],'auth.login',r['id'])
    response.set_cookie('sentinel_session',token,httponly=True,samesite='strict',secure=False,max_age=8*3600,path='/')
    return public_user(r)
@router.get('/auth/me')
def me(u=Depends(actor)): return u
@router.post('/auth/logout')
def logout(request: Request,response: Response,u=Depends(actor)):
    with db() as c:
        c.execute('DELETE FROM sessions WHERE token=?',(hashlib.sha256(request.cookies.get('sentinel_session','').encode()).hexdigest(),))
        audit(c,u['id'],'auth.logout',u['id'])
    response.delete_cookie('sentinel_session',path='/')
    return dict(ok=True)
@router.get('/users')
def users(u=Depends(actor)):
    with db() as c: return dict(items=[public_user(r) for r in c.execute('SELECT * FROM users WHERE site=? AND disabled=0 ORDER BY username',(u['site'],))])
@router.post('/users',status_code=201)
def create_user(body: UserCreate,u=Depends(admin)):
    if body.site!=u['site']: fail(403,'SITE_FORBIDDEN','ต้นแบบนี้จัดการได้เฉพาะ site ของบัญชีผู้ดูแล')
    identifier=uid()
    with db() as c:
        if c.execute('SELECT 1 FROM users WHERE username=?',(body.username,)).fetchone(): fail(409,'USERNAME_EXISTS','มีชื่อบัญชีนี้แล้ว')
        c.execute('INSERT INTO users VALUES(?,?,?,?,?,0,?)',(identifier,body.username,password_hash(body.password),body.role,body.site,now()))
        audit(c,u['id'],'account.created',identifier,dict(role=body.role,site=body.site))
    return dict(id=identifier)

@router.get('/models')
def models():
    proof=APP/'releases/it-console-v1/parity-report.json'
    verified=json.loads(proof.read_text('utf-8')) if proof.exists() else {}
    ready=verified.get('registry_sha256')==REGISTRY_SHA and verified.get('passed') is True and verified.get('inference_sha256')==hashlib.sha256((APP/'backend/console/inference.py').read_bytes()).hexdigest()
    with db() as c:
        setting=c.execute("SELECT value FROM settings WHERE key='primary'").fetchone()
    return dict(bundles=[{k:v for k,v in b.items() if k!='model_path'} | dict(offline_ready=ready,production_ready=False) for b in REGISTRY['bundles']],features=FEATURES,classes=CLASSES,schema_version=REGISTRY['schema']['version'],registry_sha256=REGISTRY_SHA,primary=json.loads(setting['value']) if setting else None,production_ready=False,ae_enabled=False,b42='not_trained',live='extractor_not_qualified',limits=dict(max_rows=1000,max_bytes=MAX_BYTES),parity_ready=ready)
class Primary(Strict):
    bundle_id: str
    expected_revision: int = Field(ge=0)
    reason: str = Field(min_length=5,max_length=1000)
@router.put('/models/primary')
def primary(body: Primary,u=Depends(admin)):
    b=bundle(body.bundle_id)
    if not b or b['family']!='RF36': fail(422,'PRIMARY_RF36_REQUIRED','ระยะนี้กำหนด RF36 เป็น primary เท่านั้น')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        old=c.execute("SELECT value FROM settings WHERE key='primary'").fetchone()
        before=json.loads(old['value']) if old else dict(revision=0)
        if before['revision']!=body.expected_revision: fail(409,'REVISION_CONFLICT','การตั้งค่าเปลี่ยนแล้ว กรุณาโหลดใหม่')
        value=dict(bundle_id=body.bundle_id,revision=before['revision']+1,updated_at=now())
        c.execute("INSERT OR REPLACE INTO settings VALUES('primary',?)",(dump(value),))
        audit(c,u['id'],'primary.changed',body.bundle_id,dict(before=before,after=value,reason=body.reason))
    return value

def parse_dataset(raw, name):
    def unique_keys(pairs):
        result={}
        for key,value in pairs:
            if key in result: raise ValueError('พบ JSON key ซ้ำ: '+key)
            result[key]=value
        return result
    try:
        if name.lower().endswith('.json'):
            obj=json.loads(raw,object_pairs_hook=unique_keys)
            if set(obj)!={'columns','rows'} or not isinstance(obj['columns'],list) or not isinstance(obj['rows'],list): raise ValueError('JSON ต้องมี columns และ rows เท่านั้น')
            header,rows=obj['columns'],obj['rows']
        elif name.lower().endswith('.csv'):
            reader=csv.reader(io.StringIO(raw.decode('utf-8-sig')),strict=True)
            header=next(reader)
            rows=list(reader)
        else: fail(415,'FORMAT_UNSUPPORTED','รองรับ CSV UTF-8 หรือ JSON columns/rows')
        if len(header)!=115 or len(set(header))!=115 or set(header)!=set(FEATURES):
            fail(422,'FEATURE_SCHEMA_MISMATCH','ต้องมีชื่อ features ตรง schema ครบ 115 คอลัมน์ โดยแยกเวลา IP และ labels เป็น sidecar',dict(missing=[f for f in FEATURES if f not in header],extra=[f for f in header if f not in FEATURES]))
        if not 1<=len(rows)<=1000: fail(422,'ROW_LIMIT','รับข้อมูล 1–1,000 แถวต่อไฟล์')
        order=[header.index(f) for f in FEATURES]
        values=[];errors=[]
        for index,row in enumerate(rows,1):
            if not isinstance(row,list) or len(row)!=115:
                errors.append(dict(row_index=index,message='จำนวนค่าไม่เท่ากับ 115'));continue
            clean=[]
            for j in order:
                try:
                    if row[j] is None or isinstance(row[j],bool): raise ValueError()
                    x=float(row[j])
                    if not math.isfinite(x) or abs(x)>3.4028234663852886e38: raise ValueError()
                    clean.append(x)
                except (ValueError,TypeError,OverflowError):
                    if len(errors)<20: errors.append(dict(row_index=index,column=header[j],message='ต้องเป็นตัวเลข finite float32'))
            values.append(clean)
        if errors: fail(422,'INVALID_FEATURE_VALUES','ประเมินไม่ได้: พบแถวเสีย ไม่มีการเติมค่าหรือส่งเข้าโมเดล',errors)
        return values
    except (UnicodeError,ValueError,TypeError,KeyError,StopIteration,csv.Error) as exc:
        fail(422,'DATASET_PARSE_ERROR','อ่านไฟล์ไม่ได้ กรุณาตรวจ encoding และรูปแบบข้อมูล: '+str(exc)[:160])
@router.post('/datasets',status_code=201)
async def upload(request: Request,filename: str=Query(min_length=1,max_length=180),source: Literal['upload_unverified','synthetic']='upload_unverified',u=Depends(write_user)):
    raw=bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw)>MAX_BYTES: fail(413,'BYTE_LIMIT','ไฟล์ใหญ่เกิน 8 MiB')
    rows=parse_dataset(bytes(raw),filename)
    identifier=uid();canonical=dump(rows).encode()
    path=DATA/'datasets'/(identifier+'.json')
    path.write_bytes(canonical)
    try:
        with db() as c:
            c.execute('INSERT INTO datasets VALUES(?,?,?,?,?,?,?,?,?,?)',(identifier,u['id'],u['site'],Path(filename).name,hashlib.sha256(raw).hexdigest(),hashlib.sha256(canonical).hexdigest(),source,len(rows),len(raw),now()))
            audit(c,u['id'],'dataset.validated',identifier,dict(rows=len(rows),source=source))
    except BaseException:
        path.unlink(missing_ok=True);raise
    return dict(id=identifier,name=Path(filename).name,rows=len(rows),sha256=hashlib.sha256(raw).hexdigest(),source=source,status='validated',preview=[dict(row_index=i+1,features=r[:6]) for i,r in enumerate(rows[:3])],missing_metadata=['event_time','ip','mac'],columns=115)
@router.get('/datasets/{identifier}')
def dataset(identifier: str,u=Depends(actor)):
    with db() as c: return owned(c,'datasets',identifier,u)

class AnalysisCreate(Strict):
    dataset_id: str
    mode: Literal['primary','comparison']='primary'
    bundle_ids: list[str] = Field(min_length=1,max_length=3)
    idempotency_key: str = Field(min_length=8,max_length=128)
def summarize(c, job):
    runs=[dict(r) for r in c.execute('SELECT * FROM runs WHERE analysis_id=? ORDER BY CASE family WHEN \'RF36\' THEN 0 WHEN \'RF44\' THEN 1 ELSE 2 END',(job['id'],))]
    for r in runs:
        r['snapshot']=json.loads(r['snapshot']);r.pop('claim',None)
        r['alert_rows']=sum(json.loads(p['payload'])['is_alert'] for p in c.execute('SELECT payload FROM predictions WHERE run_id=?',(r['id'],)))
    states=[r['status'] for r in runs]
    primary=next(r for r in runs if r['snapshot']['id']==job['primary_bundle'])
    status='running' if 'running' in states else 'queued' if 'queued' in states else 'completed' if all(s=='completed' for s in states) else 'cancelled' if job['cancel'] else 'partial' if primary['status']=='completed' else 'failed'
    c.execute('UPDATE analyses SET status=? WHERE id=?',(status,job['id']))
    d=dict(c.execute('SELECT name,source,rows,sha256 FROM datasets WHERE id=?',(job['dataset_id'],)).fetchone())
    return {**job,'status':status,'dataset':d,'runs':runs,'primary_available':primary['status']=='completed','complete_models':sum(s=='completed' for s in states),'alert_rows':primary['alert_rows'] if primary['status']=='completed' else None}
@router.post('/analyses',status_code=201)
def create_analysis(body: AnalysisCreate,u=Depends(write_user)):
    if not models()['parity_ready']: fail(503,'ADAPTER_NOT_VERIFIED','ยังไม่ผ่านการตรวจ serving parity ของรุ่นนี้')
    selected=[bundle(b) for b in body.bundle_ids]
    families=[b['family'] for b in selected if b]
    required={'RF36'} if body.mode=='primary' else {'RF36','RF44','XGBoost44'}
    if len(families)!=len(required) or set(families)!=required: fail(422,'BUNDLE_SELECTION_INVALID','เลือกหนึ่ง fold ต่อโมเดล และต้องมี RF36 primary')
    request_sha=digest(body.model_dump(exclude={'idempotency_key'}))
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        owned(c,'datasets',body.dataset_id,u)
        previous=c.execute('SELECT * FROM analyses WHERE owner=? AND idempotency_key=?',(u['id'],body.idempotency_key)).fetchone()
        if previous:
            if previous['request_sha']!=request_sha: fail(409,'IDEMPOTENCY_CONFLICT','รหัสคำขอนี้ถูกใช้กับข้อมูลอื่นแล้ว')
            return summarize(c,dict(previous))
        identifier=uid();stamp=now();primary=next(b['id'] for b in selected if b['family']=='RF36')
        c.execute('INSERT INTO analyses VALUES(?,?,?,?,?,?,?,?,?,?,?,0)',(identifier,body.dataset_id,u['id'],u['site'],body.mode,'queued',primary,body.idempotency_key,request_sha,stamp,stamp))
        for b in selected:
            c.execute("INSERT INTO runs(id,analysis_id,family,snapshot,status,updated_at) VALUES(?,?,?,?,'queued',?)",(uid(),identifier,b['family'],dump(snapshot(b)),stamp))
        audit(c,u['id'],'analysis.created',identifier,dict(dataset_id=body.dataset_id,bundles=body.bundle_ids))
        return summarize(c,dict(c.execute('SELECT * FROM analyses WHERE id=?',(identifier,)).fetchone()))
@router.get('/analyses')
def analyses(u=Depends(actor)):
    with db() as c:
        rows=c.execute("SELECT DISTINCT a.* FROM analyses a LEFT JOIN tasks t ON t.analysis_id=a.id LEFT JOIN analysis_readers ar ON ar.analysis_id=a.id WHERE a.site=? AND (a.owner=? OR ?='admin' OR t.assignee=? OR ar.user_id=?) ORDER BY a.created_at DESC LIMIT 100",(u['site'],u['id'],u['role'],u['id'],u['id'])).fetchall()
        return dict(items=[summarize(c,dict(r)) for r in rows])
@router.get('/analyses/{identifier}')
def analysis(identifier: str,u=Depends(actor)):
    with db() as c: return summarize(c,owned(c,'analyses',identifier,u))
class ReaderGrant(Strict):
    user_id: str
@router.get('/analyses/{identifier}/readers')
def readers(identifier: str,u=Depends(admin)):
    with db() as c:
        owned(c,'analyses',identifier,u)
        return dict(items=[dict(r) for r in c.execute('SELECT ar.user_id,u.username,ar.created_at FROM analysis_readers ar JOIN users u ON u.id=ar.user_id WHERE ar.analysis_id=? ORDER BY ar.created_at',(identifier,))])
@router.post('/analyses/{identifier}/readers')
def grant_reader(identifier: str,body: ReaderGrant,u=Depends(admin)):
    with db() as c:
        owned(c,'analyses',identifier,u)
        if not c.execute('SELECT 1 FROM users WHERE id=? AND site=? AND disabled=0',(body.user_id,u['site'])).fetchone(): fail(422,'READER_INVALID','เลือกบัญชีใน site เดียวกัน')
        c.execute('INSERT OR IGNORE INTO analysis_readers VALUES(?,?,?,?)',(identifier,body.user_id,u['id'],now()))
        audit(c,u['id'],'analysis.reader_granted',identifier,dict(user_id=body.user_id))
    return dict(granted=True)
@router.delete('/analyses/{identifier}/readers/{reader_id}')
def revoke_reader(identifier: str,reader_id: str,u=Depends(admin)):
    with db() as c:
        owned(c,'analyses',identifier,u)
        c.execute('DELETE FROM analysis_readers WHERE analysis_id=? AND user_id=?',(identifier,reader_id))
        audit(c,u['id'],'analysis.reader_revoked',identifier,dict(user_id=reader_id))
    return dict(revoked=True)
def result_snapshot(c,job,offset,limit):
    identifier=job['id']
    maps={r['family']:{p['row_index']:json.loads(p['payload']) for p in c.execute('SELECT row_index,payload FROM predictions WHERE run_id=?',(r['id'],))} if r['status']=='completed' else {} for r in job['runs']}
    items=[]
    for i in range(offset+1,min(job['dataset']['rows'],offset+limit)+1):
        cells={r['family']:maps[r['family']].get(i) for r in job['runs']}
        complete=all(p is not None for p in cells.values())
        verdicts=[p['is_alert'] for p in cells.values() if p]
        candidates=[p['attack_candidate_class_id'] for p in cells.values() if p and p['is_alert']]
        type_agreement=(len(set(candidates))==1) if complete and len(cells)==3 and len(candidates)>=2 else None
        task=c.execute('SELECT id,state,disposition FROM tasks WHERE analysis_id=? AND row_index=?',(identifier,i)).fetchone()
        items.append(dict(row_index=i,source=job['dataset']['source'],models=cells,complete=complete,available_models=[f for f,p in cells.items() if p],all_required_complete=complete,alert_agreement=len(set(verdicts))==1 if complete and len(cells)==3 else None,type_agreement_when_alerting=type_agreement,alert_disagreement=len(set(verdicts))>1 if complete and len(cells)==3 else None,type_disagreement=None if type_agreement is None else not type_agreement,task=dict(task) if task else None))
    return dict(items=items,total=job['dataset']['rows'],offset=offset,limit=limit,dataset_id=job['dataset_id'],no_ground_truth=True)
@router.get('/analyses/{identifier}/rows')
def results(identifier: str,offset: int=Query(default=0,ge=0),limit: int=Query(default=100,ge=1,le=1000),u=Depends(actor)):
    with db() as c:
        job=summarize(c,owned(c,'analyses',identifier,u))
        return result_snapshot(c,job,offset,limit)
@router.post('/analyses/{identifier}/cancel')
def cancel(identifier: str,u=Depends(write_user)):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');job=owned(c,'analyses',identifier,u)
        if job['owner']!=u['id'] and u['role']!='admin': fail(403,'MANAGE_FORBIDDEN','เฉพาะเจ้าของงานหรือ admin ยกเลิกงานได้')
        if summarize(c,job)['status'] in TERMINAL: fail(409,'ALREADY_TERMINAL','งานสิ้นสุดแล้ว')
        c.execute('UPDATE analyses SET cancel=1,updated_at=? WHERE id=?',(now(),identifier))
        c.execute("UPDATE runs SET status='cancelled',updated_at=? WHERE analysis_id=? AND status='queued'",(now(),identifier))
        audit(c,u['id'],'analysis.cancel_requested',identifier)
    return dict(status='cancel_requested',committed_results_preserved=True)
@router.post('/runs/{identifier}/retry')
def retry(identifier: str,u=Depends(write_user)):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM runs WHERE id=?',(identifier,)).fetchone()
        if not r: fail(404,'NOT_FOUND','ไม่พบ model run')
        job=owned(c,'analyses',r['analysis_id'],u)
        if job['owner']!=u['id'] and u['role']!='admin': fail(403,'MANAGE_FORBIDDEN','เฉพาะเจ้าของงานหรือ admin ลองงานใหม่ได้')
        if r['status'] not in {'failed','cancelled'}: fail(409,'RETRY_NOT_ALLOWED','ลองใหม่ได้เฉพาะสมาชิกที่ล้มเหลวหรือยกเลิก')
        if json.loads(r['snapshot'])!=snapshot(bundle(json.loads(r['snapshot'])['id'])): fail(409,'SERVING_RELEASE_CHANGED','รุ่นที่ตรึงไว้เปลี่ยนแล้ว กรุณาสร้างงานใหม่')
        c.execute('UPDATE analyses SET cancel=0 WHERE id=?',(r['analysis_id'],))
        c.execute("UPDATE runs SET status='queued',claim=NULL,error=NULL,updated_at=? WHERE id=?",(now(),identifier))
        audit(c,u['id'],'run.retry',identifier,dict(previous_attempt=r['attempt']))
    return dict(status='queued',checkpoints_preserved=True)

@router.get('/review-queue')
def tasks(u=Depends(actor)):
    with db() as c:
        rows=c.execute("SELECT t.*,a.owner,d.name,d.source FROM tasks t JOIN analyses a ON a.id=t.analysis_id JOIN datasets d ON d.id=a.dataset_id WHERE a.site=? AND (a.owner=? OR ?='admin' OR t.assignee=?) ORDER BY t.updated_at DESC LIMIT 500",(u['site'],u['id'],u['role'],u['id'])).fetchall()
        return dict(items=[dict(r) for r in rows])
class TaskChange(Strict):
    expected_revision: int = Field(ge=0)
    state: Literal['open','acknowledged','in_progress','closed']
    disposition: Literal['confirmed_attack','false_positive','uncertain'] | None = None
    assignee: str | None = None
    note: str = Field(min_length=5,max_length=4000)
    due_at: str | None = None
    runbook_checks: list[Literal['check_source','check_context','collect_evidence','record_decision']] = Field(default_factory=list,max_length=4)
@router.get('/review-queue/{identifier}')
def task_detail(identifier: str,u=Depends(actor)):
    with db() as c:
        r=c.execute('SELECT t.*,a.owner,d.name,d.source FROM tasks t JOIN analyses a ON a.id=t.analysis_id JOIN datasets d ON d.id=a.dataset_id WHERE t.id=?',(identifier,)).fetchone()
        if not r: fail(404,'NOT_FOUND','ไม่พบรายการทบทวน')
        owned(c,'analyses',r['analysis_id'],u)
        events=[dict(e) | dict(payload=json.loads(e['payload'])) for e in c.execute('SELECT * FROM task_events WHERE task_id=? ORDER BY revision DESC',(identifier,))]
        return dict(**dict(r),events=events)
@router.patch('/review-queue/{identifier}')
def change_task(identifier: str,body: TaskChange,u=Depends(write_user)):
    if body.state=='closed' and not body.disposition: fail(422,'DISPOSITION_REQUIRED','กรุณาระบุผลวินิจฉัยก่อนปิดรายการ')
    if body.due_at:
        try:
            if datetime.fromisoformat(body.due_at).tzinfo is None: raise ValueError()
        except ValueError: fail(422,'DUE_AT_INVALID','กำหนดส่งต้องเป็นเวลาที่ระบุ timezone')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM tasks WHERE id=?',(identifier,)).fetchone()
        if not r: fail(404,'NOT_FOUND','ไม่พบรายการทบทวน')
        job=owned(c,'analyses',r['analysis_id'],u)
        if job['owner']!=u['id'] and u['role']!='admin' and r['assignee']!=u['id']: fail(403,'REVIEW_FORBIDDEN','รายการนี้ไม่ได้มอบหมายให้คุณทบทวน')
        if r['revision']!=body.expected_revision: fail(409,'REVISION_CONFLICT','มีผู้แก้ไขรายการนี้แล้ว กรุณาโหลดข้อมูลใหม่')
        if body.assignee and not c.execute("SELECT 1 FROM users WHERE id=? AND site=? AND role IN ('analyst','admin') AND disabled=0",(body.assignee,u['site'])).fetchone(): fail(422,'ASSIGNEE_INVALID','ผู้รับผิดชอบต้องเป็น analyst หรือ admin ใน site เดียวกัน')
        revision=r['revision']+1
        c.execute('UPDATE tasks SET state=?,disposition=?,assignee=?,note=?,revision=?,due_at=?,updated_at=? WHERE id=?',(body.state,body.disposition,body.assignee,body.note,revision,body.due_at,now(),identifier))
        c.execute('INSERT INTO task_events VALUES(?,?,?,?,?,?)',(uid(),identifier,revision,u['id'],dump(body.model_dump()),now()))
        audit(c,u['id'],'review.updated',identifier,dict(revision=revision))
    return task_detail(identifier,u)

@router.get('/health')
def health():
    with db() as c:
        counts={r['status']:r['n'] for r in c.execute('SELECT status,COUNT(*) n FROM runs GROUP BY status')}
    return dict(api='ready',database='ready',storage='ready',runtime_exists=RF_PYTHON.is_file(),queue='durable_sqlite_single_host',runs=counts,production_ready=False,live_enabled=False,ae_enabled=False,server_time=now(),scope='loopback_local',registry_sha256=REGISTRY_SHA)
@router.get('/audit')
def audit_list(u=Depends(admin)):
    with db() as c:
        rows=c.execute('SELECT * FROM audit WHERE actor IS NULL OR actor IN (SELECT id FROM users WHERE site=?) ORDER BY created_at DESC LIMIT 200',(u['site'],)).fetchall()
        return dict(items=[dict(r) | dict(payload=json.loads(r['payload'])) for r in rows])
@router.get('/evaluations/historical')
def historical():
    return dict(source='rf36_rf44_xgb44_detailed_review_2026-11-02_v1',provenance='development EVAL reused; not independent confirmation',production_ready=False,metrics=[dict(family='RF36',fp=337,fn=20,fpr=1.1759,recall=99.9933,gated_accuracy=99.5752),dict(family='RF44',fp=334,fn=20,fpr=1.1655,recall=99.9933,gated_accuracy=99.5795),dict(family='XGBoost44',fp=483,fn=4,fpr=1.6854,recall=99.9987,gated_accuracy=94.1939)],rows=326999,benign=28658,attacks=298341,known_issue='XGBoost44 Mirai SYN → UDP: 16,246 rows; 16,237 in same-input group')

# Immutable, expiring report snapshots; access is checked again at download.
with db() as c:
    c.execute('CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY, owner TEXT NOT NULL, site TEXT NOT NULL, analysis_id TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL)')
class ReportCreate(Strict):
    analysis_id: str
@router.post('/reports',status_code=201)
def create_report(body: ReportCreate,u=Depends(actor)):
    identifier=uid();expires=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        job=summarize(c,owned(c,'analyses',body.analysis_id,u))
        if job['status'] not in TERMINAL: fail(409,'REPORT_NOT_FINAL','รอให้งานสิ้นสุดก่อนสร้างรายงาน snapshot')
        rows=result_snapshot(c,job,0,1000)
        reviews=[dict(r) for r in c.execute('SELECT * FROM tasks WHERE analysis_id=? ORDER BY row_index',(body.analysis_id,))]
        for t in reviews:
            t['events']=[dict(e)|dict(payload=json.loads(e['payload'])) for e in c.execute('SELECT * FROM task_events WHERE task_id=? ORDER BY revision',(t['id'],))]
        payload=dict(version='it-console-report-v1',created_at=now(),analysis=job,rows=rows['items'],reviews=reviews,dataset_sha256=job['dataset']['sha256'],source=job['dataset']['source'],metrics=None,metrics_reason='ไม่มี ground-truth labels ที่ผ่านการผูกแถว',production_ready=False,notes=['เวลาที่แสดงคือเวลาระบบ ไม่ใช่เวลาทราฟฟิก','ไม่มีการสร้าง IP/MAC หรือทำ automatic blocking'])
        c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?,?)',(identifier,u['id'],u['site'],body.analysis_id,dump(payload),now(),expires))
        audit(c,u['id'],'report.created',identifier,dict(analysis_id=body.analysis_id))
    return dict(id=identifier,expires_at=expires)
@router.get('/reports')
def reports(u=Depends(actor)):
    with db() as c: return dict(items=[dict(r) for r in c.execute("SELECT id,analysis_id,created_at,expires_at FROM reports WHERE site=? AND (owner=? OR ?='admin') ORDER BY created_at DESC LIMIT 100",(u['site'],u['id'],u['role']))])
@router.get('/reports/{identifier}/download')
def download(identifier: str,u=Depends(actor)):
    with db() as c:
        report=owned(c,'reports',identifier,u)
        owned(c,'analyses',report['analysis_id'],u)
        if report['expires_at']<now(): fail(410,'REPORT_EXPIRED','รายงานหมดอายุแล้ว กรุณาสร้าง snapshot ใหม่')
        audit(c,u['id'],'report.downloaded',identifier)
    return JSONResponse(json.loads(report['payload']),headers={'Content-Disposition':f'attachment; filename="iot-analysis-{identifier[:12]}.json"'})

