import {useState} from 'react';
import {Button} from '@/components/ui/button';
import {Bars,clampOffset,DataTable,Metric} from './DashboardCommon';
import {comparisonFamilies,comparisonMetrics,modelPairs,outcomeOf,outcomes,pairCell} from './dashboardData';
import type {ResultRow} from './types';
import {number} from './types';
import {Badge,Empty,ListPagination,Panel} from './ui';

type ComparisonFilter = {kind:'family';family:typeof comparisonFamilies[number]} | {kind:'cell';cell:number};
const pageSize = 25;
const verdict = (alert:boolean)=>alert?'แจ้งเตือน':'ไม่แจ้งเตือน';

export function ComparisonDashboard({rows,open}:{rows:ResultRow[];open:(row:ResultRow)=>void}) {
  const [pairIndex,setPairIndex] = useState(0);
  const [filter,setFilter] = useState<ComparisonFilter|null>(null);
  const [differences,setDifferences] = useState(false);
  const [pageOffset,setOffset] = useState(0);
  const pair = modelPairs[pairIndex];
  const visible = rows.filter(row=>{
    if (differences && !row.alert_disagreement && !row.type_disagreement
        && pairCell(row,pair)!==1 && pairCell(row,pair)!==2) return false;
    if (filter?.kind==='family') return comparisonFamilies.every(family=>!!row.models[family]) && !!row.models[filter.family]?.is_alert;
    if (filter?.kind==='cell') return pairCell(row,pair)===filter.cell;
    return true;
  });
  const metrics = comparisonMetrics(visible,pair);
  const offset = clampOffset(pageOffset,pageSize,visible.length);
  const cellLabel = (cell:number)=>`${pair[0]} ${verdict(cell>=2)} · ${pair[1]} ${verdict(cell%2===1)}`;
  const activeLabel = [
    differences?'เฉพาะความเห็นต่าง':'',
    filter?.kind==='family'?filter.family+' แจ้งเตือนบนแถวที่ครบ 3 โมเดล':'',
    filter?.kind==='cell'?cellLabel(filter.cell):'',
  ].filter(Boolean).join(' · ')||'ทุกแถว';
  function apply(next:ComparisonFilter|null) {setFilter(next);setOffset(0);}

  return <>
    <Panel title="เปรียบเทียบโมเดลบนแถวเดียวกัน">
      <div className="dash-toolbar">
        <label>คู่โมเดล<select value={pairIndex} onChange={event=>{
          setPairIndex(Number(event.target.value));apply(filter?.kind==='cell'?null:filter);
        }}>{modelPairs.map(([a,b],index)=><option value={index} key={a+b}>{a} / {b}</option>)}</select></label>
        <Button variant="outline" aria-pressed={differences} onClick={()=>{setDifferences(!differences);setOffset(0);}}>เฉพาะความเห็นต่าง</Button>
        <Button variant="ghost" disabled={!filter&&!differences} onClick={()=>{setDifferences(false);apply(null);}}>ล้างตัวกรอง</Button>
      </div>
      <p aria-live="polite">ตัวกรอง · {activeLabel}</p>
      <div className="dash-metrics">
        <Metric label="แถวในตัวกรอง" value={number(visible.length)}/>
        <Metric label="มีผลครบทั้ง 3 โมเดล" value={number(metrics.threeModelN)}/>
        <Metric label={'มีผลครบคู่ '+pair.join(' / ')} value={number(metrics.pairN)}/>
      </div>
      <p className="muted">ทั้งไฟล์ · {number(rows.length)} แถว</p>
    </Panel>
    <div className="dash-grid">
      <Panel title="จำนวนคำเตือนบนแถวที่ครบ 3 โมเดล">
        <p className="muted">นับจาก {number(metrics.threeModelN)} แถว · ผลไม่ครบ {number(visible.length-metrics.threeModelN)} แถว</p>
        <Bars empty={metrics.threeModelN?'ไม่มีคำเตือนในชุดแถวนี้':'ยังไม่มีแถวที่ประเมินครบทั้ง 3 โมเดล'}
          items={comparisonFamilies.map((family,index)=>{
            const active=filter?.kind==='family'&&filter.family===family;
            return {label:family,count:metrics.alerts[index],active,select:()=>apply(active?null:{kind:'family',family})};
          })}/>
      </Panel>
      <Panel title="ความเห็นโมเดลรายคู่">
        <p className="muted">นับจาก {number(metrics.pairN)} แถวที่มีผลทั้งคู่ · ผลไม่ครบคู่ {number(visible.length-metrics.pairN)} แถว</p>
        <DataTable headers={[pair[0]+' / '+pair[1],verdict(false),verdict(true)]}>
          {[0,1].map(a=><tr key={a}><th scope="row">{verdict(!!a)}</th>
            {[0,1].map(b=>{
              const cell = a*2+b;
              const active = filter?.kind==='cell'&&filter.cell===cell;
              return <td key={cell}><Button variant={active?'default':'outline'} disabled={!metrics.cells[cell]&&!active}
                aria-label={cellLabel(cell)+': '+number(metrics.cells[cell])} aria-pressed={active}
                onClick={()=>apply(active?null:{kind:'cell',cell})}>{number(metrics.cells[cell])}</Button></td>;
            })}
          </tr>)}
        </DataTable>
      </Panel>
    </div>
    <Panel title="ผลเทียบรายแถวและหลักฐาน" action={<Badge>{number(visible.length)} แถว</Badge>}>
      {visible.length?<><DataTable headers={['แถว',...comparisonFamilies,'ความเห็นต่าง','รายละเอียด']}>
        {visible.slice(offset,offset+pageSize).map(row=>{
          const cell = pairCell(row,pair);
          const differs = row.alert_disagreement||cell===1||cell===2;
          return <tr key={row.row_index}><td>#{row.row_index}</td>
            {comparisonFamilies.map(family=>{
              const prediction = row.models[family];
              const outcome = outcomeOf(prediction);
              return <td key={family}><Badge tone={outcome==='alert'?'warning':'neutral'}>{outcomes[outcome]}</Badge>
                {prediction?.is_alert&&<small>{prediction.gated_label}</small>}</td>;
            })}
            <td>{differs?'คำเตือนต่างกัน':row.complete?'คำเตือนตรงกัน':'ผลไม่ครบ'}
              {row.type_disagreement&&<small>ชนิดต่างกันในโมเดลที่เตือน</small>}</td>
            <td><button type="button" className="text-link" onClick={()=>open(row)}>เปิดหลักฐานแถว {row.row_index}</button></td>
          </tr>;
        })}
      </DataTable><ListPagination offset={offset} limit={pageSize} count={visible.length} change={setOffset}/></>:
      <Empty title="ไม่พบแถวในตัวกรองนี้" detail="ล้างตัวกรองเพื่อกลับไปดูผลทั้งหมดของงานนี้"/>}
    </Panel>
  </>;
}
