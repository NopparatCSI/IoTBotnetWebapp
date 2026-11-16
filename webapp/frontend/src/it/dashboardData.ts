import type {Analysis, Prediction, ResultRow} from './types';

export type Snapshot = {id:string; as_of:string; expires_at:string; schema_version:1};
export type AnalysisSnapshot = Snapshot & {analysis:Analysis; rows:ResultRow[]};
export type DateRange = {date_from:string; date_to:string};
export type ITSnapshot = Snapshot & DateRange & {
  timezone:string;
  analyses:{id:string; name:string; created_at:string; status:string}[];
  tasks:{id:string; name:string; row_index:number; state:string; due_at:string|null; mine:0|1; overdue:0|1}[];
  cases:{id:string; title:string; status:string}[]|null;
};

export const outcomes = {alert:'แจ้งเตือน', clear:'ไม่แจ้งเตือน', unavailable:'ประเมินไม่ได้'};
export type Outcome = keyof typeof outcomes;
export type FileFilter = {outcome?:Outcome; label?:string; bin?:number; from?:number; to?:number};
export const bins = ['0–<0.2', '0.2–<0.4', '0.4–<0.6', '0.6–<0.8', '0.8–1'];
export const bangkokDay = (value:Date|string) => new Intl.DateTimeFormat('sv-SE', {
  timeZone:'Asia/Bangkok', year:'numeric', month:'2-digit', day:'2-digit',
}).format(new Date(value));

export function defaultDates():DateRange {
  const today = bangkokDay(new Date());
  const first = new Date(today+'T00:00:00+07:00');
  first.setUTCDate(first.getUTCDate()-6);
  return {date_from:bangkokDay(first), date_to:today};
}

export const outcomeOf = (prediction:Prediction|null|undefined):Outcome =>
  prediction ? prediction.is_alert ? 'alert' : 'clear' : 'unavailable';

const boundaries = [0.2,0.4,0.6,0.8];
export const scoreBin = (score:number) => {
  const index = boundaries.findIndex(boundary=>score<boundary);
  return index===-1?boundaries.length:index;
};

export function fileSelection(rows:ResultRow[], family:string, filter:FileFilter) {
  return rows.filter(row => {
    const prediction = row.models[family];
    return (!filter.outcome || outcomeOf(prediction)===filter.outcome)
      && (!filter.label || (prediction?.is_alert && prediction.gated_label===filter.label))
      && (filter.bin===undefined || (prediction && scoreBin(prediction.attack_score)===filter.bin))
      && (filter.from===undefined || row.row_index>=filter.from)
      && (filter.to===undefined || row.row_index<=filter.to);
  });
}

export function fileMetrics(rows:ResultRow[], family:string) {
  const counts = {alert:0, clear:0, unavailable:0};
  const classes = new Map<string,number>();
  const distribution = bins.map(()=>0);
  const points:{row:number; score:number; alert:boolean}[] = [];
  for (const row of rows) {
    const prediction = row.models[family];
    counts[outcomeOf(prediction)]++;
    if (!prediction) continue;
    distribution[scoreBin(prediction.attack_score)]++;
    if (prediction.is_alert) classes.set(prediction.gated_label,(classes.get(prediction.gated_label)??0)+1);
    points.push({row:row.row_index,score:prediction.attack_score,alert:prediction.is_alert});
  }
  return {counts, classes, distribution, points, assessed:counts.alert+counts.clear, total:rows.length};
}

export const percent = (part:number, total:number) => total
  ? (part/total).toLocaleString('th-TH',{style:'percent',maximumFractionDigits:2}) : 'คำนวณไม่ได้';

export const comparisonFamilies = ['RF36','RF44','XGBoost44'] as const;
export const modelPairs = [
  ['RF36','RF44'],['RF36','XGBoost44'],['RF44','XGBoost44'],
] as const;
export type ModelPair = typeof modelPairs[number];

export function pairCell(row:ResultRow, pair:ModelPair) {
  const [a,b] = pair.map(family=>row.models[family]);
  return a&&b ? Number(a.is_alert)*2+Number(b.is_alert) : null;
}

export function comparisonMetrics(rows:ResultRow[], pair:ModelPair) {
  const paired = rows.filter(row=>comparisonFamilies.every(family=>!!row.models[family]));
  const alerts = comparisonFamilies.map(family=>paired.filter(row=>row.models[family]?.is_alert).length);
  const cells = [0,0,0,0];
  for (const row of rows) {
    const cell = pairCell(row,pair);
    if (cell!==null) cells[cell]++;
  }
  return {threeModelN:paired.length,alerts,cells,pairN:cells.reduce((a,b)=>a+b,0)};
}
