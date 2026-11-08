export type User={id:string;username:string;role:'admin'|'analyst'|'viewer'|'ml_maintainer';site:string};
export type Bundle={id:string;family:string;fold:string;threshold:number;threshold_hex:string;model_sha256:string;adapter:string;offline_ready:boolean;production_ready:false};
export type Catalog={bundles:Bundle[];features:string[];classes:string[];schema_version:string;registry_sha256:string;primary:{bundle_id:string;revision:number}|null;parity_ready:boolean};
export type Run={id:string;family:string;status:string;attempt:number;error:string|null;completed_rows:number;alert_rows:number;snapshot:Bundle};
export type Analysis={id:string;owner:string;dataset_id:string;mode:string;status:string;created_at:string;updated_at:string;primary_bundle:string;primary_available:boolean;complete_models:number;alert_rows:number|null;dataset:{name:string;rows:number;source:string;sha256:string};runs:Run[]};
export type Prediction={attack_score:number;threshold:number;is_alert:boolean;closed_set_label:string;attack_candidate_label:string;attack_candidate_score:number;attack_class_margin:number;gated_label:string;bundle_id:string;model_sha256:string};
export type ResultRow={row_index:number;source:string;models:Record<string,Prediction|null>;complete:boolean;alert_disagreement:boolean|null;type_disagreement:boolean|null;task:{id:string;state:string;disposition:string|null}|null};
export type Task={id:string;owner:string;analysis_id:string;row_index:number;state:string;disposition:string|null;assignee:string|null;note:string;revision:number;name:string;source:string;due_at:string|null;events?:{revision:number;actor:string;created_at:string;payload:{note:string;state:string;disposition:string|null;runbook_checks:string[]}}[]};
export type Report={id:string;analysis_id:string;created_at:string;expires_at:string};
export type Dataset={id:string;name:string;rows:number;sha256:string;source:string;columns:number;status:string;preview:{row_index:number;features:number[]}[]};
export type Health={api:string;database:string;storage:string;runtime_exists:boolean;queue:string;production_ready:boolean;live_enabled:boolean;server_time:string;registry_sha256:string};
export type History={source:string;provenance:string;rows:number;benign:number;attacks:number;known_issue:string;metrics:{family:string;fp:number;fn:number;fpr:number;recall:number;gated_accuracy:number}[]};
export type Audit={id:string;action:string;entity:string;actor:string|null;created_at:string;payload:unknown};
export const date=(value:string)=>new Intl.DateTimeFormat('th-TH',{dateStyle:'medium',timeStyle:'short'}).format(new Date(value));
export const number=(value:number|null|undefined)=>value==null?'—':value.toLocaleString('en-US');
export const terminal=(status:string)=>['completed','partial','failed','cancelled'].includes(status);
export const stateLabels:Record<string,string>={queued:'รอคิว',running:'กำลังประเมิน',completed:'เสร็จสมบูรณ์',partial:'ผลบางส่วน',failed:'ประเมินไม่ได้',cancelled:'ยกเลิกแล้ว',cancel_requested:'กำลังยกเลิก',open:'รอรับเรื่อง',acknowledged:'รับเรื่องแล้ว',in_progress:'กำลังตรวจสอบ',closed:'ปิดรายการ'};
export const dispositionLabels:Record<string,string>={confirmed_attack:'ยืนยันการโจมตี',false_positive:'คำเตือนคลาดเคลื่อน',uncertain:'ยังสรุปไม่ได้'};

