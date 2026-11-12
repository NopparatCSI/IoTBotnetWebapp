import {useEffect, useRef, useState} from 'react';
import type {FormEvent} from 'react';
import {ArrowRight,ClipboardList} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {Input} from '@/components/ui/input';
import {errorText, post, request} from './api';
import {appPath} from './routes';
import {date} from './types';
import {useListPage} from './listPage';
import type {Task, User} from './types';
import {Badge, Empty, LinkButton, ListPagination, Loading, Notice, Panel} from './ui';

export type Phase1Features = {cases: boolean; exports: boolean; views: boolean};
const statuses: Record<string, string> = {
  open:'รอรับเรื่อง', acknowledged:'รับเรื่องแล้ว', in_progress:'กำลังตรวจสอบ', pending_evidence:'รอหลักฐาน',
  resolved:'สรุปแล้ว', closed:'ปิดแล้ว', queued:'รอดำเนินการ', running:'กำลังวิเคราะห์',
  completed:'เสร็จสมบูรณ์', partial:'ผลบางส่วน', failed:'ประเมินไม่ได้', cancelled:'ยกเลิกแล้ว',
  generating:'กำลังสร้าง', ready:'พร้อมดาวน์โหลด', expired:'หมดอายุ', superseded:'ต้องสร้างรายงานใหม่',
};
const priorities: Record<string,string> = {low:'ต่ำ',normal:'ปกติ',high:'สูง',urgent:'เร่งด่วน'};
const caseEvents: Record<string,string> = {
  'case.created':'สร้างเคส', 'case.updated':'แก้ไขเคส', 'case.tasks_added':'เพิ่มคำเตือน',
  'case.task_removed':'นำคำเตือนออก', 'case.note_added':'บันทึกหมายเหตุ', 'case.assigned':'แก้ผู้รับผิดชอบหรือกำหนดส่ง',
  'case.member_changed':'แก้สมาชิกเคส',
};
type CaseTask = {id:string;analysis_id:string;row_index:number;state:string;disposition:string|null};
type Case = {id:string;title:string;description:string;status:string;priority:string;priority_reason:string;
  creator_id:string;assignee_id:string|null;due_at:string|null;revision:number;resolution_summary:string|null;
  updated_at:string;tasks:CaseTask[];allowed_actions:string[];can_export?:boolean};
type CaseEvent = {id:string;revision:number;event_type:string;created_at:string;payload:{reason?:string;note?:string;status?:string}};
type Assignee = {id:string;username:string};

const write = <T,>(path: string, method: string, body: unknown) =>
  request<T>(path, {method, body:JSON.stringify(body)});

export function CasesPage({id,user,exportsEnabled}:{id?:string;user:User;exportsEnabled:boolean}) {
  const [cases,setCases] = useState<Case[]>([]);
  const [nextCase,setNextCase] = useState<string|null>(null);
  const [assignees,setAssignees] = useState<Assignee[]>([]);
  const [record,setRecord] = useState<Case|null>(null);
  const [timeline,setTimeline] = useState<CaseEvent[]>([]);
  const [nextEvent,setNextEvent] = useState<number|null>(null);
  const [selected,setSelected] = useState<Task[]>([]);
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  const [loaded,setLoaded] = useState(false);
  const [title,setTitle] = useState('');
  const [description,setDescription] = useState('');
  const [priority,setPriority] = useState('normal');
  const [priorityReason,setPriorityReason] = useState('');
  const [reason,setReason] = useState('');
  const [note,setNote] = useState('');
  const [summary,setSummary] = useState('');
  const [assignee,setAssignee] = useState('');
  const [due,setDue] = useState('');
  const [transition,setTransition] = useState('');
  const [destination,setDestination] = useState('');
  const [organizing,setOrganizing] = useState(false);
  const pending = useRef<{body:string;key:string}|null>(null);
  const canCreate = user.permissions.includes('case.create');
  const editable = record?.allowed_actions.includes('update');
  const canAssign = user.permissions.includes('review.assign');

  async function load(signal?:AbortSignal) {
    setBusy(true); setError('');
    try {
      const [caseData, people, detail, history] = await Promise.all([
        id ? null : request<{items:Case[];next_cursor:string|null}>('/cases',{signal}),
        id&&canAssign ? request<{items:Assignee[]}>('/review-assignees',{signal}) : null,
        id ? request<Case>('/cases/'+id,{signal}) : null,
        id ? request<{items:CaseEvent[];next_before:number|null}>('/cases/'+id+'/events',{signal}) : null,
      ]);
      if (signal?.aborted) return;
      setCases(caseData?.items ?? []); setNextCase(caseData?.next_cursor??null);
      setAssignees(people?.items ?? []);
      setRecord(detail); setTimeline(history?.items ?? []); setNextEvent(history?.next_before ?? null);
      setAssignee(detail?.assignee_id ?? ''); setPriority(detail?.priority ?? 'normal');
      setTitle(detail?.title ?? ''); setDescription(detail?.description ?? ''); setPriorityReason(detail?.priority_reason ?? '');
      setDue(detail?.due_at ? localInput(detail.due_at) : '');
      setTransition(''); setSummary(''); setLoaded(true);
    } catch (e) {
      if (!signal?.aborted) { setRecord(null);setCases([]);setSelected([]);setError(errorText(e)); }
    } finally {
      if (!signal?.aborted) setBusy(false);
    }
  }
  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [id,canAssign]);

  async function perform(action:()=>Promise<unknown>) {
    setBusy(true); setError('');
    try {
      const result=await action();
      if(result&&typeof result==='object'&&'access_lost' in result&&result.access_lost){
        location.assign(appPath('cases'));
        return;
      }
      setSelected([]);setReason('');await load();
    }
    catch(e){setError(errorText(e));setBusy(false);}
  }
  function toggle(task:Task,checked:boolean) {
    setSelected(previous=>checked ? [...previous,task] : previous.filter(value=>value.id!==task.id));
  }
  function keyFor(body:unknown) {
    const serialized=JSON.stringify(body);
    if(pending.current?.body!==serialized) pending.current={body:serialized,key:crypto.randomUUID()};
    return pending.current.key;
  }
  async function submitNew(event:FormEvent) {
    event.preventDefault();
    const body={title,description,priority,priority_reason:priorityReason,task_ids:selected.map(task=>task.id)};
    await perform(async()=>{
      if (destination) {
        const target=cases.find(item=>item.id===destination);
        if (!target) return;
        await post('/cases/'+target.id+'/tasks',{expected_revision:target.revision,task_ids:body.task_ids,reason:description});
        location.assign(appPath('cases/'+target.id));
      } else {
        const created=await post<Case>('/cases',{...body,idempotency_key:keyFor(body)});
        location.assign(appPath('cases/'+created.id));
      }
    });
  }
  const taskPicker=<CaseTaskPicker selected={selected} toggle={toggle} busy={busy} revision={record?.revision??0}/>;

  if(!loaded && !error) return <Loading/>;
  if(id && !record) return <Notice tone="danger">{error} <Button onClick={()=>void load()}>ลองใหม่</Button></Notice>;
  if(!record) return <>
    <div className="page-title workspace-overview-title"><div><h1>เคสคำเตือน</h1><p>เปิดเคสเพื่อดูคำเตือน ผลทบทวน และรายงานของเคสนั้น</p></div>
      <div className="inline-actions"><LinkButton to="views?resource=cases">ชุดตัวกรอง</LinkButton>
        {canCreate&&<Button aria-expanded={organizing} aria-controls="case-organizer" onClick={()=>setOrganizing(value=>!value)}>{organizing?'ซ่อนแบบฟอร์ม':'จัดกลุ่มคำเตือน'}</Button>}
      </div>
    </div>
    {error && <Notice tone="danger">{error}</Notice>}
    <Panel title="เคสที่เข้าถึงได้" action={<Button variant="outline" disabled={busy} onClick={()=>void load()}>โหลดข้อมูลล่าสุด</Button>}>
      {cases.length ? <ul className="phase1-case-list">{cases.map(item=><li key={item.id}>
        <a className="phase1-case-link" href={appPath('cases/'+item.id)} aria-label={item.title}>
          <span className="surface-icon"><ClipboardList size={19}/></span>
          <span className="phase1-case-text"><strong>{item.title}</strong><small>{item.tasks.length} คำเตือน · อัปเดต {date(item.updated_at)}</small></span>
          <Badge>{statuses[item.status]}</Badge><ArrowRight size={17} aria-hidden="true"/>
        </a>
      </li>)}</ul> : <Empty title="ยังไม่มีเคส" detail="เคสในขอบเขตสิทธิ์ของคุณจะแสดงที่นี่"/>}
      {nextCase&&<Button variant="outline" disabled={busy} onClick={async()=>{
        setBusy(true);setError('');
        try{
          const data=await request<{items:Case[];next_cursor:string|null}>('/cases?cursor='+encodeURIComponent(nextCase));
          setCases(data.items);setNextCase(data.next_cursor);setDestination('');
        }catch(e){setCases([]);setNextCase(null);setDestination('');setError(errorText(e));}
        finally{setBusy(false);}
      }}>หน้าถัดไป</Button>}
    </Panel>
    {canCreate && <div id="case-organizer" hidden={!organizing}><Panel title="จัดกลุ่มคำเตือน"><form onSubmit={submitNew}>
      <div className="field"><label htmlFor="case-destination">นำคำเตือนไปที่</label><select id="case-destination" value={destination} onChange={e=>setDestination(e.target.value)}>
        <option value="">สร้างเคสใหม่</option>{cases.filter(item=>item.allowed_actions.includes('update')).map(item=><option key={item.id} value={item.id}>{item.title}</option>)}
      </select></div>
      {!destination && <div className="field"><label htmlFor="case-title">ชื่อเคส</label><Input id="case-title" required maxLength={150} value={title} onChange={e=>setTitle(e.target.value)}/></div>}
      <div className="field"><label htmlFor="case-description">เหตุผลที่รวมคำเตือน</label><textarea id="case-description" required maxLength={4000} value={description} onChange={e=>setDescription(e.target.value)}/></div>
      {!destination && <><div className="field"><label htmlFor="case-priority">ความสำคัญ</label><select id="case-priority" value={priority} onChange={e=>setPriority(e.target.value)}>{Object.entries(priorities).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></div>
        <div className="field"><label htmlFor="case-priority-reason">เหตุผลของความสำคัญ</label><Input id="case-priority-reason" required value={priorityReason} onChange={e=>setPriorityReason(e.target.value)}/></div></>}
      {organizing&&taskPicker}
      <Button type="submit" disabled={busy || !selected.length}>{destination ? 'เพิ่มเข้าเคส' : 'สร้างเคส'}</Button>
    </form></Panel></div>}
  </>;

  const casePath='/cases/'+record.id;
  const next:Record<string,string[]>={open:['in_progress'],in_progress:['pending_evidence','resolved'],pending_evidence:['in_progress','resolved'],resolved:['closed','in_progress'],closed:['in_progress']};
  return <>
    <div className="page-title"><div><a className="text-link" href={appPath('cases')}>กลับรายการเคส</a><h1>{record.title}</h1><p>{record.description}</p></div>
      <Badge>{statuses[record.status]}</Badge>
    </div>
    {error && <Notice tone="danger">{error} <Button variant="outline" onClick={()=>void load()}>โหลดข้อมูลล่าสุด</Button></Notice>}
    <Panel title="คำเตือนต้นทาง" action={exportsEnabled&&record.can_export&&<Button asChild variant="outline"><a href={appPath('exports')+'?case='+record.id}>ส่งออก PDF หรือ CSV</a></Button>}>
      <p className="muted">{priorities[record.priority]} · {record.priority_reason} · รุ่น {record.revision}</p>
      {record.due_at && <p>กำหนดส่ง {date(record.due_at)}</p>}
      {record.resolution_summary && <p>ผลทบทวน {record.resolution_summary}</p>}
      <ul className="overview-recent">{record.tasks.map(task=><li key={task.id}>
        <a className="text-link" href={appPath('review-queue/'+task.id)}>เปิดคำเตือนแถว {task.row_index}</a>
        <Badge>{statuses[task.state]}</Badge>
        {editable && <Button variant="outline" disabled={busy || !reason.trim()} onClick={()=>void perform(()=>write(casePath+'/tasks/'+task.id,'DELETE',{expected_revision:record.revision,reason}))}>นำออก</Button>}
      </li>)}</ul>
    </Panel>
    {editable && <Panel title="แก้ไขเคส">
      <form onSubmit={e=>{e.preventDefault();void perform(()=>write(casePath,'PATCH',{
        expected_revision:record.revision, reason, ...(transition ? {status:transition} : {}),
        ...(summary.trim() ? {resolution_summary:summary} : {}), ...(title!==record.title ? {title} : {}),
        ...(description!==record.description ? {description} : {}), ...(priority!==record.priority ? {priority} : {}),
      }));}}>
        <div className="field"><label htmlFor="case-edit-title">ชื่อเคส</label><Input id="case-edit-title" required maxLength={150} value={title} onChange={e=>setTitle(e.target.value)}/></div>
        <div className="field"><label htmlFor="case-edit-description">รายละเอียดเคส</label><textarea id="case-edit-description" required maxLength={4000} value={description} onChange={e=>setDescription(e.target.value)}/></div>
        <div className="field"><label htmlFor="case-edit-priority">ความสำคัญ</label><select id="case-edit-priority" value={priority} onChange={e=>setPriority(e.target.value)}>{Object.entries(priorities).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></div>
        <div className="field"><label htmlFor="case-next-status">เปลี่ยนสถานะ</label><select id="case-next-status" value={transition} onChange={e=>setTransition(e.target.value)}><option value="">ใช้สถานะปัจจุบัน</option>{next[record.status].map(value=><option key={value} value={value}>{statuses[value]}</option>)}</select></div>
        {transition==='resolved' && <div className="field"><label htmlFor="case-resolution">ผลสรุป</label><textarea id="case-resolution" required value={summary} onChange={e=>setSummary(e.target.value)}/></div>}
        <div className="field"><label htmlFor="case-reason">เหตุผลสำหรับการแก้ไขหรือมอบหมาย</label><Input id="case-reason" required value={reason} onChange={e=>setReason(e.target.value)}/></div>
        <Button type="submit" disabled={busy}>บันทึกเคส</Button>
      </form>
      {record.allowed_actions.includes('assign') && <>
        <div className="field"><label htmlFor="case-assignee">ผู้รับผิดชอบ</label><select id="case-assignee" value={assignee} onChange={e=>setAssignee(e.target.value)}><option value="">ยังไม่มอบหมาย</option>{assignees.map(item=><option key={item.id} value={item.id}>{item.username}</option>)}</select></div>
        <div className="field"><label htmlFor="case-due">กำหนดส่ง (เวลาท้องถิ่น)</label><Input id="case-due" type="datetime-local" value={due} onChange={e=>setDue(e.target.value)}/></div>
        <Button variant="outline" disabled={busy || !reason.trim()} onClick={()=>void perform(()=>write(casePath+'/assignment','PUT',{expected_revision:record.revision,reason,assignee_id:assignee||null,due_at:due?new Date(due).toISOString():null}))}>บันทึกผู้รับผิดชอบ</Button>
      </>}
      {taskPicker}
      <Button variant="outline" disabled={busy || !selected.length || !reason.trim()} onClick={()=>void perform(()=>post(casePath+'/tasks',{expected_revision:record.revision,reason,task_ids:selected.map(task=>task.id)}))}>เพิ่มคำเตือนที่เลือก</Button>
    </Panel>}
    {record.allowed_actions.includes('manage_members')&&<CaseMembers path={casePath} revision={record.revision} busy={busy} perform={perform}/>}
    {record.allowed_actions.includes('reopen') && <Panel title="เปิดเคสใหม่">
      <div className="field"><label htmlFor="case-reopen-reason">เหตุผลที่เปิดใหม่</label><Input id="case-reopen-reason" value={reason} onChange={e=>setReason(e.target.value)}/></div>
      <Button disabled={busy || !reason.trim()} onClick={()=>void perform(()=>write(casePath,'PATCH',{expected_revision:record.revision,status:'in_progress',reason}))}>เปิดเคสใหม่</Button>
    </Panel>}
    <Panel title="ประวัติเคส">
      {editable && <form onSubmit={e=>{e.preventDefault();const body={note,expected_revision:record.revision};void perform(async()=>{await post(casePath+'/notes',{...body,idempotency_key:keyFor(body)});setNote('');});}}>
        <div className="field"><label htmlFor="case-note">หมายเหตุ</label><textarea id="case-note" required maxLength={4000} value={note} onChange={e=>setNote(e.target.value)}/></div>
        <Button variant="outline" disabled={busy} type="submit">เพิ่มหมายเหตุ</Button>
      </form>}
      <ul className="overview-recent">{timeline.map(item=><li key={item.id}><strong>{caseEvents[item.event_type]} · รุ่น {item.revision}</strong>
        <p>{item.payload.note ?? item.payload.reason ?? ''}</p><small>{date(item.created_at)}</small></li>)}</ul>
      {nextEvent!==null && <Button variant="outline" onClick={async()=>{
        try {const result=await request<{items:CaseEvent[];next_before:number|null}>(casePath+'/events?before='+nextEvent);setTimeline(old=>[...old,...result.items]);setNextEvent(result.next_before);}
        catch(e){setError(errorText(e));}
      }}>ดูเหตุการณ์ก่อนหน้า</Button>}
    </Panel>
  </>;
}

function CaseTaskPicker({selected,toggle,busy,revision}:{selected:Task[];toggle:(task:Task,checked:boolean)=>void;busy:boolean;revision:number}){
  const [draft,setDraft]=useState(''),[query,setQuery]=useState(''),[offset,setOffset]=useState(0);
  const [includeClosed,setIncludeClosed]=useState(false);
  const limit=20;
  const params=new URLSearchParams({purpose:'case',q:query,limit:String(limit),offset:String(offset)});
  if(!includeClosed)params.set('state','active');
  const {page,error,reload}=useListPage<Task>('/review-queue?'+params,revision);
  function search(){setQuery(draft.trim());setOffset(0);}
  return <fieldset className="phase1-task-picker"><legend>เลือกคำเตือน</legend>
    <div className="toolbar scoped-search">
      <Input type="search" aria-label="ค้นหาคำเตือนเข้าเคส" placeholder="ชื่อไฟล์ รหัสงาน หรือเลขแถว" value={draft} maxLength={150}
        onChange={e=>{setDraft(e.target.value);if(!e.target.value){setQuery('');setOffset(0);}}}
        onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();search();}}}/>
      <Button type="button" variant="outline" onClick={search}>ค้นหาคำเตือน</Button>
    </div>
    <label className="check-row"><input type="checkbox" checked={includeClosed} onChange={e=>{setIncludeClosed(e.target.checked);setOffset(0);}}/>รวมคำเตือนที่ทบทวนเสร็จแล้ว</label>
    <p role="status" className="muted">เลือกแล้ว {selected.length} รายการ</p>
    {!!selected.length&&<ul className="overview-recent">{selected.map(task=><li key={task.id}>
      <span>{task.name} · แถว {task.row_index}</span>
      <Button type="button" variant="ghost" disabled={busy} onClick={()=>toggle(task,false)} aria-label={'นำ '+task.name+' แถว '+task.row_index+' ออกจากตัวเลือก'}>นำออก</Button>
    </li>)}</ul>}
    {error?<Notice tone="danger">{error} <Button type="button" variant="outline" onClick={reload}>ลองใหม่</Button></Notice>:!page?<Loading/>:<>
      {page.items.length?page.items.map(task=><label className="check-row" key={task.id}>
        <input type="checkbox" checked={selected.some(item=>item.id===task.id)}
          disabled={busy||(!selected.some(item=>item.id===task.id)&&selected.length>=100)} onChange={e=>toggle(task,e.target.checked)}/>
        <span>{task.name} · แถว {task.row_index} · {statuses[task.state]??task.state}</span>
      </label>):<p className="muted">ไม่พบคำเตือนที่เลือกได้ตามเงื่อนไข</p>}
      <ListPagination offset={offset} limit={limit} count={page.count} change={setOffset}/>
    </>}
  </fieldset>;
}

function CaseMembers({path,revision,busy,perform}:{path:string;revision:number;busy:boolean;perform:(action:()=>Promise<unknown>)=>Promise<void>}){
  const [data,setData]=useState<{members:Assignee[];candidates:Assignee[]}>();
  const [error,setError]=useState('');
  const [retry,setRetry]=useState(0);
  const [choice,setChoice]=useState('');
  const [reason,setReason]=useState('');
  useEffect(()=>{
    const controller=new AbortController();
    setData(undefined);setError('');setChoice('');
    void request<{members:Assignee[];candidates:Assignee[]}>(path+'/members',{signal:controller.signal})
      .then(value=>{if(!controller.signal.aborted)setData(value);})
      .catch(e=>{if(!controller.signal.aborted)setError(errorText(e));});
    return ()=>controller.abort();
  },[path,revision,retry]);
  function change(member:string,active:boolean){
    void perform(async()=>{const result=await write(path+'/members/'+member,'PUT',{expected_revision:revision,reason,active});setReason('');return result;});
  }
  return <Panel title="สมาชิกเคส">
    <p className="muted">เพิ่มได้เฉพาะบัญชีที่มีสิทธิ์อ่านต้นทางทุกชิ้นในเคสอยู่แล้ว</p>
    {error?<Notice tone="danger">{error} <Button variant="outline" onClick={()=>setRetry(v=>v+1)}>ลองใหม่</Button></Notice>:!data?<Loading/>:<>
      <div className="field"><label htmlFor="case-member">เพิ่มสมาชิก</label><select id="case-member" value={choice} onChange={e=>setChoice(e.target.value)}>
        <option value="">{data.candidates.length?'เลือกบัญชี':'ไม่มีบัญชีที่เข้าเงื่อนไข'}</option>
        {data.candidates.map(item=><option key={item.id} value={item.id}>{item.username}</option>)}
      </select></div>
      <div className="field"><label htmlFor="case-member-reason">เหตุผลที่เพิ่มหรือนำสมาชิกออก</label>
        <Input id="case-member-reason" value={reason} onChange={e=>setReason(e.target.value)} maxLength={4000}/></div>
      <Button variant="outline" disabled={busy||!choice||!reason.trim()} onClick={()=>change(choice,true)}>เพิ่มสมาชิก</Button>
      <ul className="overview-recent">{data.members.map(item=><li key={item.id}>
        <strong>{item.username}</strong>
        <Button variant="outline" disabled={busy||!reason.trim()} onClick={()=>change(item.id,false)}>นำ {item.username} ออกจากเคส</Button>
      </li>)}</ul>
    </>}
  </Panel>;
}

function localInput(value:string) {
  const parsed=new Date(value);
  return new Date(parsed.getTime()-parsed.getTimezoneOffset()*60000).toISOString().slice(0,16);
}
