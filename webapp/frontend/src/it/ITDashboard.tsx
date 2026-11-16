import {useState} from 'react';
import {Button} from '@/components/ui/button';
import {request} from './api';
import {bangkokDay,defaultDates} from './dashboardData';
import type {DateRange,ITSnapshot} from './dashboardData';
import {Bars,clampOffset,DashboardError,DataTable,Metric,useDashboard} from './DashboardCommon';
import {appPath} from './routes';
import {date,number,stateLabels} from './types';
import type {User} from './types';
import {Empty,LinkButton,ListPagination,Loading,Panel,Status} from './ui';

const limit = 25;
const analysisStates = ['queued','running','completed','partial','failed','cancelled'];
const reviewStates = ['open','acknowledged','in_progress'];
const caseStates:Record<string,string> = {
  open:'เปิดเคส',in_progress:'กำลังดำเนินการ',pending_evidence:'รอหลักฐาน',resolved:'แก้ไขแล้ว',closed:'ปิดเคส',
};

export function ITDashboard({user,version,canSeeReports}:{user:User;version:number;canSeeReports:boolean}) {
  const [period,setPeriod] = useState(defaultDates);
  const [draft,setDraft] = useState<DateRange>(period);
  const [refresh,setRefresh] = useState(0);
  const scope = JSON.stringify({view:'it',...period});
  const {data,error,validate,refreshing} = useDashboard<ITSnapshot>(scope,version+refresh);
  return <>
    <div className="page-title"><div><h1>ภาพรวมงาน IT</h1><p>ไซต์ {user.site}</p></div>
      <div className="inline-actions">
        <LinkButton to={user.permissions.includes('analysis.create')?'analyses/new':'analyses'} primary>
          {user.permissions.includes('analysis.create')?'วิเคราะห์ไฟล์':'ดูงานวิเคราะห์'}
        </LinkButton>
        <LinkButton to="review-queue">คิวทบทวน</LinkButton>
        <LinkButton to={canSeeReports?'exports':'reports'}>รายงาน</LinkButton>
      </div>
    </div>
    <form className="dash-toolbar" onSubmit={event=>{event.preventDefault();setPeriod(draft);setRefresh(value=>value+1);}}>
      <label>งานวิเคราะห์ตั้งแต่<input type="date" required max={draft.date_to} value={draft.date_from} onChange={event=>setDraft({...draft,date_from:event.target.value})}/></label>
      <label>ถึงวันที่<input type="date" required min={draft.date_from} value={draft.date_to} onChange={event=>setDraft({...draft,date_to:event.target.value})}/></label>
      <Button type="submit" variant="outline">ใช้ช่วงวันที่</Button>
    </form>
    {error?<DashboardError message={error} retry={()=>setRefresh(value=>value+1)}/>:!data?<Loading/>:
      <ITContent key={scope} data={data} refreshing={refreshing} open={async path=>{
        if (await validate(data.id)) location.assign(appPath(path));
      }} refresh={()=>setRefresh(value=>value+1)}/>}
  </>;
}

function ITContent({data,open,refresh,refreshing}:{
  data:ITSnapshot;open:(path:string)=>Promise<void>;refresh:()=>void;refreshing:boolean;
}) {
  const [work,setWork] = useState<'all'|'mine'|'overdue'>('all');
  const [review,setReview] = useState('');
  const [caseState,setCaseState] = useState('');
  const [jobFilter,setJobFilter] = useState<{day:string;status:string}|null>(null);
  const [taskPage,setTaskOffset] = useState(0);
  const [casePage,setCaseOffset] = useState(0);
  const [jobPage,setJobOffset] = useState(0);
  const [dayPage,setDaysPerPage] = useState(0);
  const workLabels = {all:'งานรอทบทวน',mine:'งานของฉัน',overdue:'งานเกินกำหนด'};
  const tasks = data.tasks.filter(task=>(work==='all'||task[work])&&(!review||task.state===review));
  const cases = (data.cases??[]).filter(item=>!caseState||item.status===caseState);
  const jobs = data.analyses.filter(job=>!jobFilter||bangkokDay(job.created_at)===jobFilter.day&&job.status===jobFilter.status);
  const byDay = new Map<string,Map<string,number>>();
  for (const job of jobs) {
    const day = bangkokDay(job.created_at);
    const statuses = byDay.get(day)??new Map<string,number>();
    statuses.set(job.status,(statuses.get(job.status)??0)+1);
    byDay.set(day,statuses);
  }
  const days = [...byDay.entries()].sort(([a],[b])=>b.localeCompare(a));
  const taskOffset = clampOffset(taskPage,limit,tasks.length);
  const caseOffset = clampOffset(casePage,limit,cases.length);
  const jobOffset = clampOffset(jobPage,limit,jobs.length);
  const daysPerPage = clampOffset(dayPage,7,days.length);
  const scale = Math.max(0,...days.flatMap(([,statuses])=>[...statuses.values()]));
  const reset = ()=>{
    setWork('all');setReview('');setCaseState('');setJobFilter(null);
    setTaskOffset(0);setCaseOffset(0);setJobOffset(0);setDaysPerPage(0);
  };
  return <>
    <div className="dash-toolbar dash-snapshot">
      <span className="dash-refresh-status" role="status">{refreshing?'กำลังอัปเดตข้อมูล…':`ข้อมูล ณ ${date(data.as_of)}`}</span>
      <Button variant="outline" aria-disabled={refreshing} onClick={()=>{if(!refreshing)refresh();}}>รีเฟรชข้อมูล</Button>
      <Button variant="ghost" disabled={work==='all'&&!review&&!caseState&&!jobFilter} onClick={reset}>ล้างตัวกรอง</Button>
    </div>
    <Panel title="งานคงค้างทั้งหมด ณ ตอนนี้">
      <div className="dash-metrics" role="group" aria-label="ตัวกรองงานทบทวน">{(['all','mine','overdue'] as const).map(key=><Metric key={key} label={workLabels[key]}
        value={number(tasks.filter(task=>key==='all'||task[key]).length)} active={work===key}
        controls="dashboard-review-results" select={()=>{setWork(work===key?'all':key);setTaskOffset(0);}}/>)}</div>
      <div id="dashboard-review-results">
      <p aria-live="polite" className="muted">กำลังแสดง {workLabels[work]}{review?' · '+stateLabels[review]:''} · {number(tasks.length)} รายการ</p>
      <Bars items={reviewStates.map(state=>({label:stateLabels[state],count:tasks.filter(task=>task.state===state).length,
        active:review===state,select:()=>{setReview(review===state?'':state);setTaskOffset(0);}}))}/>
      {tasks.length?<><DataTable headers={['ไฟล์','แถว','สถานะ','กำหนดทบทวน','รายละเอียด']}>
        {tasks.slice(taskOffset,taskOffset+limit).map(task=><tr key={task.id}><td>{task.name}{task.mine===1&&<small>มอบหมายให้ฉัน</small>}</td><td>{task.row_index}</td>
          <td><Status value={task.state}/></td><td>{task.due_at?date(task.due_at):'—'}</td>
          <td><button className="text-link" onClick={()=>void open('review-queue/'+task.id)}>เปิดงานทบทวน</button></td></tr>)}
      </DataTable><ListPagination offset={taskOffset} limit={limit} count={tasks.length} change={setTaskOffset}/></>:
      <Empty title="ไม่มีงานทบทวนในขอบเขตนี้" detail="งานคงค้างแสดงตามสิทธิ์ของบัญชีและตัวกรองด้านบน"/>}
      </div>
    </Panel>
    <Panel title="งานวิเคราะห์ที่สร้างในช่วงที่เลือก">
      <p className="muted">{data.date_from} ถึง {data.date_to} · เวลาไทย · สถานะล่าสุด ณ เวลาที่อ่านข้อมูล</p>
      <p aria-live="polite" className="dash-scope">{jobFilter?jobFilter.day+' · '+stateLabels[jobFilter.status]:'ทุกวันและสถานะ'} · {number(jobs.length)} งาน
        {jobFilter&&<Button variant="ghost" onClick={()=>{setJobFilter(null);setJobOffset(0);setDaysPerPage(0);}}>ล้างตัวกรองงานวิเคราะห์</Button>}
      </p>
      {days.slice(daysPerPage,daysPerPage+7).map(([day,statuses])=><section key={day} className="dash-day">
        <h3>{day}</h3><Bars scale={scale} items={analysisStates.filter(status=>statuses.has(status)).map(status=>({
          label:stateLabels[status],count:statuses.get(status)??0,active:jobFilter?.day===day&&jobFilter?.status===status,
          select:()=>{setJobFilter(jobFilter?null:{day,status});setJobOffset(0);setDaysPerPage(0);},
        }))}/>
      </section>)}
      <ListPagination offset={daysPerPage} limit={7} count={days.length} change={setDaysPerPage}/>
      {jobs.length?<><DataTable headers={['ไฟล์','วันที่สร้าง','สถานะ','รายละเอียด']}>
        {jobs.slice(jobOffset,jobOffset+limit).map(job=><tr key={job.id}><td>{job.name}</td><td>{date(job.created_at)}</td>
          <td><Status value={job.status}/></td><td><button className="text-link" onClick={()=>void open('analyses/'+job.id)}>เปิดผลวิเคราะห์</button></td></tr>)}
      </DataTable><ListPagination offset={jobOffset} limit={limit} count={jobs.length} change={setJobOffset}/></>:
      <Empty title="ไม่มีงานวิเคราะห์ในช่วงนี้" detail="ลองเลือกช่วงวันที่อื่นเพื่อดูงานที่คุณเข้าถึงได้"/>}
    </Panel>
    {data.cases!==null&&<Panel title="สถานะเคส">
      <p aria-live="polite" className="muted">{caseState?caseStates[caseState]:'ทุกสถานะ'} · {number(cases.length)} เคส
        {caseState&&<Button variant="ghost" onClick={()=>{setCaseState('');setCaseOffset(0);}}>ล้างตัวกรองเคส</Button>}</p>
      <Bars items={Object.entries(caseStates).map(([status,label])=>({label,count:cases.filter(item=>item.status===status).length,
        active:caseState===status,select:()=>{setCaseState(caseState===status?'':status);setCaseOffset(0);}}))}/>
      {cases.length?<><DataTable headers={['เคส','สถานะ','รายละเอียด']}>{cases.slice(caseOffset,caseOffset+limit).map(item=><tr key={item.id}>
        <td>{item.title}</td><td>{caseStates[item.status]}</td><td><button className="text-link" onClick={()=>void open('cases/'+item.id)}>เปิดเคส</button></td>
      </tr>)}</DataTable><ListPagination offset={caseOffset} limit={limit} count={cases.length} change={setCaseOffset}/></>:
      <Empty title="ไม่มีเคสในขอบเขตนี้" detail="ระบบจะแสดงเคสที่บัญชีนี้มีสิทธิ์เข้าถึง"/>}
    </Panel>}
  </>;
}
