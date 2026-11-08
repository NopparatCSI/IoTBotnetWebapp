export async function api<T>(path:string, options:RequestInit={}):Promise<T>{
  const response=await fetch('/api'+path,{...options,headers:{'X-Sentinel-Local':'1',...(options.body&&typeof options.body==='string'?{'Content-Type':'application/json'}:{}),...options.headers}});
  if(!response.ok){const body=await response.json().catch(()=>({detail:'เชื่อมต่อบริการไม่ได้'}));throw new Error(typeof body.detail==='string'?body.detail:body.message??'คำขอไม่สำเร็จ กรุณาตรวจข้อมูลแล้วลองอีกครั้ง');}
  return response.json();
}
