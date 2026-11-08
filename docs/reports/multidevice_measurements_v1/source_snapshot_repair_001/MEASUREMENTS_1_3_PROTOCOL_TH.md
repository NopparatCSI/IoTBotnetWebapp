> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_v1/source_snapshot_repair_001/MEASUREMENTS_1_3_PROTOCOL_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# วัดเพิ่มเติมข้อ 1–3 ก่อนปรับรุ่น

ใช้ผลครบ 27 development jobs จาก batch lock 9b64434f231ee87186b5225de0021caef3f35d8c19b32e669d9c694ea433cfca เท่านั้น ไม่ฝึก/refit ไม่เปลี่ยนจุดตัดที่ใช้จริง ไม่แก้ dataset ไม่ประเมิน outer test เก็บ source/tests/output ใหม่แยกจากผลที่ล็อกไว้

ขอบเขตหลัก C4 งบ FPR 1%; งบเดิม 0.1% และ 0.5% เป็นผลประกอบสำหรับข้อ 1–2 ข้อ 3 ใช้งบหลัก 1% แยก model-validation (เคยเลือกโมเดลแล้ว) กับ held blocks (เกณฑ์ที่เลือกจากช่วงอื่นพร้อม gap เดิม) calibration reuse ใช้ตรวจ constraints/ลายนิ้วมือเท่านั้น ไม่ใช้แทนหลักฐาน generalization

## 1. ประโยชน์ของ AE ที่คง RF cutoff

ใช้คู่ E3 ที่ frozen แล้ว เปรียบเทียบ RF-only ที่ RF cutoff ของ E3 กับ OR ที่ RF cutoff เดิมและ AE cutoff เดิม แยกสี่กลุ่ม both / RF-only / AE-only / neither รายคลาส AE-only attackers เป็นจำนวนช่วยเพิ่มตรงๆ และ AE-only benign เป็น FP เพิ่ม แยกผลการเลื่อน RF cutoff จาก E1 → RF-at-E3 ออกมา ตรวจเอกลักษณ์ผลรวม shift + AE_increment = OR − E1 ทั้ง TP และ FP เทียบผล E1/E3 เดิมทุกจุด

## 2. ความไวบริเวณจุดตัด

ตรวจ E1 RF, E2 AE และ RF/AE ของ E3 โดยตรึงอีกองค์ประกอบไว้ จุดตรวจเป็น cutoff frozen และการผ่อน/เข้มขึ้นหนึ่งหรือสองกลุ่มคะแนนที่มีจริง ใช้เฉพาะ **คะแนน calibration** สร้างจุดตรวจ ไม่ใช้ held/model-validation เลือกจุดตรวจ ทำครบ 27 งาน ทุก held block และ model-validation ประเมิน FP/FN/Recall/FPR รายคลาส พร้อมบันทึกจำนวน calibration groups ที่เกินงบ ไม่เลือกจุดที่ดูดีที่สุดไปแทน frozen cutoff

## 3. ผลแยก overlap

สร้าง fingerprint แบบเดิมสอง precision: raw float64 กับ input float32 โดย normalize signed zero และใช้ BLAKE2b 128 bit ของ 115 features ใช้ row identities ที่เป็น train/validation ในแต่ละ job เท่านั้น guard ก่อนอ่านต้นฉบับ สร้าง index ครั้งเดียวจาก union ของคำขอที่อนุญาต แม้อุปกรณ์จะเป็น test ใน fold อื่น ก็ไม่ใช้ test role ของ fold นั้น ตรวจ schema/raw-row count/SHA256 ทุกไฟล์หลังอ่านและไม่แก้ไฟล์

แยก references ที่ใช้จริง rf_train, ae_fit, ae_stop, RF+AE fit union และ union รวม early-stop (ae_stop เป็นข้อมูลหยุดฝึก ไม่เรียกว่า AE-fit) ทวน overlap counts รายคลาสให้ตรง overlap.csv เดิมครบทั้งสอง precision ก่อนคำนวณ metrics matched/unmatched ใช้ E1 RF, E2 AE และ E3 OR ที่จุดเดิม รายงาน denominators และ N/A เมื่อกลุ่มไม่มี normal/attack/class support ไม่ลบแถวซ้ำหรือใช้ overlap เลือก threshold

ผลรวมเป็น evaluation instances ที่อาจซ้ำหลาย seed/fold อัตราแต่ละกลุ่มอาจต่างกันเพราะส่วนผสมคลาส จึงรายงานรายคลาสและให้อุปกรณ์น้ำหนักเท่ากันด้วย Unmatched ไม่ยืนยัน recording อิสระ และ overlap ไม่ยืนยัน shared recording/leakage โดยลำพัง ผลยังเป็น exploratory เพราะเคยเห็น binary test เดิมและ HH_jit provenance ยัง unresolved
