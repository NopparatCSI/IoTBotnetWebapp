> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/MULTIDEVICE_PILOT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผล Pilot หลายอุปกรณ์ RF binary / RF11 + shared AE

วันที่ 24 ตุลาคม 2026 — ผลตรวจเกณฑ์ก่อนขยาย: **ผ่าน**

Pilot fold_01/seed_42 เสร็จและตรวจผลซ้ำผ่านแล้ว ผลด้านวิศวกรรมของโปรแกรมต้องแยกจาก Pilot gate ด้าน FPR/Recall ตารางด้านล่างใช้ข้อมูล development ที่เคยใช้เลือกโมเดล/เกณฑ์ ไม่ใช่ผลทดสอบอิสระ

## ขอบเขตที่ทำจริง

- Train 5 รุ่น: Ennio, Provision 838, Samsung, SimpleHome 1002/1003; model validation=Philips; threshold primary=Ecobee; secondary=Provision 737; test Danmini ปิดไว้
- RF binary/RF11 ใช้ rf_train เดียวกัน 177,640 แถว AE fit benign 73,110 / stop 19,530 แถว สมดุลห้ารุ่นพร้อม gap เดิม
- ฝึก RF 4 candidates ต่อแขน และ AE 2 architectures เดิม เลือกบน Philips แล้วตรึง weights/scaler/schema ก่อนอ่าน primary ตรึง C1 ของทั้งสองแขนก่อนอ่าน secondary
- คง raw 115-feature RF และ AE preprocessing เดิม ไม่ใช้ scaler/mask sensitivity ไม่ลบแถว/เปลี่ยน label ไม่เขียนทับโมเดลเดิม
- ไม่เปิด test features/predictions ไม่รันคิว 27 งานและไม่เชื่อมเว็บ ไม่เลือก deployment model ในรอบนี้

เลือก RF binary `binary_depth_20_leaf_5`, RF11 `multiclass_depth_20_leaf_5` และ AE `ae_115_64_16_64_115` AE/scaler ตัวเดียวใช้ร่วมทั้งสอง RF arms ทุก policy

## ผลหลัก: ช่วงแถวที่กันออกจากการเลือกเกณฑ์

C1=รุ่นเดียว, C2=รวมสองรุ่น, C3=คุมทุกอุปกรณ์, C4=คุมทุกอุปกรณ์/ทุก benign block (primary ที่ประกาศก่อนทดลอง) งบ calibration หลัก 1% comparator >=

แบ่งแต่ละ source file เป็นห้า contiguous valid-row blocks กัน block เดียวกันของสองอุปกรณ์ออก พร้อม gap 1,000 valid rows ต่อด้านจาก calibration ทั้ง benign/attack เลือกเกณฑ์ใหม่จากอีกสี่ blocks แล้วประเมิน held block ครบ โมเดลถูกตรึงตลอด แต่ละแถวถูกนับเป็น held หนึ่งครั้งต่อ arm/policy/budget/method

| แขน | Policy | อุปกรณ์ | FPR รวม held rows | FPR block แย่สุด | FP | FN | ตรวจพบโจมตี |
| --- | --- | --- | --- | --- | --- | --- | --- |
| binary | C1 | Ecobee | 0.899870% | 1.601831% | 118 | 17 | 99.997934% |
| binary | C1 | Provision 737 | 0.413489% | 0.530931% | 257 | 16 | 99.997912% |
| binary | C2 | Ecobee | 1.677724% | 2.173084% | 220 | 2 | 99.999757% |
| binary | C2 | Provision 737 | 0.865592% | 1.383638% | 538 | 2 | 99.999739% |
| binary | C3 | Ecobee | 0.899870% | 1.601831% | 118 | 17 | 99.997934% |
| binary | C3 | Provision 737 | 0.413489% | 0.530931% | 257 | 16 | 99.997912% |
| binary | C4 | Ecobee | 0.533821% | 1.067887% | 70 | 21 | 99.997448% |
| binary | C4 | Provision 737 | 0.242945% | 0.394208% | 151 | 21 | 99.997259% |
| multiclass | C1 | Ecobee | 1.006635% | 1.258581% | 132 | 32 | 99.996111% |
| multiclass | C1 | Provision 737 | 0.242945% | 0.321776% | 151 | 33 | 99.995693% |
| multiclass | C2 | Ecobee | 2.745367% | 4.729214% | 360 | 2 | 99.999757% |
| multiclass | C2 | Provision 737 | 0.653216% | 0.965329% | 406 | 2 | 99.999739% |
| multiclass | C3 | Ecobee | 1.006635% | 1.258581% | 132 | 32 | 99.996111% |
| multiclass | C3 | Provision 737 | 0.242945% | 0.321776% | 151 | 33 | 99.995693% |
| multiclass | C4 | Ecobee | 0.488065% | 1.144165% | 64 | 51 | 99.993801% |
| multiclass | C4 | Provision 737 | 0.178589% | 0.281554% | 111 | 57 | 99.992560% |

![FPR รายอุปกรณ์และ block](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/figures/01_held_FPR.png)

![จำนวนโจมตีที่พลาด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/figures/02_held_FN.png)

การเว้น gap และกัน block ไม่ยืนยัน recording/time independence เนื่องจากไม่มี timestamps/session IDs/raw pcaps และอาจมี features ซ้ำ งานนี้เป็น conditional exploratory development หลังเห็นผล binary benchmark เดิมแล้ว

## เกณฑ์ตัดสินก่อนขยายที่ประกาศไว้

ใช้ C4/E1 ที่งบ 1% ทั้งสอง RF arms: worst held block FPR<=2%, held aggregate ต่ออุปกรณ์<=1.2%, Macro-device attack Recall ลดจาก C1 ไม่เกิน 0.1 percentage points, Recall รายคลาส/อุปกรณ์ลดไม่เกิน 1 percentage point และ useful=true ค่านี้เป็น engineering gate ไม่ใช่ production requirement

| แขน | ผ่าน gate | Worst block FPR (≤2%) | Worst device FPR (≤1.2%) | Macro Recall ลด (≤0.1 pp) | Class Recall ลดสูงสุด (≤1 pp) | มีประโยชน์ |
| --- | --- | --- | --- | --- | --- | --- |
| binary | ผ่าน | 1.067887% | 0.533821% | 0.000431 | 0.004807 | True |
| multiclass | ผ่าน | 1.144165% | 0.488065% | 0.002082 | 0.012439 | True |


## ผลบนข้อมูลที่ใช้เลือกเกณฑ์ทั้งชุด

ตารางนี้เป็น calibration reuse หลังใช้สองอุปกรณ์เลือก cutoff จึงเป็นการตรวจความสอดคล้องของ constraint ไม่ใช่หลักฐานอิสระ C1 fullถูกเลือกและตรึงก่อนเห็น secondary ส่วน C1 ใน blocked sensitivityเลือกใหม่เฉพาะ primary calibration portions ของแต่ละรอบ

| แขน | Policy | อุปกรณ์ | RF cutoff | FPR calibration reuse | FP | FN |
| --- | --- | --- | --- | --- | --- | --- |
| binary | C1 | Ecobee | 0.04631631138184356 | 0.999009% | 131 | 15 |
| binary | C1 | Provision 737 | 0.04631631138184356 | 0.442449% | 275 | 15 |
| binary | C4 | Ecobee | 0.08163860708522953 | 0.518569% | 68 | 21 |
| binary | C4 | Provision 737 | 0.08163860708522953 | 0.213985% | 133 | 21 |
| multiclass | C1 | Ecobee | 0.18872381951762576 | 0.999009% | 131 | 26 |
| multiclass | C1 | Provision 737 | 0.18872381951762576 | 0.257425% | 160 | 26 |
| multiclass | C4 | Ecobee | 0.31295048665098274 | 0.419431% | 55 | 59 |
| multiclass | C4 | Provision 737 | 0.31295048665098274 | 0.141584% | 88 | 66 |

## AE / OR ช่วยเพิ่มหรือไม่ใน Pilot นี้

เปรียบเทียบ OR ที่เลือกเกณฑ์ร่วมภายใต้ direct FPR constraint กับ RF-only ที่เลือกแยก ดังนั้นแม้เป็น OR ก็ไม่รับรองว่า TP จะไม่ลดจาก RF-only เพราะใช้คนละคู่ cutoff ตารางเป็น net count difference รวม held blocks ไม่ใช่การตรวจ event identity แบบ gained/lost ต่อแถว

| แขน | C4 อุปกรณ์ | RF FN | OR FN | OR TP เพิ่มสุทธิ | OR FP เพิ่มสุทธิ |
| --- | --- | --- | --- | --- | --- |
| binary | Ecobee | 21 | 22 | -1 | 1 |
| binary | Provision 737 | 21 | 22 | -1 | 2 |
| multiclass | Ecobee | 51 | 52 | -1 | 6 |
| multiclass | Provision 737 | 57 | 59 | -2 | 6 |

## ข้อจำกัดสำคัญ: Philips ที่ใช้เลือกโมเดล

Pilot gate ตรวจ held blocks ของ threshold devices สองรุ่น การผ่าน gate ไม่รับรองว่า FPR ต่ำทุกอุปกรณ์ บน Philips ซึ่งใช้เลือกโมเดล เมื่อใช้เกณฑ์ final ที่เลือกจาก threshold devices ทั้งชุด ได้ดังนี้:

| แขน | Policy | FPR บน Philips | FP | FN |
| --- | --- | --- | --- | --- |
| binary | C1 | 9.047021% | 15854 | 15 |
| binary | C4 | 3.935745% | 6897 | 21 |
| multiclass | C1 | 2.279160% | 3994 | 26 |
| multiclass | C4 | 1.104200% | 1935 | 60 |

Binary ยังเตือนผิดบน Philips สูง แม้ผ่าน gate ของสอง threshold devices ส่วน RF11 ยังต้องรายงานค่าที่เกินงบ 1% ตามจริง Philips เคยใช้เลือกโมเดลแล้วจึงไม่ใช่ independent test และไม่ถูกนำกลับไปปรับ cutoff ในรอบนี้ ผลนี้สนับสนุนการประเมินหลาย folds ต่อไป ยังไม่รับรอง deployment

ผลทั้งหมด E1–E5 และงบ 0.1/0.5/1% อยู่ใน held_aggregate.csv/json ไม่สรุปว่ารวม AE ต้องดีกว่า RF จากสมมติฐาน

## การจำแนกชื่อ 11 คลาส

คะแนนต่อไปนี้เป็น raw argmax โดยไม่ใช้ cutoff เตือนก่อนเลือกชื่อ จึงอ่านแยกจาก detection Recall/FPR ด้านบน ทั้งสามบทบาทเป็น development data

| ชุด | จำนวนแถว | ชื่อถูก argmax | Macro-F1 | Weighted-F1 |
| --- | --- | --- | --- | --- |
| เลือกโมเดล: Philips | 1098677 | 99.617995% | 0.996256 | 0.996176 |
| เลือกเกณฑ์: Ecobee | 835876 | 99.731539% | 0.996877 | 0.997315 |
| เลือกเกณฑ์: Provision 737 | 828260 | 99.113563% | 0.991993 | 0.991123 |

![Confusion รายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/figures/03_type_confusion.png)

ชื่อหลัง RF alert ใช้ candidate attack class ที่คะแนนสูงสุดและเลือก benign เมื่อไม่เตือน ผล gated type metrics แยกใน gated_type_metrics.json ไม่มี class rejection/unknown validation จึงยังไม่ใช่เกณฑ์แสดงชื่อบนเว็บที่อนุมัติแล้ว

การแปลง float32/ความสับสน TCP–UDP และ HH_jit provenance ที่ยังยืนยันไม่ได้ยังเป็นข้อจำกัด ข้อมูลซ้ำไม่ถูกลบ ผล overlap และ cross-label fingerprint diagnostics ของ Pilot นี้อยู่ใน overlap.csv/label_conflicts.json ไม่ใช้ค่าซ้ำเป็นหลักฐานยืนยัน shared recording หรือใช้ลบแถวเพื่อเพิ่มคะแนน

## การตรวจรับและการรักษาข้อมูล

ตรวจผลซ้ำ 1,560 detection points และ 2,220 group constraints ทั้ง full/held พร้อม row/gap identity, class probabilities/Macro-F1/gated confusion, model/scaler roundtrip และผล gate จาก metrics ที่ทวนแล้ว ผ่านครบ

ตรวจโมเดลกลับใน process ใหม่อีกครั้งผ่าน ตรวจ source/config/row/runtime lock 130 ไฟล์และ core completion manifest ผ่าน Dataset ต้นทาง 25/25 ไฟล์ รวมโมเดล binary Pilot/27 benchmark jobs, multiclass Pilot และ sensitivity เดิมไม่เปลี่ยน ไม่แก้ threshold/model ที่เลือกใน Pilot หลังเห็นผล

เวลา core run 15.04 นาที ไม่รวมการสร้างกราฟและรายงาน หลักฐานอยู่ใน verification.json และ post_run_integrity.json

ระหว่างรันพบพื้นที่ D เหลือประมาณ 1 GB จึงบีบอัดเฉพาะ raw64 caches ของงาน development_precision_threshold_v1 ที่ manifest ระบุเป็น reconstructible/excluded caches เก็บเป็น gzip พร้อมตรวจ decompression SHA-256 ตรงทุกไฟล์ก่อนนำไฟล์แคชเดิมออก Dataset ต้นฉบับ, extracted CSV, โมเดล, scores และ metrics เก่าคงเดิม หากจะรัน helper เก่าที่อ่าน raw64_cache ให้ restore ก่อน ดู [แคชที่เก็บแบบบีบอัด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/archived_numeric_cache_v1/README_TH.md) เวลา run นี้มีงานบีบอัดร่วมด้วย จึงไม่ใช้เทียบความเร็วกับงานก่อน

## ขั้นถัดไป

Pilot ผ่าน gate ที่ประกาศไว้ จึงพร้อมเตรียมการประเมินหลาย folds/seeds ต่อไป โดยต้องเพิ่ม runner สำหรับคิวเต็มและจัดพื้นที่/นโยบายแคชก่อนเริ่ม เนื่องจาก D เหลือพื้นที่น้อย ไม่เริ่มคิวเต็มโดยอัตโนมัติ คงเกณฑ์และรายงาน Philips/provenance/overlap ตามจริง ผลนี้ยังไม่รับรองความพร้อมใช้งาน

- [สรุปเข้าใจง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/pilot_multidevice_v1/SUMMARY_SIMPLE_TH.md)
- [Held aggregate](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/held_aggregate.csv), [ผล gate](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/pilot_gate.json), [ผล integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/post_run_integrity.json)
- [ผลเลือกโมเดล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/model_selection.json), [นโยบาย/axes/cutoffs](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/thresholds.json), [Type summary](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1/type_summary.json)
- [ขอบเขตคำสั่งเริ่ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_pilot_execution_v1.json), [แผนเกณฑ์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/MULTIDEVICE_CALIBRATION_PLAN_TH.md)
