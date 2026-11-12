import {useEffect,useState} from 'react';
import {errorText,post,request} from './api';
import type {ManagedUser,User} from './types';
import {date} from './types';
import {Dialog,Notice,Panel} from './ui';

type Session = {created_at:number;last_seen:number;expires:number;current:boolean};
const sessionDate = (seconds:number) => date(new Date(seconds*1000).toISOString());

export function AccountPage({user,onLogout}:{user:User;onLogout:()=>void}) {
  const [sessions,setSessions] = useState<Session[]>([]);
  const [current,setCurrent] = useState('');
  const [next,setNext] = useState('');
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState('');
  useEffect(()=>{
    let active=true;
    request<{items:Session[]}>('/auth/sessions').then(r=>{if(active)setSessions(r.items)}).catch(e=>{if(active)setError(errorText(e))});
    return ()=>{active=false};
  },[]);
  async function run(path:string,body?:unknown){
    setBusy(true);setError('');
    try {await post(path,body);onLogout();} catch(e){setError(errorText(e));setBusy(false);}
  }
  return <><div className="page-title"><div><p className="eyebrow">ACCOUNT</p><h1>บัญชีของฉัน</h1><p>{user.username} · {user.site}</p></div></div>
    {user.must_change_password&&<Notice tone="warning">ตั้งรหัสผ่านใหม่ก่อนเริ่มงานด้วยบัญชีนี้</Notice>}
    {error&&<Notice tone="danger">{error}</Notice>}
    <Panel title="เปลี่ยนรหัสผ่าน"><p className="muted">เมื่อบันทึกแล้ว ระบบจะออกจากระบบทุกอุปกรณ์และให้คุณเข้าสู่ระบบใหม่</p>
      <form onSubmit={e=>{e.preventDefault();void run('/auth/password',{current_password:current,new_password:next})}}>
        <div className="field"><label htmlFor="current-password">รหัสผ่านปัจจุบัน</label><input id="current-password" type="password" autoComplete="current-password" required value={current} onChange={e=>setCurrent(e.target.value)}/></div>
        <div className="field"><label htmlFor="next-password">รหัสผ่านใหม่ อย่างน้อย 10 ตัวอักษร</label><input id="next-password" type="password" autoComplete="new-password" required minLength={10} maxLength={128} value={next} onChange={e=>setNext(e.target.value)}/></div>
        <button className="button primary" disabled={busy}>บันทึกรหัสผ่านใหม่</button>
      </form></Panel>
    <Panel title="เซสชันที่ใช้งานได้" action={<button className="button" disabled={busy} onClick={()=>void run('/auth/logout-all')}>ออกจากระบบทุกอุปกรณ์</button>}>
      <p className="muted">หมดอายุเมื่อไม่ใช้งาน 30 นาที หรือครบ 8 ชั่วโมงหลังเข้าสู่ระบบ</p>
      <ul>{sessions.map((s,i)=><li key={`${s.created_at}-${i}`}>{s.current?'เซสชันนี้':'อีกเซสชัน'} · ใช้งานล่าสุด {sessionDate(s.last_seen)} · หมดอายุ {sessionDate(s.expires)}</li>)}</ul>
    </Panel>
  </>;
}

export function ManageAccount({account,onClose,onSaved}:{account:ManagedUser;onClose:()=>void;onSaved:()=>void}) {
  const [role,setRole] = useState(account.role);
  const [disabled,setDisabled] = useState(account.disabled);
  const [permissions,setPermissions] = useState<string[]>(account.permissions.filter(p=>p==='comparison.run'||p==='review.assign'));
  const [temporary,setTemporary] = useState('');
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState('');
  async function save(action:'update'|'reset'|'revoke') {
    setBusy(true);setError('');
    const path='/users/'+account.id;
    try {
      if(action==='update')await request(path,{method:'PATCH',body:JSON.stringify({role,disabled,expected_revision:account.revision,permissions:role==='analyst'?permissions:[]})});
      if(action==='reset')await post(path+'/reset-password',{temporary_password:temporary});
      if(action==='revoke')await post(path+'/revoke-sessions');
      onSaved();onClose();
    } catch(e){setError(errorText(e));setBusy(false);}
  }
  return <Dialog title={'จัดการบัญชี '+account.username} onClose={onClose}>
    <div className="dialog-body">
      {error&&<Notice tone="danger">{error}</Notice>}
      <form onSubmit={e=>{e.preventDefault();void save('update')}}>
        <div className="field"><label htmlFor="account-role">บทบาท</label><select id="account-role" value={role} onChange={e=>setRole(e.target.value as User['role'])}><option value="viewer">Viewer</option><option value="analyst">IT Analyst</option><option value="ml_maintainer">ML Maintainer</option><option value="admin">Admin</option></select></div>
        <label className="check-row"><input type="checkbox" checked={disabled} onChange={e=>setDisabled(e.target.checked)}/> ระงับบัญชี</label>
        {role==='analyst'&&<fieldset><legend>สิทธิ์เพิ่มเติม</legend>{[['review.assign','มอบหมายงานทบทวน'],['comparison.run','เริ่มงานเปรียบเทียบ']].map(([key,label])=><label className="check-row" key={key}><input type="checkbox" checked={permissions.includes(key)} onChange={e=>setPermissions(e.target.checked?[...permissions,key]:permissions.filter(p=>p!==key))}/> {label}</label>)}</fieldset>}
        <button className="button primary" disabled={busy}>บันทึกและยกเลิกเซสชันเดิม</button>
      </form>
      <form onSubmit={e=>{e.preventDefault();void save('reset')}}>
        <div className="field"><label htmlFor="temporary-password">รหัสผ่านชั่วคราวใหม่</label><input id="temporary-password" type="password" autoComplete="new-password" required minLength={10} maxLength={128} value={temporary} onChange={e=>setTemporary(e.target.value)}/></div>
        <button className="button" disabled={busy}>ตั้งรหัสชั่วคราว</button>
      </form>
      <button className="button" disabled={busy} onClick={()=>void save('revoke')}>ยกเลิกเซสชันทุกอุปกรณ์</button>
    </div>
  </Dialog>;
}
