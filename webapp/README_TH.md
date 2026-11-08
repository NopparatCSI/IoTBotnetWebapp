# IoT Sentinel · IT Console บน local

ปรับปรุง 4 พฤศจิกายน 2026 ตามเอกสาร WEBAPP_IT_MULTIMODEL_PLAN_TH_2026-11-03 และ WEBAPP_IT_MULTIMODEL_TECH_SPEC_TH_2026-11-03 โดยอ่านแผนหลักก่อนสเปก

เปิด http://127.0.0.1:8766/#overview แล้วกด **ตั้งค่าบัญชี** เพื่อสร้างผู้ดูแลคนแรกด้วยชื่อบัญชีและรหัสผ่านของคุณเอง ไม่มีรหัสผ่านเริ่มต้น การทดสอบใช้ฐานข้อมูลและบัญชี QA แยก ไม่สร้างบัญชีให้ในพื้นที่ใช้งานจริง

ไฟล์แอป build, dependencies ฝั่งเว็บ ข้อมูล รายงาน และผลทดสอบอยู่ภายใน `D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/webapp/` เท่านั้น ใช้ Python environments ที่มีอยู่แล้วโดยไม่ติดตั้งหรือเปลี่ยน packages ของโมเดล

## สิ่งที่ทำงานได้จริงในรุ่นนี้

- ธีมฟ้า–ดำและฟอนต์ Noto Sans Thai ที่เก็บในเว็บ แยกงาน IT กับห้องเปรียบเทียบ รองรับจอเล็ก loading/empty/error/partial/ไม่มีสิทธิ์
- บัญชี local ที่ผู้ดูแลสร้าง: admin, analyst, viewer, ml_maintainer; session 8 ชั่วโมง, HttpOnly/SameSite cookie, origin/header checks, role/site/owner checks, สิทธิ์อ่านผลเฉพาะงานที่ admin ให้ และ audit
- รับ CSV UTF-8/BOM หรือ JSON `{columns,rows}` ที่มีชื่อ features ครบ 115 คอลัมน์ 1–1,000 แถว สูงสุด 8 MiB สลับคอลัมน์ตามชื่อได้ ปฏิเสธค่าว่าง/NaN/Infinity/float32 overflow/boolean/ชื่อซ้ำ/JSON key ซ้ำ ก่อนสร้างงาน ไม่เติมค่าที่หาย
- เลือก RF36 หนึ่ง fold สำหรับงาน IT หรือเลือกหนึ่ง fold ต่อ RF36/RF44/XGBoost44 สำหรับเปรียบเทียบ บังคับ exact bundle ID ไม่มี ensemble/device routing/การเลือกดีที่สุดอัตโนมัติ
- RF36 ผ่าน sealed offline adapter เดิม; RF44 ผ่าน saved pipeline; XGBoost44 ใช้ native UBJ + Mask115 + DMatrix และ runtime 3.0.5 ที่ตรึงไว้ รับ115features ไม่มี scaler เพิ่ม คำนวณ float64 `1-p(benign)` และใช้ `score >= cutoff` เต็มความละเอียด
- งานหลักมี child runs 1 หรือ 3 รายการ ตรึง schema/hash/runtime/adapter code/cutoff ต่อ run มี idempotency, attempt ledger, checkpoint ทุก100แถว, uniqueผลต่อrun+row, claim fencing, กู้ lease เกิน180วินาที, ยกเลิก และลองใหม่เฉพาะ run ที่ล้มเหลว/ยกเลิก โดยคงผลที่ commit แล้ว
- SQLite queue เก็บงานถาวร worker เป็น process แยกจากหน้าเว็บ การปิดเบราว์เซอร์ไม่หยุดงานที่บริการรับไว้ ต้องเปิดบริการ local อยู่เพื่อ dispatch งานที่รอ
- ผลรายแถว กราฟ RF36 ตามเลขแถว ตัวกรองคำเตือน/ความเห็นต่าง/ประเมินไม่ครบ และรายละเอียด score/cutoff/hash/candidate/margin หากโมเดลล้มเหลวแสดง null และประเมินไม่ได้ ไม่คืน benign แทน
- จับคู่ด้วย dataset_id + row_index แยก alert agreement จากชนิดของโมเดลที่แจ้งเตือน ไม่เฉลี่ยคะแนนหรือสร้าง fused prediction Primary ล้มเหลวไม่ถูกแทนด้วย challenger
- สร้างคิวทบทวนจาก RF36 alert เพียงชุดเดียวต่อแถว มีผู้รับผิดชอบ workflow แยก disposition, checklist, เหตุผล, revisions และ conflict check การปิดงานหรือ review ไม่ใช่ ground-truth label
- รายงาน JSON snapshot จาก transaction เดียว เก็บ lineage ผลทุกโมเดลและ review/events ตรวจสิทธิ์ซ้ำตอนดาวน์โหลด รายงานหมดอายุหลัง7วัน ไม่คำนวณ Accuracy/Recall/FPR เมื่อไม่มี labels
- คลังโมเดล9bundles/3foldsต่อfamily, ค่า primary local สำหรับงานใหม่และ rollback ด้วย revision ใหม่ โดยไม่เปลี่ยนงานเก่า และไม่แก้ active pointer ของงานวิจัย
- ผลวิจัยเดิมอ่านอย่างเดียว มีที่มาและข้อความว่า development EVAL ใช้ซ้ำ ไม่ใช่ independent confirmation

## เริ่มทดลอง

1. เปิดเว็บและตั้งค่าบัญชีแรก
2. ไป **เริ่มวิเคราะห์** หรือ **เปรียบเทียบโมเดล**
3. ดาวน์โหลดหัวคอลัมน์ หรือไฟล์ทดสอบสังเคราะห์12แถว เลือก source เป็นข้อมูลสังเคราะห์หากใช้ไฟล์ตัวอย่าง
4. ตรวจไฟล์ เลือก fold ของโมเดลอย่างชัดเจน แล้วเริ่มงาน
5. กด **โหลดผลล่าสุด** เมื่อมีความคืบหน้า หน้าตารางไม่ขยับอัตโนมัติระหว่างอ่าน
6. เปิดคำเตือนเพื่อทบทวน หรือสร้างรายงานเมื่อสิ้นสุดงาน

ไฟล์ `examples/synthetic-mixed-inputs.csv` และ `synthetic-zero-inputs.csv` ใช้ทดสอบการเชื่อมระบบเท่านั้น ไม่ใช่ทราฟฟิกจริง ไม่ใช่ข้อมูล benign และไม่ใช้รับรองคุณภาพโมเดล

## เปิดบริการใหม่

```powershell
Set-Location 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE\webapp'
.\start-local.ps1
```

API ใช้ `D:/ProjectFinal4Y/.venv/Scripts/python.exe` โดยค่าเริ่มต้น ส่วน worker ใช้ `C:/Users/noppa/miniconda3/envs/nongpla/python.exe` Python3.11.15/numpy1.26.4/scikit-learn1.8.0/joblib1.5.3/scipy1.17.1/threadpoolctl3.6.0 และ XGBoost3.0.5 ใน experiment-local packages ตาม runtime lock เดิม เปลี่ยนตำแหน่งได้ผ่าน `-ApiPython` และ `-RfPython` โดยยังต้องตรง runtime contract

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

ข้อมูลเดิม `.localdata/sentinel.sqlite` และ uploads ยังอยู่ที่เดิม legacy `/api/*` ยังทำงานตามสัญญาเดิม20MB/50,000แถว และไม่ย้าย ownership เข้าบัญชีใหม่โดยเดา ข้อมูลใหม่ใช้ `/api/v1/*` และฐานข้อมูลแยก; routes `/api/rf36/*` และ sensor ในโครงการ `D:/ProjectFinal4Y` ไม่ถูกแก้ไข

**ขอบเขตความปลอดภัย:** ระบบนี้ bind127.0.0.1 เท่านั้น legacy API ยังไม่มีบัญชีองค์กร จึงห้ามอ้างว่าการเพิ่มบัญชีใน v1 ทำให้ legacy data มี production RBAC แล้ว cookie local ใช้ HTTP จึงยังไม่ตั้ง Secure ต้องทำ migration/auth ของ legacy, HTTPS และทดสอบ deployment ก่อนเปิดให้เข้าจากเครือข่าย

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
# จากโฟลเดอร์ webapp
& 'D:\ProjectFinal4Y\.venv\Scripts\python.exe' -B -m unittest tests.test_console -v
& 'D:\ProjectFinal4Y\.venv\Scripts\python.exe' -B -m unittest tests.test_local -v
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B tools\verify-serving.py
# จาก frontend
& 'C:\nvm4w\nodejs\node.exe' node_modules\typescript\bin\tsc -b
& 'C:\nvm4w\nodejs\node.exe' node_modules\vite\bin\vite.js build
```

ชุดทดสอบสร้างฐานข้อมูลเฉพาะใน `.localdata` ไม่ใช้ข้อมูลวิจัย FIT/CAL/EVAL และไม่ฝึกหรือปรับ threshold ของโมเดล

## เปิดและปิดจาก Command Prompt (ปรับปรุง 5 พฤศจิกายน 2026)

เปิด: `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE\webapp\start-local.cmd`

ปิดเว็บจากหน้าต่างคำสั่งใดก็ได้: `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE\webapp\stop-local.cmd`

หากบริการเปิดโดยเครื่องมือพัฒนา Ctrl+C ในหน้าต่างอื่นจะไม่ถูกส่งไปยังบริการนั้น ใช้ stop-local.cmd แทน สคริปต์ตรวจพอร์ต loopback ชื่อบริการ และ Python launcher ก่อนหยุดเฉพาะ API ไม่ลบข้อมูลหรือหยุด Python อื่น Worker ที่กำลังประมวลผลอาจทำต่อจนจบ ส่วนงานที่รอเก็บใน queue จนเปิดบริการอีกครั้ง
