# ML1byPlanE — B42 และ IoT Sentinel IT Console

โครงการตรวจทราฟฟิก IoT สำหรับงานวิจัยและส่งต่อให้ทีมพัฒนาต่อ โฟลเดอร์นี้เป็นรากของ repository และรวมเว็บ IT Console ที่ `webapp/`

| สายงาน | อินพุตและสถานะ |
| --- | --- |
| **B42** | สกัด 42 ฟีเจอร์จากแพ็กเก็ต IPv4/TCP หรือ UDP แผนโมเดลเลือก Random Forest แบบ RF-only ข้อมูลยัง `qualified0 / NO_GO` และยังไม่มีโมเดล B42 ที่ฝึกแล้ว |
| **IT Console** | เว็บออฟไลน์สำหรับ CSV/JSON ตามสัญญา 115 ฟีเจอร์ รองรับ RF36, RF44 และ XGBoost44 ตระกูลละ 3 bundles พร้อมคิวงาน เปรียบเทียบผล ทบทวนคำเตือน และออกรายงาน |
| **งานกล้อง Yoosee** | ตรวจการสกัด B42 จากไฟล์บันทึกหนึ่งไฟล์แล้ว แผนเก็บข้อมูลเพิ่มและแบบบันทึกเหตุอยู่ในชุดส่งต่อด้านล่าง |

เริ่มจาก [กฎการทำงาน](AGENTS.md) และ [สถานะล่าสุด](docs/status/LATEST_STATUS_TH.md) อ่าน [คู่มือทีม](docs/getting_started/TEAM_GUIDE_TH.md) สำหรับที่มาของงานเดิม และ [สัญญา B42](deliverables/b42_segmented_a07_2026-11-04_v1/FEATURE_SCHEMA.json) สำหรับชื่อและนิยามฟีเจอร์

## โครงสร้าง

| ตำแหน่ง | งานที่อยู่ในนั้น |
| --- | --- |
| `src/`, `scripts/`, `tests/` | โค้ด ML งานทดลอง เครื่องมือวินิจฉัย ตัวเรียกงาน และชุดทดสอบ |
| `configs/`, `tools/`, `project.py` | ค่าตั้ง เวอร์ชัน Python แผนผังไฟล์เดิม และตัวเรียกที่รักษาพาธและชื่อโมดูลเดิม |
| `docs/`, `data/metadata/` | สถานะ โพรโทคอล ประวัติ แผนแบ่งชุดข้อมูล และข้อมูลกำกับ |
| `deliverables/b42_segmented_a07_2026-11-04_v1/` | ตัวสกัด B42 ตัวจัดลำดับแพ็กเก็ต ตัวตรวจอิสระ และชุดทดสอบสังเคราะห์ |
| `webapp/backend/console/` | FastAPI, SQLite, บัญชี คิวงาน สัญญาอินพุต ตัวเรียกโมเดล และรายงาน |
| `webapp/frontend/src/it/` | หน้าจอ IT Console ด้วย React และ TypeScript |
| `webapp/releases/it-console-v1/serving-registry.json` | รายชื่อ bundles สคีมา runtime จุดตัด พาธ และ SHA-256 ที่ worker ตรวจ |
| `DatasetsIoTBotnet/`, `results/`, `models/` | ชุดข้อมูล ผลทดลอง และโมเดลที่ทีมจัดเก็บและส่งต่อแยกตามสิทธิ์ Git มีเฉพาะไฟล์อ้างอิงรุ่นใน `models/research_reference/` เพื่อให้ตรวจ layout ได้ |
| `webapp/.localdata/` | บัญชี งานที่อัปโหลด ฐานข้อมูลและรายงานของแต่ละเครื่อง |

## ติดตั้งและตรวจฝั่ง ML บน Windows

ใช้ Git, PowerShell และ Conda ที่เรียกจากเทอร์มินัลได้ โครงการใช้ Python **3.11.15** ใน Conda prefix ชื่อ `.venv` ซึ่งมี `.venv/python.exe` ตามที่ตัวเรียกของโครงการกำหนด คำสั่งรันจากรากของ checkout ใหม่

```powershell
conda create --prefix ./.venv python=3.11.15 pip
.\ml-python.cmd -m pip install -r configs/requirements-ml-local.lock.txt
.\ml-python.cmd --version
.\ml.cmd --check-layout
.\ml.cmd --check-docs
```

[ไฟล์ตรึงแพ็กเกจ ML](configs/requirements-ml-local.lock.txt) บันทึก dependency ที่ตรวจในเครื่องเดิม รวมถึง Torch ซึ่งเครื่องเดิมใช้ build CPU ให้ทีมตรวจ build และ wheel ที่ได้รับก่อนทำงานที่ต้องเทียบผลเดิม ตัวเรียก `ml.cmd` ใช้กับโค้ดทดลองเดิมเพื่อจัดพาธชั่วคราว ส่วน `ml-python.cmd` ใช้เรียก Python ของโครงการโดยตรง [คู่มือ Python และหลักฐาน runtime](docs/getting_started/PYTHON_ENV_TH.md)

ตรวจการสกัด B42 ด้วยชุดสังเคราะห์ที่เขียนผลลงพื้นที่ชั่วคราว

```powershell
$env:PAIR_RECEIVER_TEST_WORK = Join-Path ([IO.Path]::GetTempPath()) ("b42-" + [guid]::NewGuid())
.\ml-python.cmd -m unittest discover -s deliverables/b42_segmented_a07_2026-11-04_v1 -p test_common42.py
Remove-Item Env:PAIR_RECEIVER_TEST_WORK
```

การตรวจ layout/documents ตรวจรายการไฟล์และ SHA ของซอร์สที่ตรึง ส่วนชุดสังเคราะห์ตรวจพฤติกรรมตัวสกัด ทีมที่ต้องรันงานวิจัยหรือเชื่อมข้อมูลจริงให้อ่าน [โพรโทคอล](docs/protocols/README.md) และหลักฐานอนุมัติเฉพาะงานนั้น

## ติดตั้งและเปิด IT Console

ตั้ง API environment แยกจาก ML และ serving worker ใช้ Python 3.13 ตรวจ `node --version` และ `npm --version` ก่อน build frontend ชุดปัจจุบันทดสอบด้วย Node 20.18.1 และ npm 11.1.0

```powershell
py -3.13 -m venv .venv-api
$apiPython = (Resolve-Path .venv-api/Scripts/python.exe).Path
& $apiPython -m pip install -r webapp/requirements-api.txt -r webapp/requirements-phase1-pdf.txt
Push-Location webapp/frontend
npm.cmd ci
npm.cmd run build
Pop-Location
```

คำสั่ง `npm ci` ใช้ [lockfile ของ frontend](webapp/frontend/package-lock.json) ส่วนข้อกำหนด PDF อยู่ใน environment ของ API

สำหรับ checkout ที่มีเฉพาะซอร์ส ให้สร้างผู้ดูแลครั้งแรกและเปิดเว็บด้วยคำสั่งด้านล่าง โหมดนี้เปิดหน้าเว็บและฟังก์ชัน Phase 1 ส่วนงานทำนายต้องเตรียม serving bundle และ worker ตามขั้นตอนถัดไป

```powershell
Push-Location webapp
& $apiPython -B -m backend.console.bootstrap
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

เปิด [หน้าเข้าสู่ระบบ](http://127.0.0.1:8766/login) ด้วยบัญชีที่สร้างไว้ จากนั้นเปิด **ช่วยเหลือ → คู่มือการใช้งาน** ใช้ Ctrl+C เพื่อหยุดบริการ หรือเรียก `webapp\stop-local.cmd -ApiPython $apiPython` จากอีกเทอร์มินัลที่ตั้งตัวแปร `$apiPython` เป็นพาธเดียวกัน ดู [วิธีใช้ IT Console](webapp/README_TH.md) และ [การเปลี่ยนแปลงล่าสุด](webapp/CHANGELOG_TH.md)

สำหรับงานทำนายออฟไลน์เต็มรูปแบบ ให้เจ้าของโครงการส่งชุด release ที่ทีมมีสิทธิ์ใช้ แยกจาก repository และคืนไฟล์ตามพาธใน [serving registry](webapp/releases/it-console-v1/serving-registry.json) รายการนี้ผูกทั้งโมเดล 9 bundles และ dependencies 61 พาธรวมกัน โดยพาธใน `deliverables/` ครอบคลุมชุด RF36 และ adapter ส่วน `results/rf_xgb_v44/` ครอบคลุม RF44, XGBoost44 และ native runtime ที่ตรึงไว้ เครื่องใหม่ต้องใช้ worker Python 3.11.15 กับเวอร์ชันแพ็กเกจตรงกับ registry รวม XGBoost 3.0.5 ที่ตรึงไว้

เมื่อชุด release และ worker พร้อม ให้ตรวจ [สคริปต์ parity](webapp/tools/verify-serving.py) ด้วย worker นั้นก่อนเปิดคิว สคริปต์ประเมินอินพุตสังเคราะห์และสร้าง `parity-report.json` ในเครื่อง เมื่อผ่านแล้วจึงเปิดบริการโดยส่งพาธของเครื่องทีมเอง

```powershell
$rfPython = 'C:\path\to\verified-worker\python.exe'
& $rfPython -B .\webapp\tools\verify-serving.py
if ($LASTEXITCODE -ne 0) { throw 'Serving parity failed' }
.\webapp\start-local.ps1 -ApiPython $apiPython -RfPython $rfPython
```

หลังเปิดบริการ ใช้ [ไฟล์ตัวอย่างสังเคราะห์ 115 ฟีเจอร์](webapp/examples/synthetic-mixed-inputs.csv) ตรวจเส้นทางอัปโหลด คิว ผล และ review ก่อนใช้ข้อมูลอื่น ไฟล์ 42 ฟีเจอร์ของ B42 ต้องใช้โมเดลตามสัญญา B42 ที่จะฝึกในอนาคต

## เตรียมส่งอัปเดตเว็บขึ้น GitHub

ใช้โฟลเดอร์ `ML1byPlanE` เป็นรากเดียว [กฎเลือกไฟล์](.gitignore) เปิดเฉพาะหมวดซอร์ส เอกสารที่ใช้ต่อ ข้อมูลกำกับ และสัญญาที่จำเป็น ส่วน [กฎรักษาไบต์](.gitattributes) เก็บไฟล์ตามไบต์เดิมเพื่อให้ SHA ที่ตรึงยังตรวจได้หลัง clone

| ส่งใน Git | ส่งแยกหลังตรวจสิทธิ์และ checksum |
| --- | --- |
| ซอร์สและสคริปต์ ทดสอบ ค่าตั้ง เอกสาร สคีมา B42 ตัวอย่างสังเคราะห์ และ serving registry | raw capture และ dataset, weights และผลรายแถว, ชุด serving RF36/RF44/XGBoost44, หลักฐานทดลองฉบับเต็ม |
| ไฟล์ติดตั้งและตัวเรียกโปรเจกต์ | runtime ให้สร้างใหม่ตามคู่มือ ส่วนฐานข้อมูล บัญชี กุญแจ แคช และ build output ให้เก็บในเครื่อง |

สำหรับอัปเดต Phase 1 ให้ตรวจเฉพาะซอร์สเว็บและไฟล์ประกอบจากราก repository

```powershell
git status --short
git add --dry-run -- .gitignore README.md webapp
git check-ignore -v DatasetsIoTBotnet/ results/ models/research_reference/model.joblib webapp/.localdata/ .venv/
```

เมื่อจะส่งอัปเดต ให้ stage รายการที่ตรวจแล้วและดู `git diff --cached --name-only` ก่อน commit ใช้ remote ของทีมที่ตั้งไว้ เอกสารประวัติบางฉบับอ้างพาธเดิมหรือหลักฐานที่ส่งแยก ให้ใช้ลิงก์สัมพัทธ์ใน README นี้เป็นจุดเริ่มสำหรับ checkout ใหม่

ผลตรวจชุดส่งต่อวันที่ 8 พฤศจิกายน 2026 ในสำเนาที่เลือกด้วยกฎ Git มี 912 ไฟล์ รวมประมาณ 7 MiB ตรวจ layout 204 ไฟล์ เอกสารที่ตรึง 32 รายการ ทดสอบ B42 ด้วยข้อมูลสังเคราะห์ผ่าน 32 กรณี และ build frontend ด้วย dependency ที่มีในเครื่อง ตรวจการนำเข้าแอป API และตัวจัดการ health/catalog ในสำเนาแล้ว การติดตั้ง dependency จากแหล่งแพ็กเกจและการตรวจ serving parity บนเครื่องใหม่ยังเป็นขั้นตรวจรับของทีม

## ส่งงานให้ทีมทำต่อ

1. **ทีมข้อมูล** อ่าน [สถานะรับรองข้อมูล](deliverables/unsw_region_a19_2026-11-06_v1/READINESS.json) และ [แผนเก็บข้อมูล Yoosee](deliverables/yoosee_lab_label_plan_2026-11-07_v1/PLAN_TH.md) พร้อม [แบบบันทึกเหตุ](deliverables/yoosee_lab_label_plan_2026-11-07_v1/EVENT_LOG_TEMPLATE_TH.md)
2. **ทีม ML** อ่าน [ผลสกัดบนไฟล์กล้อง](deliverables/yoosee_b42_actual_2026-11-06_v1/REPORT_TH.md) และ [แผนทดลองเดิม](deliverables/b42_model_comparison_plan_2026-11-06_v1/EXPERIMENT_PLAN_TH.md) คำตัดสินล่าสุดในหน้าสถานะเลือก RF-only ฝึกหลังข้อมูลและโพรโทคอลผ่านการรับรอง
3. **ทีมเว็บ** เริ่มจากโหมดตรวจหน้าจอใน checkout ใหม่ แล้วตรวจ serving parity เมื่อได้รับชุด release และ worker ที่ตรง registry

