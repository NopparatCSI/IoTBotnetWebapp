import {useState} from 'react';
import type {ReactNode} from 'react';
import {ArrowUpRight,FileSearch,X} from 'lucide-react';
import {Alert} from '@/components/ui/alert';
import {Badge as UIBadge} from '@/components/ui/badge';
import {Button} from '@/components/ui/button';
import {Card} from '@/components/ui/card';
import {Dialog as UIDialog, DialogClose, DialogContent, DialogTitle} from '@/components/ui/dialog';
import {Skeleton} from '@/components/ui/skeleton';
import {stateLabels} from './types';
import {appPath} from './routes';
export function Badge({children,tone='neutral'}:{children:ReactNode;tone?:string}){return <UIBadge variant="outline" className={'badge '+tone}>{children}</UIBadge>}
export function Source({value}:{value:string}){const labels:Record<string,string>={synthetic:'ข้อมูลสังเคราะห์',upload_unverified:'อัปโหลด · ยังไม่ยืนยันแหล่ง',verified_features:'Features ที่ตรวจแหล่งแล้ว',pcap_replay:'PCAP replay',live:'Live'};return <Badge tone={value==='synthetic'?'purple':'neutral'}>{labels[value]??value}</Badge>}
export function Status({value}:{value:string}){return <Badge tone={value==='failed'?'danger':['partial','cancel_requested'].includes(value)?'warning':['running','queued'].includes(value)?'blue':value==='completed'?'success':'neutral'}><span className="status-dot"/>{stateLabels[value]??value}</Badge>}
export function Empty({title,detail,action}:{title:string;detail:string;action?:ReactNode}){return <div className="empty"><span className="empty-icon"><FileSearch size={26}/></span><h3>{title}</h3><p>{detail}</p>{action}</div>}
export function Loading(){return <div className="workspace-loading" role="status"><span>กำลังโหลดข้อมูล…</span><Skeleton className="h-3 w-40"/><Skeleton className="h-24 w-full"/></div>}
export function Notice({children,tone='blue'}:{children:ReactNode;tone?:string}){return <Alert className={'notice '+tone} role={tone==='danger'?'alert':undefined}>{children}</Alert>}
export function Panel({title,eyebrow,action,children,className=''}:{title:string;eyebrow?:string;action?:ReactNode;children:ReactNode;className?:string}){return <Card className={'panel '+className}><header className="panel-head"><div>{eyebrow&&<p className="eyebrow">{eyebrow}</p>}<h2>{title}</h2></div>{action}</header>{children}</Card>}
export function LinkButton({to,children,primary=false}:{to:string;children:ReactNode;primary?:boolean}){return <Button asChild variant={primary?'default':'outline'}><a href={appPath(to)}>{children}<ArrowUpRight size={16}/></a></Button>}
export function ListPagination({offset,limit,count,change}:{offset:number;limit:number;count:number;change:(offset:number)=>void}){
  if(offset===0&&count<=limit)return null;
  return <div className="pagination">
    <span>{offset<count?`${offset+1}–${Math.min(offset+limit,count)} จาก ${count} รายการ`:`${count} รายการ`}</span>
    <div><Button type="button" variant="outline" disabled={!offset} onClick={()=>change(Math.max(0,offset-limit))}>ก่อนหน้า</Button>
      <Button type="button" variant="outline" disabled={offset+limit>=count} onClick={()=>change(offset+limit)}>ถัดไป</Button></div>
  </div>;
}
export function Dialog({title,children,onClose,wide=false}:{title:string;children:ReactNode;onClose:()=>void;wide?:boolean}){
 const [previous]=useState(()=>document.activeElement instanceof HTMLElement?document.activeElement:null);
 return <UIDialog open onOpenChange={open=>{if(!open)onClose();}}>
   <DialogContent showCloseButton={false} aria-describedby={undefined} onPointerDownOutside={event=>event.preventDefault()}
     onCloseAutoFocus={event=>{event.preventDefault();previous?.focus({preventScroll:true});}}
     className={wide?'workspace-dialog workspace-dialog-wide':'workspace-dialog'}>
     <header className="dialog-head">
       <DialogTitle>{title}</DialogTitle>
       <DialogClose asChild><Button variant="ghost" size="icon" className="ui-icon" aria-label="ปิดหน้าต่าง"><X/></Button></DialogClose>
     </header>
     {children}
   </DialogContent>
 </UIDialog>;
}
