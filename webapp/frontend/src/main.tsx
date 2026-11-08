import React from 'react';
import {createRoot} from 'react-dom/client';
import App from './it/App';
class ErrorBoundary extends React.Component<{children:React.ReactNode},{failed:boolean}>{
 state={failed:false};
 static getDerivedStateFromError(){return {failed:true}}
 render(){return this.state.failed?<main className="fatal-error"><h1>ไม่สามารถแสดงหน้านี้ได้</h1><p>ข้อมูลที่รับไว้ยังอยู่ กรุณาโหลดหน้าจอใหม่</p><button className="button primary" onClick={()=>location.reload()}>โหลดใหม่</button></main>:this.props.children}
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><ErrorBoundary><App/></ErrorBoundary></React.StrictMode>);
