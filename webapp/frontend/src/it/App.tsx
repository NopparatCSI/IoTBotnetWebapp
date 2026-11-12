import {lazy,Suspense,useCallback,useEffect,useState} from 'react';
import {Activity,ArrowRight,BookOpen,ChevronDown,CircleAlert,CircleHelp,ClipboardCheck,ClipboardList,Clock,CloudUpload,FileClock,FileText,FlaskConical,Layers3,LayoutDashboard,LogOut,Menu,RefreshCw,Settings2,Shield,UserRound,X} from 'lucide-react';
import type {LucideIcon} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {Card} from '@/components/ui/card';
import {DropdownMenu,DropdownMenuContent,DropdownMenuItem,DropdownMenuTrigger} from '@/components/ui/dropdown-menu';
import {Sheet,SheetClose,SheetContent,SheetHeader,SheetTitle,SheetTrigger} from '@/components/ui/sheet';
import {AccountPage} from './AccountPages';
import {NotificationBell,NotificationsPage} from './NotificationsPage';
import type {Phase1Features} from './Phase1Pages';
import {AnalysisDetail,HistoryPage,NewAnalysis} from './AnalysisPages';
import {ApiError,errorText,post,request} from './api';
import {AdminPage,EvaluationPage,ModelsPage,MonitoringPage,ReportsPage,ReviewPage,SystemPage} from './OperationsPages';
import {LandingPage,LoginPage,ThemeControl} from './PublicPages';
import {appPath,loginPath,safeDestination} from './routes';
import type {ReviewSummary} from './listPage';
import {date} from './types';
import type {Analysis,AnalysisProfile,Catalog,ComparisonDataset,ComparisonOptions,Health,History,ManagedUser,Report,Task,User} from './types';
import {Empty,LinkButton,Loading,Notice,Panel,Source,Status} from './ui';
import '../shadcn.css';
import './theme.css';
import './access-theme.css';

const CasesPage=lazy(()=>import('./Phase1Pages').then(module=>({default:module.CasesPage})));
const ReportExportsPage=lazy(()=>import('./ReportExportsPage'));
const SavedViewsPage=lazy(()=>import('./SavedViewsPage'));
const GuidePage=lazy(()=>import('./GuidePage'));

type NavItem = [route:string,label:string,icon:LucideIcon,permission:string];
const navigation: {title:string;items:NavItem[]}[] = [
  {title:'พื้นที่ทำงาน',items:[
    ['overview','ภาพรวม',LayoutDashboard,''],
    ['review-queue','งานทบทวน',ClipboardCheck,''],
    ['analyses','งานวิเคราะห์',FileClock,''],
    ['analyses/new','เริ่มวิเคราะห์',CloudUpload,'analysis.create'],
    ['reports','รายงาน',FileText,''],
  ]},
  {title:'โมเดลและหลักฐาน',items:[
    ['comparisons','เปรียบเทียบโมเดล',FlaskConical,'comparison.run'],
    ['models','คลังโมเดล',Layers3,'model.detail.read'],
    ['evaluations','ผลประเมินเดิม',BookOpen,'model.detail.read'],
  ]},
  {title:'จัดการระบบ',items:[
    ['admin','ผู้ใช้และ Audit',Settings2,'user.manage'],
    ['system','สถานะระบบ',Activity,'system.read'],
  ]},
  {title:'ช่วยเหลือ',items:[['guide','คู่มือการใช้งาน',CircleHelp,'']]},
];

type Assignee = Pick<User,'id'|'username'>;
type PageData = {
  jobs:Analysis[]; tasks:Task[]; reviewSummary:ReviewSummary|null; reports:Report[]; users:ManagedUser[]; assignees:Assignee[];
  catalog:Catalog|null; comparison:ComparisonOptions|null; comparisonDatasets:ComparisonDataset[];
  profile:AnalysisProfile|null; history:History|null; health:Health|null;
};

function Overview({jobs,tasks,summary,user,features}:{jobs:Analysis[];tasks:Task[];summary:ReviewSummary|null;user:User;features:Phase1Features|null}) {
  const open = tasks;
  const mine = open.filter(t=>t.assignee===user.id);
  const incomplete = jobs.filter(j=>j.status==='partial'||j.status==='failed');
  const rows = [...mine,...open.filter(t=>t.assignee!==user.id)].slice(0,8);
  const counters = [
    {label:'มอบหมายให้ฉัน',count:summary?.mine_open??'—',icon:UserRound},
    {label:'รอทบทวน',count:summary?summary.total-summary.closed:'—',icon:ClipboardCheck},
    {label:'เกินกำหนด',count:summary?.overdue??'—',icon:Clock},
    {label:'ผลบางส่วนหรือล้มเหลวใน 100 งานล่าสุด',count:incomplete.length,icon:CircleAlert},
  ];
  const canCreate=user.permissions.includes('analysis.create');
  const shortcuts=[
    {to:canCreate?'analyses/new':'analyses',title:canCreate?'วิเคราะห์ไฟล์ CSV':'ดูงานวิเคราะห์',detail:canCreate?'อัปโหลดไฟล์และตรวจผล':'เปิดผลตรวจจากไฟล์ที่คุณเข้าถึงได้',icon:canCreate?CloudUpload:FileClock},
    {to:'review-queue',title:'ทบทวนคำเตือน',detail:'เปิดหลักฐานและดูสถานะงานทบทวน',icon:ClipboardCheck},
    {to:'exports',title:'สร้างและดาวน์โหลดรายงาน',detail:'เลือกรายงาน PDF ภาษาไทย หรือ CSV สำหรับ Excel',icon:FileText},
  ];
  return <>
    <div className="page-title workspace-overview-title"><div><h1>ภาพรวมการทำงาน</h1><p>ไซต์ {user.site}{location.port==='8768'?' · รุ่นทดลอง Phase 1':''}</p></div>{canCreate&&!features?.exports&&<LinkButton to="analyses/new" primary>วิเคราะห์ไฟล์</LinkButton>}</div>
    {features?.exports&&<section className="phase1-start" aria-labelledby="phase1-start-title">
      <h2 id="phase1-start-title">เลือกงานที่ต้องการทำ</h2>
      <div className="phase1-shortcuts">{shortcuts.map(({to,title,detail,icon:Icon})=><a className="phase1-shortcut" key={to} href={appPath(to)}>
        <span className="surface-icon"><Icon size={20}/></span>
        <span className="phase1-link-text"><strong>{title}</strong><small>{detail}</small></span><ArrowRight size={17} aria-hidden="true"/>
      </a>)}</div>
    </section>}
    <div className="overview-stats">{counters.map(({label,count,icon:Icon})=><Card className="overview-stat" key={label}>
      <span className="surface-icon"><Icon size={18}/></span><strong>{count}</strong><span>{label}</span>
    </Card>)}</div>
    <Panel title="รายการทบทวน" action={<LinkButton to="review-queue">เปิดคิวทบทวน</LinkButton>}>
      {rows.length?<div className="table-scroll"><table><thead><tr><th>ไฟล์ / แหล่งข้อมูล</th><th>สถานะ</th><th>ผู้รับผิดชอบ</th><th>ปรับปรุงล่าสุด</th><th>ขั้นถัดไป</th></tr></thead><tbody>
        {rows.map(t=><tr key={t.id}><td><strong>{t.name}</strong><Source value={t.source}/></td><td><Status value={t.state}/></td><td>{t.assignee===user.id?'ฉัน':t.assignee_name??'รอมอบหมาย'}</td><td>{date(t.updated_at)}</td><td><a className="text-link" href={appPath('review-queue/'+t.id)}>เปิดหลักฐาน</a></td></tr>)}
      </tbody></table></div>:<Empty title="ยังไม่มีงานที่ต้องทบทวน" detail="งานที่ได้รับสิทธิ์และยังเปิดอยู่จะแสดงที่นี่"/>}
    </Panel>
    <Panel title="งานวิเคราะห์ล่าสุด" action={<LinkButton to="analyses">ดูงานทั้งหมด</LinkButton>}>
      {jobs.length?<ul className="overview-recent">{jobs.slice(0,5).map(j=><li key={j.id}><a className="text-link" href={appPath('analyses/'+j.id)}>{j.dataset.name}</a><Status value={j.status}/></li>)}</ul>:<Empty title="ยังไม่มีงานวิเคราะห์" detail="เมื่อมีผลตรวจที่คุณเข้าถึงได้ ระบบจะแสดงที่นี่"/>}
    </Panel>
  </>;
}

function Workspace({user,onLogout}:{user:User;onLogout:()=>void}) {
  const path=location.pathname;
  const item=navigation.flatMap(g=>g.items).find(([key])=>appPath(key)===path);
  const route=item?.[0]??(path==='/app'||path==='/app/'?'overview':
    path.startsWith('/app/analyses/')?'analysis-detail':path.startsWith('/app/reviews/')?'review-detail':
    path==='/app/cases'||path.startsWith('/app/cases/')?'cases':
    path==='/app/exports'?'exports':path==='/app/views'?'views':
    path==='/app/account'?'account':path==='/app/notifications'?'notifications':path==='/app/admin/monitoring'?'monitoring':'unknown');
  const [features,setFeatures]=useState<Phase1Features|null>(null);
  const [featureError,setFeatureError]=useState('');
  const [featureAttempt,setFeatureAttempt]=useState(0);
  useEffect(()=>{
    if(user.must_change_password)return;
    const controller=new AbortController();
    setFeatureError('');
    void request<Phase1Features>('/phase1/features',{headers:{'X-Sentinel-Passive':'1'},signal:controller.signal})
      .then(next=>{if(!controller.signal.aborted)setFeatures(next);})
      .catch(e=>{if(!controller.signal.aborted)setFeatureError(errorText(e));});
    return ()=>controller.abort();
  },[user.must_change_password,featureAttempt]);
  const allowed=!user.must_change_password||route==='account';
  const has=(permission:string)=>user.permissions.includes(permission);
  const permitted=allowed&&(!item?.[3]||has(item[3]))&&(route!=='monitoring'||has('system.read'));
  const [data,setData]=useState<PageData|null>(null);
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  const [version,setVersion]=useState(0);
  const load=useCallback(async()=>{
    if(!permitted)return;
    setBusy(true);setError('');
    try{
      const [jobs,tasks,reports,users,assignees,catalog,comparison,comparisonDatasets,profile,history,health]=await Promise.all([
        route==='overview'?request<{items:Analysis[]}>('/analyses'):null,
        route==='overview'?request<{items:Task[];summary:ReviewSummary}>('/review-queue?state=active&limit=8'):null,
        route==='reports'?request<{items:Report[]}>('/reports'):null,
        ['admin','analysis-detail'].includes(route)&&user.permissions.includes('user.manage')?request<{items:ManagedUser[]}>('/users'):null,
        route==='review-detail'&&user.permissions.includes('review.assign')?request<{items:Assignee[]}>('/review-assignees'):null,
        ['models','system'].includes(route)&&user.permissions.includes('model.detail.read')?request<Catalog>('/models'):null,
        route==='comparisons'?request<ComparisonOptions>('/comparison-options'):null,
        route==='comparisons'?request<{items:ComparisonDataset[]}>('/comparison-datasets'):null,
        route==='analyses/new'?request<AnalysisProfile>('/analysis-profile'):null,
        route==='evaluations'?request<History>('/evaluations/historical'):null,
        route==='system'?request<Health>('/health'):null,
      ]);
      setData({jobs:jobs?.items??[],tasks:tasks?.items??[],reviewSummary:tasks?.summary??null,reports:reports?.items??[],users:users?.items??[],assignees:assignees?.items??[],catalog,comparison,comparisonDatasets:comparisonDatasets?.items??[],profile,history,health});
      setVersion(v=>v+1);
    }catch(e){setError(errorText(e));}finally{setBusy(false);}
  },[permitted,route,user.permissions]);
  useEffect(()=>{void load();},[load]);
  async function logout(){
    try{await post('/auth/logout');onLogout();}catch(e){setError(errorText(e));}
  }
  const goLogin=()=>location.assign(loginPath(path));
  const created=(job:Analysis)=>location.assign(appPath('analyses/'+job.id));
  const id=path.split('/').at(-1)??'';
  const phase1Workspace:NavItem[]=[
    navigation[0].items[0],navigation[0].items[3],navigation[0].items[2],navigation[0].items[1],
  ];
  if(features?.cases)phase1Workspace.push(['cases','เคสคำเตือน',ClipboardList,'']);
  phase1Workspace.push(features?.exports?['exports','รายงาน',FileText,'']:navigation[0].items[4]);
  if(features?.views)phase1Workspace.push(['views','ชุดตัวกรอง',Settings2,'']);
  const menu=features&&(features.cases||features.exports||features.views)
    ?[{...navigation[0],items:phase1Workspace},...navigation.slice(1)]:navigation;
  const activeRoute:Record<string,string>={'analysis-detail':'analyses','review-detail':'review-queue',reports:features?.exports?'exports':'reports'};
  const headings:Record<string,string>={account:'บัญชีของฉัน',cases:'เคสคำเตือน',exports:'รายงาน',views:'ชุดตัวกรอง',notifications:'การแจ้งเตือน','analysis-detail':'ผลวิเคราะห์','review-detail':'ทบทวนคำเตือน'};
  const nav=<><a className="brand" href="/app/overview"><span className="brand-icon"><Shield size={20}/></span><span>IoT Sentinel<small>{user.site}</small></span></a>
    {!user.must_change_password&&<nav aria-label="เมนูพื้นที่ทำงาน">{menu.map(g=>{
      const visible=g.items.filter(entry=>!entry[3]||has(entry[3]));
      return visible.length>0&&<div className="nav-group" key={g.title}><p>{g.title}</p>{visible.map(([key,label,Icon])=>{
        const active=(activeRoute[route]??route)===key;
        return <a key={key} href={appPath(key)} className={active?'active':''} aria-current={active?'page':undefined}><Icon size={19}/><span>{label}</span></a>;
      })}</div>;
    })}</nav>}
  </>;
  let page;
  if(!permitted)page=<Empty title="บัญชีนี้ไม่มีสิทธิ์เข้าหน้านี้" detail="ติดต่อผู้ดูแล site เพื่อขอสิทธิ์ตามหน้าที่" action={<LinkButton to="overview">กลับภาพรวม</LinkButton>}/>;
  else if(error)page=<Notice tone="danger">{error} <button className="button" onClick={()=>void load()}>ลองใหม่</button></Notice>;
  else if(route==='account')page=<AccountPage user={user} onLogout={onLogout}/>;
  else if(route==='guide')page=<GuidePage user={user} features={features}/>;
  else if(route==='notifications')page=<NotificationsPage canManage={has('system.read')}/>;
  else if(['cases','exports','views'].includes(route)&&!features)page=featureError
    ?<Notice tone="danger">{featureError} <Button variant="outline" onClick={()=>setFeatureAttempt(v=>v+1)}>ลองใหม่</Button></Notice>:<Loading/>;
  else if(route==='cases')page=features?.cases?<CasesPage id={path==='/app/cases'?undefined:id} user={user} exportsEnabled={features.exports}/>:<Notice>ยังไม่ได้เปิดใช้เคส</Notice>;
  else if(route==='exports')page=features?.exports?<ReportExportsPage casesEnabled={features.cases}/>:<Notice>ยังไม่ได้เปิดใช้รายงาน PDF และ CSV</Notice>;
  else if(route==='views')page=features?.views?<SavedViewsPage casesEnabled={features.cases}/>:<Notice>ยังไม่ได้เปิดใช้ชุดตัวกรอง</Notice>;
  else if(!data)page=<Loading/>;
  else switch(route){
    case 'overview':page=<Overview jobs={data.jobs} tasks={data.tasks} summary={data.reviewSummary} user={user} features={features}/>;break;
    case 'analyses':page=<HistoryPage user={user} version={version}/>;break;
    case 'analyses/new':page=<NewAnalysis profile={data.profile} user={user} onLogin={goLogin} onCreated={created}/>;break;
    case 'comparisons':page=<NewAnalysis catalog={data.comparison} existing={data.comparisonDatasets} user={user} onLogin={goLogin} onCreated={created} comparison/>;break;
    case 'analysis-detail':page=<AnalysisDetail id={id} user={user} users={data.users} version={version} onRefresh={load} exportsEnabled={Boolean(features?.exports)}/>;break;
    case 'review-detail':
    case 'review-queue':page=<ReviewPage id={route==='review-detail'?id:undefined} user={user} users={data.assignees} version={version} onRefresh={load}/>;break;
    case 'reports':page=<ReportsPage reports={data.reports} user={user} onLogin={goLogin}/>;break;
    case 'models':page=data.catalog&&<ModelsPage catalog={data.catalog} user={user} onRefresh={load}/>;break;
    case 'evaluations':page=<EvaluationPage history={data.history}/>;break;
    case 'admin':page=<AdminPage user={user} users={data.users} version={version} onRefresh={load}/>;break;
    case 'system':page=data.catalog&&<SystemPage health={data.health} catalog={data.catalog}/>;break;
    case 'monitoring':page=<MonitoringPage/>;break;
    default:page=<Empty title="ไม่พบหน้า" detail="เลือกเมนูในพื้นที่ทำงาน" action={<LinkButton to="overview">กลับภาพรวม</LinkButton>}/>;
  }
  return <div className="app-shell">
    <a className="skip-link" href="#main-content">ข้ามไปยังเนื้อหา</a>
    <aside className="sidebar">{nav}</aside>
    <div className="main-shell"><header className="topbar">
      <div className="breadcrumbs">
        <Sheet>
          <SheetTrigger asChild><Button variant="ghost" size="icon" className="ui-icon mobile-only" aria-label="เปิดเมนูหลัก"><Menu/></Button></SheetTrigger>
          <SheetContent side="left" className="workspace-sheet" aria-describedby={undefined} showCloseButton={false}>
            <SheetHeader><SheetTitle>เมนูพื้นที่ทำงาน</SheetTitle><SheetClose asChild><Button variant="ghost" size="icon" className="ui-icon" aria-label="ปิดเมนูหลัก"><X/></Button></SheetClose></SheetHeader>
            <div className="mobile-nav">{nav}</div>
          </SheetContent>
        </Sheet>
        <strong>{item?.[1]??headings[route]??'พื้นที่ทำงาน'}</strong>
      </div>
      <div className="topbar-actions">
        {!user.must_change_password&&<NotificationBell/>}
        {!user.must_change_password&&<Button asChild variant="ghost" size="icon" className="ui-icon">
          <a href={appPath('guide')} aria-label="เปิดคู่มือการใช้งาน" title="คู่มือการใช้งาน"><CircleHelp aria-hidden="true"/></a>
        </Button>}
        <ThemeControl/>
        <Button variant="ghost" size="icon" className="ui-icon" aria-label="โหลดข้อมูลล่าสุด" title="โหลดข้อมูลล่าสุด" disabled={busy} onClick={()=>void load()}><RefreshCw/></Button>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="profile-trigger" aria-label="เมนูบัญชี">
              <span className="avatar">{user.username.slice(0,1).toUpperCase()}</span>
              <span className="profile-name">{user.username}</span><ChevronDown/>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="theme-menu">
            <DropdownMenuItem asChild><a href="/app/account"><UserRound/>บัญชีของฉัน</a></DropdownMenuItem>
            <DropdownMenuItem onSelect={()=>void logout()}><LogOut/>ออกจากระบบ</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header><main id="main-content" tabIndex={-1}>
      {permitted&&features&&(route==='analyses'||route==='review-queue'||route==='reports')&&<div className="inline-actions mb-4">
        {features.views&&route==='analyses'&&<LinkButton to="views?resource=analyses">ชุดตัวกรองงานวิเคราะห์</LinkButton>}
        {features.views&&route==='review-queue'&&<LinkButton to="views?resource=reviews">ชุดตัวกรองงานทบทวน</LinkButton>}
        {features.cases&&route==='review-queue'&&<LinkButton to="cases">จัดกลุ่มคำเตือนเป็นเคส</LinkButton>}
        {features.exports&&route==='reports'&&<LinkButton to="exports">รายงาน PDF และ CSV</LinkButton>}
      </div>}
      <Suspense fallback={<Loading/>}>{page}</Suspense>
    </main></div>
  </div>;
}

function PrivateEntry() {
  const [user,setUser]=useState<User|null>(null);
  const [error,setError]=useState('');
  useEffect(()=>{
    let active=true;
    const end=(expired:boolean)=>{
      if(!active)return;
      setUser(null);
      location.replace(loginPath(location.pathname,expired));
    };
    const sessionChanged=(event:Event)=>{
      if((event as CustomEvent).detail==='PASSWORD_CHANGE_REQUIRED') {
        setUser(null);location.replace('/app/account');
      } else end(true);
    };
    async function check(){
      try{
        const next=await request<User>('/auth/me',{headers:{'X-Sentinel-Passive':'1'}});
        if(!active)return;
        if(next.must_change_password&&location.pathname!=='/app/account'){setUser(null);location.replace('/app/account');return;}
        setError('');
        setUser(previous=>JSON.stringify(previous)===JSON.stringify(next)?previous:next);
      }catch(e){
        if(!active)return;
        setUser(null);
        if(e instanceof ApiError&&e.status===401)end(true);
        else setError(errorText(e));
      }
    }
    const restored=(event:PageTransitionEvent)=>{if(event.persisted){setUser(null);void check();}};
    window.addEventListener('sentinel-session-changed',sessionChanged);
    window.addEventListener('focus',check);
    window.addEventListener('pageshow',restored);
    const timer=window.setInterval(check,30000);
    void check();
    return ()=>{active=false;clearInterval(timer);window.removeEventListener('sentinel-session-changed',sessionChanged);window.removeEventListener('focus',check);window.removeEventListener('pageshow',restored);};
  },[]);
  if(error)return <main className="auth-main"><Notice tone="danger">{error}</Notice><a className="button" href="/login">ไปหน้าเข้าสู่ระบบ</a></main>;
  if(!user)return <Loading/>;
  return <Workspace key={user.id+user.role+user.permissions.join(',')} user={user} onLogout={()=>{setUser(null);location.replace('/login')}}/>;
}

export default function App(){
  const path=location.pathname;
  const oldRoute=location.hash.slice(1);
  const legacyPath=path==='/'&&/^(overview|analyses|review-queue|models|comparisons|evaluations|reports|system|admin|monitoring)(\/|$)/.test(oldRoute)?safeDestination(appPath(oldRoute)):null;
  useEffect(()=>{if(legacyPath)location.replace(legacyPath);},[legacyPath]);
  if(legacyPath)return <Loading/>;
  if(path==='/login')return <LoginPage/>;
  if(path==='/app'||path.startsWith('/app/'))return <PrivateEntry/>;
  return <LandingPage/>;
}
