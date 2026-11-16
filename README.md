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

ใช้ [คู่มือเตรียม Deploy](webapp/DEPLOY_TH.md) สำหรับตรวจไฟล์ก่อน commit, ติดตั้ง dependencies, สร้าง frontend, เปิดเว็บจาก checkout ใหม่ และตรวจ serving parity ก่อนเปิดงานวิเคราะห์บน Windows ดู [คู่มือใช้งาน](webapp/README_TH.md) และ [ประวัติรุ่น](webapp/CHANGELOG_TH.md)

โค้ดเว็บอยู่ใน Git ส่วนไฟล์โมเดลและ runtime ที่ตรึงไว้ส่งแยกตามสิทธิ์ ดูพาธและ SHA-256 ใน [serving registry](webapp/releases/it-console-v1/serving-registry.json) ฐานข้อมูลและไฟล์ใช้งานเก็บในเครื่อง

## ส่งงานให้ทีมทำต่อ

1. **ทีมข้อมูล** อ่าน [สถานะรับรองข้อมูล](deliverables/unsw_region_a19_2026-11-06_v1/READINESS.json) และ [แผนเก็บข้อมูล Yoosee](deliverables/yoosee_lab_label_plan_2026-11-07_v1/PLAN_TH.md) พร้อม [แบบบันทึกเหตุ](deliverables/yoosee_lab_label_plan_2026-11-07_v1/EVENT_LOG_TEMPLATE_TH.md)
2. **ทีม ML** อ่าน [ผลสกัดบนไฟล์กล้อง](deliverables/yoosee_b42_actual_2026-11-06_v1/REPORT_TH.md) และ [แผนทดลองเดิม](deliverables/b42_model_comparison_plan_2026-11-06_v1/EXPERIMENT_PLAN_TH.md) คำตัดสินล่าสุดในหน้าสถานะเลือก RF-only ฝึกหลังข้อมูลและโพรโทคอลผ่านการรับรอง
3. **ทีมเว็บ** เริ่มจากโหมดตรวจหน้าจอใน checkout ใหม่ แล้วตรวจ serving parity เมื่อได้รับชุด release และ worker ที่ตรง registry

