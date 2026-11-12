import {useEffect, useState} from 'react';
import {ArrowDown, ArrowLeft, ArrowRight, CheckCircle2, ChevronDown, ClipboardCheck, Database, Eye, EyeOff, FileUp, Layers3, LockKeyhole, Monitor, Moon, Shield, Sun} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {Card, CardContent, CardHeader, CardTitle} from '@/components/ui/card';
import {DropdownMenu, DropdownMenuContent, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuTrigger} from '@/components/ui/dropdown-menu';
import {Input} from '@/components/ui/input';
import {errorText, post} from './api';
import {safeDestination} from './routes';
import type {User} from './types';
import {Notice} from './ui';

const themeKey = 'iot-sentinel-theme';
const themes = {dark: {label: 'มืด', icon: Moon}, light: {label: 'สว่าง', icon: Sun}, system: {label: 'ตามระบบ', icon: Monitor}};
type Theme = keyof typeof themes;

function storedTheme(): Theme {
  try {
    const saved = localStorage.getItem(themeKey);
    if (saved === 'light' || saved === 'system') return saved;
  } catch { /* Browser storage can be unavailable. */ }
  return 'dark';
}

export function ThemeControl() {
  const [theme, setTheme] = useState<Theme>(storedTheme);
  useEffect(() => {
    const media = matchMedia('(prefers-color-scheme: dark)');
    const apply = () => {
      document.documentElement.dataset.theme = theme === 'system' ? (media.matches ? 'dark' : 'light') : theme;
    };
    apply();
    if (theme === 'system') media.addEventListener('change', apply);
    try { localStorage.setItem(themeKey, theme); } catch { /* Keep the current selection in memory. */ }
    return () => media.removeEventListener('change', apply);
  }, [theme]);
  const Icon = themes[theme].icon;
  return <DropdownMenu>
    <DropdownMenuTrigger asChild>
      <Button variant="ghost" size="icon" className="ui-icon" aria-label="ธีมการแสดงผล" title="ธีมการแสดงผล"><Icon /></Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" className="theme-menu">
      <DropdownMenuRadioGroup value={theme} onValueChange={value => setTheme(value as Theme)}>
        {Object.entries(themes).map(([key, {label, icon: ThemeIcon}]) =>
          <DropdownMenuRadioItem value={key} key={key}><ThemeIcon />{label}</DropdownMenuRadioItem>
        )}
      </DropdownMenuRadioGroup>
    </DropdownMenuContent>
  </DropdownMenu>;
}

function PublicHeader({landing = false}: {landing?: boolean}) {
  return <header className="public-header"><div className="public-wrap public-nav">
    <a className="brand" href="/" aria-label="IoT Sentinel หน้าหลัก">
      <span className="brand-icon"><Shield size={20}/></span><span>IoT Sentinel</span>
    </a>
    {landing && <nav aria-label="เมนูสาธารณะ"><a href="#workflow">ขั้นตอน</a><a href="#capabilities">ความสามารถ</a><a href="#public-models">โมเดล</a></nav>}
    <div className="public-actions"><ThemeControl/>{landing && <Button variant="outline" asChild><a href="/login">เข้าสู่ระบบ</a></Button>}</div>
  </div></header>;
}

const steps = [
  {icon: FileUp, title: 'นำเข้าไฟล์', detail: 'CSV หรือ JSON ที่มี features ของทราฟฟิก'},
  {icon: CheckCircle2, title: 'ตรวจข้อมูลและประเมิน', detail: 'ตรวจ schema 115 features ก่อนส่งเข้าโมเดล'},
  {icon: ClipboardCheck, title: 'ทบทวนผลและเก็บหลักฐาน', detail: 'เปิดผลตรวจและบันทึกการทบทวนตามสิทธิ์'},
];

const capabilities = [
  {icon: Database, title: 'วิเคราะห์ข้อมูล', detail: 'อัปโหลดไฟล์ ติดตามงาน และกลับมาดูผลจากประวัติได้'},
  {icon: ClipboardCheck, title: 'จัดการคำเตือน', detail: 'มอบหมายงาน บันทึกหลักฐาน และส่งออกรายงานตามสิทธิ์'},
  {icon: Layers3, title: 'เปรียบเทียบโมเดล', detail: 'ศึกษาผลของ RF36, RF44 และ XGBoost44 จากข้อมูลชุดเดียวกันในพื้นที่ ML'},
];

const models = [
  ['RF36', 'ชุดตรวจหลักสำหรับงานวิเคราะห์ไฟล์'],
  ['RF44', 'Random Forest สำหรับเปรียบเทียบผล'],
  ['XGBoost44', 'Gradient boosting สำหรับเปรียบเทียบผล'],
];

export function LandingPage() {
  return <div className="public-shell">
    <PublicHeader landing/>
    <main className="public-wrap landing-main">
      <section className="public-hero">
        <div className="hero-intro">
          <p className="hero-context"><span /> ระบบวิเคราะห์ไฟล์แบบออฟไลน์</p>
          <h1>วิเคราะห์ข้อมูล IoT<br/> <span>จัดการคำเตือน</span><br/> ในที่เดียว</h1>
          <p className="hero-description">พื้นที่ทำงานสำหรับทีม IT ตั้งแต่ตรวจไฟล์และอ่านผลจากโมเดล ไปจนถึงทบทวนและเก็บหลักฐาน</p>
          <div className="public-actions">
            <Button size="lg" asChild><a href="/login">เข้าสู่พื้นที่ทำงาน <ArrowRight/></a></Button>
            <Button size="lg" variant="outline" asChild><a href="#capabilities">ดูความสามารถ <ArrowDown/></a></Button>
          </div>
        </div>
        <div className="workflow-frame" id="workflow">
          <Card className="workflow-card">
            <div className="workflow-illustration" aria-hidden="true">
              <span className="workflow-orbits"/>
              <span className="workflow-node"><FileUp size={17}/></span>
              <span className="workflow-core"><Shield size={31}/></span>
              <span className="workflow-node workflow-node-review"><ClipboardCheck size={17}/></span>
            </div>
            <CardHeader className="workflow-head">
              <div><CardTitle><h2>จากไฟล์ถึงผลทบทวน</h2></CardTitle><p>ขั้นตอนการทำงาน</p></div>
            </CardHeader>
            <CardContent>
              <ol className="workflow-list">{steps.map(({icon: Icon, title, detail}) =>
                <li key={title}><span className="surface-icon"><Icon size={19}/></span><div><strong>{title}</strong><p>{detail}</p></div></li>
              )}</ol>
            </CardContent>
          </Card>
        </div>
      </section>
      <section id="capabilities" className="landing-section" aria-labelledby="capabilities-title">
        <h2 id="capabilities-title">งานที่ทำได้ในระบบ</h2>
        <div className="landing-grid">
          {capabilities.map(({icon: Icon, title, detail}) => <Card className="capability-card" key={title}>
            <span className="surface-icon"><Icon size={21}/></span><h3>{title}</h3><p>{detail}</p>
          </Card>)}
        </div>
      </section>
      <section id="public-models" className="landing-section" aria-labelledby="models-title">
        <h2 id="models-title">โมเดลในโครงการ</h2>
        <div className="landing-grid">
          {models.map(([name, detail]) => <Card className="capability-card model-summary" key={name}><h3>{name}</h3><p>{detail}</p></Card>)}
        </div>
        <Notice tone="neutral">ระบบรุ่นนี้รองรับการวิเคราะห์ไฟล์ features แบบออฟไลน์ การตรวจทราฟฟิกสดและการประเมินเพื่อใช้งานจริงยังอยู่ระหว่างพัฒนา</Notice>
      </section>
    </main>
    <footer className="public-footer"><div className="public-wrap"><span>IoT Sentinel</span><a href="/login">เข้าสู่ระบบสำหรับเจ้าหน้าที่ <ArrowRight size={15}/></a></div></footer>
  </div>;
}

export function LoginPage() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const params = new URLSearchParams(location.search);

  async function submit() {
    if (busy) return;
    setBusy(true);
    setError('');
    try {
      const user = await post<User>('/auth/login', {username, password});
      location.replace(user.must_change_password ? '/app/account' : safeDestination(params.get('next')));
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  }

  return <div className="public-shell auth-shell">
    <PublicHeader/>
    <main className="public-wrap login-layout">
      <div className="login-intro">
        <span className="surface-icon"><LockKeyhole size={23}/></span>
        <h1>เข้าสู่ระบบ<br/>สำหรับเจ้าหน้าที่</h1>
        <p>ใช้บัญชีที่ผู้ดูแลไซต์จัดให้เพื่อเปิดพื้นที่ทำงานของคุณ</p>
        <a href="/" className="text-link"><ArrowLeft size={16}/> กลับหน้าแนะนำ</a>
      </div>
      <Card className="login-card">
        <CardHeader><CardTitle><h2>บัญชี IoT Sentinel</h2></CardTitle></CardHeader>
        <CardContent>
          {params.has('expired') && <Notice tone="warning">เซสชันสิ้นสุดแล้ว กรุณาเข้าสู่ระบบอีกครั้ง</Notice>}
          <form className="login-form" onSubmit={e => {e.preventDefault(); void submit();}}>
            <label htmlFor="login-username">ชื่อบัญชี</label>
            <Input id="login-username" autoComplete="username" required maxLength={80} value={username} onChange={e => setUsername(e.target.value)}/>
            <label htmlFor="login-password">รหัสผ่าน</label>
            <div className="login-password">
              <Input id="login-password" type={show ? 'text' : 'password'} autoComplete="current-password" required maxLength={128} value={password} onChange={e => setPassword(e.target.value)}/>
              <Button type="button" variant="ghost" size="icon" className="ui-icon" aria-label={show ? 'ซ่อนรหัสผ่าน' : 'แสดงรหัสผ่าน'} aria-pressed={show} onClick={() => setShow(!show)}>
                {show ? <EyeOff/> : <Eye/>}
              </Button>
            </div>
            {error && <Notice tone="danger">{error}</Notice>}
            <Button size="lg" type="submit" disabled={busy}>{busy ? 'กำลังเข้าสู่ระบบ…' : 'เข้าสู่ระบบ'} <ArrowRight/></Button>
          </form>
          <details className="login-help"><summary>ขอสิทธิ์หรือขอรหัสผ่านใหม่ <ChevronDown size={16}/></summary><p>ติดต่อผู้ดูแลไซต์เพื่อขอบัญชีหรือรหัสผ่านชั่วคราว เมื่อได้รับรหัสชั่วคราว ระบบจะให้ตั้งรหัสใหม่หลังเข้าสู่ระบบ</p></details>
        </CardContent>
      </Card>
    </main>
  </div>;
}
