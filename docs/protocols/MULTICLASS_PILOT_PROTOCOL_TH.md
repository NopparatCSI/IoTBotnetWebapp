# แผน Pilot RF 11 คลาส และ binary baseline บนชุดแบ่งเดียวกัน

เวอร์ชัน ML1-PlanE-multiclass-pilot-v1 — 24 ตุลาคม 2026

## ขอบเขตที่ผู้ใช้อนุญาต

เตรียม config → รัน Pilot เฉพาะ train/validation → ประเมินก่อนรันเต็ม → สรุปผลและคำอธิบายเข้าใจง่าย คง dataset ต้นฉบับ 115 features และสถาปัตยกรรม AE เดิม ไม่รัน Benchmark ใหม่ 27 งาน ไม่อ่าน test features/ทำนาย test ในรอบนี้ ไม่เชื่อมเว็บ

ผล binary test รอบก่อนถูกเปิดแล้ว จึงระบุงานนี้เป็น exploratory development pilot และไม่อ้างว่าชุด test เดิมเป็นข้อมูลที่ยังไม่เคยเห็นในบริบทโครงการโดยรวม โปรแกรมยังบล็อกการอ่าน test features สำหรับ Pilot นี้โดยตรง

## การแบ่งและการฝึก

- ใช้ multiclass/fold_01/seed_42 จาก splits_v2 ที่ล็อกไว้ก่อน binary Benchmark: test=Danmini, validation_threshold=Ecobee, validation_model=Philips ทั้งสอง validation ต้องมีทุกคลาสตาม valid-row support
- Train 6 อุปกรณ์คือ Ennio, Provision 737, Provision 838, Samsung, SimpleHome 1002/1003 ใช้ row_manifest เดิมและ SHA-256 ไม่สุ่มใหม่ตามผล ไม่ย้ายแถวเพื่อเพิ่มคะแนน ไม่ลบค่าซ้ำ
- RF binary และ RF 11 คลาสฝึกใหม่จาก row identities ของ RF train ชุดเดียวกัน ต่างที่ target labels เท่านั้น (binary vs 11 class IDs) จำนวน 217,168 แถว คง 300 trees/sqrt/balanced_subsample และ 4 depth/leaf candidates ตาม experiment_plan.json
- AE/scaler ฝึกใหม่จาก benign-fit 87,732 แถว และ benign-stop 23,436 แถว ตาม train split นี้ ใช้ 2 architectures เดิมและข้อกำหนดฝึกเดิม เลือกบน validation_model แล้วใช้ AE/scaler เดียวกันร่วมกับ RF ทั้งสองแขน เพื่อให้การเปรียบเทียบยุติธรรม ไม่มีการเพิ่มชั้น เปลี่ยน optimizer หรือเพิ่ม epochs จากผลวิเคราะห์ก่อนหน้า
- validation_model 1,098,677 แถว และ validation_threshold 835,876 แถว ใช้ทุก valid row ตามสัดส่วนจริง ทุกคลาสต้องมี support>0 ทั้งคู่

## การเลือก candidate ที่กำหนดก่อนฝึก

Binary RF/AE ใช้ objective และ tie-break เดิมจากแผนหลัก ส่วน RF 11 คลาสใช้คะแนน attack=1-p(benign) โดยอ่าน classes_ จริง ไม่สมมติลำดับ probability columns

1. หา provisional cutoff บน validation_model ภายใต้งบ FPR 1% ด้วย grid เดิม
2. เลือก candidate ตามลำดับ lexicographic: macro recall ของ attack types สูงกว่า → closed-set Macro-F1 ทั้ง 11 คลาสสูงกว่า → จำนวน RF nodes น้อยกว่า → candidate order เดิม
3. Macro-F1 เป็นเกณฑ์รอง ไม่ใช่ objective ที่มีน้ำหนักเท่ากับ detection; รายงานทั้งสองค่าและข้อจำกัดของลำดับนี้ ไม่กำหนด tolerance ของ detection loss หรือ production target ขึ้นเอง

ป้าย closed-set ใช้ argmax probability ทั้ง 11 คลาส ส่วนการแจ้งเตือนใช้ attack_score เทียบ cutoff เป็นคนละผลลัพธ์ จะรายงาน confusion ทั้งแบบ argmax และแบบ gated (ถ้า RF เตือนให้เลือก attack candidate ไม่เช่นนั้น benign) โดยไม่เรียก candidate ว่าเป็นการยืนยันชนิดโจมตี

## Calibration และการวัดผล

- ตรึง models/scaler/schema หลัง candidate selection ก่อนอ่าน validation_threshold ทั้งสองแขนเลือก thresholds ใหม่แยกกันบนชุดเดียวกัน ภายใต้งบ 0.1%,0.5%,1% ด้วย E1–E5 และ >= ตามเดิม ห้ามยืม RF binary cutoff มาเป็น cutoff ของ RF 11 คลาส
- ใช้ AE คะแนนเดียวกันทั้งสองแขน ตรวจว่าคะแนนตรงกันทุกแถว วัด detection Recall, macro attack recall, FPR และ rescue/extra FP พร้อม confusion counts และผลรายคลาส
- RF 11 คลาสรายงาน accuracy, Macro-F1, weighted-F1, Precision/Recall/F1/support รายคลาส, confusion 11×11 และ behavior-group confusion แยกกัน พร้อมคู่คลาสที่สับสน
- เก็บ class probabilities ตาม canonical class schema, argmax class, attack candidate, candidate score/margin และ gated label; class rejection/เกณฑ์ยืนยันชื่อยังไม่ calibrate และ type_reporting_enabled_for_web=false ไม่ตั้งค่าความมั่นใจ 0.8/0.9 ให้เป็นเกณฑ์ที่รับรองแล้ว
- รายงาน overlap เทียบตัวอย่าง train ที่ใช้จริง ทั้ง float64/float32 และ matching/nonmatching ด้วย weights/threshold เดิม ไม่กรองแถวจากผลหลัก
- ตรวจ feature fingerprints ที่มีมากกว่า 1 label ใน train/validation เท่านั้น รายงานจำนวนและขอบเขตความผิดพลาดขั้นต่ำของ deterministic classifier บนแถวชุดนั้นตาม fingerprint equality เป็น diagnostic ไม่ใช้เปลี่ยน sampling/labels/objective และไม่อ้างเป็นขอบเขตของข้อมูลทดสอบอิสระ
- ตัวชี้วัด validation_threshold เป็นผลบนชุดเลือกเกณฑ์ จึงไม่ใช่ผลทดสอบอิสระ ไม่เทียบคะแนนกับ binary Benchmark ที่ใช้คนละ split แล้วสรุปว่าเป็นผลของการเปลี่ยน target อย่างเดียว

## Artifacts และการตรวจรับ

สร้าง protocol lock/source snapshot ก่อนฝึก เก็บ config, environment, audit/schema/row checksums, source inventories, candidates, selected models, histories, thresholds, scores และ reports แยก output ใหม่ ไม่เขียนทับผล binary เดิม

ตรวจ permutation ของ classes_, class metrics/support, behavior grouping, candidate objective และ guard ห้าม test ด้วยข้อมูลจำลอง ก่อนรันจริง หลังฝึกตรวจโหลด artifacts ใน process แยก, recount detection/class confusion จาก predictions, hashes ของ models/scaler/schema/thresholds, access log ไม่มี test และ source dataset 25 ไฟล์ตรงเดิม

Pilot สำเร็จเมื่อโปรแกรมและ artifacts ตรวจผ่าน มีผลเปรียบเทียบทั้ง detection/classification บน split เดียวกัน และอธิบายข้อจำกัดได้ ไม่กำหนดให้ RF 11 คลาสหรือ AE ต้องชนะ baseline จึงถือว่างานเสร็จ
