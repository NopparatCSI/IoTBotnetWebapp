from __future__ import annotations
import csv
import hashlib
import io
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse, FileResponse, Response
from pydantic import Field
from .store import APP, ROOT, DATA, FEATURES, CLASSES, REGISTRY, REGISTRY_SHA, TERMINAL, db, dump, digest, uid, now, audit, bundle, snapshot
from ..common import RF_PYTHON
from .access import REVIEW_READ_SCOPE, actor, fail, permit, require, review_scope_params
from .accounts import Strict, router as accounts_router
from .notifications import inbox_actor, review_schedule_changed, router as notifications_router

router = APIRouter(prefix='/api/v1')
router.include_router(accounts_router)
router.include_router(notifications_router)
MAX_BYTES = 8 * 1024 * 1024
admin = permit('user.manage')

PageLimit = Annotated[int, Query(ge=1, le=500)]
PageOffset = Annotated[int, Query(ge=0)]
ListQuery = Annotated[str, Query(max_length=150)]
AnalysisState = Literal['queued','running','completed','partial','failed','cancelled']
ReviewState = Literal['active','mine','open','acknowledged','in_progress','closed']
ANALYSIS_READ_SCOPE = """a.site=? AND
    (a.owner=? OR ?='admin' OR EXISTS(SELECT 1 FROM tasks t WHERE t.analysis_id=a.id AND t.assignee=?)
     OR EXISTS(SELECT 1 FROM analysis_readers ar WHERE ar.analysis_id=a.id AND ar.user_id=?))"""
ANALYSIS_STATUS_SQL = """(SELECT CASE WHEN SUM(r.status='running')>0 THEN 'running'
    WHEN SUM(r.status='queued')>0 THEN 'queued'
    WHEN SUM(r.status='completed')=COUNT(*) THEN 'completed'
    WHEN a.cancel THEN 'cancelled'
    WHEN SUM(r.status='completed' AND r.family='RF36')>0 THEN 'partial' ELSE 'failed' END
    FROM runs r WHERE r.analysis_id=a.id)"""

def profile(c, site):
    setting = c.execute('SELECT value FROM settings WHERE key=?', ('primary:'+site,)).fetchone()
    if setting is None and site == 'local-site':
        setting = c.execute("SELECT value FROM settings WHERE key='primary'").fetchone()
    return json.loads(setting['value']) if setting else None

def owned(c, table, identifier, u, *, allow_assignment=True):
    assert table in {'datasets','analyses','reports'}
    r=c.execute(f'SELECT * FROM {table} WHERE id=? AND site=?', (identifier,u['site'])).fetchone()
    allowed=r and (r['owner']==u['id'] or u['role']=='admin')
    if r and table=='analyses' and not allowed:
        allowed=allow_assignment and 'review.update' in u['permissions'] and bool(c.execute('SELECT 1 FROM tasks WHERE analysis_id=? AND assignee=?', (identifier,u['id'])).fetchone())
        if not allowed:
            allowed=bool(c.execute('SELECT 1 FROM analysis_readers WHERE analysis_id=? AND user_id=?',(identifier,u['id'])).fetchone())
    if not allowed: fail(404,'NOT_FOUND','ไม่พบรายการนี้ในขอบเขตสิทธิ์ของคุณ')
    return dict(r)

def can_export(c, job, u):
    if 'report.export' in u['permissions']:
        return u['role'] == 'admin' or job['owner'] == u['id'] or bool(c.execute(
            'SELECT 1 FROM analysis_readers WHERE analysis_id=? AND user_id=?', (job['id'], u['id'])).fetchone())
    return bool(c.execute('''SELECT 1 FROM analysis_exporters e JOIN analysis_readers r
        ON r.analysis_id=e.analysis_id AND r.user_id=e.user_id
        WHERE e.analysis_id=? AND e.user_id=? AND e.expires_at>?''', (job['id'], u['id'], now())).fetchone())

def export_analysis(c, identifier, u):
    job = owned(c, 'analyses', identifier, u, allow_assignment=False)
    if not can_export(c, job, u):
        fail(403, 'EXPORT_FORBIDDEN', 'บัญชีนี้ไม่มีสิทธิ์ส่งออกงานนี้')
    return job

@router.get('/examples/synthetic-mixed.csv')
def synthetic_example(u=Depends(actor)):
    return FileResponse(APP/'examples/synthetic-mixed-inputs.csv',media_type='text/csv; charset=utf-8',filename='synthetic-mixed-inputs.csv',headers={'X-Data-Source':'synthetic'})

@router.get('/examples/template.csv')
def input_template(u=Depends(actor)):
    stream = io.StringIO()
    csv.writer(stream).writerow(FEATURES)
    return Response(stream.getvalue(), media_type='text/csv', headers={'Content-Disposition':'attachment; filename="iot-template.csv"'})

def parity_ready():
    proof = APP/'releases/it-console-v1/parity-report.json'
    verified = json.loads(proof.read_text('utf-8')) if proof.exists() else {}
    return (verified.get('registry_sha256') == REGISTRY_SHA and verified.get('passed') is True
            and verified.get('inference_sha256') == hashlib.sha256((APP/'backend/console/inference.py').read_bytes()).hexdigest())

@router.get('/analysis-profile')
def analysis_profile(u=Depends(permit('analysis.create'))):
    with db() as c:
        configured = profile(c, u['site']) is not None
    return {'configured': configured, 'name': 'RF36', 'parity_ready': parity_ready()}

@router.get('/models')
def models(u=Depends(permit('model.detail.read'))):
    ready = parity_ready()
    with db() as c:
        setting = profile(c, u['site'])
    return dict(bundles=[{k:v for k,v in b.items() if k!='model_path'} | dict(offline_ready=ready,production_ready=False) for b in REGISTRY['bundles']],features=FEATURES,classes=CLASSES,schema_version=REGISTRY['schema']['version'],registry_sha256=REGISTRY_SHA,primary=setting,production_ready=False,ae_enabled=False,b42='not_trained',live='extractor_not_qualified',limits=dict(max_rows=1000,max_bytes=MAX_BYTES),parity_ready=ready)

@router.get('/comparison-options')
def comparison_options(u=Depends(permit('comparison.run'))):
    return {'bundles': [{k:b[k] for k in ('id','family','fold','threshold')} for b in REGISTRY['bundles']],
            'parity_ready': parity_ready()}
class Primary(Strict):
    bundle_id: str
    expected_revision: int = Field(ge=0)
    reason: str = Field(min_length=5,max_length=1000)
@router.put('/models/primary')
def primary(body: Primary,u=Depends(permit('model.primary.change'))):
    b=bundle(body.bundle_id)
    if not b or b['family']!='RF36': fail(422,'PRIMARY_RF36_REQUIRED','ระยะนี้กำหนด RF36 เป็น primary เท่านั้น')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        before = profile(c, u['site']) or dict(revision=0)
        if before['revision']!=body.expected_revision: fail(409,'REVISION_CONFLICT','การตั้งค่าเปลี่ยนแล้ว กรุณาโหลดใหม่')
        value=dict(bundle_id=body.bundle_id,revision=before['revision']+1,updated_at=now())
        c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',('primary:'+u['site'],dump(value)))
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
async def upload(request: Request,filename: str=Query(min_length=1,max_length=180),source: Literal['upload_unverified','synthetic']='upload_unverified',purpose: Literal['primary','comparison']='primary',u=Depends(actor)):
    require(u, 'comparison.run' if purpose == 'comparison' else 'analysis.create')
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

def comparison_dataset(c, identifier, u):
    row = c.execute('''SELECT d.* FROM datasets d WHERE d.id=? AND d.site=? AND
        (d.owner=? OR ?='admin' OR EXISTS(SELECT 1 FROM dataset_comparators g
        WHERE g.dataset_id=d.id AND g.user_id=? AND g.expires_at>?))''',
                    (identifier,u['site'],u['id'],u['role'],u['id'],now())).fetchone()
    if row is None:
        fail(404,'NOT_FOUND','ไม่พบข้อมูลในขอบเขตเปรียบเทียบของคุณ')
    return row

@router.get('/comparison-datasets')
def comparison_datasets(u=Depends(permit('comparison.run'))):
    with db() as c:
        rows = c.execute('''SELECT d.id,d.name,d.source,d.rows FROM datasets d WHERE d.site=? AND
            (d.owner=? OR ?='admin' OR EXISTS(SELECT 1 FROM dataset_comparators g
            WHERE g.dataset_id=d.id AND g.user_id=? AND g.expires_at>?)) ORDER BY d.created_at DESC LIMIT 100''',
                         (u['site'],u['id'],u['role'],u['id'],now()))
        return {'items':[dict(r) for r in rows]}

class AnalysisCreate(Strict):
    dataset_id: str
    mode: Literal['primary','comparison']='primary'
    bundle_ids: list[str] = Field(default_factory=list,max_length=3)
    idempotency_key: str = Field(min_length=8,max_length=128)
def summarize(c, job, *, persist=True):
    runs=[dict(r) for r in c.execute('SELECT * FROM runs WHERE analysis_id=? ORDER BY CASE family WHEN \'RF36\' THEN 0 WHEN \'RF44\' THEN 1 ELSE 2 END',(job['id'],))]
    for r in runs:
        r['snapshot']=json.loads(r['snapshot']);r.pop('claim',None)
        r['alert_rows']=sum(json.loads(p['payload'])['is_alert'] for p in c.execute('SELECT payload FROM predictions WHERE run_id=?',(r['id'],)))
    states=[r['status'] for r in runs]
    primary=next(r for r in runs if r['snapshot']['id']==job['primary_bundle'])
    status='running' if 'running' in states else 'queued' if 'queued' in states else 'completed' if all(s=='completed' for s in states) else 'cancelled' if job['cancel'] else 'partial' if primary['status']=='completed' else 'failed'
    if persist:
        c.execute('UPDATE analyses SET status=? WHERE id=?',(status,job['id']))
    d=dict(c.execute('SELECT name,source,rows,sha256 FROM datasets WHERE id=?',(job['dataset_id'],)).fetchone())
    return {**job,'status':status,'dataset':d,'runs':runs,'primary_available':primary['status']=='completed','complete_models':sum(s=='completed' for s in states),'alert_rows':primary['alert_rows'] if primary['status']=='completed' else None}
@router.post('/analyses',status_code=201)
def create_analysis(body: AnalysisCreate,u=Depends(actor)):
    require(u, 'comparison.run' if body.mode == 'comparison' else 'analysis.create')
    request_sha=digest(body.model_dump(exclude={'idempotency_key'}))
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if body.mode == 'comparison':
            comparison_dataset(c,body.dataset_id,u)
        else:
            owned(c,'datasets',body.dataset_id,u)
        previous=c.execute('SELECT * FROM analyses WHERE owner=? AND site=? AND idempotency_key=?',(u['id'],u['site'],body.idempotency_key)).fetchone()
        if previous:
            if previous['request_sha']!=request_sha: fail(409,'IDEMPOTENCY_CONFLICT','รหัสคำขอนี้ถูกใช้กับข้อมูลอื่นแล้ว')
            return summarize(c,dict(previous))
        if not parity_ready():
            fail(503,'ADAPTER_NOT_VERIFIED','ยังไม่ผ่านการตรวจ serving parity ของรุ่นนี้')
        configured = None
        if body.mode == 'primary':
            configured = profile(c, u['site'])
            if not configured:
                fail(409,'PRIMARY_NOT_CONFIGURED','กรุณาให้ผู้ดูแลกำหนดชุดตรวจสำหรับ site นี้')
            if body.bundle_ids and body.bundle_ids != [configured['bundle_id']]:
                fail(422,'PROFILE_MISMATCH','งาน IT ใช้ชุดตรวจที่ผู้ดูแลกำหนด')
            selected = [bundle(configured['bundle_id'])]
            required = {'RF36'}
        else:
            selected = [bundle(b) for b in body.bundle_ids]
            required = {'RF36','RF44','XGBoost44'}
        families = [b['family'] for b in selected if b]
        if len(selected) != len(required) or len(families) != len(required) or set(families) != required:
            fail(422,'BUNDLE_SELECTION_INVALID','ชุดตรวจต้องมี RF36 และระบุหนึ่ง fold ต่อโมเดลที่ใช้')
        identifier=uid();stamp=now();primary=next(b['id'] for b in selected if b['family']=='RF36')
        c.execute('''INSERT INTO analyses(id,dataset_id,owner,site,mode,status,primary_bundle,idempotency_key,request_sha,created_at,updated_at,profile_revision)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',(identifier,body.dataset_id,u['id'],u['site'],body.mode,'queued',primary,body.idempotency_key,request_sha,stamp,stamp,configured['revision'] if configured else None))
        for b in selected:
            c.execute("INSERT INTO runs(id,analysis_id,family,snapshot,status,updated_at) VALUES(?,?,?,?,'queued',?)",(uid(),identifier,b['family'],dump(snapshot(b)),stamp))
        audit(c,u['id'],'analysis.created',identifier,dict(dataset_id=body.dataset_id,bundles=[b['id'] for b in selected],profile_revision=configured['revision'] if configured else None))
        return summarize(c,dict(c.execute('SELECT * FROM analyses WHERE id=?',(identifier,)).fetchone()))
@router.get('/analyses')
def analyses(u=Depends(actor), q: ListQuery = '', status: AnalysisState | None = None,
             limit: PageLimit = 100, offset: PageOffset = 0):
    with db() as c:
        scope = 'FROM analyses a JOIN datasets d ON d.id=a.dataset_id WHERE '+ANALYSIS_READ_SCOPE
        scope += ' AND (instr(lower(d.name),lower(?))>0 OR instr(lower(a.id),lower(?))>0)'
        args = [*review_scope_params(u),q.strip(),q.strip()]
        if status:
            scope += ' AND '+ANALYSIS_STATUS_SQL+'=?'
            args.append(status)
        count = c.execute('SELECT COUNT(*) '+scope,args).fetchone()[0]
        rows = c.execute('SELECT a.* '+scope+' ORDER BY a.created_at DESC,a.id DESC LIMIT ? OFFSET ?',
                         (*args,limit,offset)).fetchall()
        return dict(items=[summarize(c,dict(r)) for r in rows],count=count)
@router.get('/analyses/{identifier}')
def analysis(identifier: str,u=Depends(actor)):
    with db() as c:
        job = owned(c,'analyses',identifier,u)
        return summarize(c,job) | {'can_export': can_export(c,job,u)}
class ReaderGrant(Strict):
    user_id: str

class ExportGrant(ReaderGrant):
    reason: str = Field(min_length=5,max_length=1000)
    days: int = Field(ge=1,le=30)

@router.get('/datasets/{identifier}/comparators')
def comparators(identifier: str, u=Depends(admin)):
    with db() as c:
        owned(c,'datasets',identifier,u)
        rows = c.execute('''SELECT g.user_id,u.username,g.expires_at FROM dataset_comparators g
            JOIN users u ON u.id=g.user_id WHERE g.dataset_id=? ORDER BY u.username''',(identifier,))
        return {'items':[dict(r) for r in rows]}

@router.put('/datasets/{identifier}/comparators')
def grant_comparison(identifier: str, body: ExportGrant, u=Depends(admin)):
    expires = (datetime.now(timezone.utc)+timedelta(days=body.days)).isoformat()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        owned(c,'datasets',identifier,u)
        if not c.execute('SELECT 1 FROM users WHERE id=? AND site=? AND disabled=0',(body.user_id,u['site'])).fetchone():
            fail(404,'NOT_FOUND','ไม่พบบัญชีใน site นี้')
        c.execute('INSERT OR REPLACE INTO dataset_comparators VALUES(?,?,?,?,?)',(identifier,body.user_id,u['id'],expires,body.reason))
        audit(c,u['id'],'dataset.comparison_granted',identifier,{'user_id':body.user_id,'reason':body.reason,'expires_at':expires})
    return {'expires_at':expires}

@router.delete('/datasets/{identifier}/comparators/{reader_id}')
def revoke_comparison(identifier: str, reader_id: str, u=Depends(admin)):
    with db() as c:
        owned(c,'datasets',identifier,u)
        c.execute('DELETE FROM dataset_comparators WHERE dataset_id=? AND user_id=?',(identifier,reader_id))
        audit(c,u['id'],'dataset.comparison_revoked',identifier,{'user_id':reader_id})
    return {'revoked':True}
@router.get('/analyses/{identifier}/readers')
def readers(identifier: str,u=Depends(admin)):
    with db() as c:
        owned(c,'analyses',identifier,u)
        return dict(items=[dict(r) for r in c.execute('''SELECT ar.user_id,u.username,ar.created_at,e.expires_at AS export_expires_at
            FROM analysis_readers ar JOIN users u ON u.id=ar.user_id LEFT JOIN analysis_exporters e
            ON e.analysis_id=ar.analysis_id AND e.user_id=ar.user_id WHERE ar.analysis_id=? ORDER BY ar.created_at''',(identifier,))])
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
        c.execute('DELETE FROM analysis_exporters WHERE analysis_id=? AND user_id=?',(identifier,reader_id))
        audit(c,u['id'],'analysis.reader_revoked',identifier,dict(user_id=reader_id))
    return dict(revoked=True)

@router.put('/analyses/{identifier}/exporters')
def grant_export(identifier: str, body: ExportGrant, u=Depends(admin)):
    expires = (datetime.now(timezone.utc)+timedelta(days=body.days)).isoformat()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        owned(c,'analyses',identifier,u)
        if not c.execute('''SELECT 1 FROM analysis_readers r JOIN users u ON u.id=r.user_id
            WHERE r.analysis_id=? AND r.user_id=? AND u.site=? AND u.disabled=0''',(identifier,body.user_id,u['site'])).fetchone():
            fail(422,'READER_REQUIRED','ต้องให้สิทธิ์อ่านแก่บัญชีใน site ก่อนส่งออก')
        c.execute('INSERT OR REPLACE INTO analysis_exporters VALUES(?,?,?,?,?,?)',
                  (identifier,body.user_id,u['id'],now(),expires,body.reason))
        audit(c,u['id'],'analysis.export_granted',identifier,{'user_id':body.user_id,'reason':body.reason,'expires_at':expires})
    return {'expires_at': expires}

@router.delete('/analyses/{identifier}/exporters/{reader_id}')
def revoke_export(identifier: str, reader_id: str, u=Depends(admin)):
    with db() as c:
        owned(c,'analyses',identifier,u)
        c.execute('DELETE FROM analysis_exporters WHERE analysis_id=? AND user_id=?',(identifier,reader_id))
        audit(c,u['id'],'analysis.export_revoked',identifier,{'user_id':reader_id})
    return {'revoked': True}
def result_snapshot(c,job,offset,limit,*,user=None):
    identifier=job['id']
    maps={r['family']:{p['row_index']:json.loads(p['payload']) for p in c.execute('SELECT row_index,payload FROM predictions WHERE run_id=?',(r['id'],))} if r['status']=='completed' else {} for r in job['runs']}
    task_sql = 'SELECT t.row_index,t.id,t.state,t.disposition FROM tasks t JOIN analyses a ON a.id=t.analysis_id WHERE t.analysis_id=? AND t.row_index BETWEEN ? AND ?'
    task_args = (identifier,offset+1,offset+limit)
    if user is not None:
        task_sql += ' AND '+REVIEW_READ_SCOPE
        task_args += review_scope_params(user)
    visible_tasks = {row['row_index']: {k: row[k] for k in ('id','state','disposition')}
                     for row in c.execute(task_sql,task_args)}
    items=[]
    for i in range(offset+1,min(job['dataset']['rows'],offset+limit)+1):
        cells={r['family']:maps[r['family']].get(i) for r in job['runs']}
        complete=all(p is not None for p in cells.values())
        verdicts=[p['is_alert'] for p in cells.values() if p]
        candidates=[p['attack_candidate_class_id'] for p in cells.values() if p and p['is_alert']]
        type_agreement=(len(set(candidates))==1) if complete and len(cells)==3 and len(candidates)>=2 else None
        items.append(dict(row_index=i,source=job['dataset']['source'],models=cells,complete=complete,available_models=[f for f,p in cells.items() if p],all_required_complete=complete,alert_agreement=len(set(verdicts))==1 if complete and len(cells)==3 else None,type_agreement_when_alerting=type_agreement,alert_disagreement=len(set(verdicts))>1 if complete and len(cells)==3 else None,type_disagreement=None if type_agreement is None else not type_agreement,task=visible_tasks.get(i)))
    return dict(items=items,total=job['dataset']['rows'],offset=offset,limit=limit,dataset_id=job['dataset_id'],no_ground_truth=True)
@router.get('/analyses/{identifier}/rows')
def results(identifier: str,offset: int=Query(default=0,ge=0),limit: int=Query(default=100,ge=1,le=1000),u=Depends(actor)):
    with db() as c:
        job=summarize(c,owned(c,'analyses',identifier,u))
        return result_snapshot(c,job,offset,limit,user=u)
@router.post('/analyses/{identifier}/cancel')
def cancel(identifier: str,u=Depends(actor)):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');job=owned(c,'analyses',identifier,u)
        require(u, 'comparison.run' if job['mode'] == 'comparison' else 'analysis.create')
        if job['owner']!=u['id'] and u['role']!='admin': fail(403,'MANAGE_FORBIDDEN','เฉพาะเจ้าของงานหรือ admin ยกเลิกงานได้')
        if summarize(c,job)['status'] in TERMINAL: fail(409,'ALREADY_TERMINAL','งานสิ้นสุดแล้ว')
        c.execute('UPDATE analyses SET cancel=1,updated_at=? WHERE id=?',(now(),identifier))
        c.execute("UPDATE runs SET status='cancelled',updated_at=? WHERE analysis_id=? AND status='queued'",(now(),identifier))
        audit(c,u['id'],'analysis.cancel_requested',identifier)
    return dict(status='cancel_requested',committed_results_preserved=True)
@router.post('/runs/{identifier}/retry')
def retry(identifier: str,u=Depends(actor)):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM runs WHERE id=?',(identifier,)).fetchone()
        if not r: fail(404,'NOT_FOUND','ไม่พบ model run')
        job=owned(c,'analyses',r['analysis_id'],u)
        require(u, 'comparison.run' if job['mode'] == 'comparison' else 'analysis.create')
        if job['owner']!=u['id'] and u['role']!='admin': fail(403,'MANAGE_FORBIDDEN','เฉพาะเจ้าของงานหรือ admin ลองงานใหม่ได้')
        if r['status'] not in {'failed','cancelled'}: fail(409,'RETRY_NOT_ALLOWED','ลองใหม่ได้เฉพาะสมาชิกที่ล้มเหลวหรือยกเลิก')
        if json.loads(r['snapshot'])!=snapshot(bundle(json.loads(r['snapshot'])['id'])): fail(409,'SERVING_RELEASE_CHANGED','รุ่นที่ตรึงไว้เปลี่ยนแล้ว กรุณาสร้างงานใหม่')
        c.execute('UPDATE analyses SET cancel=0 WHERE id=?',(r['analysis_id'],))
        c.execute("UPDATE runs SET status='queued',claim=NULL,error=NULL,updated_at=? WHERE id=?",(now(),identifier))
        audit(c,u['id'],'run.retry',identifier,dict(previous_attempt=r['attempt']))
    return dict(status='queued',checkpoints_preserved=True)

@router.get('/review-queue')
def tasks(u=Depends(actor), q: ListQuery = '', state: ReviewState | None = None,
          limit: PageLimit = 500, offset: PageOffset = 0,
          purpose: Literal['review','case'] = 'review'):
    if purpose == 'case':
        from .cases import case_actor
        case_actor(inbox_actor(u))
        if not {'case.create','case.update'}.intersection(u['permissions']):
            fail(403,'FORBIDDEN','บัญชีนี้ไม่มีสิทธิ์เลือกคำเตือนเข้าเคส')
    with db() as c:
        c.execute('BEGIN')
        scope = """FROM tasks t JOIN analyses a ON a.id=t.analysis_id JOIN datasets d ON d.id=a.dataset_id
            LEFT JOIN users person ON person.id=t.assignee AND person.site=a.site WHERE """+REVIEW_READ_SCOPE
        args = list(review_scope_params(u))
        if purpose == 'case':
            scope += ' AND NOT EXISTS(SELECT 1 FROM active_case_tasks ac WHERE ac.task_id=t.id)'
        totals = c.execute("""SELECT COUNT(*) AS total,
            COUNT(CASE WHEN t.state='open' THEN 1 END) AS open,
            COUNT(CASE WHEN t.state='acknowledged' THEN 1 END) AS acknowledged,
            COUNT(CASE WHEN t.state='in_progress' THEN 1 END) AS in_progress,
            COUNT(CASE WHEN t.state='closed' THEN 1 END) AS closed,
            COUNT(CASE WHEN t.state<>'closed' AND t.assignee=? THEN 1 END) AS mine_open,
            COUNT(CASE WHEN t.state<>'closed' AND julianday(t.due_at)<julianday(?) THEN 1 END) AS overdue
            """+scope,(u['id'],now(),*args)).fetchone()
        conditions = {'active':"t.state<>'closed'",'mine':'t.assignee=?'}
        if state:
            scope += ' AND '+conditions.get(state,'t.state=?')
            if state != 'active':
                args.append(u['id'] if state == 'mine' else state)
        if q.strip():
            scope += """ AND (instr(lower(d.name),lower(?))>0 OR instr(lower(t.id),lower(?))>0
                OR instr(lower(a.id),lower(?))>0 OR CAST(t.row_index AS TEXT)=?)"""
            args.extend([q.strip()]*4)
        count = c.execute('SELECT COUNT(*) '+scope,args).fetchone()[0]
        rows = c.execute('SELECT t.*,a.owner,d.name,d.source,person.username AS assignee_name '+scope+
                         " ORDER BY (t.state='closed'),t.updated_at DESC,t.id DESC LIMIT ? OFFSET ?",
                         (*args,limit,offset)).fetchall()
        return dict(items=[dict(r) for r in rows],count=count,summary=dict(totals))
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
        c.execute('BEGIN')
        r=c.execute('''SELECT t.*,a.owner,d.name,d.source,person.username AS assignee_name FROM tasks t
            JOIN analyses a ON a.id=t.analysis_id JOIN datasets d ON d.id=a.dataset_id
            LEFT JOIN users person ON person.id=t.assignee AND person.site=a.site
            WHERE t.id=? AND '''+REVIEW_READ_SCOPE,(identifier,*review_scope_params(u))).fetchone()
        if not r: fail(404,'NOT_FOUND','ไม่พบรายการทบทวน')
        events=[dict(e) | dict(payload=json.loads(e['payload'])) for e in c.execute('SELECT * FROM task_events WHERE task_id=? ORDER BY revision DESC',(identifier,))]
        evidence=c.execute("""SELECT p.payload FROM predictions p JOIN runs r ON r.id=p.run_id
            WHERE r.analysis_id=? AND r.family='RF36' AND r.status='completed' AND p.row_index=?""",
                           (r['analysis_id'],r['row_index'])).fetchone()
        return dict(**dict(r),events=events,evidence=json.loads(evidence['payload']) if evidence else None)
@router.patch('/review-queue/{identifier}')
def change_task(identifier: str,body: TaskChange,u=Depends(permit('review.update'))):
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
        if body.assignee != r['assignee'] or body.due_at != r['due_at']:
            require(u, 'review.assign')
        if body.assignee and body.assignee != r['assignee'] and not c.execute("SELECT 1 FROM users WHERE id=? AND site=? AND role IN ('analyst','admin') AND disabled=0 AND must_change=0",(body.assignee,u['site'])).fetchone(): fail(422,'ASSIGNEE_INVALID','ผู้รับผิดชอบต้องเป็น analyst หรือ admin ใน site เดียวกัน')
        revision=r['revision']+1
        c.execute('UPDATE tasks SET state=?,disposition=?,assignee=?,note=?,revision=?,due_at=?,updated_at=? WHERE id=?',(body.state,body.disposition,body.assignee,body.note,revision,body.due_at,now(),identifier))
        c.execute('INSERT INTO task_events VALUES(?,?,?,?,?,?)',(uid(),identifier,revision,u['id'],dump(body.model_dump()),now()))
        audit(c,u['id'],'review.updated',identifier,dict(revision=revision))
        if body.assignee != r['assignee'] or body.due_at != r['due_at']:
            review_schedule_changed(c, job['site'], identifier, revision, body.assignee, body.assignee != r['assignee'])
        # The previous assignee can legitimately lose read access in this mutation.
        if not c.execute('SELECT 1 FROM tasks t JOIN analyses a ON a.id=t.analysis_id WHERE t.id=? AND '+REVIEW_READ_SCOPE,
                         (identifier,*review_scope_params(u))).fetchone():
            return dict(id=identifier, revision=revision, access_lost=True)
    return task_detail(identifier,u)

@router.get('/health')
def health(u=Depends(permit('system.read'))):
    with db() as c:
        counts={r['status']:r['n'] for r in c.execute('SELECT r.status,COUNT(*) n FROM runs r JOIN analyses a ON a.id=r.analysis_id WHERE a.site=? GROUP BY r.status',(u['site'],))}
    return dict(api='ready',database='ready',storage='ready' if (DATA/'datasets').is_dir() else 'unavailable',runtime_exists=RF_PYTHON.is_file(),queue='durable_sqlite_single_host',runs=counts,production_ready=False,live_enabled=False,ae_enabled=False,server_time=now(),scope='loopback_local',registry_sha256=REGISTRY_SHA)
@router.get('/audit')
def audit_list(u=Depends(admin)):
    with db() as c:
        rows=c.execute('SELECT * FROM audit WHERE site=? ORDER BY created_at DESC LIMIT 200',(u['site'],)).fetchall()
        return dict(items=[dict(r) | dict(payload=json.loads(r['payload'])) for r in rows])
@router.get('/evaluations/historical')
def historical(u=Depends(permit('model.detail.read'))):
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
        job=summarize(c,export_analysis(c,body.analysis_id,u))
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
    with db() as c:
        rows = c.execute("SELECT id,analysis_id,created_at,expires_at FROM reports WHERE site=? AND (owner=? OR ?='admin') ORDER BY created_at DESC LIMIT 100",(u['site'],u['id'],u['role']))
        items = []
        for row in rows:
            job = c.execute('SELECT * FROM analyses WHERE id=? AND site=?',(row['analysis_id'],u['site'])).fetchone()
            if job is not None and can_export(c,job,u):
                items.append(dict(row))
        return {'items': items}
@router.get('/reports/{identifier}/download')
def download(identifier: str,u=Depends(actor)):
    with db() as c:
        report=owned(c,'reports',identifier,u)
        export_analysis(c,report['analysis_id'],u)
        if report['expires_at']<now(): fail(410,'REPORT_EXPIRED','รายงานหมดอายุแล้ว กรุณาสร้าง snapshot ใหม่')
        audit(c,u['id'],'report.downloaded',identifier)
    return JSONResponse(json.loads(report['payload']),headers={'Content-Disposition':f'attachment; filename="iot-analysis-{identifier[:12]}.json"'})


@router.get("/phase1/features")
def phase1_features(u=Depends(actor)):
    from .notifications import enabled
    from .report_exports import reports_enabled
    import os
    active = enabled()
    return {
        "cases": active and os.environ.get("SENTINEL_PHASE1_CASES") == "1",
        "exports": active and reports_enabled(),
        "views": active,
    }

