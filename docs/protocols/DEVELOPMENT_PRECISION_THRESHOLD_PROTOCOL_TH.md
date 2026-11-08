# ตรวจความละเอียดตัวเลขและการถ่ายโอนเกณฑ์ — development v1

วันที่ 24 ตุลาคม 2026 ผู้ใช้อนุญาตให้ทำขั้น 1–2 หลัง paired multiclass Pilot

## ขอบเขตและข้อจำกัด

เป็น exploratory diagnosis หลังเห็น validation และ binary benchmark เดิมแล้ว ไม่ใช่การทดสอบอิสระใหม่ ใช้เฉพาะ 6 train devices, Philips (validation_model) และ Ecobee (validation_threshold) ตาม multiclass/fold_01/seed_42 เดิม ห้ามเปิด Danmini/test features หรือ predictions รอบนี้ ไม่เริ่ม multiclass benchmark 27 งาน ไม่เชื่อมเว็บ ไม่แก้ raw dataset/labels ไม่ลบแถว และไม่เขียนทับโมเดล/threshold/source ที่ล็อกเดิม

## 1. Features และความละเอียด

- ตรวจความหมาย HH_jit จาก UCI/บทความต้นฉบับและโค้ดสาธารณะของผู้เขียน โดยแยกหลักฐานจากข้อสันนิษฐาน ไม่อ้างว่าโค้ด Kitsune รุ่นปัจจุบันเป็น extractor รุ่นที่ผลิต CSV นี้ หากไม่มี provenance ยืนยัน
- อ่านตัวเลข float64 ตรงจาก CSV ที่ผ่าน audit ผูกด้วย SHA-256 ตรวจ row identities กับ Pilot cache และตรวจว่าการ cast float32 ตรง input เดิมทุกแถว อ่าน train เฉพาะ RF rows ที่เลือกเดิม ส่วน validation ใช้ valid rows เดิมทั้งหมด
- ตรวจขนาด/ค่าคงที่/weight และความสัมพันธ์กับ class/file ของ HH_jit พร้อมเปรียบเทียบ fingerprint ก่อนและหลังแปลง
- Sensitivity สองแบบที่กำหนดก่อนรัน: (A) StandardScaler fit บน RF train float64 เท่านั้น แล้ว transform ก่อน cast float32; (B) ตั้ง HH_jit ทั้ง 15 คอลัมน์เป็นศูนย์ใน input สำเนาของ train/validation เพื่อวัดการพึ่งกลุ่มนี้ คงความกว้าง 115 และไม่แก้ไฟล์ต้นฉบับ
- ฝึก RF 11 คลาสอย่างละหนึ่งตัวด้วย hyperparameters ที่เลือกแล้วจาก Pilot: 300 trees, depth 20, leaf 1, sqrt, balanced_subsample, seed 42 ไม่ค้น hyperparameters เพิ่ม ไม่เลือกผู้ชนะ/นำมาใช้จริงจากผลสอง validation นี้ AE คง frozen และไม่ฝึกใหม่
- รายงาน raw argmax accuracy/Macro-F1/confusion, detection ที่ calibrate ตาม grid เดิมบน Ecobee และถ่ายไป Philips พร้อมข้อจำกัดว่าการ scale อาจเปลี่ยนความละเอียดและ tolerance ของ tree จึงไม่ใช่การพิสูจน์ causal effect ของ float32 เพียงอย่างเดียว

## 2. เกณฑ์แจ้งเตือน

- ใช้ frozen binary RF, RF11 และ AE scores เดิม ตรวจ selected cutoff, comparator >=, การปัด grid 0.01 และ ties เทียบ exact empirical benign-only cutoff ที่รักษางบ 0.1/0.5/1%
- ทดสอบถ่ายโอน cutoff สองทิศทางระหว่าง Philips/Ecobee โดยไม่แก้ thresholds เดิม รายงาน Recall/FPR และจำนวนจริง
- วิเคราะห์การเตือนผิดรายช่วงลำดับแถว 10 ช่วงของ benign CSV และ quantiles ของ scores/features ไม่เรียกช่วงเหล่านี้ว่าเวลาหรือเหตุการณ์อิสระ
- ตรวจความเสถียรเพิ่มเติมด้วย 5 contiguous blocks ต่อ source file: กัน block เดียวกันของทั้งสองอุปกรณ์ออก calibrate จาก benign อีก 4 blocks แล้วประเมิน block ที่กันออก ทั้งแบบ pooled benign และ stricter max ของ cutoff รายอุปกรณ์ รายงานผลทุก block ไม่เลือก split ที่คะแนนดีที่สุด ไม่มี gap จึงยังมี dependence และเป็น conditional development check บนโมเดลที่เคยเลือกจาก Philips แล้ว
- เกณฑ์ exact เลือก cutoff ต่ำสุดที่นับ FP ได้ไม่เกิน floor(budget*n) ด้วย >= ไม่แยก tie ระหว่างค่าคะแนนเดียวกัน ไม่ใช้ attack labels เลือก cutoff ใน sensitivity นี้

## การตรวจรับ

เก็บ protocol/config/script hashes ก่อนรัน แยก output ใหม่ ทดสอบ tie/boundary/test guard/fit role และการกัน block ตรวจ models โหลดกลับได้ รายงานเทียบ baseline ซ้ำอย่างอิสระ ตรวจไฟล์ต้นทาง 25 ไฟล์และโมเดลเดิมไม่เปลี่ยน สรุปภาษาไทยทั้งแบบละเอียดและเข้าใจง่าย ผลนี้ใช้ตัดสินว่าจะเตรียม protocol ทดลองรอบใหม่อย่างไร ไม่รับรอง FPR บนอุปกรณ์ที่ยังไม่เคยเห็น
