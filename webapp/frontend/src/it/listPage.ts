import {useEffect,useState} from 'react';
import {errorText,request} from './api';

export type ReviewSummary={total:number;open:number;acknowledged:number;in_progress:number;closed:number;mine_open:number;overdue:number};
type Page<T>={items:T[];count:number;summary?:ReviewSummary};

export function useListPage<T>(path:string,version=0) {
  const [response,setResponse]=useState<{path:string;version:number;page?:Page<T>;error?:string}>();
  const [retry,setRetry]=useState(0);
  useEffect(()=>{
    const controller=new AbortController();
    void request<Page<T>>(path,{signal:controller.signal}).then(page=>{
      if(!controller.signal.aborted)setResponse({path,version,page});
    }).catch(e=>{
      if(!controller.signal.aborted)setResponse({path,version,error:errorText(e)});
    });
    return ()=>controller.abort();
  },[path,version,retry]);
  const current=response?.path===path&&response.version===version?response:undefined;
  return {page:current?.page,error:current?.error,reload:()=>{setResponse(undefined);setRetry(v=>v+1);}};
}
