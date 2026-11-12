import {useEffect, useRef, useState} from 'react';
import type {FormEvent} from 'react';
import {ArrowDown, ArrowRight, ClipboardList, Download, FileSearch, FileSpreadsheet, FileText, RefreshCw} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {errorText, post, request} from './api';
import {date} from './types';
import {Badge, Empty, LinkButton, Loading, Notice, Panel} from './ui';

type SourceKind = 'analysis'|'case';
type Format = 'pdf'|'csv';
type JobStatus = 'queued'|'generating'|'ready'|'failed'|'cancelled'|'expired'|'superseded';
type ExportJob = {id:string;format:Format;status:JobStatus;error:string|null;
  expires_at:string;source_kind?:SourceKind;source_title?:string|null};
type Source = {id:string;title:string;revision:number|null};
const statuses:Record<JobStatus,string> = {
  queued:'รอสร้างไฟล์', generating:'กำลังสร้าง', ready:'พร้อมดาวน์โหลด',
  failed:'สร้างไม่สำเร็จ', cancelled:'ยกเลิกแล้ว', expired:'หมดอายุ', superseded:'ต้องสร้างรายงานใหม่',
};
const sourceOptions = {
  analysis:{title:'งานวิเคราะห์',detail:'ผลจากไฟล์ที่อัปโหลด',icon:FileSearch},
  case:{title:'เคสคำเตือน',detail:'คำเตือนที่รวมไว้ในเคส',icon:ClipboardList},
};

export default function ReportExportsPage({casesEnabled}:{casesEnabled:boolean}) {
  const query=new URLSearchParams(location.search);
  const startsFromCase=casesEnabled&&query.has('case');
  const [kind,setKind]=useState<SourceKind>(startsFromCase?'case':'analysis');
  const [sourceId,setSourceId]=useState((startsFromCase?query.get('case'):query.get('analysis'))??'');
  const [format,setFormat]=useState<Format>('pdf');
  const [sources,setSources]=useState<Source[]|null>(null);
  const [sourceError,setSourceError]=useState('');
  const [reloadSources,setReloadSources]=useState(0);
  const [jobs,setJobs]=useState<ExportJob[]|null>(null);
  const [formError,setFormError]=useState('');
  const [jobError,setJobError]=useState('');
  const [busy,setBusy]=useState(false);
  const [submitted,setSubmitted]=useState<string|null>(null);
  const pending=useRef<{spec:string;snapshotKey:string;exportKey:string}|null>(null);
  const newestFetch=useRef(0);
  const selected=sources?.find(source=>source.id===sourceId);
  const submittedJob=jobs?.find(job=>job.id===submitted);
  const csvScope=kind==='case'?'เฉพาะแถวคำเตือนในเคส':'ทุกแถวในงานวิเคราะห์';
  const sourceKinds:SourceKind[]=casesEnabled?['analysis','case']:['analysis'];
  const linkedId=query.get(kind);

  async function refresh(signal?:AbortSignal,passive=false) {
    const serial=++newestFetch.current;
    try {
      const result=await request<{items:ExportJob[]}>('/report-exports',{
        signal,headers:passive?{'X-Sentinel-Passive':'1'}:{},
      });
      if(!signal?.aborted&&serial===newestFetch.current){setJobs(result.items);setJobError('');}
    }catch(e){
      if(!signal?.aborted&&serial===newestFetch.current){setJobs(null);setJobError(errorText(e));}
    }
  }
  useEffect(()=>{
    const controller=new AbortController();
    void refresh(controller.signal);
    const timer=window.setInterval(()=>{
      if(document.visibilityState==='visible')void refresh(controller.signal,true);
    },5000);
    return ()=>{controller.abort();window.clearInterval(timer);};
  },[]);
  useEffect(()=>{
    const controller=new AbortController();
    setSources(null);setSourceError('');
    const path='/report-sources?source_kind='+kind;
    const listed=request<{items:Source[]}>(path,{signal:controller.signal});
    const linked=linkedId&&/^[a-zA-Z0-9_-]{1,64}$/.test(linkedId)
      ?request<{items:Source[]}>(path+'&source_id='+encodeURIComponent(linkedId),{signal:controller.signal})
      :null;
    void Promise.all([listed,linked]).then(([result,direct])=>{
      if(controller.signal.aborted)return;
      const additional=direct?.items.filter(item=>!result.items.some(source=>source.id===item.id))??[];
      setSources([...additional,...result.items]);
    })
      .catch(e=>{if(!controller.signal.aborted)setSourceError(errorText(e));});
    return ()=>controller.abort();
  },[kind,linkedId,reloadSources]);

  async function create(event:FormEvent) {
    event.preventDefault();
    if(!selected||busy)return;
    setBusy(true);setFormError('');setSubmitted(null);
    const body={source_kind:kind,source_id:selected.id,expected_revision:selected.revision};
    const spec=JSON.stringify([body,format]);
    if(pending.current?.spec!==spec)pending.current={spec,snapshotKey:crypto.randomUUID(),exportKey:crypto.randomUUID()};
    const keys=pending.current;
    try {
      const snapshot=await post<{snapshot_id:string}>('/report-snapshots',{...body,idempotency_key:keys.snapshotKey});
      const job=await post<ExportJob>('/report-exports',{
        snapshot_id:snapshot.snapshot_id,format,layout_version:1,idempotency_key:keys.exportKey,
      });
      setSubmitted(job.id);pending.current=null;
      await refresh();
    }catch(e){setFormError(errorText(e));}
    finally{setBusy(false);}
  }
  async function changeJob(job:ExportJob,action:'retry'|'cancel') {
    setBusy(true);setJobError('');
    try{await post('/report-exports/'+job.id+'/'+action);await refresh();}
    catch(e){setJobError(errorText(e));}
    finally{setBusy(false);}
  }

  return <>
    <div className="page-title workspace-overview-title"><div><h1>รายงาน PDF และ CSV</h1><p>เลือกข้อมูลและรูปแบบไฟล์ แล้วดาวน์โหลดเมื่อรายงานพร้อม</p></div>
      <LinkButton to="reports">ประวัติรายงาน JSON</LinkButton>
    </div>
    <div className="report-layout">
      <Panel title="สร้างรายงาน">
        <form className="report-form" onSubmit={create}>
          <fieldset className="report-fieldset"><legend>เลือกข้อมูลต้นทาง</legend>
            <div className="report-options">{sourceKinds.map(value=>{
              const {title,detail,icon:Icon}=sourceOptions[value];
              return <label className="report-option" key={value}>
                <input type="radio" name="export-kind" checked={kind===value} disabled={busy}
                  onChange={()=>{setKind(value);setSourceId('');setSources(null);setFormError('');}}/>
                <span><strong><Icon size={17}/>{title}</strong><small>{detail}</small></span>
              </label>;
            })}</div>
          </fieldset>
          <div className="field report-source">
            <label htmlFor="export-source">{kind==='case'?'เลือกเคส':'เลือกงานวิเคราะห์'}</label>
            <select id="export-source" disabled={busy||!sources?.length} required value={selected?.id??''} onChange={e=>setSourceId(e.target.value)}>
              <option value="">{sourceError?'โหลดรายการไม่สำเร็จ':!sources?'กำลังโหลด…':sources.length?'เลือกรายการ':'ไม่มีรายการที่พร้อมส่งออก'}</option>
              {sources?.map(item=><option key={item.id} value={item.id}>{item.title}</option>)}
            </select>
            {sourceError?<Notice tone="danger">{sourceError} <Button type="button" variant="outline" onClick={()=>setReloadSources(v=>v+1)}>ลองโหลดใหม่</Button></Notice>:
              sources?.length===0?<p className="muted">รายงานสร้างได้จากงานที่สิ้นสุดแล้วและบัญชีของคุณมีสิทธิ์ส่งออก</p>:
              sourceId&&sources&&!selected&&<p className="muted">รายการจากลิงก์ยังส่งออกไม่ได้ กรุณาเลือกรายการอื่นที่คุณมีสิทธิ์</p>}
          </div>
          <fieldset className="report-fieldset"><legend>เลือกรูปแบบไฟล์</legend>
            <div className="report-options">
              <label className="report-option">
                <input type="radio" name="export-format" checked={format==='pdf'} disabled={busy} onChange={()=>setFormat('pdf')}/>
                <span><strong><FileText size={17}/> PDF ภาษาไทย</strong><small>อ่านสรุปและส่งต่อ</small></span>
              </label>
              <label className="report-option">
                <input type="radio" name="export-format" checked={format==='csv'} disabled={busy} onChange={()=>setFormat('csv')}/>
                <span><strong><FileSpreadsheet size={17}/> CSV สำหรับ Excel</strong><small>{csvScope}</small></span>
              </label>
            </div>
          </fieldset>
          <div className="report-submit">
            {selected&&<p className="muted"><strong>{selected.title}</strong><br/>{format==='csv'?csvScope:'สรุปภาษาไทย'}</p>}
            <Button type="submit" disabled={busy||!selected}>{busy?'กำลังส่งคำขอ…':`สร้าง ${format.toUpperCase()}`} <ArrowRight/></Button>
          </div>
          {formError&&<Notice tone="danger">{formError}</Notice>}
          {submitted&&<p role="status" className="report-feedback">
            {submittedJob?statuses[submittedJob.status]:'ส่งคำขอสร้างรายงานแล้ว'}
            {submittedJob&&<> <a className="text-link" href={'#report-'+submitted}>ดูไฟล์ <ArrowDown size={14}/></a></>}
          </p>}
        </form>
      </Panel>
      <Panel title="ไฟล์ที่สร้าง" action={<Button variant="outline" disabled={busy} onClick={()=>void refresh()}><RefreshCw/> รีเฟรช</Button>}>
        {jobError&&<Notice tone="danger">{jobError}</Notice>}
        {!jobs&&!jobError&&<Loading/>}
        {jobs&&(jobs.length?<ul className="report-jobs">{jobs.map(job=><li key={job.id} id={'report-'+job.id} className="report-job" tabIndex={-1}>
          <div className="report-job-heading">
            <div><strong>{job.source_title??`รายงาน ${job.id.slice(0,8)}`}</strong>
              <small>{job.format.toUpperCase()}{job.source_kind?' · '+sourceOptions[job.source_kind].title:''}</small>
            </div>
            <Badge tone={job.status==='ready'?'success':job.status==='failed'?'danger':'neutral'}>{statuses[job.status]}</Badge>
          </div>
          {job.status==='ready'&&<small>ดาวน์โหลดได้ถึง {date(job.expires_at)}</small>}
          {job.error==='CSV_SCOPE_OUTDATED'?<small>สร้าง CSV ใหม่จากหน้าเคสเพื่อใช้ขอบเขตปัจจุบัน</small>:
            job.error&&<small>รหัสข้อผิดพลาด {job.error}</small>}
          {job.status==='ready'&&<Button variant="outline" asChild><a href={'/api/v1/report-exports/'+job.id+'/download'}><Download/> ดาวน์โหลด {job.format.toUpperCase()}</a></Button>}
          {['failed','cancelled'].includes(job.status)&&<Button variant="outline" disabled={busy} onClick={()=>void changeJob(job,'retry')}>ลองใหม่</Button>}
          {['queued','generating'].includes(job.status)&&<Button variant="outline" disabled={busy} onClick={()=>void changeJob(job,'cancel')}>ยกเลิก</Button>}
        </li>)}</ul>:<Empty title="ยังไม่มีรายงาน" detail="ไฟล์จะปรากฏที่นี่เมื่อส่งคำขอสร้างรายงาน"/>)}
      </Panel>
    </div>
  </>;
}
