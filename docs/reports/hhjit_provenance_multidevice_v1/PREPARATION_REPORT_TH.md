> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/PREPARATION_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานเตรียมแผนเกณฑ์หลายอุปกรณ์

วันที่ 24 ตุลาคม 2026 — เตรียม config/metadata/ตัวต้นแบบและตรวจผ่านแล้ว ยังไม่ได้ฝึกโมเดลหรือเลือก cutoff จากข้อมูลจริงรอบใหม่

## สิ่งที่เตรียมแล้ว

- แผนใหม่แยกไฟล์จาก protocol ที่ล็อกก่อนหน้า ใช้ 5 train / 1 model validation / 2 threshold validation / 1 test
- ตารางบทบาทครบ 9 folds; coverage ทุกคลาสของสอง threshold devices และ train รวมผ่าน
- คิว 9 folds × 3 seeds รวม 27 jobs ทุกงาน planned_disabled; ไม่มีคำสั่ง execute ในโปรแกรมเตรียม
- Metadata สำหรับ held benign blocks พร้อม gap 1,000 แถว ตรวจ 90 ชุดหลังกัน gap กลุ่ม calibration ที่เล็กที่สุดยังเหลือ 1,622 แถว มากกว่าขั้นต่ำ 1,000
- ตัวต้นแบบ RF/AE single cutoff และ OR/AND joint candidate selection บนคะแนนจำลอง พร้อม 14 tests
- ล็อกเอกสาร/config/source/metadata/evidence/dataset source checksums 64 ไฟล์ และเก็บ SHA-256 ของ lock

## บทบาทในแต่ละ fold

คง test/model-validation/primary threshold จาก multiclass splits_v2 เดิม แล้วเพิ่ม secondary จาก train ตามกฎ circular full-class coverage ไม่เลือกตามคะแนน ตารางนี้ยังเป็น metadata ไม่ใช่ row manifest สำหรับฝึกจริง

| Fold | Test (ปิดไว้) | เลือกโมเดล | เลือกเกณฑ์หลัก | เลือกเกณฑ์เพิ่ม |
| --- | --- | --- | --- | --- |
| fold_01 | Danmini | Philips | Ecobee | Provision 737 |
| fold_02 | Ecobee | Provision 737 | Philips | Provision 838 |
| fold_03 | Ennio | Provision 737 | Philips | Provision 838 |
| fold_04 | Philips | Provision 838 | Provision 737 | SimpleHome 1002 |
| fold_05 | Provision 737 | SimpleHome 1002 | Provision 838 | SimpleHome 1003 |
| fold_06 | Provision 838 | SimpleHome 1003 | SimpleHome 1002 | Danmini |
| fold_07 | Samsung | SimpleHome 1003 | SimpleHome 1002 | Danmini |
| fold_08 | SimpleHome 1002 | Danmini | SimpleHome 1003 | Ecobee |
| fold_09 | SimpleHome 1003 | Ecobee | Danmini | Philips |

เพื่อเพิ่ม threshold device โดยแยกบทบาทครบ จำเป็นต้องลด train จากหกเหลือห้า ผลของ split ใหม่นี้ต้องเปรียบเทียบ binary/RF11 และ C1–C4 ที่ฝึกจากห้ารุ่นเดียวกัน ไม่ใช้คะแนน benchmark เดิมจากหกรุ่นอธิบายผลของ calibration เพียงอย่างเดียว

## กฎเลือกเกณฑ์

| Policy | ใช้ข้อมูล | ควบคุม |
| --- | --- | --- |
| C1 | threshold_primary | FPR ของรุ่นหลัก |
| C2 | สอง threshold devices รวม | FPR รวม (control ที่อาจซ่อนรุ่นเล็ก) |
| C3 | สอง threshold devices | FPR ของทุกอุปกรณ์ |
| C4 — primary ที่กำหนดล่วงหน้า | สองอุปกรณ์ × 5 benign blocks | FPR ของทุกช่วงในทุกอุปกรณ์ |

RF/AE เดี่ยวใช้ benign-only cutoff ที่รักษาจำนวน FP แบบ integer ภายใต้ >= และไม่แยก tie; OR/AND นับผลร่วมจริง ไม่อ้างว่า RF/AE ผ่านงบแยกแล้ว OR ต้องผ่านด้วย Joint selection ใช้ Macro-Recall แบบให้น้ำหนักอุปกรณ์เท่ากัน และเปิดเผยการใช้ attack labels ของ threshold devices

งบ 1% เป็นหลัก พร้อม 0.1%,0.5%; รายงาน FP/FN/Recall รายอุปกรณ์และรายช่วงด้วย C4 อาจลด FP แลก FN มากขึ้น การมี threshold devices สองรุ่นยังไม่รับรองว่าเกณฑ์ใช้ได้กับรุ่นใหม่ทุกตัว

## Pilot gate ก่อนคิวเต็ม

ต้องพัฒนา runner รุ่นใหม่และทดสอบ synthetic end-to-end ก่อนเริ่ม Pilot fold_01/seed_42 ตาม split ใหม่นี้ เกณฑ์ชั่วคราวที่ประกาศก่อนทดลอง: C4 ที่งบ 1% มี E1 held-block FPR ไม่เกิน 2%, held-device aggregate FPR ไม่เกิน 1.2%, Macro-device Recall ลดจาก C1 ไม่เกิน 0.1 percentage points และ Recall รายคลาส/อุปกรณ์ลดไม่เกิน 1 percentage point ทั้งสอง RF arms พร้อม useful=true และ integrity ผ่าน

ค่าข้างต้นเป็นข้อเสนอ engineering สำหรับตัดสินใจขยายงานวิจัย ไม่ใช่ production requirement หากไม่ผ่านให้รายงานและทบทวน protocol บน development ไม่เปิด test เพื่อเลือกกฎที่ดูดีที่สุด

การตรวจ held blocks ใช้ gap 1,000 แถวตาม valid row rank ไม่มี timestamp/session ให้รับรองความเป็นอิสระ และผล binary test เดิมถูกเห็นแล้ว จึงเปิดเผยว่าเป็น exploratory version ใหม่

## ความครอบคลุมและต้นทุน

จำนวน training rows ที่วางแผนต่อ fold (ยังไม่ได้สุ่มแถว): RF 145,565–180,000; AE fit 47,450–100,000; AE stop 13,115–25,000 รายละเอียดอยู่ใน planned_sampling_caps.json คง caps เดิมต่อคลาส/อุปกรณ์และความสมดุล AE ภายในห้ารุ่น

กฎ full-class validation ทำให้บทบาทหมุนไม่เท่ากัน โดยเฉพาะ Ennio/Samsung ที่ไม่มี Mirai จะไม่เป็น model/threshold validation ในแผนนี้ ต้องเปิดเผยข้อจำกัด ห้ามอ้างเป็นการประเมิน calibration ครบทุกชนิดอุปกรณ์อย่างสมดุล:

| อุปกรณ์ | Train folds | Model validation | Threshold validation | Test |
| --- | --- | --- | --- | --- |
| Danmini | 4 | 1 | 3 | 1 |
| Ecobee | 5 | 1 | 2 | 1 |
| Ennio | 8 | 0 | 0 | 1 |
| Philips | 4 | 1 | 3 | 1 |
| Provision 737 | 4 | 2 | 2 | 1 |
| Provision 838 | 4 | 1 | 3 | 1 |
| Samsung | 8 | 0 | 0 | 1 |
| SimpleHome 1002 | 4 | 1 | 3 | 1 |
| SimpleHome 1003 | 4 | 2 | 2 | 1 |

## สิ่งที่ยังไม่ได้ทำ

ยังไม่มี runner ฝึกจริงสำหรับ train=5, ยังไม่สร้าง sampled row identities ใหม่, ยังไม่คำนวณคะแนน/เกณฑ์จริง, ยังไม่รัน Pilot ใหม่หรือ benchmark 27 jobs และยังไม่เปิด test รอบนี้ งานต่อไปคือพัฒนา runner ใหม่โดยคง source ที่ล็อกเดิมไว้ แล้วตรวจ synthetic end-to-end ก่อน Pilot

## การตรวจรับ

Tests 14 รายการผ่าน ตรวจ jobs 27 งาน และ support/gap 90 ชุดผ่าน source lock 64 ไฟล์ยืนยันได้ Dataset ต้นฉบับ 25/25 ไฟล์ตรงเดิม โมเดล binary Pilot/27 benchmark jobs, multiclass Pilot และ sensitivity สองตัวก่อนหน้าไม่เปลี่ยน ไม่รันโค้ด extractor ที่ดาวน์โหลด ไม่อ่าน features/real scores เพิ่มในรอบนี้

Lock ชุดแรกครอบ log ที่กำลังเขียน จึงถูกแทนที่ก่อนมีการฝึก/ใช้งานใด ๆ และเก็บเป็น preparation_lock_superseded_log_binding.json ชุดใช้งานปัจจุบันแยก log ออกจาก scientific lock แล้วตรวจใน process แยกผ่าน รายงานนี้และเอกสารสรุปที่สร้างหลัง lock มี hashes ใน completion manifest

[แผนเต็ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/MULTIDEVICE_CALIBRATION_PLAN_TH.md) · [config](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/config.json) · [jobs ปิดการรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/jobs_planned_disabled.json) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/verification.json) · [สรุปเข้าใจง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/hhjit_provenance_multidevice_v1/SUMMARY_SIMPLE_TH.md)
