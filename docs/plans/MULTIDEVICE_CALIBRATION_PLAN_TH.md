# แผนเลือกเกณฑ์หลายอุปกรณ์ก่อนทดลองเต็ม

เวอร์ชัน ML1-multidevice-calibration-plan-v1 — 24 ตุลาคม 2026

## สถานะและขอบเขต

ผู้ใช้อนุญาตให้ตรวจที่มา HH_jit และเตรียมแผนเลือกเกณฑ์หลายอุปกรณ์ รอบนี้สร้าง config, ตารางบทบาท/coverage, คิวงานที่ปิดการรัน, ตัวต้นแบบเลือกเกณฑ์ และทดสอบด้วยคะแนนจำลองเท่านั้น ไม่ฝึกโมเดลจริง ไม่ calibrate threshold จริงเพิ่ม ไม่เปิด test features/predictions ไม่รัน benchmark และไม่เชื่อมเว็บ

คง dataset/labels/115 features, raw RF input และ AE architecture เดิม ไม่ใช้ StandardScaler sensitivity หรือ mask HH_jit แทน reference เนื่องจากผลรอบก่อนแย่ลง ไม่แก้ไฟล์ source/config/protocol ที่ผูกกับผลเดิม

โครงการเคยเห็น binary test benchmark และ validation จากงานก่อนแล้ว การเปลี่ยนแผนนี้เป็น exploratory version ใหม่ ไม่อ้างว่า test เดิมกลับเป็นข้อมูลที่ยังไม่เคยเห็น ต้องมี recording/dataset อิสระเพิ่มเติมก่อนอ้าง deployment readiness

## 1. การกันข้อมูล: 5 train / 1 เลือกโมเดล / 2 เลือกเกณฑ์ / 1 test

มีอุปกรณ์เก้ารุ่น จึงเพิ่ม threshold device โดยคง train หกรุ่น พร้อมแยก model validation และ test คนละรุ่นไม่ได้ แผนนี้ลด train เหลือห้ารุ่นและเปิดเผย tradeoff นี้อย่างชัดเจน ไม่ใช้ validation_model ซ้ำเพื่อเลือก threshold

ใช้ลำดับชื่ออุปกรณ์และ multiclass splits_v2 เดิม: test, validation_model และ threshold_primary คงเดิมทุก fold เลือก threshold_secondary เป็นอุปกรณ์แรกถัดตามลำดับวนจาก test ที่ยังอยู่ใน train และมีครบ 11 คลาสตาม audit metadata ที่เหลือห้ารุ่นเป็น train กฎนี้ไม่ใช้คะแนน/ผล test เลือกอุปกรณ์

ตัวอย่าง fold_01:

| บทบาท | อุปกรณ์ |
| --- | --- |
| Test ที่ปิดไว้ | Danmini_Doorbell |
| เลือกโมเดล | Philips_B120N10_Baby_Monitor |
| เลือกเกณฑ์หลัก | Ecobee_Thermostat |
| เลือกเกณฑ์เพิ่ม | Provision_PT_737E_Security_Camera |
| Train 5 รุ่น | Ennio, Provision 838, Samsung, SimpleHome 1002/1003 |

สอง threshold devices ต้องมี benign และทุก attack class; ห้า train devices รวมกันต้องมีทุกคลาส รุ่นที่ไม่มี Mirai ยังใช้ฝึกคลาสที่มีตาม support จริง รายงาน role frequency เพราะกฎ full-class coverage ทำให้การหมุนไม่สมดุลทุกบทบาท

RF binary และ RF11 ต้องใช้ training row identities เดียวกันภายใน fold/seed; AE fit/stop ใช้ benign จาก train ห้ารุ่นแบบสมดุล พร้อม gap 1,000 แถวตามแผนเดิม สร้าง row manifest รุ่นใหม่ก่อนรันและห้ามหยิบโมเดล/scaler/threshold เดิมมาผสม ขณะนี้ยังไม่สร้าง row samples ใหม่

การเปรียบเทียบเกณฑ์ C1–C4 ใช้โมเดลเดียวกันที่ฝึกจากห้ารุ่นเหมือนกันทั้งหมด ดังนั้นไม่ใช้ผล 6-train เดิมเทียบ 5-train แล้วอ้างว่าความต่างเกิดจาก calibration เพียงอย่างเดียว ผลเดิมใช้เป็น historical reference เท่านั้น

## 2. การเลือกโมเดล

คง RF 300 trees/sqrt/balanced_subsample และ 4 depth/leaf candidates; AE สอง architectures/optimizer/epochs/patience เดิมจาก experiment_plan.json เลือก candidates บน validation_model เพียงรุ่นเดียวตาม objective เดิมของแต่ละแขน แล้วตรึงโมเดลก่อนเปิด threshold devices

RF11 ใช้ attack_score=1-p(benign) และอ่าน classes_ จริง คง tie-break ที่ประกาศไว้ใน multiclass Pilot; ประเมินชื่อจาก argmax และชื่อหลังผ่านเกณฑ์แยกกัน ไม่เพิ่ม score/margin rejection หรือเปลี่ยน architecture จากผล threshold devices

AE ใหม่ตัวเดียวที่เลือกภายใน fold/seed ใช้ร่วมกับ RF binary และ RF11 ทั้ง C1–C4 ห้าม refit รวม validation หลังเลือกเกณฑ์

## 3. นโยบายเกณฑ์ที่เปรียบเทียบ

งบหลัก 1% และ sensitivity 0.1%, 0.5%; comparator >= เสมอ รายงาน integer FP และจำนวน benign ควบคู่ FPR คะแนน RF ไม่ใช่ calibrated infection probability และ AE error ไม่ใช่ probability

| Policy | ข้อมูลเลือกเกณฑ์ | ข้อจำกัด FP |
| --- | --- | --- |
| C1 single-device control | threshold_primary เท่านั้น | FP_primary <= floor(budget*n_primary) |
| C2 pooled control | benign ของสอง threshold devices | FP รวม <= floor(budget*n รวม) |
| C3 per-device | สอง threshold devices | ทุกอุปกรณ์ต้อง FP_d <= floor(budget*n_d) |
| C4 per-device/per-block (นโยบายหลักที่กำหนดล่วงหน้า) | สองอุปกรณ์ แต่แบ่ง benign CSV รุ่นละ 5 ช่วงตามลำดับแถว | ทุกช่วงของทุกอุปกรณ์ต้อง FP_db <= floor(budget*n_db) |

C2 อาจซ่อน FPR สูงของอุปกรณ์ที่มี benign น้อยจึงใช้เป็น control; C3 อาจซ่อนช่วงแถวที่เตือนผิดสูง จึงใช้ C4 เป็น primary exploratory policy โดยไม่เปลี่ยน primary จากผล test การมีข้อจำกัดมากขึ้นอาจเพิ่ม FN/ลด Recall และต้องรายงานตามจริง

### RF-only / AE-only (E1/E2)

เลือก cutoff จาก benign เท่านั้น โดยหาค่าต่ำสุดที่รักษาข้อจำกัด integer FP ของ policy ด้วย >= และไม่แยก tie: เรียงคะแนน b, k=floor(budget*n), cutoff=nextafter(b[n-k-1],+inf) สำหรับหนึ่งกลุ่ม; C3/C4 ใช้ max ของ cutoff ทุกกลุ่ม ส่วน C2 ใช้ pooled benign คะแนนโจมตีใช้วัด Recall ไม่ใช้เลือก E1/E2 cutoff ในแผนนี้

สำหรับโมเดลเดิม/ข้อมูลเดิม ค่า cutoff ที่ขยับสูงขึ้นต้องไม่ทำ FP หรือ TP เพิ่ม ทดสอบ monotonicity และ ties โดยตรง ไม่ตั้ง cutoff 0.21 จากงานก่อนเป็นค่าที่อนุมัติให้ใช้ใหม่

### OR/AND (E3–E5)

ห้ามตั้งแต่ละโมเดล FPR<=budget แล้วอ้างว่า OR<=budget ต้องนับคำตัดสิน OR/AND จริงต่อกลุ่ม C1–C4:

- E3 เลือกคู่ RF/AE cutoffs โดย maximize ค่าเฉลี่ยเท่ากันระหว่างอุปกรณ์ของ Macro-Recall 10 attack classes ภายใต้ OR FP ของทุกกลุ่มที่ policy กำหนด
- E4 คือ AND ที่คู่ cutoffs ของ E3; E5 เลือกคู่ใหม่โดย objective เดียวกันแต่ constrain AND FP จริง
- C1 objective ใช้ primary device เท่านั้น; C2–C4 objective ให้น้ำหนักสองอุปกรณ์เท่ากัน ไม่ให้อุปกรณ์แถวมากครอบงำ
- Tie-break: Recall สูงกว่า, FPR แย่ที่สุดต่ำกว่า, FPR รวมต่ำกว่า, Recall ของอีกกฎสูงกว่า, RF cutoff สูงกว่า, AE cutoff สูงกว่า ตามลำดับ
- มี inf/never-alert boundaries เพื่อให้ search feasible เสมอ แต่ต้องติดธง useful=false หากไม่พบโจมตี ห้ามถือว่าคำตอบที่ไม่เตือนเลยผ่าน gate ด้านประโยชน์
- Candidate RF axis = grid 0..1 step .01 + exact benign cutoffs ของทุกกลุ่มสำหรับสามงบ; AE axis = quantiles .90..1 step .001 พร้อม nextafter ของค่าแต่ละ quantile + exact group cutoffs + 0/inf เก็บ axes ที่ใช้จริง
- C1 สร้าง axes จาก primary เท่านั้น ไม่อ่าน secondary เพื่อเลือก C1; C2–C4 ใช้ axes ชุดเดียวกันที่สร้างจากสองอุปกรณ์และสิบ benign blocks เพื่อให้ C2→C3→C4 เปรียบเทียบ constraint ได้ตรงกัน C1→C4 เปลี่ยนทั้งขอบเขตข้อมูลและ axes จึงไม่อ้างเป็น causal effect ของ constraint อย่างเดียว

OR/AND joint search ใช้ attack labels ของ threshold devices จึงเป็น supervised calibration ตามแผน ไม่เรียกว่า unsupervised threshold selection ตัวต้นแบบรอบเตรียมตรวจการเลือกคู่จาก candidate counts บนข้อมูลจำลองเท่านั้น ยังไม่มี runner ฝึก/คำนวณ scores จริงสำหรับแผนใหม่

## 4. ตรวจความเสถียรก่อนเปิด test

ก่อนรันเต็มให้ทำ Pilot fold_01/seed_42 ตาม split ใหม่ก่อนหนึ่งงาน หลังได้รับคำสั่งเริ่ม Pilot แยกต่างหาก รายงาน C1–C4 ทั้งสอง RF arms และ E1–E5 ไม่เลือก policy จาก test

ภายใน threshold devices แบ่งแต่ละ source file เป็น 5 contiguous blocks ตาม valid row rank กำหนด held block index เดียวกันสองอุปกรณ์ แต่ละครั้ง calibrate อีก 4 blocks และกัน gap 1,000 แถวแต่ละด้านของ held range ออกจาก calibration เท่านั้น ประเมิน held block ครบ ไม่ตัดแถวออกจากผล รายงานแถว gap/fit/eval ชัดเจน ใช้ labels เฉพาะตามกฎแต่ละ method

C4 ในแต่ละรอบใช้เฉพาะ calibration portions ของ 4 blocks ที่เหลือเป็น constraints ไม่ใช้ held scores/labels สร้าง axes, cutoff หรือ objective หาก benign เหลือน้อยกว่า 1,000 ต่อ calibration group ให้หยุดตรวจ protocol ไม่ลด gap หรือรวมกลุ่มอัตโนมัติ

การกัน gap นี้เป็น engineering sensitivity ไม่รับรองความเป็นอิสระเชิงเวลาหรือ shared recording เพราะไม่มี pcap/session/timestamps ให้ยืนยัน โมเดลยังเคยเลือกบน validation_model และแผนเกิดหลังเห็นผลเก่า จึงเป็น conditional development check

### เกณฑ์ตัดสินใจว่าจะขยาย Pilot หรือยัง

เกณฑ์ชั่วคราวสำหรับงานวิจัยก่อน full benchmark ไม่ใช่ production requirement:

1. Integrity/row identity/test guard/probability order/โหลดโมเดลกลับต้องผ่านทั้งหมด
2. C4 ที่งบ 1% ต้องให้ E1 FPR บนทุก held device/block ไม่เกิน 2% และ aggregate ของ held rows แต่ละอุปกรณ์ไม่เกิน 1.2%; ไม่ใช้ pooled average กลบอุปกรณ์ที่ไม่ผ่าน
3. Macro-device attack Recall ลดจาก C1 ไม่เกิน 0.1 percentage points และ Recall ของ attack class ใดบนอุปกรณ์ใดลดไม่เกิน 1 percentage point ทั้งสอง RF arms โดยต้อง useful=true
4. รายงานผลชื่อ argmax/gated, support/F1/confusion, FP/FN และ overlap ครบ ไม่กำหนดให้ RF11 หรือ OR ต้องชนะ binary
5. หากข้อ 2–3 ไม่ผ่าน ให้รายงานและปรับ protocol รุ่นถัดไปบน development ก่อน ไม่เปิด test เพื่อหา policy ที่ชนะ ไม่ผ่อน gate หลังเห็น test

ผลช่วง calibration ที่ถูกใช้คุม FPR ไม่ใช่หลักฐานอิสระ; เกณฑ์ C4 ที่ fit ทั้งสอง validation devices หลังตรวจ blocked sensitivity จะถูก freeze ไว้สำหรับ evaluation ภายหลัง ห้ามจูนใหม่ตาม test

## 5. คิวที่เตรียมและงานก่อนรันจริง

เตรียม metadata queue 9 folds × seeds 42,43,44 รวม 27 jobs ที่ status=planned_disabled ไม่เริ่มงาน คิวนี้ฝึก paired binary/RF11 และ shared AE ภายใน job ไม่ใช่การอนุญาตรัน 27 jobs ในรอบนี้

ก่อน execute ต้องพัฒนา runner รุ่นใหม่ที่รองรับ train=5 (runner เดิมผูกสมมติฐาน train=6), สร้าง/ตรวจ row manifests ใหม่, ทดสอบ synthetic end-to-end รวม C1–C4/E1–E5/blocked gap, ล็อก source/runtime/weights-before-calibration และผ่าน Pilot gate ข้างต้น ไม่มีคำสั่ง execute ในโปรแกรมเตรียมนี้

ชื่อ attack สำหรับเว็บ/unknown rejection และ deployment readiness ยังคงอยู่นอกขอบเขต การสืบ HH_jit ที่ยังไม่มี extractor รุ่นจริงไม่จำเป็นต้องหยุด exploratory research แต่ต้องติดธง provenance unresolved ทุกผลและยังใช้ยืนยัน recording independence/ความพร้อมใช้งานจริงไม่ได้
