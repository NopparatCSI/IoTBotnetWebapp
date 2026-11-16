# เตรียม Deploy IoT Sentinel · Phase 1 พร้อม Dashboard

รุ่นนี้ใช้ Windows เครื่องเดียว โดยให้ FastAPI เสิร์ฟหน้าเว็บและ API ที่ [127.0.0.1:8766](http://127.0.0.1:8766/login) ใช้ SQLite และพื้นที่เก็บไฟล์ในเครื่อง โค้ดปัจจุบันอนุญาต Host และ Origin ของ localhost เท่านั้น การเปิดให้ผู้ใช้นอกเครื่องเข้าถึงต้องมีการตรวจรับการตั้งค่า Host, Origin, HTTPS และพื้นที่จัดเก็บบนปลายทางนั้น

ดู [ประวัติรุ่น](CHANGELOG_TH.md) และ [คู่มือใช้งาน](README_TH.md) สำหรับฟีเจอร์ Phase 1 และ Dashboard ทั้งสามมุมมอง

## 1. ตรวจไฟล์ก่อนส่งขึ้น Git

รันจากราก `ML1byPlanE` ใช้รายการ dry run เพื่อตรวจไฟล์ที่จะส่งในรุ่นนี้ โฟลเดอร์ `D:/ProjectFinal4Y` เป็นงานต้นแบบคนละ checkout

```powershell
git status --short --branch
git diff --check
git add --dry-run -- .gitignore README.md docs/status/LATEST_STATUS_TH.md webapp/
git check-ignore -v -- webapp/.localdata/ webapp/frontend/dist/ webapp/frontend/node_modules/ webapp/releases/it-console-v1/parity-report.json DatasetsIoTBotnet/ results/
```

ส่ง source, lockfile, ตัวอย่างสังเคราะห์, สคริปต์ และ serving registry ใน Git ส่วนฐานข้อมูล บัญชี ไฟล์ที่อัปโหลด รายงานจริง model weights และ worker runtime ส่งผ่านช่องทางของทีมตามสิทธิ์ เก็บ SHA-256 ตาม registry ตรวจรายการ staged หลังเลือกไฟล์และก่อน commit ด้วย `git diff --cached --name-status` และ `git diff --cached --check`

## 2. สร้างเว็บจาก checkout ใหม่

รันจากราก repository บนเครื่องปลายทาง ใช้ Python 3.13 สำหรับ API และ Node 20.18.1 / npm 11.1.0 ซึ่งใช้ตรวจรุ่นนี้

```powershell
py -3.13 -m venv .venv-api
$apiPython = (Resolve-Path .venv-api/Scripts/python.exe).Path
& $apiPython -m pip install -r webapp/requirements-api.txt -r webapp/requirements-phase1-pdf.txt
if ($LASTEXITCODE -ne 0) { throw 'API dependency installation failed' }
& $apiPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'API dependency check failed' }

Push-Location webapp/frontend
try {
    npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed' }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed' }
} finally {
    Pop-Location
}
```

สำหรับฐานใหม่ ให้สร้างบัญชีผู้ดูแลด้วย `& $apiPython -B -m backend.console.bootstrap` จากโฟลเดอร์ `webapp` ระบบถามรหัสผ่านผ่านเทอร์มินัล สำหรับฐานที่มีบัญชีแล้วให้เข้าสู่ระบบด้วยบัญชีเดิม

### เปิดซอร์สเพื่อตรวจหน้าเว็บก่อนติดตั้งโมเดล

ใช้ checkout ใหม่และฐานทดลอง ขั้นตอนนี้ตรวจหน้า Login, Dashboard, รายการงาน และเมนู Phase 1 โดยคิวยังปิดอยู่ รันจากราก repository หลังสร้างบัญชีทดลอง

```powershell
Push-Location webapp
$env:SENTINEL_CONSOLE_NO_QUEUE = '1'
$env:SENTINEL_PHASE1_NOTIFICATIONS = '1'
$env:SENTINEL_PHASE1_CASES = '1'
$env:SENTINEL_PHASE1_REPORTS = '1'
try {
    & $apiPython -B -m uvicorn backend.app:app --host 127.0.0.1 --port 8766
} finally {
    Remove-Item Env:SENTINEL_CONSOLE_NO_QUEUE,Env:SENTINEL_PHASE1_NOTIFICATIONS,Env:SENTINEL_PHASE1_CASES,Env:SENTINEL_PHASE1_REPORTS
    Pop-Location
}
```

## 3. เปิดงานวิเคราะห์ออฟไลน์

1. คืนไฟล์ทั้ง 9 bundles และ dependencies ตาม [serving registry](releases/it-console-v1/serving-registry.json) ไปยังพาธที่กำหนดจากราก repo จัด worker Python 3.11.15 และแพ็กเกจตาม runtime ที่ registry ระบุ
2. รัน parity บนเครื่องปลายทางด้วย Python ของ worker แล้วเปิดบริการ ใช้ชุดโมเดลและ runtime ตาม registry

```powershell
$rfPython = 'C:\path\to\verified-worker\python.exe'
& $rfPython -B .\webapp\tools\verify-serving.py
if ($LASTEXITCODE -ne 0) { throw 'Serving parity failed' }
.\webapp\start-local.cmd -RfPython $rfPython
```

ตัวเปิดเลือก API Python ที่ `.venv-api/Scripts/python.exe` ของ checkout ก่อน ระบุ `-ApiPython` ถ้าใช้ environment อื่น เปิด [หน้าเข้าสู่ระบบ](http://127.0.0.1:8766/login) แล้วตั้ง RF36 profile ของไซต์ด้วยบัญชีที่มีสิทธิ์จัดการโมเดล

ก่อนส่งมอบ ใช้ [ไฟล์ตัวอย่างสังเคราะห์](examples/synthetic-mixed-inputs.csv) ลองทั้งการตรวจด้วย RF36 และงานเปรียบเทียบสามโมเดล ตรวจผล Dashboard, เปิดหลักฐานรายแถว, รับงานทบทวน และดาวน์โหลด PDF/CSV ด้วยบัญชีที่มีสิทธิ์ ผลชุดนี้ใช้ตรวจเส้นทางซอฟต์แวร์

## 4. อัปเดตเครื่องที่มีข้อมูลเดิมและย้อนรุ่น

- ระบุ commit และ build ก่อนอัปเดต รอคิวและ worker เก่าจบแล้วหยุดบริการ เก็บสำเนาโฟลเดอร์ state `webapp/.localdata/it-console/` ทั้งโฟลเดอร์ หรือพาธที่ตั้งใน `SENTINEL_CONSOLE_DATA` รวมถึง source และ build รุ่นเดิมในที่เก็บของทีม
- หลังประกอบรุ่นใหม่ เปิดด้วย state เดิม แล้วตรวจบัญชีเดิม ประวัติงาน และไฟล์รายงานก่อนรับงานจริง
- หากต้องย้อน ให้หยุดรุ่นใหม่ เก็บสำเนา state ล่าสุด และเปิด **source กับ build รุ่นเดิมคู่กัน** ด้วย state สำรองที่ตรวจแล้ว งานที่เกิดหลังจุดสำรองอยู่ในสำเนา state ล่าสุดและต้องจัดการก่อนสลับกลับมาใช้งาน
- หยุดด้วย Ctrl+C ที่เทอร์มินัลที่เปิดบริการ หรือใช้ `.\webapp\stop-local.cmd` โดยส่ง `-ApiPython` ตัวเดียวกับตอนเปิดหากเคยระบุพาธเอง
