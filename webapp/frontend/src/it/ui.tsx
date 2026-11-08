import {useEffect,useRef} from 'react';
import type {KeyboardEvent,ReactNode} from 'react';
import {ArrowUpRight,FileSearch,LoaderCircle,X} from 'lucide-react';
import {stateLabels} from './types';
export function Badge({children,tone='neutral'}:{children:ReactNode;tone?:string}){return <span className={'badge '+tone}>{children}</span>}
export function Source({value}:{value:string}){const labels:Record<string,string>={synthetic:'ข้อมูลสังเคราะห์',upload_unverified:'อัปโหลด · ยังไม่ยืนยันแหล่ง',verified_features:'Features ที่ตรวจแหล่งแล้ว',pcap_replay:'PCAP replay',live:'Live'};return <Badge tone={value==='synthetic'?'purple':'neutral'}>{labels[value]??value}</Badge>}
export function Status({value}:{value:string}){return <Badge tone={value==='failed'?'danger':['partial','cancel_requested'].includes(value)?'warning':['running','queued'].includes(value)?'blue':value==='completed'?'success':'neutral'}><span className="status-dot"/>{stateLabels[value]??value}</Badge>}
export function Empty({title,detail,action}:{title:string;detail:string;action?:ReactNode}){return <div className="empty"><span className="empty-icon"><FileSearch size={26}/></span><h3>{title}</h3><p>{detail}</p>{action}</div>}
export function Loading(){return <div className="loading" role="status"><LoaderCircle className="spin" size={22}/> กำลังโหลดข้อมูล…</div>}
export function Notice({children,tone='blue'}:{children:ReactNode;tone?:string}){return <div className={'notice '+tone} role={tone==='danger'?'alert':undefined}>{children}</div>}
export function Panel({title,eyebrow,action,children,className=''}:{title:string;eyebrow?:string;action?:ReactNode;children:ReactNode;className?:string}){return <section className={'panel '+className}><header className="panel-head"><div>{eyebrow&&<p className="eyebrow">{eyebrow}</p>}<h2>{title}</h2></div>{action}</header>{children}</section>}
export function LinkButton({to,children,primary=false}:{to:string;children:ReactNode;primary?:boolean}){return <a className={'button '+(primary?'primary':'')} href={'#'+to}>{children}<ArrowUpRight size={16}/></a>}
export function Dialog({title,children,onClose,wide=false}:{title:string;children:ReactNode;onClose:()=>void;wide?:boolean}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const dialog=ref.current;const previous=document.activeElement instanceof HTMLElement?document.activeElement:null;if(dialog&&!dialog.open){dialog.showModal();dialog.querySelector<HTMLElement>('input:not([type=hidden]),select,textarea')?.focus()}return()=>{if(dialog?.open)dialog.close();previous?.focus({preventScroll:true})}},[]);
 function keepFocus(event:KeyboardEvent<HTMLDialogElement>){
  if(event.key!=='Tab')return;
  const controls=Array.from(event.currentTarget.querySelectorAll<HTMLElement>('button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex="0"]')).filter(el=>el.getClientRects().length>0);
  const first=controls[0],last=controls[controls.length-1];
  if(!first){event.preventDefault();return}
  if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus()}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus()}
 }
 return <dialog ref={ref} aria-label={title} className={wide?'wide':''} onKeyDown={keepFocus} onCancel={onClose}><header className="dialog-head"><h2>{title}</h2><button className="icon-button" aria-label="ปิดหน้าต่าง" onClick={onClose}><X size={20}/></button></header>{children}</dialog>;
}
