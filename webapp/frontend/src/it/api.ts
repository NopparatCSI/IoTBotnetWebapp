export class ApiError extends Error{
 constructor(message:string,public status:number,public code:string,public fields:unknown,public requestId:string){super(message)}
}
export async function request<T>(path:string,options:RequestInit={}):Promise<T>{
 const response=await fetch('/api/v1'+path,{...options,headers:{'X-Sentinel-Local':'1',...(options.body instanceof Blob?{}:{'Content-Type':'application/json'}),...options.headers},credentials:'same-origin'});
 if(!response.ok){const detail=await response.json().catch(()=>({}));if(detail.code==='AUTH_REQUIRED'||detail.code==='PASSWORD_CHANGE_REQUIRED')window.dispatchEvent(new CustomEvent('sentinel-session-changed',{detail:detail.code}));throw new ApiError(detail.message??'ไม่สามารถติดต่อระบบได้',response.status,detail.code??'REQUEST_FAILED',detail.field_errors,detail.request_id??'')}
 return response.json();
}
export const post=<T,>(path:string,body:unknown={})=>request<T>(path,{method:'POST',body:JSON.stringify(body)});
export const errorText=(error:unknown)=>error instanceof Error?error.message:'เกิดข้อผิดพลาด กรุณาลองใหม่';
