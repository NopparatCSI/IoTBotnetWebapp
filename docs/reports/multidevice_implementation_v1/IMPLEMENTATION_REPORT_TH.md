> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/IMPLEMENTATION_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานพัฒนาโปรแกรมและทดสอบแผน 5/1/2/1

วันที่ 24 ตุลาคม 2026 — ขั้น 1–2 เสร็จ: โปรแกรมพร้อมสำหรับ Pilot ที่สั่งเริ่มแยกภายหลัง ยังไม่ได้ฝึก dataset จริง

## ผลที่ได้

พัฒนา runner ใหม่แยกจาก source เดิม รองรับ RF binary/RF11 พร้อม shared AE และเกณฑ์ C1–C4/E1–E5 ครบ สร้างรายการแถวจาก audit metadata ครบ 9 folds × seeds 42,43,44 รวม 27 งาน ล็อก source/config/runtime/row inputs แล้ว โดยยังไม่มี real Pilot output และไม่รันคิวเต็ม

ไม่แก้ raw dataset/labels/115 features ไม่ลบแถวซ้ำ ไม่ใช้ StandardScaler sensitivity หรือ HH_jit mask แทน reference ไม่เปลี่ยน RF/AE architecture ที่กำหนดเดิมในการตั้งค่าจริง

## โปรแกรมที่เพิ่ม

- run_multidevice.py: prepare / verify / run-pilot; ค่าเริ่มต้นเป็น verify และ run-pilot ต้องมี --execute ไม่มีคำสั่ง full queue/test
- multidevice_v1/protocol.py: เตรียม/ตรวจ role coverage, deterministic row sampling, AE gap/balance และ source/runtime locks
- multidevice_v1/data.py: cache สำหรับห้า train devices, model validation และ threshold primary/secondary แยกกัน พร้อม stage guards
- multidevice_v1/calibration.py: exact integer-budget RF/AE cutoffs และ vectorized joint OR/AND search พร้อม direct group FPR constraints
- multidevice_v1/pipeline.py: paired fitting/selection, shared AE, staged calibration, blocked evaluation, type/behavior metrics, overlap และ Pilot gate
- multidevice_v1/verification.py: โหลด artifacts กลับและตรวจผลที่บันทึกอย่างอิสระ
- configs/multidevice_runner_v1.json, MULTIDEVICE_IMPLEMENTATION_PROTOCOL_TH.md และ tests_multidevice_v1/

## รายการแถวจริงที่เตรียมจาก metadata

แต่ละ job มี split_manifest.json และ row_manifest.npz แยกใน results/multidevice_preparation_v1/rows/ RF สองแขนอ้าง rf_train ชุดเดียวกัน ไม่สุ่ม binary/RF11 แยกคนละชุด AE ใช้ benign-fit/stop ของห้าอุปกรณ์แบบสมดุลและเว้น gap 1,000 raw rows ตามแผน ส่วน threshold blocked gap ใช้ valid-row rank ภายใน source file

Pilot fold_01/seed_42: test=Danmini (ปิดไว้), เลือกโมเดล=Philips, threshold_primary=Ecobee, threshold_secondary=Provision 737, train=Ennio/Provision 838/Samsung/SimpleHome 1002/1003

| ส่วน | จำนวนแถว |
| --- | ---: |
| RF binary และ RF11 ใช้แถวเดียวกัน | 177,640 |
| AE fit benign | 73,110 |
| AE stop benign | 19,530 |
| AE gap ที่ไม่นำไป fit/stop | 5,000 |
| เลือกโมเดล Philips | 1,098,677 |
| เลือกเกณฑ์ Ecobee | 835,876 |
| เลือกเกณฑ์ Provision 737 | 828,260 |

จำนวนเหล่านี้เป็น row identities ที่เตรียมไว้ ไม่ใช่การย้าย/ลบ/เขียนทับข้อมูลต้นฉบับ การเตรียมไม่ parse CSV features จริง ใช้ audit metadata, invalid-row index files และ checksums เท่านั้น ดู [row_summary.csv](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/row_summary.csv) และ [support ราย source/class](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/row_support_by_source_class.csv)

## การป้องกันการใช้ข้อมูลข้ามบทบาท

1. Fit/เลือก RF สองแขนและ AE จาก train/model-validation ก่อน; AE/scaler ไม่ใช้ threshold devices fit
2. บันทึก model/AE/scaler/schema/training identities เป็น seal แล้วจึงปลดทางอ่าน primary
3. เลือก C1 ของทั้งสองแขนและตรึงไฟล์ก่อนปลดทางอ่าน secondary; ผล C1 ไม่เปลี่ยนตาม secondary scores/labels
4. C2–C4 ใช้ axes ร่วมกันและ constraint ตาม policy; E3/E5 นับ OR/AND จริง ไม่อนุมานจากงบของ RF/AE แยกกัน
5. Blocked sensitivity กัน held block และ gap ออกจาก axes/cutoff/objective ทั้ง benign/attack รายงาน held rows ครบ มีขั้นต่ำ benign 1,000 ต่อ calibration group
6. Data adapter ปฏิเสธ test ก่อนเปิดไฟล์ ไม่เปิด merged threshold cache แทนการแยกสองรุ่น และตรวจ model/C1 seals ทุกครั้งที่อ่าน calibration source

## การทดสอบที่ทำจริง

ผ่าน automated tests รวม **61 รายการ**: ใหม่ 24 และ regression เดิม 37 ไม่มี failures/errors การตั้งค่า trees/epochs/caps/gap ที่ลดลงใช้เฉพาะ fixture จำลองที่อยู่ใน results/test_tmp/ และถูกลบหลังทดสอบ ไม่ได้เปลี่ยน config จริง

- Vectorized joint search เทียบ exhaustive direct-count search บนคะแนนจำลองสอง seeds; ตรวจ tie-break/inf และ integer FP budgets
- C1 ไม่เปลี่ยนแม้ secondary scores ถูกเปลี่ยนเป็น NaN และ labels เปลี่ยน; held score changes ไม่เปลี่ยนผล calibration
- ตรวจ >=/ties, E1/E2 ไม่ใช้ attack names เลือก cutoff, OR ไม่ใช้ข้อสมมติ FPR แยก, และ never-alert ต้อง useful=false
- ตรวจ AE sampled rows/quarantine, deterministic sampling, model/threshold/test role guards, source/row lock tamper และห้าม synthetic profile ชี้ออกจาก fixture
- ตรวจ Pilot gate ด้วยกรณีผ่าน กรณีช่วงหนึ่ง FPR สูง กรณีไม่พบโจมตี และกรณี Recall รายคลาสลดเกินเกณฑ์

Synthetic end-to-end ใช้ข้อมูลสร้างใหม่เก้าอุปกรณ์/115 features/11 คลาส รันโปรแกรมจริงตั้งแต่ prepare → fit 8 RF + 2 AE candidates → select → seal → C1 → secondary → C2–C4 → blocked evaluation → reload มี RF train 140 แถว, AE fit 40/stop 20 และ validation รุ่นละ 160 แถว

ตรวจผลที่บันทึกซ้ำอิสระ **1,560 detection points** (full/model-calibration 360 + held blocks 1,200) และ **2,220 group constraints** พร้อม class probabilities/argmax/Macro-F1, gated type confusions, gap/row identities, shared AE และผล gate จาก metrics ที่ตรวจแล้ว

ผลผ่านและ gate ของข้อมูลจำลองไม่ใช่หลักฐานว่าโมเดลจริงดีขึ้น หรือว่า Pilot จริงจะผ่าน การทดสอบนี้ยืนยันการทำงานของโปรแกรมและขอบเขตข้อมูลเท่านั้น

## Integrity และสถานะปัจจุบัน

Implementation lock ผูก 130 ไฟล์ SHA-256: `9b5198a13376b4db46c51e5d2c4e6c410d1529d9bfb222e3abcf9909696b032c` ตรวจ row manifests ทั้ง 27 ใน process แยกผ่าน และ protocol/source เดิมผ่านเช่นกัน

Dataset ต้นทางตรงเดิม 25/25 ไฟล์ binary Pilot/27 benchmark jobs, multiclass Pilot และ sensitivity RF/scalers ก่อนหน้าไม่เปลี่ยน ไม่มี real feature scan/training/calibration/test inference ในรอบนี้ โฟลเดอร์ results/pilot_multidevice_v1 ยังไม่มี เพราะยังไม่เริ่ม Pilot จริง

## วิธีใช้และขั้นถัดไป

ตรวจ preparation ได้โดยใช้ Python environment nongpla เดิม:

```powershell
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE\run_multidevice.py' verify
```

ขั้นต่อไปเมื่อผู้ใช้สั่งเริ่มคือ Pilot fold_01/seed_42 เพียงหนึ่งงาน โปรแกรมมีทางรันดังนี้ แต่ไม่ได้เรียกคำสั่งนี้ในรอบพัฒนา:

```powershell
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE\run_multidevice.py' run-pilot --execute
```

หลัง Pilot ต้องอ่าน FPR รายอุปกรณ์/ช่วง, Recall/FN, type confusion และ gate ที่ประกาศไว้ก่อนพิจารณาขยาย ไม่รัน 27 งานอัตโนมัติ แม้ synthetic หรือ real Pilot gate ผ่าน โปรแกรมรุ่นนี้ยังปิด test/full benchmark/เว็บ และยังติดธง HH_jit provenance unresolved/เคยเห็น binary test results เดิม

หาก source/config ที่ล็อกเปลี่ยนหรือ output มีอยู่แล้ว โปรแกรมปฏิเสธการทำต่อ ต้องสร้างเวอร์ชันแยกเพื่อรักษาประวัติผลเดิม

## หลักฐาน

- [สรุปเข้าใจง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_implementation_v1/SUMMARY_SIMPLE_TH.md), [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/verification.json), [synthetic witness](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/synthetic_end_to_end_summary.json)
- [Tests ใหม่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/unit_tests.log), [Regression เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/legacy_regression_tests.log), [CLI guard](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1/cli_guard.log)
- [Implementation protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/MULTIDEVICE_IMPLEMENTATION_PROTOCOL_TH.md), [แผนเกณฑ์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/MULTIDEVICE_CALIBRATION_PLAN_TH.md)
- [Prepared jobs](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_preparation_v1/jobs.json), [Source/runtime/row lock](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_preparation_v1/implementation_lock.json)
