import {useCallback,useEffect,useRef,useState} from 'react';
import type {ReactNode} from 'react';
import {Check} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {Card} from '@/components/ui/card';
import {errorText,request} from './api';
import {number} from './types';
import {Notice} from './ui';
import type {Snapshot} from './dashboardData';

const passive = {'X-Sentinel-Passive':'1'};

export function useDashboard<T extends Snapshot>(body:string, version:number) {
  const [state,setState] = useState<{body:string; version:number; data:T|null; error:string}|null>(null);
  const active = useRef<{id:string; controller:AbortController}|null>(null);
  const data = state?.body===body ? state.data : null;
  const pending = state?.body!==body || state.version!==version;
  const error = pending ? '' : state.error;

  useEffect(()=>{
    const controller = new AbortController();
    void request<T>('/dashboard/snapshots',{method:'POST',body,signal:controller.signal})
      .then(result=>{if (!controller.signal.aborted) setState({body,version,data:result,error:''});})
      .catch(reason=>{if (!controller.signal.aborted) setState({body,version,data:null,error:errorText(reason)});});
    return ()=>controller.abort();
  },[body,version]);

  const invalidate = useCallback((id:string, message:string)=>{
    setState(current=>current?.data?.id===id ? {...current,data:null,error:message} : current);
  },[]);

  const validate = useCallback(async (id:string, background=false)=>{
    const validation = active.current;
    if (!validation || validation.id!==id || validation.controller.signal.aborted) return false;
    const {signal} = validation.controller;
    try {
      await request('/dashboard/snapshots/'+id+'?validate_only=true',{signal,headers:background?passive:{}});
      return !signal.aborted;
    } catch (reason) {
      if (!signal.aborted) {
        validation.controller.abort();
        invalidate(id,errorText(reason));
      }
      return false;
    }
  },[invalidate]);

  useEffect(()=>{
    if (!data) return;
    const controller = new AbortController();
    active.current = {id:data.id,controller};
    const check = ()=>{if (document.visibilityState==='visible') void validate(data.id,true);};
    const interval = window.setInterval(check,15000);
    const expiry = window.setTimeout(()=>{
      controller.abort();
      invalidate(data.id,'ข้อมูลชุดนี้หมดอายุ กรุณารีเฟรชแดชบอร์ด');
    },Math.max(0,Date.parse(data.expires_at)-Date.now()));
    document.addEventListener('visibilitychange',check);
    return ()=>{
      controller.abort();
      window.clearInterval(interval);
      window.clearTimeout(expiry);
      document.removeEventListener('visibilitychange',check);
    };
  },[data,invalidate,validate]);

  return {data,error,validate,refreshing:pending&&!!data};
}

export const clampOffset = (offset:number,limit:number,count:number) =>
  Math.min(offset,Math.floor(Math.max(0,count-1)/limit)*limit);

export function DashboardError({message,retry}:{message:string;retry:()=>void}) {
  return <Notice tone="danger">{message} <Button type="button" variant="outline" onClick={retry}>รีเฟรชแดชบอร์ด</Button></Notice>;
}

export type FilterBar = {label:string; count:number; detail?:string; active?:boolean; select:()=>void};

export function Bars({items,empty='ไม่มีข้อมูลในช่วงที่เลือก',scale}:{
  items:FilterBar[];empty?:string;scale?:number;
}) {
  const max = Math.max(0,...items.map(item=>item.count));
  if (!max) return <p className="muted">{empty}</p>;
  return <div className="dash-bars">{items.map(item=><button className="dash-bar" type="button" key={item.label}
    onClick={item.select} aria-pressed={!!item.active} disabled={!item.count && !item.active}>
    <span>{item.label}</span><span className="dash-bar-track" aria-hidden="true"><span style={{width:(item.count/(scale??max)*100)+'%'}}/></span>
    <strong>{number(item.count)}{item.detail&&<small> {item.detail}</small>}</strong>
  </button>)}</div>;
}

export function Metric({label,value,select,active,controls}:{
  label:string;value:ReactNode;select?:()=>void;active?:boolean;controls?:string;
}) {
  if (!select) {
    return <Card className="dash-metric">
      <span className="dash-metric-label">{label}</span><strong>{value}</strong>
    </Card>;
  }
  return <Button type="button" variant="outline" className="dash-metric"
    onClick={select} aria-pressed={!!active} aria-controls={controls}>
    <span className="dash-metric-heading">
      <span className="dash-metric-label">{label}</span>
      <Check className="dash-metric-check" aria-hidden="true"/>
    </span>
    <strong>{value}</strong>
  </Button>;
}

export function DataTable({headers,children}:{headers:string[];children:ReactNode}) {
  return <div className="table-scroll"><table><thead><tr>{headers.map(label=><th scope="col" key={label}>{label}</th>)}</tr></thead>
    <tbody>{children}</tbody></table></div>;
}
