import {useEffect,useRef,useState} from 'react';
import {ArrowLeft,ArrowRight,Check,ChevronRight,Download,FileCheck2,FlaskConical,RefreshCw,UploadCloud} from 'lucide-react';
import type {Analysis,AnalysisProfile,ComparisonDataset,ComparisonOptions,Dataset,ResultRow,User} from './types';
import {date,number,terminal} from './types';
import {ApiError,errorText,post,request} from './api';
import {appPath} from './routes';
import {useListPage} from './listPage';
import {Badge,Dialog,Empty,LinkButton,ListPagination,Loading,Notice,Panel,Source,Status} from './ui';

export function NewAnalysis({catalog,profile,existing=[],user,onLogin,onCreated,comparison=false}:{catalog?:ComparisonOptions|null;profile?:AnalysisProfile|null;existing?:ComparisonDataset[];user:User|null;onLogin:()=>void;onCreated:(job:Analysis)=>void;comparison?:boolean}){
 const mode=comparison?'comparison':'primary';
 const [picked,setPicked]=useState('');
 const [file,setFile]=useState<File|null>(null),[source,setSource]=useState('upload_unverified'),[dataset,setDataset]=useState<Dataset|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[fields,setFields]=useState<unknown>(null);
 const [selected,setSelected]=useState<Record<string,string>>({RF36:'',RF44:'',XGBoost44:''});
 const key=useRef(crypto.randomUUID());
 const input=useRef<HTMLInputElement>(null);
 const canWrite=user?.permissions.includes(comparison?'comparison.run':'analysis.create');
 async function validate(){if(!file)return;setBusy(true);setError('');setFields(null);try{const data=await request<Dataset>('/datasets?filename='+encodeURIComponent(file.name)+'&source='+source+'&purpose='+mode,{method:'POST',body:file});setDataset(data);key.current=crypto.randomUUID()}catch(e){setError(errorText(e));if(e instanceof ApiError)setFields(e.fields)}finally{setBusy(false)}}
 async function start(){const datasetId=dataset?.id??picked;if(!datasetId)return;setBusy(true);setError('');try{const ids=comparison?['RF36','RF44','XGBoost44'].map(f=>selected[f]):[];onCreated(await post<Analysis>('/analyses',{dataset_id:datasetId,mode,bundle_ids:ids,idempotency_key:key.current}))}catch(e){setError(errorText(e))}finally{setBusy(false)}}
 function choose(f:File|undefined){if(busy)return;setPicked('');setFile(f??null);setDataset(null);setError('');setFields(null)}
 return <><div className="page-title"><div><p className="eyebrow">OFFLINE ANALYSIS</p><h1>{comparison?'ห้องเปรียบเทียบโมเดล':'เริ่มการวิเคราะห์'}</h1><p>ตรวจข้อมูลก่อนส่งเข้าโมเดล แล้วเก็บผลให้กลับมาทบทวนได้</p></div><Badge tone="blue">CSV / JSON · 115 features</Badge></div>
 {!user?<Panel title="เริ่มต้นด้วยบัญชี local"><Empty title="เข้าสู่ระบบเพื่ออัปโหลดข้อมูล" detail="ไฟล์ งานตรวจ และรายการทบทวนจะผูกกับบัญชีและ site ของคุณ" action={<button className="button primary" onClick={onLogin}>ตั้งค่าบัญชี / เข้าสู่ระบบ <ArrowRight size={16}/></button>}/></Panel>:!canWrite?<Notice tone="warning">บัญชี {user.role} ดูข้อมูลได้ แต่ไม่มีสิทธิ์สร้างงานวิเคราะห์</Notice>:<>
 <div className="stepper"><span className="active"><b>1</b> เลือกข้อมูล</span><ChevronRight size={17}/><span className={dataset?'active':''}><b>2</b> ตรวจความถูกต้อง</span><ChevronRight size={17}/><span><b>3</b> ประเมินและทบทวน</span></div>
 <div className="grid upload-grid"><Panel title="ข้อมูลสำหรับตรวจ" eyebrow="01 / INPUT">{comparison&&existing.length>0&&<div className="field"><label htmlFor="comparison-dataset">ชุดข้อมูลที่ใช้ได้</label><select id="comparison-dataset" disabled={busy} value={picked} onChange={e=>{choose(undefined);setPicked(e.target.value);key.current=crypto.randomUUID()}}><option value="">อัปโหลดไฟล์ใหม่</option>{existing.map(d=><option key={d.id} value={d.id}>{d.name} · {d.rows} แถว</option>)}</select></div>}<label className="drop-zone" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();choose(e.dataTransfer.files[0])}}><input ref={input} disabled={busy} type="file" accept=".csv,.json" onChange={e=>choose(e.target.files?.[0])} aria-label="เลือกไฟล์ CSV หรือ JSON"/><span className="upload-icon"><UploadCloud size={32}/></span><strong>{file?file.name:'เลือกไฟล์ หรือลากมาวางที่นี่'}</strong><span>CSV UTF-8 หรือ JSON · สูงสุด 8 MiB / 1,000 แถว</span><span className="button">เลือกไฟล์จากเครื่อง</span></label>
 <div className="field"><label htmlFor="source-mode">ที่มาของข้อมูล</label><select id="source-mode" disabled={busy} value={source} onChange={e=>{setSource(e.target.value);setDataset(null)}}><option value="upload_unverified">ไฟล์อัปโหลด · ยังไม่ยืนยันแหล่ง</option><option value="synthetic">ข้อมูลสังเคราะห์สำหรับทดสอบ</option></select></div><div className="inline-actions"><a className="text-link" href="/api/v1/examples/template.csv">ดาวน์โหลดหัวคอลัมน์ 115 features <Download size={15}/></a><a className="text-link" href="/api/v1/examples/synthetic-mixed.csv">ไฟล์ทดสอบสังเคราะห์</a></div><button className="button primary full" disabled={!file||busy||!!dataset} onClick={validate}>{dataset?<Check size={18}/>:<FileCheck2 size={18}/>} {busy&&!dataset?'กำลังตรวจไฟล์…':dataset?'ผ่านการตรวจข้อมูลแล้ว':'ตรวจสอบไฟล์ก่อนเริ่ม'}</button>
 {dataset&&<div className="validation-summary"><div><Check size={20}/><strong>พร้อมประเมิน {number(dataset.rows)} แถว</strong></div><p>ครบ 115 คอลัมน์ · ตัวเลข finite · ไม่เติมค่าที่หาย</p><Source value={dataset.source}/><code className="hash">SHA-256 {dataset.sha256}</code><details><summary>ดูตัวอย่าง 3 แถวแรก (6 features แรก)</summary>{dataset.preview.map(r=><p key={r.row_index}>แถว {r.row_index}: <code>{r.features.join(', ')}</code></p>)}</details></div>}
 </Panel><Panel title={comparison?'เลือกชุดเปรียบเทียบ':'ชุดตรวจสำหรับงาน IT'} eyebrow="02 / ANALYSIS">
 {comparison&&catalog?<><p className="muted">เลือกหนึ่ง fold ต่อโมเดลเพื่อเปรียบเทียบผลในแถวเดียวกัน</p>
 {['RF36','RF44','XGBoost44'].map(f=><div className="field" key={f}><label htmlFor={'bundle-'+f}>{f}</label><select id={'bundle-'+f} disabled={busy} value={selected[f]} onChange={e=>{setSelected(s=>({...s,[f]:e.target.value}));key.current=crypto.randomUUID()}}><option value="">เลือก fold</option>{catalog.bundles.filter(b=>b.family===f).map(b=><option value={b.id} key={b.id}>{b.fold} · cutoff {b.threshold.toPrecision(8)}</option>)}</select></div>)}</>:<Notice tone={profile?.configured?'blue':'warning'}>{profile?.configured?'ใช้ชุดตรวจ RF36 ที่ผู้ดูแลกำหนด':'กรุณาติดต่อผู้ดูแลเพื่อกำหนดชุดตรวจก่อนเริ่มงาน'}</Notice>}
 <button className="button primary full" disabled={busy||(!dataset&&!picked)||(comparison?(!catalog?.parity_ready||!['RF36','RF44','XGBoost44'].every(f=>selected[f])):(!profile?.configured||!profile?.parity_ready))} onClick={start}>{comparison?<FlaskConical size={18}/>:<ArrowRight size={18}/>} {busy&&dataset?'กำลังรับงาน…':comparison?'เริ่มเปรียบเทียบ':'เริ่มประเมินด้วย RF36'}</button><p className="caption">เมื่อรับงานแล้ว worker ทำต่อได้แม้ปิดหน้าเว็บ โดยต้องเปิดบริการ local ไว้</p></Panel></div>
 {error&&<Notice tone="danger"><strong>{error}</strong><ValidationDetails fields={fields}/></Notice>}
 <Notice tone="neutral">CSV ที่ไม่มีเวลา IP หรือ MAC จะแสดงผลตามเลขแถวเท่านั้น ผลนี้ยังไม่ใช่หลักฐานยืนยันเหตุการณ์ในเครือข่ายจริง</Notice></>}
 </>;
}

function ValidationDetails({fields}:{fields:unknown}){
 if(!fields||typeof fields!=='object')return null;
 if(Array.isArray(fields)){
   const errors=fields.filter(issue=>issue&&typeof issue==='object'&&typeof issue.row_index==='number'&&typeof issue.message==='string');
   return errors.length?<div><ul className="plain-list">{errors.map((issue,index)=><li key={index}>
     แถว {issue.row_index}{typeof issue.column==='string'&&<> · คอลัมน์ <code>{issue.column}</code></>} · {issue.message}
   </li>)}</ul><p>แก้ข้อมูลตามรายการ แล้วเลือกไฟล์ที่แก้ไขเพื่อตรวจอีกครั้ง</p></div>:null;
 }
 const schema=fields as Record<string,unknown>;
 const missing=Array.isArray(schema.missing)?schema.missing.filter(value=>typeof value==='string'):[];
 const extra=Array.isArray(schema.extra)?schema.extra.filter(value=>typeof value==='string'):[];
 return <div>{missing.length>0&&<p>คอลัมน์ที่ขาด {missing.join(', ')}</p>}
   {extra.length>0&&<p>คอลัมน์ที่เกิน {extra.join(', ')}</p>}
   <p><a className="text-link" href="/api/v1/examples/template.csv">ดาวน์โหลดหัวคอลัมน์ตัวอย่างเพื่อตรวจเทียบ</a></p>
 </div>;
}

export function HistoryPage({user,version}:{user:User;version:number}){
 const [filter,setFilter]=useState(''),[draft,setDraft]=useState(''),[query,setQuery]=useState(''),[offset,setOffset]=useState(0);
 const limit=30;
 const params=new URLSearchParams({q:query,limit:String(limit),offset:String(offset)});
 if(filter)params.set('status',filter);
 const {page,error,reload}=useListPage<Analysis>('/analyses?'+params,version);
 return <>
   <div className="page-title"><div><h1>งานวิเคราะห์ทั้งหมด</h1><p>ค้นหาจากชื่อไฟล์หรือรหัสงานที่คุณเข้าถึงได้</p></div>
     {user.permissions.includes('analysis.create')&&<LinkButton to="analyses/new" primary>วิเคราะห์ไฟล์ใหม่</LinkButton>}
   </div>
   <Panel title="ประวัติงาน" action={page&&<Badge>{number(page.count)} งาน</Badge>}>
     <form className="toolbar scoped-search" onSubmit={e=>{e.preventDefault();setQuery(draft.trim());setOffset(0);}}>
       <input type="search" aria-label="ค้นหาชื่อไฟล์หรือรหัสงาน" placeholder="ชื่อไฟล์ หรือรหัสงาน" maxLength={150} value={draft} onChange={e=>{setDraft(e.target.value);if(!e.target.value){setQuery('');setOffset(0);}}}/>
       <select aria-label="กรองสถานะงาน" value={filter} onChange={e=>{setFilter(e.target.value);setOffset(0);}}>
         <option value="">ทุกสถานะ</option><option value="queued">รอคิว</option><option value="completed">เสร็จสมบูรณ์</option><option value="partial">ผลบางส่วน</option>
         <option value="failed">ประเมินไม่ได้</option><option value="running">กำลังประเมิน</option><option value="cancelled">ยกเลิกแล้ว</option>
       </select>
       <button type="submit" className="button">ค้นหา</button>
     </form>
     {error?<Notice tone="danger">{error} <button className="button" onClick={reload}>ลองใหม่</button></Notice>:!page?<Loading/>:
       <>{page.items.length?<div className="table-scroll"><table><thead><tr><th>ไฟล์ / รหัสงาน</th><th>แหล่งข้อมูล</th><th>สถานะ</th><th>แถว</th><th>โมเดลครบ</th><th>เวลารับงาน</th><th>ผล</th></tr></thead>
         <tbody>{page.items.map(j=><tr key={j.id}><td><strong>{j.dataset.name}</strong><code>{j.id.slice(0,12)}</code></td><td><Source value={j.dataset.source}/></td><td><Status value={j.status}/></td><td>{number(j.dataset.rows)}</td><td>{j.complete_models}/{j.runs.length}</td><td>{date(j.created_at)}</td><td><a className="text-link" href={appPath('analyses/'+j.id)}>เปิดผล <ArrowRight size={15}/></a></td></tr>)}</tbody></table></div>:
         <Empty title={query||filter?'ไม่พบงานที่ตรงกับตัวกรอง':'ยังไม่มีงานวิเคราะห์'} detail={query||filter?'ลองใช้คำค้นหรือสถานะอื่น':'เริ่มจากอัปโหลดไฟล์ที่มี 115 features'}/>}
         <ListPagination offset={offset} limit={limit} count={page.count} change={setOffset}/>
       </>}
   </Panel>
 </>;
}

export function ScoreChart({rows,threshold}:{rows:ResultRow[];threshold:number}){
 const values=rows.flatMap(row=>{
   const score=row.models.RF36?.attack_score;
   return score==null?[]:[{index:row.row_index,score}];
 }).sort((a,b)=>a.index-b.index);
 if(!values.length)return <div className="chart-empty"><span>ยังไม่มีผล RF36 ที่ประเมินครบ</span><small>กราฟจะแสดงคะแนนตามเลขแถวจากข้อมูลจริง</small></div>;
 const first=values[0].index,last=values[values.length-1].index;
 const x=(index:number)=>48+(index-first)/Math.max(1,last-first)*800;
 const y=(score:number)=>180-score*150;
 return <>
   <div className="chart-wrap"><svg viewBox="0 0 890 215" role="img" aria-label={`คะแนน RF36 ตามเลขแถว ${first} ถึง ${last} มีเส้น cutoff ${threshold}`}>
     {[0,.5,1].map(n=><g key={n}><line x1="48" x2="850" y1={y(n)} y2={y(n)} stroke="var(--border)"/>
       <text x="8" y={y(n)+5} fill="var(--muted-foreground)" fontSize="13">{n.toFixed(1)}</text></g>)}
     <line x1="48" x2="850" y1={y(threshold)} y2={y(threshold)} stroke="var(--iot-warning)" strokeDasharray="6 5"/>
     {values.map(({index,score},i)=>{
       const previous=values[i-1];
       return <g key={index}>
         {previous?.index===index-1&&<line x1={x(previous.index)} x2={x(index)} y1={y(previous.score)} y2={y(score)} stroke="var(--chart-1)" strokeWidth="2.5"/>}
         <circle cx={x(index)} cy={y(score)} r={values.length>100?1.5:3} fill="var(--chart-1)">
           <title>{`แถว ${index} · score ${score.toPrecision(16)} · cutoff ${threshold.toPrecision(16)}`}</title>
         </circle>
       </g>;
     })}
     <text x="48" y="207" fill="var(--muted-foreground)" fontSize="13">แถว {first}</text>
     {first!==last&&<text x="848" y="207" textAnchor="end" fill="var(--muted-foreground)" fontSize="13">แถว {last}</text>}
   </svg></div>
   <div className="chart-legend"><span><i className="legend-line"/> RF36 score</span><span><i className="legend-line cutoff"/> cutoff {threshold.toPrecision(8)}</span><span>แกน X = เลขแถว · เว้นช่องที่ประเมินไม่ได้</span></div>
 </>;
}

export function AnalysisDetail({id,user,users,version,onRefresh,exportsEnabled}:{id:string;user:User|null;users:User[];version:number;onRefresh:()=>void;exportsEnabled:boolean}){
 const [job,setJob]=useState<Analysis|null>(null),[rows,setRows]=useState<ResultRow[]>([]),[error,setError]=useState(''),[loading,setLoading]=useState(true),[filter,setFilter]=useState('all'),[selected,setSelected]=useState<ResultRow|null>(null),[busy,setBusy]=useState(false),[notice,setNotice]=useState(''),[page,setPage]=useState(0);
 useEffect(()=>{let alive=true;setLoading(true);setError('');Promise.all([request<Analysis>('/analyses/'+id),request<{items:ResultRow[]}>('/analyses/'+id+'/rows?limit=1000')]).then(([j,r])=>{if(alive){setJob(j);setRows(r.items)}}).catch(e=>{if(alive)setError(errorText(e))}).finally(()=>{if(alive)setLoading(false)});return()=>{alive=false}},[id,version]);
 if(loading)return <Loading/>;if(error)return <Notice tone="danger">{error} <button className="button" onClick={onRefresh}>ลองโหลดใหม่</button></Notice>;if(!job)return null;
 const current=job;
 const canWrite=user&&(user.role==='admin'||(user.id===job.owner&&user.permissions.includes(job.mode==='comparison'?'comparison.run':'analysis.create')));
 const visible=rows.filter(r=>filter==='all'||(filter==='alerts'&&r.models.RF36?.is_alert)||(filter==='different'&&r.alert_disagreement)||(filter==='types'&&r.type_disagreement)||(filter==='missing'&&!r.complete));
 const primary=job.runs.find(r=>r.family==='RF36')!;
 async function action(path:string){setBusy(true);setError('');try{await post(path);onRefresh()}catch(e){setError(errorText(e))}finally{setBusy(false)}}
 async function report(){setBusy(true);try{const r=await post<{id:string}>('/reports',{analysis_id:id});setNotice('สร้างรายงาน snapshot แล้ว เก็บได้ 7 วัน');window.location.assign('/api/v1/reports/'+r.id+'/download')}catch(e){setNotice(errorText(e))}finally{setBusy(false)}}
 return <><a className="back-link" href={appPath('analyses')}><ArrowLeft size={16}/> กลับประวัติงาน</a><div className="page-title"><div><p className="eyebrow">{job.mode==='comparison'?'MODEL COMPARISON':'ANALYSIS RESULT'}</p><h1>{job.dataset.name}</h1><p>รหัส {id.slice(0,12)} · รับข้อมูล {date(job.created_at)}</p></div><div className="inline-actions"><button className="button" disabled={busy} onClick={onRefresh}><RefreshCw size={16}/> รีเฟรช</button>{terminal(job.status)?job.can_export&&<>
   {exportsEnabled&&<LinkButton to={'exports?analysis='+encodeURIComponent(id)} primary>ส่งออก PDF หรือ CSV</LinkButton>}
   <button className={'button'+(exportsEnabled?'':' primary')} disabled={busy} onClick={report}><Download size={16}/> {exportsEnabled?'ดาวน์โหลด JSON':'รายงาน'}</button>
 </>:canWrite&&<button className="button" disabled={busy} onClick={()=>action('/analyses/'+id+'/cancel')}>ยกเลิกงาน</button>}</div></div>
 <div className="job-meta"><Source value={job.dataset.source}/><Status value={job.status}/><Badge>{job.complete_models}/{job.runs.length} โมเดลครบ</Badge><span className="muted">{number(job.dataset.rows)} แถว · ไม่มี ground-truth labels</span></div>{!job.primary_available&&<Notice tone="warning">RF36 primary ยังไม่พร้อม — ยังสรุปคำเตือนหลักไม่ได้ แม้ challenger จะมีผลแล้ว</Notice>}{notice&&<Notice>{notice}</Notice>}
 <div className={'grid run-grid count-'+job.runs.length}>{job.runs.map(r=><div className={'panel run-card family-'+r.family} key={r.id}><div className="spread"><h3>{r.family}</h3><Badge>{r.family==='RF36'?'Primary':'Challenger'}</Badge></div><Status value={r.status}/><p className="run-score">{r.status==='completed'?number(r.alert_rows):'—'}<span>คำเตือนจากโมเดลนี้</span></p><dl><div><dt>Checkpoint</dt><dd>{r.completed_rows}/{job.dataset.rows} แถว · ครั้งที่ {r.attempt}</dd></div></dl>{r.error&&<Notice tone="danger">{r.error}</Notice>}{['failed','cancelled'].includes(r.status)&&canWrite&&<button className="button" disabled={busy} onClick={()=>action('/runs/'+r.id+'/retry')}><RefreshCw size={15}/> ลองเฉพาะโมเดลนี้ใหม่</button>}<details><summary>รายละเอียดโมเดล</summary><code>{r.snapshot.id}</code><p>Cutoff {r.snapshot.threshold.toPrecision(17)}</p><code className="hash">{r.snapshot.model_sha256}</code><code>{r.snapshot.threshold_hex}</code></details></div>)}</div>
 <Panel title="คะแนนตามลำดับข้อมูล" eyebrow="PRIMARY / RF36" action={<Badge>score ≥ cutoff = คำเตือน</Badge>}><ScoreChart rows={rows.slice(0,200)} threshold={primary.snapshot.threshold}/>{rows.length>200&&<p className="caption">กราฟแสดง 200 แถวแรก ตารางและรายงานเก็บผลครบทุกแถว</p>}</Panel>
 <Panel title={job.mode==='comparison'?'ผลเปรียบเทียบในแถวเดียวกัน':'ผลการประเมินแต่ละแถว'} action={<Badge>{visible.length} แถว</Badge>}><div className="toolbar"><div className="filter-tabs" aria-label="กรองผล">{[['all','ทั้งหมด'],['alerts','คำเตือนหลัก'],...(job.mode==='comparison'?[['different','คำเตือนต่างกัน'],['types','ชนิดต่างกัน']]:[]),['missing','ประเมินไม่ครบ']].map(([v,l])=><button key={v} className={filter===v?'selected':''} onClick={()=>{setFilter(v);setPage(0)}}>{l}</button>)}</div></div>{visible.length?<><div className="table-scroll"><table><thead><tr><th>แถว</th>{job.runs.map(r=><th key={r.id}><span className={'model-mark '+r.family}/>{r.family} {r.family==='RF36'&&<small>Primary</small>}</th>)}{job.mode==='comparison'&&<th>ความเห็นต่าง</th>}<th>รายละเอียด</th></tr></thead><tbody>{visible.slice(page*25,page*25+25).map(row=><tr key={row.row_index}><td className="row-id">#{row.row_index}</td>{job.runs.map(r=>{const p=row.models[r.family];return <td key={r.id}>{p?<><Badge tone={p.is_alert?'warning':'blue'}>{p.is_alert?'แจ้งเตือน':'ไม่แจ้งเตือน'}</Badge><strong className="score" title={String(p.attack_score)}>{p.attack_score.toFixed(6)}</strong><small>{p.gated_label}</small></>:<><Badge>ประเมินไม่ได้</Badge><small>{r.status==='failed'?'โมเดลล้มเหลว':'รอผลที่สมบูรณ์'}</small></>}</td>})}{job.mode==='comparison'&&<td>{!row.complete?<Badge>ไม่ครบ {Object.values(row.models).filter(Boolean).length}/3</Badge>:row.alert_disagreement?<Badge tone="warning">คำเตือนต่างกัน</Badge>:<Badge>คำเตือนตรงกัน</Badge>}{row.type_disagreement&&<small>ชนิดต่างกันในโมเดลที่เตือน</small>}</td>}<td><button className="text-link" onClick={()=>setSelected(row)}>ตรวจรายละเอียด <ArrowRight size={15}/></button>{row.task&&<a href={appPath('review-queue/'+row.task.id)} className="small-link">เปิดรายการทบทวน</a>}</td></tr>)}</tbody></table></div><div className="pagination"><span>{page*25+1}–{Math.min((page+1)*25,visible.length)} จาก {visible.length} แถว</span><div><button className="icon-button" aria-label="หน้าก่อนหน้า" disabled={page===0} onClick={()=>setPage(p=>p-1)}><ArrowLeft size={18}/></button><button className="icon-button" aria-label="หน้าถัดไป" disabled={(page+1)*25>=visible.length} onClick={()=>setPage(p=>p+1)}><ArrowRight size={18}/></button></div></div></>:<Empty title="ไม่พบแถวที่ตรงกับตัวกรอง" detail="ลองเลือกทั้งหมด หรือรอโมเดลประมวลผลให้เสร็จแล้วรีเฟรช"/>}</Panel>
 {user?.role==='admin'&&<><AccessPanel id={id} users={users}/><ComparisonAccess datasetId={job.dataset_id} users={users}/></>}
 <Notice tone="neutral">ไม่มี Accuracy / Recall / FPR สำหรับไฟล์นี้ เพราะไม่มี labels ที่ยืนยันแล้ว · คะแนนระหว่างโมเดลไม่ใช่ค่าความเสี่ยงที่นำมาเฉลี่ยกันได้</Notice>
 {selected&&<Dialog title={'รายละเอียดแถว #'+selected.row_index} onClose={()=>setSelected(null)} wide><div className="dialog-body"><Source value={selected.source}/><p className="muted">จับคู่ด้วย dataset {current.dataset_id.slice(0,12)} + row_index {selected.row_index}</p>{Object.entries(selected.models).map(([family,p])=><section className="detail-model" key={family}><h3>{family}</h3>{p?<dl className="detail-list"><div><dt>คำตัดสิน</dt><dd>{p.is_alert?'แจ้งเตือน':'ไม่แจ้งเตือน'}</dd></div><div><dt>Attack score</dt><dd><code>{p.attack_score.toPrecision(17)}</code></dd></div><div><dt>Cutoff (≥)</dt><dd><code>{p.threshold.toPrecision(17)}</code></dd></div><div><dt>Closed-set / gated</dt><dd>{p.closed_set_label} / {p.gated_label}</dd></div><div><dt>Attack candidate</dt><dd>{p.attack_candidate_label}</dd></div><div><dt>Candidate score / margin</dt><dd>{p.attack_candidate_score.toPrecision(12)} / {p.attack_class_margin.toPrecision(12)}</dd></div><div><dt>Bundle</dt><dd><code>{p.bundle_id}</code></dd></div><div><dt>Model SHA-256</dt><dd><code className="hash">{p.model_sha256}</code></dd></div></dl>:<Notice tone="warning">ประเมินไม่ได้ — ไม่คืน benign หรือคะแนน 0 แทน</Notice>}</section>)}<Notice>Attack candidate คือชนิดที่โมเดลเสนอในกลุ่มโจมตี ยังต้องตรวจบริบทประกอบ โดยเฉพาะเมื่อคะแนนใกล้ cutoff หรือ margin ต่ำ</Notice>{selected.task&&<LinkButton to={'review-queue/'+selected.task.id}>ทบทวนคำเตือนหลัก</LinkButton>}</div></Dialog>}
 </>;
}

function AccessPanel({id,users}:{id:string;users:User[]}){
 const [reason,setReason]=useState('');
 const [readers,setReaders]=useState<{user_id:string;username:string;export_expires_at:string|null}[]>([]),[choice,setChoice]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 const reload=()=>request<{items:{user_id:string;username:string;export_expires_at:string|null}[]}>('/analyses/'+id+'/readers').then(r=>setReaders(r.items));
 useEffect(()=>{let alive=true;request<{items:{user_id:string;username:string;export_expires_at:string|null}[]}>('/analyses/'+id+'/readers').then(r=>{if(alive)setReaders(r.items)}).catch(e=>{if(alive)setError(errorText(e))});return()=>{alive=false}},[id]);
 async function change(reader?:string){setBusy(true);setError('');try{if(reader)await request('/analyses/'+id+'/readers/'+reader,{method:'DELETE'});else await post('/analyses/'+id+'/readers',{user_id:choice});await reload();setChoice('')}catch(e){setError(errorText(e))}finally{setBusy(false)}}
 async function exportAccess(reader:string,revoke:boolean){
  setBusy(true);setError('');
  try{
   if(revoke)await request('/analyses/'+id+'/exporters/'+reader,{method:'DELETE'});
   else await request('/analyses/'+id+'/exporters',{method:'PUT',body:JSON.stringify({user_id:reader,reason,days:7})});
   await reload();
  }catch(e){setError(errorText(e))}finally{setBusy(false)}
 }
 return <Panel title="สิทธิ์อ่านและส่งออก" eyebrow="ADMIN / SAME-SITE ACCESS"><p className="muted">ให้สิทธิ์ดูผลเฉพาะงานนี้แก่บัญชีใน site เดียวกัน ไม่ให้สิทธิ์เปลี่ยนงานหรือทบทวนแทนเจ้าของ</p><div className="toolbar"><select aria-label="เลือกผู้รับสิทธิ์อ่านผล" value={choice} onChange={e=>setChoice(e.target.value)}><option value="">เลือกบัญชี</option>{users.filter(u=>!readers.some(r=>r.user_id===u.id)).map(u=><option value={u.id} key={u.id}>{u.username} · {u.role}</option>)}</select><button className="button" disabled={!choice||busy} onClick={()=>change()}>ให้สิทธิ์อ่านผล</button></div>{readers.length>0&&<div className="field"><label htmlFor="export-reason">เหตุผลให้ส่งออก (7 วัน)</label><input id="export-reason" value={reason} onChange={e=>setReason(e.target.value)}/></div>}{readers.map(r=><div className="spread reader-row" key={r.user_id}><span>{r.username}{r.export_expires_at&&<small> · สิทธิ์ส่งออกถึง {date(r.export_expires_at)}</small>}</span><div className="inline-actions"><button className="text-link" disabled={busy||(!r.export_expires_at&&reason.trim().length<5)} onClick={()=>void exportAccess(r.user_id,!!r.export_expires_at)}>{r.export_expires_at?'ถอนสิทธิ์ส่งออก':'ให้สิทธิ์ส่งออก'}</button><button className="text-link" disabled={busy} onClick={()=>change(r.user_id)}>ถอนสิทธิ์อ่าน</button></div></div>)}{error&&<Notice tone="danger">{error}</Notice>}</Panel>;
}

function ComparisonAccess({datasetId,users}:{datasetId:string;users:User[]}) {
 const path='/datasets/'+datasetId+'/comparators';
 const [grants,setGrants]=useState<{user_id:string;username:string;expires_at:string}[]>([]);
 const [recipient,setRecipient]=useState('');
 const [reason,setReason]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 useEffect(()=>{
  let active=true;
  request<{items:typeof grants}>(path).then(r=>{if(active)setGrants(r.items)}).catch(e=>{if(active)setError(errorText(e))});
  return ()=>{active=false};
 },[path]);
 async function update(revoke?:string){
  setBusy(true);setError('');
  try{
   if(revoke)await request(path+'/'+revoke,{method:'DELETE'});
   else await request(path,{method:'PUT',body:JSON.stringify({user_id:recipient,reason,days:7})});
   setGrants((await request<{items:typeof grants}>(path)).items);
  }catch(e){setError(errorText(e))}finally{setBusy(false)}
 }
 return <Panel title="ให้สิทธิ์ใช้ชุดข้อมูลในงาน ML">
  <form onSubmit={e=>{e.preventDefault();void update()}}>
   <div className="field"><label htmlFor="comparison-recipient">บัญชีที่มีสิทธิ์เปรียบเทียบ</label><select id="comparison-recipient" value={recipient} onChange={e=>setRecipient(e.target.value)}><option value="">เลือกบัญชี</option>{users.filter(u=>u.permissions.includes('comparison.run')&&u.role!=='admin').map(u=><option key={u.id} value={u.id}>{u.username}</option>)}</select></div>
   <div className="field"><label htmlFor="comparison-reason">เหตุผลให้สิทธิ์ (7 วัน)</label><input id="comparison-reason" value={reason} onChange={e=>setReason(e.target.value)} minLength={5} required/></div>
   <button className="button" disabled={busy||!recipient||reason.trim().length<5}>ให้สิทธิ์ใช้ชุดข้อมูล</button>
  </form>
  {grants.map(grant=><div className="spread reader-row" key={grant.user_id}><span>{grant.username} · {date(grant.expires_at)}</span><button className="text-link" disabled={busy} onClick={()=>void update(grant.user_id)}>ถอนสิทธิ์ใช้ชุดข้อมูล</button></div>)}
  {error&&<Notice tone="danger">{error}</Notice>}
 </Panel>;
}




