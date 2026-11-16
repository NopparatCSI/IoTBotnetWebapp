import {ArrowRight, Bell, BookOpen, ClipboardCheck, ClipboardList, CloudUpload, FileClock, FileText, FlaskConical, Layers3, LayoutDashboard, LifeBuoy, Settings2, Shield, SlidersHorizontal, UserRound, Activity} from 'lucide-react';
import type {LucideIcon} from 'lucide-react';
import {Card, CardContent, CardDescription, CardHeader} from '@/components/ui/card';
import type {Phase1Features} from './Phase1Pages';
import {appPath} from './routes';
import type {User} from './types';
import {Badge, LinkButton} from './ui';

type Role = User['role'];
const roles: Record<Role,{label:string;description:string;icon:LucideIcon}> = {
  analyst:{label:'Analyst · เจ้าหน้าที่ IT',description:'อัปโหลดไฟล์ ดูผล RF36 ทบทวนงานของตนหรือที่ได้รับมอบหมาย และจัดเคสตามขอบเขต มอบหมายงานหรือเปรียบเทียบโมเดลได้เมื่อได้รับสิทธิ์เพิ่ม',icon:ClipboardCheck},
  viewer:{label:'Viewer · ผู้อ่าน',description:'เปิดดูผลและเคสที่ได้รับสิทธิ์ ติดต่อเจ้าของงานหรือผู้ดูแลหากต้องการเข้าถึงข้อมูลเพิ่มเติมหรือส่งออกไฟล์',icon:BookOpen},
  ml_maintainer:{label:'ML Maintainer · ผู้ดูแลโมเดล',description:'ตรวจรุ่นและจุดตัดของโมเดล ดูผลประเมินเดิม และเปรียบเทียบโมเดลด้วยชุดข้อมูลที่ได้รับสิทธิ์',icon:FlaskConical},
  admin:{label:'Admin · ผู้ดูแลไซต์',description:'จัดการบัญชี สิทธิ์และ Audit ภายในไซต์ มอบหมายงานและจัดการสมาชิกเคส ตรวจสถานะระบบ และกำหนด RF36 สำหรับงานใหม่',icon:Shield},
};

type Topic = {
  title:string; detail:string; icon:LucideIcon; route:string; permission?:string;
  feature?:keyof Phase1Features;
};
const topics = {
  overview:{title:'ภาพรวม',route:'overview',icon:LayoutDashboard,detail:'กดตัวเลขงานของฉัน งานรอทบทวน หรือเกินกำหนดเพื่อกรองรายการด้านล่าง เลือกช่วงวันที่สำหรับดูสถานะงานวิเคราะห์ที่สร้างในช่วงนั้น'},
  upload:{title:'เริ่มวิเคราะห์',route:'analyses/new',icon:CloudUpload,permission:'analysis.create',detail:'เลือก CSV UTF-8 หรือ JSON ที่มี 115 features กดตรวจไฟล์ก่อน แล้วเริ่มประเมินด้วย RF36'},
  analyses:{title:'งานวิเคราะห์',route:'analyses',icon:FileClock,detail:'ค้นไฟล์แล้วเปิดผล เลือกโมเดลหรือกดแท่งกราฟเพื่อกรองตัวเลขและตารางพร้อมกัน เปิดหลักฐานจากแถวที่สนใจ รายงานจากหน้างานใช้ผลทั้งไฟล์'},
  reviews:{title:'งานทบทวน',route:'review-queue',icon:ClipboardCheck,detail:'ค้นคำเตือนหรือเลือกงานที่มอบหมายให้ฉัน เปิดหลักฐานแล้วบันทึกสถานะ ผลวินิจฉัย และเหตุผลตามสิทธิ์'},
  alerts:{title:'การแจ้งเตือน',route:'notifications',icon:Bell,feature:'views',detail:'กดกระดิ่งเพื่อดูงานล่าสุด หรือเปิดกล่องเต็มเพื่ออ่านแจ้งเตือนและกลับไปงานต้นทาง'},
  cases:{title:'เคสคำเตือน',route:'cases',icon:ClipboardList,feature:'cases',detail:'เลือกคำเตือนเพื่อจัดเป็นเคส หรือเปิดเคสเดิมเพื่อตรวจสมาชิก ประวัติ ผลสรุป และสถานะ'},
  exports:{title:'รายงาน PDF และ CSV',route:'exports',icon:FileText,feature:'exports',detail:'เลือกงานที่สิ้นสุดแล้วหรือเคสที่ส่งออกต้นทางได้ครบ จากนั้นเลือกรูปแบบไฟล์และดาวน์โหลดเมื่อพร้อม'},
  reports:{title:'รายงาน JSON',route:'reports',icon:FileText,detail:'เปิดประวัติ JSON ที่สร้างจากผลวิเคราะห์ แล้วดาวน์โหลดรายการที่บัญชีมีสิทธิ์'},
  views:{title:'ชุดตัวกรอง',route:'views',icon:SlidersHorizontal,feature:'views',detail:'เลือกประเภทงาน กำหนดเงื่อนไขแล้วค้นหา หากใช้บ่อยให้ตั้งชื่อและบันทึกเป็นชุดส่วนตัว'},
  comparisons:{title:'เปรียบเทียบโมเดล',route:'comparisons',icon:FlaskConical,permission:'comparison.run',detail:'เลือกไฟล์และหนึ่ง fold ต่อ RF36, RF44 และ XGBoost44 เมื่อมีผลให้เปิดแท็บเปรียบเทียบ กดแท่งคำเตือนหรือช่องในตารางรายคู่เพื่อเปิดหลักฐานจากแถวที่ตรงกัน'},
  models:{title:'คลังโมเดล',route:'models',icon:Layers3,permission:'model.detail.read',detail:'เลือก fold เพื่อดูรุ่น จุดตัด และหลักฐานการตรวจ พร้อมตรวจ RF36 ที่ใช้กับงานใหม่'},
  evaluations:{title:'ผลประเมินเดิม',route:'evaluations',icon:BookOpen,permission:'model.detail.read',detail:'อ่านตัวเลขจากชุดประเมินเดิมพร้อมที่มาของข้อมูลและข้อจำกัด ก่อนนำผลไปอ้างอิง'},
  admin:{title:'ผู้ใช้และ Audit',route:'admin',icon:Settings2,permission:'user.manage',detail:'สร้างหรือจัดการบัญชีในไซต์ กำหนดบทบาท และเปิด Audit เพื่อตรวจรายการเปลี่ยนแปลง'},
  system:{title:'สถานะระบบ',route:'system',icon:Activity,permission:'system.read',detail:'ตรวจ API ฐานข้อมูล พื้นที่เก็บไฟล์ และคิวเมื่อเริ่มงานไม่ได้หรือผลมาช้าผิดปกติ'},
  account:{title:'บัญชีของฉัน',route:'account',icon:UserRound,detail:'เปิดจากเมนูบัญชีเพื่อเปลี่ยนรหัสผ่าน ตรวจเซสชัน หรือออกจากระบบทุกอุปกรณ์'},
} satisfies Record<string,Topic>;
type TopicKey = keyof typeof topics;
type Step = {title:string;detail:string;topic:TopicKey};
const workflows: Record<Role,Step[]> = {
  analyst:[
    {title:'ตรวจไฟล์และเริ่มประเมิน',detail:'เลือกไฟล์สูงสุด 1,000 แถว หรือโหลดไฟล์ตัวอย่างในหน้าอัปโหลด เมื่อผ่านการตรวจให้กดเริ่มประเมินด้วย RF36',topic:'upload'},
    {title:'เปิดผลและติดตามคำเตือน',detail:'เปิดงานจากประวัติหรือกระดิ่งเมื่อมีแจ้งเตือนงานสิ้นสุด ดูรายละเอียดแถวและหลักฐานก่อนสรุป',topic:'analyses'},
    {title:'บันทึกผลการทบทวน',detail:'เปิดรายการในคิว ตรวจ checklist ระบุผลวินิจฉัยและเหตุผล จากนั้นบันทึกการทบทวน',topic:'reviews'},
    {title:'จัดเคสเมื่อคำเตือนเกี่ยวข้องกัน',detail:'เลือกคำเตือนที่อ่านได้ แล้วกดสร้างเคสหรือเพิ่มเข้าเคสเดิม ทบทวนคำเตือนในเคสให้ครบก่อนปิดเคส',topic:'cases'},
    {title:'ส่งต่อผลที่ตรวจแล้ว',detail:'กดส่งออก PDF หรือ CSV จากงานหรือเคส ระบบจะเลือกต้นทางให้',topic:'exports'},
  ],
  viewer:[
    {title:'หางานที่ได้รับสิทธิ์',detail:'ค้นชื่อไฟล์หรือรหัสงาน แล้วกดเปิดผลเพื่อดูหลักฐานในแต่ละแถว',topic:'analyses'},
    {title:'เปิดเคสที่เกี่ยวข้อง',detail:'เลือกเคสที่แชร์ให้เพื่ออ่านสถานะและผลสรุป การเปิดเคสต้องมีสิทธิ์อ่านข้อมูลต้นทางครบ',topic:'cases'},
    {title:'ใช้รายงานเมื่อได้รับสิทธิ์ส่งออก',detail:'เปิดหน้ารายงานเพื่อดูต้นทางที่เลือกได้ หากต้องใช้ไฟล์ของงานอื่นให้ติดต่อผู้ดูแล',topic:'exports'},
  ],
  ml_maintainer:[
    {title:'ตรวจรุ่นก่อนเปรียบเทียบ',detail:'เปิดคลังโมเดล เลือก fold และตรวจ bundle กับ cutoff ที่ต้องการใช้',topic:'models'},
    {title:'เปรียบเทียบผลบนชุดเดียวกัน',detail:'เลือกข้อมูลที่เข้าถึงได้และ fold ของทั้งสามตระกูล แล้วอ่านส่วนที่แต่ละโมเดลตัดสินต่างกัน',topic:'comparisons'},
    {title:'อ่านหลักฐานการประเมินเดิม',detail:'ตรวจแหล่งและข้อจำกัดของผลประเมินก่อนนำไปอ้างอิง',topic:'evaluations'},
  ],
  admin:[
    {title:'ตั้งบัญชีและบทบาท',detail:'สร้างบัญชีในไซต์ กำหนดบทบาทตามงาน และให้ผู้ใช้ตั้งรหัสผ่านใหม่เมื่อเข้าสู่ระบบครั้งแรก',topic:'admin'},
    {title:'ตรวจ RF36 ก่อนรับงานใหม่',detail:'ถ้าหน้าอัปโหลดขึ้นว่ายังไม่กำหนดชุดตรวจ ให้เลือก RF36 สำหรับไซต์ในคลังโมเดลและบันทึกเหตุผล',topic:'models'},
    {title:'มอบหมายและจัดสมาชิกเคส',detail:'เปิดเคส เลือกผู้รับผิดชอบและกำหนดส่ง สมาชิกที่เพิ่มต้องอ่านข้อมูลต้นทางของเคสได้ครบอยู่แล้ว',topic:'cases'},
    {title:'ตรวจเมื่อมีงานล่าช้าหรือผิดพลาด',detail:'เปิดสถานะระบบ ตรวจคิวและพื้นที่เก็บไฟล์ แล้วเปิดกล่องแจ้งเตือนหากต้องตรวจรายการที่ส่งล้มเหลว',topic:'system'},
  ],
};

const sections = [
  {id:'guide-start',title:'เริ่มตามบทบาท'},
  {id:'guide-roles',title:'บทบาทและสิทธิ์'},
  {id:'guide-pages',title:'แต่ละหน้าใช้ทำอะไร'},
  {id:'guide-faq',title:'คำถามที่พบบ่อย'},
];
const faq = [
  {question:'ทำไมบางเมนูหาย หรือเห็นหน้าแต่ไม่มีปุ่มแก้ไข?',answer:'เมนูขึ้นกับบทบาทและฟีเจอร์ที่เปิด ส่วนการอ่าน แก้ไข หรือส่งออกตรวจสิทธิ์แยกตามรายการ หากเพิ่งได้รหัสชั่วคราว ให้เปลี่ยนรหัสผ่านก่อนเข้าพื้นที่ทำงาน'},
  {question:'PDF, CSV และ JSON ใช้ต่างกันอย่างไร?',answer:'PDF ใช้ส่งสรุปให้อ่าน CSV ใช้ตรวจรายละเอียดใน Excel โดย CSV ของงานรวมทุกแถวและ CSV ของเคสรวมเฉพาะแถวคำเตือนในเคส ส่วน JSON ใช้เก็บผลในรูปแบบที่โปรแกรมอ่านได้'},
  {question:'“ประเมินไม่ได้” หมายถึงอะไร?',answer:'ระบบไม่มีผลที่ใช้ตัดสินสำหรับงานหรือแถวนั้น ให้ดูข้อความสถานะ ตรวจไฟล์ต้นทาง หรือแจ้งผู้ดูแลเมื่อระบบไม่พร้อม หากไม่มีข้อมูลกำกับที่ยืนยันแล้ว ผลนี้ใช้คำนวณความแม่นยำของโมเดลไม่ได้'},
  {question:'ปิดหน้าเว็บระหว่างวิเคราะห์ได้ไหม?',answer:'ได้หลังระบบรับงานแล้ว เมื่อบริการในเครื่องยังเปิดอยู่ ระบบจะประมวลผลต่อและกลับมาดูงานได้จากประวัติหรือกล่องแจ้งเตือน'},
  {question:'ระบบตรวจอุปกรณ์ IoT ที่กำลังออนไลน์เลยไหม?',answer:'รุ่นนี้รับไฟล์ที่จัดรูปแบบตามสัญญาของโมเดล การตรวจทราฟฟิกสดยังไม่เปิดใช้'},
];

export default function GuidePage({user,features}:{user:User;features:Phase1Features|null}) {
  const currentRole=roles[user.role];
  const enabled=(topic:Topic)=>!topic.feature||Boolean(features?.[topic.feature]);
  const allowed=(topic:Topic)=>!topic.permission||user.permissions.includes(topic.permission);
  const steps=workflows[user.role].filter(step=>enabled(topics[step.topic])&&allowed(topics[step.topic]));
  const directory=(Object.keys(topics) as TopicKey[]).filter(key=>enabled(topics[key]));

  return <div className="guide-page">
    <div className="page-title workspace-overview-title"><div>
      <h1>คู่มือการใช้งาน</h1><p>เลือกงานตามบทบาท แล้วเปิดหน้าที่เกี่ยวข้องได้จากคู่มือ</p>
    </div><Badge tone="blue">{currentRole.label}</Badge></div>
    <nav className="guide-index" aria-label="สารบัญคู่มือ">
      {sections.map(({id,title})=><a href={'#'+id} key={id}>{title}</a>)}
    </nav>

    <section id="guide-start" className="guide-section" aria-labelledby="guide-start-title">
      <h2 id="guide-start-title">เริ่มงานตามบทบาทของคุณ</h2>
      <Card className="guide-workflow">
        <CardHeader><CardDescription>{currentRole.description}</CardDescription></CardHeader>
        <CardContent><ol className="guide-steps">{steps.map(step=><li key={step.topic}>
          <div><h3>{step.title}</h3><p>{step.detail}</p></div>
          <LinkButton to={topics[step.topic].route}>{topics[step.topic].title}</LinkButton>
        </li>)}</ol></CardContent>
      </Card>
    </section>

    <section id="guide-roles" className="guide-section" aria-labelledby="guide-roles-title">
      <h2 id="guide-roles-title">บทบาทและสิทธิ์</h2>
      <p className="guide-context">สิทธิ์จริงขึ้นกับไซต์ รายการที่ได้รับมอบหมาย และสิทธิ์อ่านหรือส่งออกที่เจ้าของระบบกำหนด</p>
      <div className="guide-grid">{(Object.keys(roles) as Role[]).map(role=>{
        const {label,description,icon:Icon}=roles[role];
        return <Card key={role} className="guide-card"><CardHeader>
          <div className="guide-card-heading"><Icon size={18} aria-hidden="true"/><h3>{label}</h3>{role===user.role&&<Badge tone="blue">บทบาทของคุณ</Badge>}</div>
          <CardDescription>{description}</CardDescription>
        </CardHeader></Card>;
      })}</div>
    </section>

    <section id="guide-pages" className="guide-section" aria-labelledby="guide-pages-title">
      <h2 id="guide-pages-title">แต่ละหน้าใช้ทำอะไร</h2>
      <div className="guide-grid">{directory.map(key=>{
        const topic:Topic=topics[key];
        const Icon=topic.icon;
        return <Card key={key} className="guide-card"><CardHeader>
          <div className="guide-card-heading"><Icon size={18} aria-hidden="true"/><h3>{topic.title}</h3></div>
          <CardDescription>{topic.detail}</CardDescription>
        </CardHeader><CardContent>{allowed(topic)?<a className="text-link guide-open" href={appPath(topic.route)} aria-label={'เปิดหน้า'+topic.title}>เปิดหน้า <ArrowRight size={15} aria-hidden="true"/></a>:
          <span className="guide-unavailable">ต้องมีสิทธิ์เพิ่มเติมเพื่อเปิดหน้า</span>}</CardContent></Card>;
      })}</div>
    </section>

    <section id="guide-faq" className="guide-section" aria-labelledby="guide-faq-title">
      <h2 id="guide-faq-title"><LifeBuoy size={20} aria-hidden="true"/> คำถามที่พบบ่อย</h2>
      <div className="guide-faq">{faq.map(({question,answer})=><details key={question}>
        <summary>{question}</summary><p>{answer}</p>
      </details>)}</div>
    </section>
  </div>;
}
