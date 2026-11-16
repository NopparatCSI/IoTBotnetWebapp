# IoT Sentinel · IT Console บน local

คู่มือ Phase 1 และ Dashboard ดู [ประวัติรุ่น](./CHANGELOG_TH.md) และ [คู่มือเตรียม Deploy บน Windows](./DEPLOY_TH.md)

เปิด http://127.0.0.1:8766/ เพื่อดูหน้าแนะนำ แล้วเข้า `/login` ด้วยบัญชีเดิมหรือบัญชีที่ผู้ดูแลสร้าง สำหรับฐานข้อมูลใหม่ ผู้ดูแลสร้างบัญชีแรกจากเทอร์มินัลในโฟลเดอร์ `webapp` ด้วยคำสั่งนี้ ระบบจะถามชื่อบัญชีและรหัสผ่านโดยไม่แสดงรหัสบนจอ

```powershell
& '..\.venv-api\Scripts\python.exe' -B -m backend.console.bootstrap
```

บัญชีใหม่และรหัสผ่านที่ผู้ดูแลตั้งใหม่ใช้รหัสชั่วคราวอายุ 24 ชั่วโมง เมื่อเข้าสู่ระบบให้ตั้งรหัสใหม่ที่หน้าบัญชี ผู้ใช้เปลี่ยนรหัสผ่านและยกเลิกเซสชันทุกอุปกรณ์ได้ การระงับบัญชี เปลี่ยนบทบาท และรีเซ็ตรหัสจะยกเลิกเซสชันของบัญชีนั้น เซสชันหมดอายุเมื่อไม่ใช้งาน 30 นาทีหรือครบ 8 ชั่วโมงหลังเข้าสู่ระบบ

ไฟล์แอป build, dependencies ฝั่งเว็บ ข้อมูล รายงาน และผลทดสอบอยู่ภายใน `D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/webapp/` เท่านั้น ใช้ Python environments ที่มีอยู่แล้วโดยไม่ติดตั้งหรือเปลี่ยน packages ของโมเดล

## สิ่งที่ทำงานได้จริงในรุ่นนี้

### แดชบอร์ด

- **ภาพรวม** แสดงงานของฉัน งานรอทบทวน งานเกินกำหนด สถานะเคส และสถานะงานวิเคราะห์ตามวันที่สร้าง กดตัวเลขหรือแท่งเพื่อกรองตารางในส่วนเดียวกัน ช่วงวันที่มีผลเฉพาะงานวิเคราะห์
- **งานวิเคราะห์ → เปิดผล** เลือกโมเดลและกรองจากแท่งผลประเมิน ชนิดคำเตือน หรือช่วงคะแนน กราฟและตารางใช้ชุดแถวเดียวกัน กดหลักฐานเพื่อดูคะแนน จุดตัด และ bundle ของแถวนั้น
- **แท็บเปรียบเทียบโมเดล** อยู่ในผลของงานเปรียบเทียบ แท่งจำนวนคำเตือนใช้แถวที่มีผลครบทั้งสามโมเดล ส่วนตารางรายคู่ใช้แถวที่มีผลครบของคู่ที่เลือก กดตัวเลขเพื่อกรองแถวหลักฐาน

ชุดข้อมูลแดชบอร์ดอายุ 5 นาที กดรีเฟรชเพื่ออ่านสถานะล่าสุด รายงาน PDF/CSV/JSON จากหน้างานใช้ผลทั้งไฟล์ตามสิทธิ์ ตัวกรองแดชบอร์ดใช้กับการสำรวจบนหน้าจอในรุ่นนี้

### Phase 1 บนพอร์ตหลัก 8766

เปิด `start-local.cmd` จากโฟลเดอร์ `webapp` แล้วเข้าที่ [พอร์ตหลัก](http://127.0.0.1:8766/login) สคริปต์เปิดแจ้งเตือน เคส รายงาน PDF/CSV และชุดตัวกรองด้วยฐานข้อมูลหลักเดิม PDF ใช้ dependencies ฝั่ง API จาก `.localdata/phase1-pdf` หากมี หรือจาก Python ของ API โดยตรง

ศูนย์แจ้งเตือนอยู่ที่ `/app/notifications` ระบบแจ้งเมื่อมอบหมายหรือเมื่องานวิเคราะห์สิ้นสุด และเตือนหนึ่งครั้งก่อนครบกำหนด 30 นาทีและอีกครั้งเมื่อถึงกำหนด งานที่ปิดแล้วจะไม่สร้างการเตือนกำหนดส่ง หากบริการเริ่มใหม่หลังเลยกำหนด ระบบจะสร้างเฉพาะรายการเกินกำหนดสำหรับรอบนั้น

หากต้องถอยการเปิดฟีเจอร์ ให้ใช้ `stop-local.cmd` แล้วเปิด `start-local.cmd -DisablePhase1` ตาราง ข้อมูล และประวัติ Phase 1 ยังคงอยู่ หากเปิดด้วย Python ของเครื่องอื่น ให้ส่ง `-ApiPython` พาธเดียวกันทั้งตอนเปิดและปิด

CSV จากหน้าเคสส่งออกเฉพาะแถวคำเตือนที่อยู่ในเคสตอนตรึงรายงาน CSV จากหน้างานวิเคราะห์ส่งออกทุกแถวตามสิทธิ์เดิม หากพบสถานะต้องสร้างรายงานใหม่ ให้ส่งคำขอ CSV จากหน้าเคสอีกครั้ง

### ความสามารถของเว็บหลัก

- ธีมฟ้า–ดำด้วย shadcn/ui และ Tailwind CSS ใช้ฟอนต์ Noto Sans Thai ที่เก็บในเว็บ เลือกมืด สว่าง หรือตามระบบจากไอคอนธีม หน้าแนะนำ หน้าเข้าสู่ระบบ และพื้นที่ทำงานรองรับจอเล็ก
- บัญชี local ที่ผู้ดูแลสร้าง: admin, analyst, viewer, ml_maintainer; session 8 ชั่วโมง, HttpOnly/SameSite cookie, origin/header checks, role/site/owner checks, สิทธิ์อ่านผลเฉพาะงานที่ admin ให้ และ audit
- รับ CSV UTF-8/BOM หรือ JSON `{columns,rows}` ที่มีชื่อ features ครบ 115 คอลัมน์ 1–1,000 แถว สูงสุด 8 MiB สลับคอลัมน์ตามชื่อได้ ปฏิเสธค่าว่าง/NaN/Infinity/float32 overflow/boolean/ชื่อซ้ำ/JSON key ซ้ำ ก่อนสร้างงาน ไม่เติมค่าที่หาย
- งาน IT ใช้ชุดตรวจ RF36 ที่ผู้ดูแลกำหนดสำหรับ site ห้องเปรียบเทียบเลือกหนึ่ง fold ต่อ RF36/RF44/XGBoost44 และใช้ไฟล์ของตนหรือชุดข้อมูลที่ได้รับสิทธิ์ ระบบตรึง exact bundle ID ของแต่ละงาน
- RF36 ผ่าน sealed offline adapter เดิม; RF44 ผ่าน saved pipeline; XGBoost44 ใช้ native UBJ + Mask115 + DMatrix และ runtime 3.0.5 ที่ตรึงไว้ รับ115features ไม่มี scaler เพิ่ม คำนวณ float64 `1-p(benign)` และใช้ `score >= cutoff` เต็มความละเอียด
- งานหลักมี child runs 1 หรือ 3 รายการ ตรึง schema/hash/runtime/adapter code/cutoff ต่อ run มี idempotency, attempt ledger, checkpoint ทุก100แถว, uniqueผลต่อrun+row, claim fencing, กู้ lease เกิน180วินาที, ยกเลิก และลองใหม่เฉพาะ run ที่ล้มเหลว/ยกเลิก โดยคงผลที่ commit แล้ว
- SQLite queue เก็บงานถาวร worker เป็น process แยกจากหน้าเว็บ การปิดเบราว์เซอร์ไม่หยุดงานที่บริการรับไว้ ต้องเปิดบริการ local อยู่เพื่อ dispatch งานที่รอ
- ผลรายแถว กราฟคะแนนตามเลขแถว ตัวกรองคำเตือน/ความเห็นต่าง/ประเมินไม่ได้ และรายละเอียด score/cutoff/hash/candidate/margin หากโมเดลล้มเหลว แสดงสถานะประเมินไม่ได้และเว้นคะแนนของแถวนั้น
- จับคู่ด้วย dataset_id + row_index แยก alert agreement จากชนิดของโมเดลที่แจ้งเตือน ไม่เฉลี่ยคะแนนหรือสร้าง fused prediction Primary ล้มเหลวไม่ถูกแทนด้วย challenger
- สร้างคิวทบทวนจาก RF36 alert เพียงชุดเดียวต่อแถว มีผู้รับผิดชอบ workflow แยก disposition, checklist, เหตุผล, revisions และ conflict check การปิดงานหรือ review ไม่ใช่ ground-truth label
- รายงาน JSON snapshot จาก transaction เดียว เก็บ lineage ผลทุกโมเดลและ review/events ตรวจสิทธิ์ซ้ำตอนดาวน์โหลด รายงานหมดอายุหลัง7วัน ไม่คำนวณ Accuracy/Recall/FPR เมื่อไม่มี labels
- คลังโมเดล9bundles/3foldsต่อfamily, ค่า primary local สำหรับงานใหม่และ rollback ด้วย revision ใหม่ โดยไม่เปลี่ยนงานเก่า และไม่แก้ active pointer ของงานวิจัย
- ผลวิจัยเดิมอ่านอย่างเดียว มีที่มาและข้อความว่า development EVAL ใช้ซ้ำ ไม่ใช่ independent confirmation

## เริ่มทดลอง

1. เปิดเว็บและเข้าสู่ระบบที่ `/login`
2. ไป **เริ่มวิเคราะห์** หรือ **เปรียบเทียบโมเดล**
3. ดาวน์โหลดหัวคอลัมน์ หรือไฟล์ทดสอบสังเคราะห์12แถว เลือก source เป็นข้อมูลสังเคราะห์หากใช้ไฟล์ตัวอย่าง
4. ตรวจไฟล์แล้วเริ่มงานด้วยชุดตรวจที่ผู้ดูแลกำหนด สำหรับงานในห้องเปรียบเทียบ ให้เลือก fold ของทั้งสามโมเดล
5. กด **โหลดผลล่าสุด** เมื่อมีความคืบหน้า หน้าตารางไม่ขยับอัตโนมัติระหว่างอ่าน
6. เปิดคำเตือนเพื่อทบทวน หรือสร้างรายงานเมื่อสิ้นสุดงาน

ไฟล์ `examples/synthetic-mixed-inputs.csv` และ `synthetic-zero-inputs.csv` ใช้ทดสอบการเชื่อมระบบเท่านั้น ไม่ใช่ทราฟฟิกจริง ไม่ใช่ข้อมูล benign และไม่ใช้รับรองคุณภาพโมเดล

## เปิดบริการใหม่

```powershell
Set-Location webapp
.\start-local.cmd
```

ตัวเปิดและตัวหยุดบริการเลือก API Python จาก `.venv-api/Scripts/python.exe` ที่ราก checkout ก่อน จากนั้นจึงใช้พาธ environment เดิมของเครื่องพัฒนา ระบุ `-ApiPython` เพื่อใช้พาธอื่น ค่าเริ่มต้นของ worker คือ environment `nongpla` ของผู้ใช้ สำหรับเครื่องใหม่ให้ระบุ `-RfPython` ที่ตรวจตรงกับ [serving registry](releases/it-console-v1/serving-registry.json)

ถ้าพอร์ตถูกใช้อยู่แล้ว ให้เปิด URL เดิม ไม่เปิด server ซ้อน ไม่มีการติดตั้ง Windows startup service ในรอบนี้ ปิดบริการด้วย Ctrl+C ในหน้าต่างที่เปิดไว้ งานที่ค้างใน ledger จะถูกรับต่อเมื่อเปิดบริการใหม่; worker ที่กำลังทำอาจ commit ต่อได้ ส่วน lease ที่ค้างจะรอ180วินาทีจึงกู้คืน

## โครงสร้างและข้อมูลเดิม

```text
backend/app.py                 API เดิม + versioned router + local middleware
backend/common.py              ข้อมูลเดิม; ปรับให้ปิด connection หลัง transaction
backend/console/api.py         auth/datasets/analyses/review/models/reports/audit
backend/console/store.py       schema และ private local storage
backend/console/queue.py       durable single-host dispatcher / claim recovery
backend/console/worker.py      checkpoint / fenced commit / review dedup
backend/console/inference.py   artifact/runtime guards และ 3 serving adapters
frontend/src/it/               หน้าจอใหม่ + typed API + design tokens
frontend/public/fonts/         Noto Sans Thai พร้อม OFL และ source/hash
releases/it-console-v1/         serving-registry.json และ parity-report.json
tools/verify-serving.py         synthetic parity ทั้ง9bundles
.localdata/it-console/          พื้นที่ใช้งานใหม่; ไม่รวมใน source control
.localdata/browser-qa/          หลักฐาน QA แยกจากข้อมูลผู้ใช้
revisions/2026-11-04-before-it-console/  source รุ่นก่อนปรับหน้าจอ
```

ข้อมูลเดิม `.localdata/sentinel.sqlite` และ uploads อยู่ในพื้นที่ legacy ที่กักไว้ การเรียก legacy `/api/*` ได้สถานะ 410 ส่วนพื้นที่ทำงานใช้ `/api/v1/*` และฐานข้อมูล SQLite แยก สิทธิ์ส่งออกตรวจแยกจากสิทธิ์อ่านงานและตรวจซ้ำกับงานต้นทางเมื่อดาวน์โหลด

ระบบรุ่นนี้เปิดที่ `127.0.0.1` สำหรับใช้งานในเครื่อง การตั้ง `SENTINEL_SECURE_COOKIE=1` รองรับการทดสอบ cookie บน HTTPS การเปิดใช้งานผ่านเครือข่ายต้องกำหนด HTTPS, origin ที่อนุญาต และนโยบายบัญชีขององค์กรแยกก่อน

## สิ่งที่ยังไม่ได้ทำ / ยังไม่ผ่านเกณฑ์

- Label sidecar/evaluation ใหม่, metadata เวลา/IP/MAC, asset registry, manual comparison cases, SLA UI, external notifications และ incident episode policy
- PostgreSQL/Alembic migration, Redis Streams, multi-host dispatcher, production auth/SSO, TLS, backup/restore drills และการพิสูจน์ load/disk-full/process-crash ทุกจุด
- Retention อัตโนมัติ/physical purge/evidence holds; รายงาน7วันเป็น download expiry เท่านั้น ไม่ใช่การลบข้อมูลตามนโยบาย
- PCAP/replay/live sensors, extractor compatibility, B42 training และ pilot qualification
- Autoencoder, automatic blocking, online retraining และ automatic threshold adjustment
- ไม่ผ่านการตรวจ production quality เพียงเพราะซอฟต์แวร์หรือ synthetic parity ผ่าน; ผล RF44/XGB รอบนี้พิสูจน์ serving บน Windows runtime ที่มีอยู่ ยังไม่ใช่ Linux release qualification

รายละเอียดเทียบ backlog/เกณฑ์ตรวจรับและสิ่งที่ค้าง: `IMPLEMENTATION_REVIEW_TH_2026-11-04.md`
หลักฐานการตรวจ: `VERIFICATION_REPORT_2026-11-04.json` และ `releases/it-console-v1/parity-report.json`

## ตรวจซ้ำ

```powershell
# จากโฟลเดอร์ webapp หลังเตรียม worker ตามคู่มือ Deploy
& '..\.venv-api\Scripts\python.exe' -B -m unittest discover -s tests -p test_console.py -v
& $rfPython -B tools/verify-serving.py
# จาก webapp/frontend หลัง npm ci
npm.cmd run build
```

ชุดทดสอบสร้างฐานข้อมูลเฉพาะใน `.localdata` ไม่ใช้ข้อมูลวิจัย FIT/CAL/EVAL และไม่ฝึกหรือปรับ threshold ของโมเดล

## เปิดและปิดจาก Command Prompt

จากราก repository เปิดด้วย `webapp\start-local.cmd` และปิดด้วย `webapp\stop-local.cmd`

หากบริการเปิดโดยเครื่องมือพัฒนา Ctrl+C ในหน้าต่างอื่นจะไม่ถูกส่งไปยังบริการนั้น ใช้ stop-local.cmd แทน สคริปต์ตรวจพอร์ต loopback ชื่อบริการ และ Python launcher ก่อนหยุดเฉพาะ API ไม่ลบข้อมูลหรือหยุด Python อื่น Worker ที่กำลังประมวลผลอาจทำต่อจนจบ ส่วนงานที่รอเก็บใน queue จนเปิดบริการอีกครั้ง
