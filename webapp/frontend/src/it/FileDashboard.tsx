import {useState} from 'react';
import {Button} from '@/components/ui/button';
import {Bars,clampOffset,DataTable,Metric} from './DashboardCommon';
import {bins,fileMetrics,fileSelection,outcomeOf,outcomes,percent} from './dashboardData';
import type {FileFilter,Outcome} from './dashboardData';
import {number} from './types';
import type {Analysis,ResultRow} from './types';
import {Badge,Empty,ListPagination,Panel,Status} from './ui';

const pageSize = 25;
type OpenRow = (row:ResultRow)=>void;

export function FileDashboard({job,rows,open}:{job:Analysis;rows:ResultRow[];open:OpenRow}) {
  const [family,setFamily] = useState('RF36');
  const [filters,setFilters] = useState<FileFilter[]>([{}]);
  const [range,setRange] = useState({from:'',to:''});
  const [pageOffset,setOffset] = useState(0);
  const filter = filters[filters.length-1];
  const baseline = fileMetrics(rows,family);
  const visible = fileSelection(rows,family,filter);
  const offset = clampOffset(pageOffset,pageSize,visible.length);
  const metrics = fileMetrics(visible,family);
  const run = job.runs.find(item=>item.family===family);
  const rowByIndex = new Map(visible.map(row=>[row.row_index,row]));
  const filterLabels = [
    filter.outcome&&outcomes[filter.outcome],
    filter.label,
    filter.bin===undefined?'':'คะแนน '+bins[filter.bin],
    filter.from!==undefined||filter.to!==undefined?'แถว '+(filter.from??1)+'–'+(filter.to??rows.length):'',
  ].filter(Boolean);
  function setFilter(next:FileFilter,history=filters) {
    setFilters([...history,next]);setOffset(0);
    setRange({from:String(next.from??''),to:String(next.to??'')});
  }
  const reset = ()=>setFilter({},[]);
  const outcomesList = Object.keys(outcomes) as Outcome[];
  return <>
    <Panel title="แดชบอร์ดผลวิเคราะห์ไฟล์">
      <div className="dash-toolbar">
        <label>โมเดล<select value={family} onChange={event=>{setFamily(event.target.value);reset();}}>
          {job.runs.map(item=><option key={item.family} value={item.family}>{item.family}</option>)}
        </select></label>
        <form className="dash-toolbar" onSubmit={event=>{
          event.preventDefault();
          setFilter({...filter,from:range.from?Number(range.from):undefined,to:range.to?Number(range.to):undefined});
        }}>
          <label>ตั้งแต่แถว<input type="number" min={1} max={range.to||rows.length} value={range.from} onChange={event=>setRange({...range,from:event.target.value})}/></label>
          <label>ถึงแถว<input type="number" min={range.from||1} max={rows.length} value={range.to} onChange={event=>setRange({...range,to:event.target.value})}/></label>
          <Button type="submit" variant="outline" disabled={!rows.length}>ใช้ช่วงแถว</Button>
        </form>
      </div>
      <div className="dash-toolbar">
        <span aria-live="polite">ตัวกรอง · {filterLabels.join(' · ')||'ทุกแถว'}</span>
        <Button variant="ghost" disabled={filters.length<2} onClick={()=>setFilter(filters[filters.length-2],filters.slice(0,-2))}>ย้อนตัวกรอง</Button>
        <Button variant="ghost" disabled={!filterLabels.length} onClick={reset}>ล้างตัวกรอง</Button>
      </div>
      <div className="dash-metrics">
        <Metric label="แถวในตัวกรอง" value={number(metrics.total)}/>
        <Metric label="ประเมินได้" value={number(metrics.assessed)}/>
        <Metric label="แจ้งเตือน" value={number(metrics.counts.alert)}/>
        <Metric label="ไม่แจ้งเตือน" value={number(metrics.counts.clear)}/>
        <Metric label="ประเมินไม่ได้" value={number(metrics.counts.unavailable)}/>
        <Metric label={`สัดส่วนแจ้งเตือน · ${metrics.counts.alert}/${metrics.assessed} แถวที่ประเมินได้`} value={percent(metrics.counts.alert,metrics.assessed)}/>
        <Metric label={`ความครอบคลุม · ${metrics.assessed}/${metrics.total} แถวในตัวกรอง`} value={metrics.total?percent(metrics.assessed,metrics.total):'ไม่มีข้อมูล'}/>
      </div>
      <p className="muted">ทั้งไฟล์ · {number(baseline.total)} แถว · ประเมินได้ {number(baseline.assessed)} · แจ้งเตือน {number(baseline.counts.alert)} · ประเมินไม่ได้ {number(baseline.counts.unavailable)}</p>
    </Panel>
    <div className="dash-grid">
      <Panel title="ผลการประเมิน">
        <Bars items={outcomesList.map(key=>({label:outcomes[key],count:metrics.counts[key],detail:'('+percent(metrics.counts[key],metrics.total)+')',active:filter.outcome===key,
          select:()=>setFilter({...filter,label:undefined,outcome:filter.outcome===key?undefined:key})}))}/>
      </Panel>
      <Panel title="ชนิดคำเตือน">
        <Bars empty="ไม่มีคำเตือนในชุดแถวนี้" items={[...metrics.classes].sort(([a],[b])=>a.localeCompare(b)).map(([label,count])=>({
          label,count,active:filter.label===label,select:()=>setFilter({...filter,outcome:undefined,label:filter.label===label?undefined:label}),
        }))}/>
      </Panel>
      <Panel title="การกระจายคะแนน">
        <Bars empty="ยังไม่มีคะแนนในชุดแถวนี้" items={bins.map((label,index)=>({
          label,count:metrics.distribution[index],active:filter.bin===index,
          select:()=>setFilter({...filter,bin:filter.bin===index?undefined:index}),
        }))}/>
      </Panel>
    </div>
    <Panel title="คะแนนตามเลขแถว" action={run&&<Badge>{run.family}</Badge>}>
      {run&&<RowScoreChart points={metrics.points} threshold={run.snapshot.threshold}
        first={visible[0]?.row_index??1} last={visible[visible.length-1]?.row_index??1}
        open={index=>{const row=rowByIndex.get(index);if(row)open(row);}}/>}
    </Panel>
    <Panel title="ผลรายแถว" action={<Badge>{number(visible.length)} แถว</Badge>}>
      {visible.length?<><DataTable headers={['แถว',...job.runs.map(item=>item.family),...(job.mode==='comparison'?['ความเห็นต่าง']:[]),'รายละเอียด']}>
        {visible.slice(offset,offset+pageSize).map(row=><tr key={row.row_index}>
          <td className="row-id">#{row.row_index}</td>
          {job.runs.map(item=>{
            const prediction = row.models[item.family];
            const outcome = outcomeOf(prediction);
            return <td key={item.id}><Badge tone={outcome==='alert'?'warning':outcome==='clear'?'blue':'neutral'}>{outcomes[outcome]}</Badge>
              {prediction?<><strong className="score" title={String(prediction.attack_score)}>{prediction.attack_score.toFixed(6)}</strong><small>{prediction.gated_label}</small></>:
                item.status==='completed'?<small>ไม่มีผลสำหรับแถวนี้</small>:<Status value={item.status}/>}
            </td>;
          })}
          {job.mode==='comparison'&&<td>{!row.complete?'ผลไม่ครบ':row.alert_disagreement?'คำเตือนต่างกัน':'คำเตือนตรงกัน'}
            {row.type_disagreement&&<small>ชนิดต่างกันในโมเดลที่เตือน</small>}</td>}
          <td><button type="button" className="text-link" onClick={()=>open(row)}>เปิดหลักฐานแถว {row.row_index}</button></td>
        </tr>)}
      </DataTable><ListPagination offset={offset} limit={pageSize} count={visible.length} change={setOffset}/></>:
      <Empty title="ไม่พบแถวที่ตรงกับตัวกรอง" detail="ลองล้างตัวกรอง หรือรีเฟรชเมื่อโมเดลประมวลผลเสร็จ"/>}
    </Panel>
  </>;
}

export function RowScoreChart({points,threshold,first,last,open}:{
  points:{row:number;score:number;alert:boolean}[];threshold:number;first:number;last:number;open:(row:number)=>void;
}) {
  if (!points.length) return <p className="muted">ยังไม่มีคะแนนให้แสดงในชุดแถวนี้</p>;
  const x = (index:number)=>52+(index-first)/Math.max(1,last-first)*774;
  const y = (score:number)=>179-score*150;
  const ticks = [...new Set([first,Math.round((first+last)/2),last])];
  return <>
    <p className="muted">{number(points.length)} จุด · แถว {first}–{last} · Cutoff <code>{threshold.toPrecision(17)}</code></p>
    <div className="dash-plot">
      <svg viewBox="0 0 860 228" role="img" aria-label="กราฟคะแนนตามเลขแถว มีข้อมูลและปุ่มเปิดหลักฐานในตารางผลรายแถว">
        {[0,0.25,0.5,0.75,1].map(value=><g key={value}>
          <line x1={52} x2={826} y1={y(value)} y2={y(value)} className="dash-gridline"/>
          <text x={44} y={y(value)+4} textAnchor="end">{value}</text>
        </g>)}
        <line x1={52} x2={826} y1={y(threshold)} y2={y(threshold)} className="dash-cutoff"/>
        {ticks.map(tick=><text key={tick} x={x(tick)} y={202} textAnchor="middle">{tick}</text>)}
        <text x={440} y={221} textAnchor="middle">เลขแถว</text>
        {points.map(point=><circle key={point.row} cx={x(point.row)} cy={y(point.score)} r={points.length>200?2.6:5}
          className={point.alert?'dash-point alert':'dash-point'} onClick={()=>open(point.row)}>
          <title>แถว {point.row} · {point.score}</title>
        </circle>)}
      </svg>
    </div>
  </>;
}
