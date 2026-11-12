import {useEffect, useRef, useState} from 'react';
import {ArrowRight, ChevronDown, ClipboardCheck, ClipboardList, FileSearch, Search} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {Input} from '@/components/ui/input';
import {errorText, post, request} from './api';
import {appPath} from './routes';
import {date, stateLabels} from './types';
import {Badge, Empty, Loading, Notice, Panel} from './ui';

type Resource = 'analyses'|'reviews'|'cases';
type Definition = {
  schema_version:1; resource:Resource;
  filters:{state:string[]; query:string; assignee:'me'|'unassigned'|null; overdue:boolean;
    date_range:'last_7_days'|'last_30_days'|'absolute'|null; from_utc:string|null; to_utc:string|null};
  sort:{field:'updated_at'|'due_at'|'id'; direction:'asc'|'desc'}[];
};
type SavedView = {id:string; name:string; revision:number; is_default:boolean; definition:Definition|null; stale:boolean};
type SearchResult = {items:{id:string; title:string; status:string; updated_at:string; due_at:string|null}[]; count:number; next_cursor:string|null};

const resources = {
  analyses:{label:'งานวิเคราะห์', icon:FileSearch, route:'analyses', placeholder:'ค้นจากชื่อไฟล์', states:['queued','running','completed','partial','failed','cancelled']},
  reviews:{label:'งานทบทวน', icon:ClipboardCheck, route:'review-queue', placeholder:'ค้นจากชื่อไฟล์ต้นทาง', states:['open','acknowledged','in_progress','closed']},
  cases:{label:'เคสคำเตือน', icon:ClipboardList, route:'cases', placeholder:'ค้นจากชื่อเคส', states:['open','in_progress','pending_evidence','resolved','closed']},
};
const labels:Record<string,string>={...stateLabels,pending_evidence:'รอหลักฐาน',resolved:'สรุปแล้ว',closed:'ปิดแล้ว'};
const periods = {last_7_days:'7 วันที่ผ่านมา',last_30_days:'30 วันที่ผ่านมา',absolute:'ระบุวันและเวลา UTC'};
const sortOptions = [
  {field:'updated_at',direction:'desc',label:'อัปเดตล่าสุด'},
  {field:'updated_at',direction:'asc',label:'อัปเดตเก่าสุด'},
  {field:'due_at',direction:'asc',label:'กำหนดส่งเร็วสุด'},
  {field:'due_at',direction:'desc',label:'กำหนดส่งช้าสุด'},
  {field:'id',direction:'asc',label:'รหัสจากน้อยไปมาก'},
  {field:'id',direction:'desc',label:'รหัสจากมากไปน้อย'},
] as const;

function defaultDefinition(resource:Resource):Definition {
  return {schema_version:1,resource,filters:{state:[],query:'',assignee:null,overdue:false,date_range:null,from_utc:null,to_utc:null},
    sort:[{field:'updated_at',direction:'desc'}]};
}

function loadViews(resource:Resource, signal?:AbortSignal) {
  return request<{items:SavedView[]}>('/saved-views?resource='+resource,{signal});
}

export default function SavedViewsPage({casesEnabled}:{casesEnabled:boolean}) {
  const requested=new URLSearchParams(location.search).get('resource');
  const [resource,setResource]=useState<Resource>(requested==='reviews'||(requested==='cases'&&casesEnabled)?requested:'analyses');
  const options:Resource[]=casesEnabled?['analyses','reviews','cases']:['analyses','reviews'];
  return <>
    <div className="page-title workspace-overview-title"><div>
      <h1>ชุดตัวกรอง</h1><p>ค้นหารายการที่คุณเข้าถึงได้ และบันทึกเงื่อนไขที่ใช้บ่อย</p>
    </div></div>
    <fieldset className="saved-resource-picker report-fieldset">
      <legend>ค้นหาใน</legend>
      <div className="report-options">{options.map(value=>{
        const {label,icon:Icon}=resources[value];
        return <label className="report-option" key={value}>
          <input type="radio" name="saved-resource" checked={resource===value} onChange={()=>setResource(value)}/>
          <span><strong><Icon size={17} aria-hidden="true"/>{label}</strong></span>
        </label>;
      })}</div>
    </fieldset>
    <SavedResource key={resource} resource={resource}/>
  </>;
}

function SavedResource({resource}:{resource:Resource}) {
  const [definition,setDefinition]=useState(()=>defaultDefinition(resource));
  const [active,setActive]=useState<SavedView|null>(null);
  const [views,setViews]=useState<SavedView[]|null>(null);
  const [result,setResult]=useState<SearchResult|null>(null);
  const [submitted,setSubmitted]=useState<Definition|null>(null);
  const [name,setName]=useState('');
  const [defaultView,setDefaultView]=useState(false);
  const [confirmName,setConfirmName]=useState('');
  const [listError,setListError]=useState('');
  const [searchError,setSearchError]=useState('');
  const [saveError,setSaveError]=useState('');
  const [feedback,setFeedback]=useState('');
  const [searching,setSearching]=useState(false);
  const [saving,setSaving]=useState(false);
  const [advanced,setAdvanced]=useState(false);
  const [manage,setManage]=useState(false);
  const createKey=useRef<{body:string;key:string}|null>(null);
  const currentSearch=useRef<AbortController|null>(null);
  const initialized=useRef(false);
  const info=resources[resource];
  const f=definition.filters;
  const primarySort=definition.sort[0];
  const dateInvalid=f.date_range==='absolute'&&(!f.from_utc||!f.to_utc||Date.parse(f.from_utc)>=Date.parse(f.to_utc));
  const dirty=Boolean(active&&(active.name!==name||active.is_default!==defaultView||
    JSON.stringify(active.definition)!==JSON.stringify(definition)));
  const searchChanged=Boolean(submitted&&JSON.stringify(submitted)!==JSON.stringify(definition));

  async function search(query:Definition,cursor?:string) {
    currentSearch.current?.abort();
    const controller=new AbortController();
    currentSearch.current=controller;
    setSearching(true);setSearchError('');setResult(null);setSubmitted(query);
    try{
      const data=await request<SearchResult>('/saved-view-search',{
        method:'POST',body:JSON.stringify({...query,...(cursor?{cursor}:{})}),signal:controller.signal,
      });
      if(!controller.signal.aborted)setResult(data);
    }catch(e){if(!controller.signal.aborted)setSearchError(errorText(e));}
    finally{if(!controller.signal.aborted)setSearching(false);}
  }

  function select(view:SavedView|null) {
    currentSearch.current?.abort();
    const next=view?.definition??defaultDefinition(resource);
    setActive(view);setName(view?.name??'');setDefaultView(view?.is_default??false);setConfirmName('');
    setDefinition(next);setResult(null);setSubmitted(null);setSearching(false);setSearchError('');
    setSaveError('');setFeedback('');setManage(Boolean(view?.stale));
    setAdvanced(Boolean(next.filters.assignee||next.filters.overdue||next.sort.length>1||
      next.sort[0].field!=='updated_at'||next.sort[0].direction!=='desc'));
    if(view?.definition)void search(next);
  }

  useEffect(()=>{
    const controller=new AbortController();
    setListError('');
    void loadViews(resource,controller.signal).then(({items})=>{
      if(controller.signal.aborted)return;
      setViews(items);
      initialized.current=true;
      select(items.find(item=>item.is_default)??null);
    }).catch(e=>{if(!controller.signal.aborted){setViews([]);setListError(errorText(e));}});
    return ()=>{controller.abort();currentSearch.current?.abort();};
  },[resource]);

  function filter(patch:Partial<Definition['filters']>) {
    setDefinition(previous=>({...previous,filters:{...previous.filters,...patch}}));
  }

  async function refreshViews() {
    setListError('');
    try{
      const {items}=await loadViews(resource);
      setViews(items);
      if(!initialized.current){
        initialized.current=true;
        select(items.find(item=>item.is_default)??null);
      }
    }
    catch(e){setListError(errorText(e));}
  }

  async function save(replace:boolean) {
    const body={...definition,name,is_default:defaultView};
    const raw=JSON.stringify(body);
    if(createKey.current?.body!==raw)createKey.current={body:raw,key:crypto.randomUUID()};
    setSaving(true);setSaveError('');setFeedback('');
    try{
      const updated=replace&&active
        ? await request<SavedView>('/saved-views/'+active.id,{method:'PATCH',body:JSON.stringify({...body,expected_revision:active.revision})})
        : await post<SavedView>('/saved-views',{...body,idempotency_key:createKey.current.key});
      setViews(previous=>[updated,...(previous??[]).filter(item=>item.id!==updated.id)]);
      setActive(updated);setName(updated.name);setDefaultView(updated.is_default);setConfirmName('');
      setFeedback(replace?'บันทึกการแก้ไขแล้ว':'บันทึกชุดใหม่แล้ว');createKey.current=null;
      await refreshViews();
    }catch(e){setSaveError(errorText(e));}
    finally{setSaving(false);}
  }

  async function remove(view:SavedView) {
    setSaving(true);setSaveError('');setFeedback('');
    try{
      await request('/saved-views/'+view.id,{method:'DELETE',body:JSON.stringify({expected_revision:view.revision})});
      setViews(previous=>previous?.filter(item=>item.id!==view.id)??[]);
      select(null);setFeedback('ลบชุดตัวกรองแล้ว');
      await refreshViews();
    }catch(e){setSaveError(errorText(e));}
    finally{setSaving(false);}
  }

  const busy=searching||saving||!views;
  return <div className="saved-layout">
    <Panel title="เงื่อนไขการค้นหา">
      <div className="saved-set-picker">
        <div className="field"><label htmlFor="saved-select">ชุดที่บันทึกไว้</label>
          <select id="saved-select" disabled={!views||saving} value={active?.id??''}
            onChange={e=>select(views?.find(view=>view.id===e.target.value)??null)}>
            <option value="">{views?'ชุดใหม่':'กำลังโหลดชุดตัวกรอง…'}</option>
            {views?.map(view=><option key={view.id} value={view.id}>{view.name}{view.is_default?' · ค่าเริ่มต้น':''}{view.stale?' · ต้องปรับเงื่อนไข':''}</option>)}
          </select>
        </div>
        {listError&&<Notice tone="danger">{listError} <Button type="button" variant="outline" onClick={()=>void refreshViews()}>โหลดชุดอีกครั้ง</Button></Notice>}
        {active?.stale?<Notice>ชุดนี้ใช้เงื่อนไขรุ่นเก่า กำหนดเงื่อนไขใหม่แล้วบันทึกเพื่อใช้ครั้งต่อไป</Notice>:
          dirty&&<small className="muted">มีการเปลี่ยนแปลงที่ยังไม่ได้บันทึก</small>}
      </div>

      <form className="saved-form" onSubmit={e=>{e.preventDefault();if(!busy&&!dateInvalid&&!active?.stale)void search(definition);}}>
        <div className="field"><label htmlFor="saved-query">คำค้น</label>
          <Input id="saved-query" value={f.query} placeholder={info.placeholder} maxLength={100} disabled={!views||saving} onChange={e=>filter({query:e.target.value})}/>
        </div>
        <fieldset className="report-fieldset">
          <legend>สถานะ <small className="muted">เว้นว่างเพื่อค้นทุกสถานะ</small></legend>
          <div className="saved-states">{info.states.map(state=><label className="check-row" key={state}>
            <input type="checkbox" checked={f.state.includes(state)} disabled={!views||saving} onChange={e=>{
              filter({state:e.target.checked?[...f.state,state]:f.state.filter(value=>value!==state)});
            }}/>{labels[state]}
          </label>)}</div>
        </fieldset>
        <div className="field"><label htmlFor="saved-period">อัปเดตในช่วง</label>
          <select id="saved-period" value={f.date_range??''} disabled={!views||saving} onChange={e=>filter({date_range:(e.target.value||null) as typeof f.date_range,from_utc:null,to_utc:null})}>
            <option value="">ทุกช่วงเวลา</option>{Object.entries(periods).map(([value,label])=><option key={value} value={value}>{label}</option>)}
          </select>
        </div>
        {f.date_range==='absolute'&&<>
          <div className="saved-dates">
            <div className="field"><label htmlFor="saved-from">เริ่ม UTC</label><Input id="saved-from" type="datetime-local" value={f.from_utc?.slice(0,16)??''} disabled={saving}
              aria-describedby={dateInvalid?'saved-date-hint':undefined} aria-invalid={dateInvalid} onChange={e=>filter({from_utc:e.target.value?e.target.value+':00Z':null})}/></div>
            <div className="field"><label htmlFor="saved-to">สิ้นสุด UTC</label><Input id="saved-to" type="datetime-local" value={f.to_utc?.slice(0,16)??''} disabled={saving}
              aria-describedby={dateInvalid?'saved-date-hint':undefined} aria-invalid={dateInvalid} onChange={e=>filter({to_utc:e.target.value?e.target.value+':00Z':null})}/></div>
          </div>
          {dateInvalid&&<small id="saved-date-hint" className="muted">เลือกวันและเวลา UTC ให้ครบ โดยเริ่มก่อนสิ้นสุด</small>}
        </>}
        <details className="saved-details" open={advanced} onToggle={e=>setAdvanced(e.currentTarget.open)}>
          <summary>ตัวกรองเพิ่มเติม <ChevronDown size={16} aria-hidden="true"/></summary>
          <div className="saved-details-content">
            {resource!=='analyses'&&<>
              <div className="field"><label htmlFor="saved-assignee">ผู้รับผิดชอบ</label><select id="saved-assignee" value={f.assignee??''} disabled={saving}
                onChange={e=>filter({assignee:(e.target.value||null) as typeof f.assignee})}>
                <option value="">ทุกคน</option><option value="me">ฉัน</option><option value="unassigned">ยังไม่มอบหมาย</option>
              </select></div>
              <label className="check-row"><input type="checkbox" checked={f.overdue} disabled={saving} onChange={e=>filter({overdue:e.target.checked})}/>เฉพาะงานเกินกำหนด</label>
            </>}
            <div className="field"><label htmlFor="saved-order">เรียงลำดับ</label>
              <select id="saved-order" value={primarySort.field+':'+primarySort.direction} disabled={saving} onChange={e=>{
                const option=sortOptions.find(item=>item.field+':'+item.direction===e.target.value);
                if(option)setDefinition(old=>({...old,sort:[{field:option.field,direction:option.direction}]}));
              }}>
                {sortOptions.filter(item=>resource!=='analyses'||item.field!=='due_at').map(({field,direction,label})=>
                  <option key={field+':'+direction} value={field+':'+direction}>{label}</option>)}
              </select>
              {definition.sort.length>1&&<small className="muted">ชุดนี้มีการเรียงลำดับรอง การเลือกใหม่จะใช้ลำดับเดียว</small>}
            </div>
          </div>
        </details>
        <div className="inline-actions">
          <Button type="submit" disabled={busy||dateInvalid||Boolean(active?.stale)}><Search data-icon="inline-start"/>{searching?'กำลังค้นหา…':'ค้นหา'}</Button>
          <Button type="button" variant="ghost" disabled={busy} onClick={()=>setDefinition(defaultDefinition(resource))}>ล้างเงื่อนไข</Button>
          {result&&<a className="text-link saved-jump" href="#saved-results">ดูผลค้นหา ({result.count})</a>}
        </div>
      </form>

      <details className="saved-details saved-manage" open={manage} onToggle={e=>setManage(e.currentTarget.open)}>
        <summary>บันทึกหรือจัดการชุด <ChevronDown size={16} aria-hidden="true"/></summary>
        <form className="saved-details-content" onSubmit={e=>{e.preventDefault();if(!busy&&!dateInvalid&&name.trim()&&(!active||dirty))void save(Boolean(active));}}>
          <div className="field"><label htmlFor="saved-name">ชื่อชุดตัวกรอง</label>
            <Input id="saved-name" value={name} maxLength={80} disabled={saving} onChange={e=>setName(e.target.value)}/>
          </div>
          <label className="check-row"><input type="checkbox" checked={defaultView} disabled={saving} onChange={e=>setDefaultView(e.target.checked)}/>ใช้เป็นค่าเริ่มต้นเมื่อเปิด{info.label}</label>
          <div className="inline-actions">
            {active&&<Button type="submit" disabled={busy||dateInvalid||!dirty||!name.trim()}>บันทึกการแก้ไข</Button>}
            <Button type={active?'button':'submit'} variant={active?'outline':'default'} disabled={busy||dateInvalid||!name.trim()}
              onClick={active?()=>void save(false):undefined}>บันทึกเป็นชุดใหม่</Button>
          </div>
        </form>
        {active&&<details key={active.id} className="saved-details saved-delete">
          <summary>ลบชุดตัวกรอง <ChevronDown size={16} aria-hidden="true"/></summary>
          <div className="saved-details-content">
            <div className="field"><label htmlFor="saved-delete">พิมพ์ชื่อชุด «{active.name}» เพื่อยืนยัน</label>
              <Input id="saved-delete" value={confirmName} disabled={saving} onChange={e=>setConfirmName(e.target.value)}/>
            </div>
            <Button type="button" variant="destructive" disabled={busy||confirmName!==active.name} onClick={()=>void remove(active)}>ยืนยันการลบ</Button>
          </div>
        </details>}
      </details>
      {saveError&&<Notice tone="danger">{saveError}</Notice>}
      {feedback&&<p className="saved-feedback" role="status">{feedback}</p>}
    </Panel>
    <section id="saved-results" className="saved-results" tabIndex={-1} aria-label={'ผลค้นหา'+info.label}>
    <Panel title={'ผลค้นหา'+info.label} action={result?<Badge>{result.count} รายการ</Badge>:undefined}>
      {searching&&<Loading/>}
      {searchError&&<Notice tone="danger">{searchError} <Button variant="outline" disabled={busy||dateInvalid||Boolean(active?.stale)}
        onClick={()=>void search(definition)}>ค้นหาใหม่</Button></Notice>}
      {!result&&!searching&&!searchError&&<Empty title="พร้อมค้นหา" detail="ระบุเงื่อนไขแล้วกดค้นหา หรือเลือกชุดที่บันทึกไว้เพื่อดูผลทันที"/>}
      {result&&<>
        {searchChanged&&<Notice>เงื่อนไขเปลี่ยนแล้ว กดค้นหาเพื่ออัปเดตผล</Notice>}
        <p className="sr-only" role="status">พบ {result.count} รายการ</p>
        {result.items.length?<ul className="phase1-case-list">{result.items.map(item=><li key={item.id}>
          <a className="phase1-case-link saved-result" href={appPath(info.route+'/'+item.id)}>
            <span className="saved-result-text phase1-case-text"><strong>{item.title}</strong>
              <small>อัปเดต {date(item.updated_at)}{item.due_at?' · ครบกำหนด '+date(item.due_at):''}</small>
            </span>
            <Badge>{labels[item.status]??item.status}</Badge><ArrowRight size={17} aria-hidden="true"/>
          </a>
        </li>)}</ul>:<Empty title="ไม่พบรายการที่ตรงเงื่อนไข" detail="ลองล้างบางเงื่อนไขแล้วค้นหาอีกครั้ง"/>}
        {result.next_cursor&&submitted&&<div className="saved-pagination"><Button variant="outline" disabled={busy||searchChanged}
          onClick={()=>void search(submitted,result.next_cursor??undefined)}>หน้าถัดไป <ArrowRight data-icon="inline-end"/></Button></div>}
      </>}
    </Panel>
    </section>
  </div>;
}
