import {useEffect, useState} from 'react';
import {Bell, Check, ChevronRight, RefreshCw} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {DropdownMenu,DropdownMenuContent,DropdownMenuGroup,DropdownMenuItem,DropdownMenuTrigger} from '@/components/ui/dropdown-menu';
import {ApiError, errorText, post, request} from './api';
import {appPath} from './routes';
import {date} from './types';
import {Badge, Empty, Loading, Notice, Panel} from './ui';

type InboxState = 'unread' | 'all';
const eventLabels = {
  'review.assigned': 'ได้รับมอบหมายงานทบทวน',
  'review.due_soon': 'งานทบทวนใกล้ครบกำหนด',
  'review.overdue': 'งานทบทวนเกินกำหนด',
  'analysis.terminal': 'งานวิเคราะห์สิ้นสุด',
  'case.assigned': 'ได้รับมอบหมายเคส',
  'case.reopened': 'เคสที่รับผิดชอบเปิดใหม่',
};
const terminalLabels = {completed:'เสร็จสมบูรณ์',partial:'ผลบางส่วน',failed:'ประเมินไม่ได้',cancelled:'ยกเลิกแล้ว'};
const inboxChanged='sentinel-notification-count';
type InboxPage = {
  items: {id: string; event_type: keyof typeof eventLabels; review_id: string | null; analysis_id: string | null; case_id: string | null;
    status: keyof typeof terminalLabels | null; occurred_at: string; read_at: string | null}[];
  unread_count: number;
  next_cursor: string | null;
  read_cursor: string;
};

function noticeDestination(item:InboxPage['items'][number]){
  return appPath(item.case_id?'cases/'+item.case_id:item.analysis_id?'analyses/'+item.analysis_id:'review-queue/'+item.review_id);
}

export function NotificationBell() {
  const [count, setCount] = useState<number | null>(null);
  const [open,setOpen]=useState(false);
  const [preview,setPreview]=useState<InboxPage|null>(null);
  const [error,setError]=useState('');
  const [retry,setRetry]=useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let interval: number | undefined;
    async function poll() {
      if (document.visibilityState !== 'visible') return;
      try {
        const inbox = await request<InboxPage>('/notifications?limit=1', {
          headers: {'X-Sentinel-Passive': '1'}, signal: controller.signal,
        });
        setCount(inbox.unread_count);
      } catch (error) {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.code === 'FEATURE_UNAVAILABLE') {
          window.clearInterval(interval);
          setCount(null);
        }
      }
    }
    interval = window.setInterval(poll, 30000);
    function applyCount(event: Event) {
      setCount((event as CustomEvent<number>).detail);
    }
    window.addEventListener(inboxChanged,applyCount);
    void poll();
    return () => {
      controller.abort();
      window.clearInterval(interval);
      window.removeEventListener(inboxChanged,applyCount);
    };
  }, []);

  useEffect(()=>{
    if(!open)return;
    const controller=new AbortController();
    void request<InboxPage>('/notifications?limit=5&state=all',{
      headers:{'X-Sentinel-Passive':'1'},signal:controller.signal,
    }).then(page=>{
      if(!controller.signal.aborted){setPreview(page);setCount(page.unread_count);}
    }).catch(e=>{if(!controller.signal.aborted)setError(errorText(e));});
    return ()=>controller.abort();
  },[open,retry]);

  if (count === null) return <span className="notification-bell-slot" aria-hidden="true"/>;
  return <DropdownMenu open={open} onOpenChange={next=>{setPreview(null);setError('');setOpen(next);}}>
    <DropdownMenuTrigger asChild><Button variant="ghost" size="icon" className="ui-icon notification-bell-slot relative"
      aria-label={count?`การแจ้งเตือน ยังไม่อ่าน ${count} รายการ`:'การแจ้งเตือน'}>
      <Bell/>
      {count > 0 && <span aria-hidden="true" className="absolute right-0 top-0 rounded-full bg-primary px-1 text-xs font-semibold text-primary-foreground">{count > 99 ? '99+' : count}</span>}
    </Button></DropdownMenuTrigger>
    <DropdownMenuContent align="end" className="notification-preview" aria-label="การแจ้งเตือนล่าสุด">
      <p className="notification-preview-title">การแจ้งเตือนล่าสุด</p>
      {!preview&&!error&&<p className="notification-preview-state" role="status">กำลังโหลด…</p>}
      {preview?.items.length===0&&<p className="notification-preview-state">ยังไม่มีการแจ้งเตือน</p>}
      {error&&<p className="notification-preview-state" role="alert">{error}</p>}
      <DropdownMenuGroup>
        {error&&<DropdownMenuItem onSelect={e=>{e.preventDefault();setError('');setRetry(v=>v+1);}}>ลองโหลดอีกครั้ง</DropdownMenuItem>}
        {preview?.items.map(item=><DropdownMenuItem asChild key={item.id}>
          <a className="notification-preview-item" href={noticeDestination(item)}>
            <strong>{eventLabels[item.event_type]}{item.status&&' · '+terminalLabels[item.status]}</strong>
            <small>{date(item.occurred_at)} · {item.read_at?'อ่านแล้ว':'ยังไม่อ่าน'}</small>
          </a>
        </DropdownMenuItem>)}
        <DropdownMenuItem asChild><a href={appPath('notifications')}>เปิดกล่องแจ้งเตือนทั้งหมด <ChevronRight/></a></DropdownMenuItem>
      </DropdownMenuGroup>
    </DropdownMenuContent>
  </DropdownMenu>;
}

export function NotificationsPage({canManage}:{canManage:boolean}) {
  const [filter, setFilter] = useState<InboxState>('unread');
  const [eventFilter,setEventFilter] = useState('');
  const [preferences,setPreferences] = useState<{event_type:keyof typeof eventLabels;enabled:boolean}[]|null>(null);
  const [page, setPage] = useState<InboxPage | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function load(state: InboxState, cursor?: string, signal?: AbortSignal) {
    setBusy(true);
    setError('');
    try {
      const params = new URLSearchParams({state});
      if (cursor) params.set('cursor', cursor);
      if(eventFilter) params.set('event_type',eventFilter);
      const next = await request<InboxPage>('/notifications?' + params, {signal});
      if (!signal?.aborted) {
        setPage(next);
        window.dispatchEvent(new CustomEvent(inboxChanged,{detail:next.unread_count}));
      }
    } catch (error) {
      if (!signal?.aborted) {
        setPage(null);
        setError(errorText(error));
      }
    } finally {
      if (!signal?.aborted) setBusy(false);
    }
  }

  useEffect(() => {
    const controller = new AbortController();
    void load(filter, undefined, controller.signal);
    return () => controller.abort();
  }, [filter,eventFilter]);

  async function loadPreferences() {
    try {setPreferences(await request<typeof preferences>('/notification-preferences'));}
    catch(e){setError(errorText(e));}
  }
  async function changePreference(event_type:keyof typeof eventLabels,enabled:boolean) {
    setBusy(true);setError('');
    try {
      await request('/notification-preferences',{method:'PATCH',body:JSON.stringify({event_type,enabled})});
      setPreferences(previous=>previous?.map(item=>item.event_type===event_type?{event_type,enabled}:item)??null);
    }catch(e){setError(errorText(e));}
    finally{setBusy(false);}
  }

  async function read(id?: string) {
    if (!page || busy) return;
    setBusy(true);
    setError('');
    try {
      if (id) {
        await request('/notifications/' + encodeURIComponent(id), {method: 'PATCH', body: JSON.stringify({read: true})});
      } else {
        await post('/notifications/read-through', {cursor: page.read_cursor, idempotency_key: crypto.randomUUID()});
      }
      await load(filter);
    } catch (error) {
      setError(errorText(error));
      setBusy(false);
    }
  }

  return <>
    <div className="page-title"><div><h1>การแจ้งเตือน</h1><p>ติดตามการมอบหมายและกำหนดส่งงานทบทวนของคุณ</p></div></div>
    <Panel title="กล่องแจ้งเตือน" action={page && <Badge tone="blue">ยังไม่อ่าน {page.unread_count} รายการ</Badge>}>
      <div className="inline-actions mb-4">
        <Button variant={filter === 'unread' ? 'default' : 'outline'} aria-pressed={filter === 'unread'} disabled={busy} onClick={() => setFilter('unread')}>ยังไม่อ่าน</Button>
        <Button variant={filter === 'all' ? 'default' : 'outline'} aria-pressed={filter === 'all'} disabled={busy} onClick={() => setFilter('all')}>ทั้งหมด</Button>
        <Button variant="outline" disabled={busy} onClick={() => void load(filter)}><RefreshCw/> โหลดล่าสุด</Button>
        {!eventFilter && page && page.items.length > 0 && page.unread_count > 0 &&
          <Button variant="outline" disabled={busy} onClick={() => void read()}><Check/> อ่านทั้งหมดถึงรายการล่าสุดในหน้านี้</Button>}
      </div>
      <div className="field"><label htmlFor="notification-event-filter">ประเภทแจ้งเตือน</label>
        <select id="notification-event-filter" value={eventFilter} disabled={busy} onChange={e=>setEventFilter(e.target.value)}>
          <option value="">ทุกประเภท</option>
          {Object.entries(eventLabels).map(([key,label])=><option key={key} value={key}>{label}</option>)}
        </select>
      </div>
      {error && <Notice tone="danger">{error}</Notice>}
      {!page && !error && <Loading/>}
      {page && <div aria-busy={busy}>
        {page.items.length ? <ul className="m-0 list-none divide-y divide-border p-0">
          {page.items.map(item => <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
            <div><strong>{eventLabels[item.event_type]}{item.status && ' · ' + terminalLabels[item.status]}</strong><p className="muted">{date(item.occurred_at)} · {item.read_at ? 'อ่านแล้ว' : 'ยังไม่อ่าน'}</p></div>
            <div className="inline-actions">
              {!item.read_at && <Button variant="ghost" disabled={busy} onClick={() => void read(item.id)}>ทำเครื่องหมายว่าอ่านแล้ว</Button>}
              <Button asChild variant="outline"><a href={noticeDestination(item)}>เปิดงาน <ChevronRight/></a></Button>
            </div>
          </li>)}
        </ul> : <Empty title="ไม่มีการแจ้งเตือนในมุมมองนี้" detail="งานทบทวนที่มอบหมายให้คุณจะแสดงที่นี่"/>}
        {page.next_cursor && <Button variant="outline" disabled={busy} onClick={() => void load(filter, page.next_cursor ?? undefined)}>หน้าถัดไป <ChevronRight/></Button>}
      </div>}
    </Panel>
    <Panel title="การตั้งค่าแจ้งเตือน">
      <p className="muted">การมอบหมายและผลวิเคราะห์สิ้นสุดจะแจ้งเสมอ</p>
      {!preferences ? <Button variant="outline" onClick={()=>void loadPreferences()}>เปิดการตั้งค่า</Button> :
        preferences.map(item=><label className="check-row" key={item.event_type}>
          <input type="checkbox" disabled={busy} checked={item.enabled} onChange={e=>void changePreference(item.event_type,e.target.checked)}/>
          {eventLabels[item.event_type]}
        </label>)}
    </Panel>
    {canManage&&<DeliveryFailures/>}
  </>;
}

type DeliveryFailure={event_id:string;event_type:keyof typeof eventLabels;attempts:number;last_error:string;completed_at:string};
function DeliveryFailures(){
  const [items,setItems]=useState<DeliveryFailure[]|null>(null);
  const [error,setError]=useState('');
  const [feedback,setFeedback]=useState('');
  const [busy,setBusy]=useState(false);
  async function load(event?:string){
    setBusy(true);setError('');setFeedback('');
    try{
      if(event){
        const result=await post<{changed:number}>('/notification-deliveries/'+event+'/retry');
        setFeedback(result.changed?'ส่งเข้าคิวอีกครั้งแล้ว':'รายการนี้ออกจากคิวข้อผิดพลาดแล้ว');
      }
      setItems(await request<DeliveryFailure[]>('/notification-deliveries'));
    }catch(e){setError(errorText(e));}
    finally{setBusy(false);}
  }
  return <Panel title="รายการส่งแจ้งเตือนล้มเหลว" action={<Button variant="outline" disabled={busy} onClick={()=>void load()}>โหลดรายการ</Button>}>
    {error&&<Notice tone="danger">{error}</Notice>}
    {feedback&&<p role="status">{feedback}</p>}
    {busy&&<Loading/>}
    {!busy&&items&&(items.length?<ul className="overview-recent">{items.map(item=><li key={item.event_id}>
      <div><strong>{eventLabels[item.event_type]??item.event_type}</strong>
        <p className="muted">{date(item.completed_at)} · {item.attempts} ครั้ง · {item.last_error}</p></div>
      <Button variant="outline" onClick={()=>void load(item.event_id)}>ส่งเข้าคิวอีกครั้ง</Button>
    </li>)}</ul>:<Empty title="ไม่มีรายการที่ส่งล้มเหลว" detail="รายการที่ลองส่งครบจำนวนครั้งจะแสดงที่นี่"/>)}
  </Panel>;
}
