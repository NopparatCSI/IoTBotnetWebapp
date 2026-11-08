# ทดลองวิธีเลือกจุดตัดข้ามอุปกรณ์ รุ่น 2 — 25 ตุลาคม 2026

## ขอบเขตที่อนุญาต

ข้อ 1 ตามคำสั่งผู้ใช้: คง RF binary/RF11 ที่เลือกแล้วทั้ง 27 งาน, dataset, features, training rows, folds/seeds และ scores เดิม ทดลอง RF-only threshold selection แยกใน results/threshold_transfer_v2 ไม่ fit/refit ไม่แก้ AE/OR ไม่เปลี่ยนจุดตัดใน artifacts เดิม ไม่อ่าน features/test scores ไม่ deploy ผลทุกข้อยัง exploratory เพราะเห็น development และ binary test รุ่นเก่ามาก่อน

เป้าหมายคือดูว่าเผื่อความปลอดภัยของ cutoff และจัดการ ties ช่วยลด worst-device/block FPR โดยรักษา Recall ได้หรือไม่ C4 เดิมเป็น cutoff ต่ำสุดที่ผ่าน empirical integer constraints อยู่แล้ว จึงไม่มี deterministic scalar cutoff ที่ลดทั้ง FP และ FN บนข้อมูลชุดเดียวกันโดยทั่วไป ต้องวัด tradeoff ไม่ตั้งสมมติฐานว่ารุ่นใหม่ต้องชนะ

## นโยบายที่กำหนดก่อนรัน

| family | cutoff จาก benign calibration เท่านั้น |
|---|---|
| C4_reference | max exact cutoff ต่อ device/block ที่งบ 1% ตรง baseline เดิม |
| C4_reserve_half | สูตรเดิม งบภายใน 0.5% เพื่อเผื่องบหลัก 1% |
| C4_reserve_quarter | สูตรเดิม งบภายใน 0.25% |
| C4_reserve_tenth | สูตรเดิม งบภายใน 0.1% |
| C4_one_benign_group_guard | เริ่ม C4_reference แล้วข้ามกลุ่มคะแนน benign ที่รวมอยู่ต่ำสุดอีกหนึ่งกลุ่มด้วย nextafter(group,+inf); หากไม่มี benign ที่รวมอยู่ ให้คงเดิมและระบุ exhausted |

exact cutoff: k=floor(budget*n+1e-12), nextafter(sorted_benign[n-k-1],+inf); comparator >= ไม่มีการแบ่ง ties หรือสุ่มแยกแถว คะแนนเกิน 1 หมายถึงไม่เตือน ไม่ clip กลับ 1 ทุกนโยบายต้องผ่านงบหลัก 1% บนทุก calibration group ที่ใช้ fit ผลงบภายในไม่ใช่การเปลี่ยนเกณฑ์ตรวจรับ

## Nested selection จาก calibration เท่านั้น

ทำแยกต่อ job/arm และ outer context: full calibration 2 อุปกรณ์สำหรับประเมิน validation-model; และ outer held 0–4 ที่ใช้ blocked_split/gap1000/ขั้นต่ำ1000เดิม ตรวจ source identity ตรง frozen record แล้วจึงส่งเฉพาะ calibration portions เข้า selector ไม่ส่ง outer-held/model-validation scores หรือ labels ให้ selector

ภายใน calibration เท่านั้น สร้าง inner leave-one-device-out 2 ชุด (fit อีกหนึ่งอุปกรณ์ ประเมินอุปกรณ์ที่เว้น) และ leave-one-existing-block-out สูงสุด 4/5 ชุด (fit blocks ที่เหลือ กัน gap1000 รอบ inner block ในแต่ละ source ประเมิน inner block ครบตามที่ยังอยู่ใน outer calibration) ไม่เพิ่ม/ย้ายบทบาทอุปกรณ์ หาก inner LBO มี fit benign ต่อ group ต่ำกว่า1000 ให้ข้าม split นั้นพร้อมบันทึกจำนวน/เหตุผลจาก metadata ไม่ลด gap/ขั้นต่ำ; ต้องมี LODO ครบ2และ LBOอย่างน้อย1 มิฉะนั้น fallback C4_reference เพราะ coverage ไม่พอ ส่วน final/LODO fit ที่ support ไม่พอให้หยุดตรวจ

แต่ละ inner fit สร้าง 5 cutoff ข้างต้นและ C1 control: benign pooled ของ primary ใน inner fit หาก primary ถูกเว้นใน inner LODO ใช้อุปกรณ์เดียวที่เหลือแทน พร้อมบันทึก effective primary C1 นี้เป็น inner control ที่ fit ใหม่ ไม่ใช่ผล C1 จาก outer held

ทุก candidate ต้องผ่าน inner engineering gates เดิมเชิงตัวเลข: worst evaluated device/block FPR <=2%, aggregate FPR ต่อ device <=1.2%, Macro Recall drop เทียบ C1 <=0.1 จุดเปอร์เซ็นต์, maximum device/class Recall drop <=1 จุดเปอร์เซ็นต์, useful=true รวม counts ต่อ device แยก LODO กับ LBO ก่อนประเมิน aggregate/class guards และใช้กรณีแย่สุดของสองชนิด inner split ไม่ถือว่าแถวที่ถูกประเมินซ้ำในสองชนิดเป็นอิสระ

ใน candidates ที่ผ่าน เลือก worst inner block FPR ต่ำสุด, equal-device Macro Recall สูงสุด, sensitivity ของ final cutoff ต่อกลุ่มคะแนนใกล้เคียงบน outer calibration ต่ำสุด, family order ตามตาราง หากไม่มี candidate ผ่าน เลือก C4_reference และติดธง fallback_no_inner_candidate_passed ไม่อ้างว่าผ่าน inner gate

การ fit cutoff ของแต่ละ family ใช้ benign เท่านั้น แต่การเลือก family ใช้ attack labels ภายใน calibration เพื่อควบคุมการเสีย Recall จึงเป็น supervised recipe selection ใน protocol รุ่นนี้ ไม่เรียก pipeline ทั้งหมดว่า benign-only หรือ unsupervised และไม่เปลี่ยนความหมายของ baseline E1 เดิม

ตรึง source/config/tests/protocol ก่อนรัน เลือกครบทั้ง 27 งานและ seal selection files ก่อนเริ่ม outer evaluation ใด ๆ จากนั้นใช้กฎ nested_selected เพียงกฎเดียวเป็นผลหลัก รายงาน 5 fixed families เป็นการวิเคราะห์ประกอบ ห้ามเลือก fixed family ที่ชนะจาก outer metrics ย้อนกลับไปแทน nested_selected

## การประเมิน

ใช้ C4_reference และ original C1/E1 ที่งบ1% เป็นตัวเทียบ ต้อง recount baseline ตรงเดิมทุกจุด ประเมิน held ทุกอุปกรณ์/block และ validation-model แยก scopes เก็บ TP/FP/TN/FN, FPR, Recall รายคลาส, Macro Recall, support, threshold/calibration identity และ inner decisions

เกณฑ์ outer gate เดิมทุกข้อ: worst held block FPR <=2%, aggregate ต่อ device <=1.2%, Macro-device attack Recall drop เทียบ original C1 <=0.1 จุดเปอร์เซ็นต์, maximum device/class drop <=1 จุดเปอร์เซ็นต์, useful=true; ใช้ original pilot_gate เป็นตัวตรวจผลหลัก ไม่มีการเปลี่ยนเกณฑ์หลังเห็นผล

รายงาน paired FP/FN change, จำนวนงานดีขึ้น/แย่ลง/เท่าเดิม, worst-case, equal-device averages, UDPplain และ Gafgyt TCP/UDP โดยกลุ่มไม่ซ้ำอ้าง actual RF train fingerprints float32 เดิม ไม่ลบแถว ประเมินความไว cutoff ที่ข้ามกลุ่มคะแนน calibration หนึ่งกลุ่มขึ้น/ลง จุดตรวจสร้างจาก calibration เท่านั้น ไม่เปลี่ยน cutoff ตาม sensitivity ที่เห็นจาก evaluation

ใช้ grouped uncertainty แบบเดียวกับข้อ6 (7 validation devices/9folds/3seeds,10,000 crossed factor reweightings) สำหรับ paired FPR/Macro Recall differences; เป็น exploratory intervals ไม่อ้าง population coverage ผลแบบเลือกใน development นี้ยังต้องแยกจากการยืนยันสุดท้าย และไม่เปิด outer test ในรอบนี้

## ตรวจรับ

Unit tests สำหรับ exact/ties/never-alert, candidate budget constraints, inner role/row/gap guards, selection fallback/tie-break และ counts จาก curve เทียบ direct predictions; ตรวจ C4_reference ตรงผลเดิม, selector/calibration identities, original gate baseline 10/27, counts sensitivity monotonic, overlap masks ตรง counts เดิม, dataset 25/89 และ prior manifests ไม่เปลี่ยน ตรวจกราฟก่อนส่ง บันทึกผลแม้ไม่ดีขึ้น
