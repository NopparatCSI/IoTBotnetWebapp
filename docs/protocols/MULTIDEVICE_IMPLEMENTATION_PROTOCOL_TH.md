# ข้อกำหนดโปรแกรมและการทดสอบ 5/1/2/1

ML1-multidevice-implementation-v1 — 24 ตุลาคม 2026

ผู้ใช้อนุญาตขั้น 1–2: พัฒนา runner และสร้าง/ตรวจ row manifests จาก audit metadata พร้อมทดสอบด้วยข้อมูลจำลอง ไม่มีคำสั่งฝึกข้อมูลจริงในรอบพัฒนานี้ ไม่มี test inference หรือ full benchmark

ใช้ MULTIDEVICE_CALIBRATION_PLAN_TH.md ที่ล็อกแล้วเป็นแผนหลัก ไม่แก้ไฟล์ source/config/แผนที่ผูกกับผลก่อนหน้า โปรแกรมใหม่อยู่ใน multidevice_v1/, run_multidevice.py และ tests_multidevice_v1/ เพื่อแยกจาก source เดิม

## สิ่งที่โปรแกรมต้องทำ

- Prepare สร้าง row manifests 9 folds × 3 seeds จาก audit ที่ยืนยันแล้วเท่านั้น ห้ามอ่าน features เพื่อสุ่มแถว แบ่ง 5 train / 1 model validation / 2 threshold validation / 1 test และตรวจ full-class coverage
- RF binary/RF11 ใช้ rf_train row identity ชุดเดียวกัน; AE fit/stop สมดุลห้าอุปกรณ์ ใช้ raw-row 80/20 และ gap 1,000 ตามแผนเดิม validation ไม่ถูกสุ่มลดและไม่ refit รวม validation
- ตรึง source/config/runtime/row identities และ snapshot ก่อนเปิดทางให้รัน Pilot ในอนาคต โปรแกรมปฏิเสธการเขียนทับ output และคำสั่ง run-pilot ต้องมี --execute โดยจำกัด fold_01/seed_42 เท่านั้น ไม่มีคำสั่งรัน full queue หรืออ่าน test
- ฝึก 4 RF candidates ต่อแขนและ 2 AE candidates ตามแผนเดิม เลือกบน validation_model แล้วบันทึก weights/scaler/schema/training identity เป็น seal ก่อนอ่าน threshold_primary
- Calibrate C1 จาก primary และตรึงผลของทั้งสอง RF arms ก่อนอ่าน secondary ใช้ AE ตัวเดียวร่วมทุกแขน/ทุกนโยบาย
- C2–C4 ใช้ candidate axes เดียวกันตามแผน C1 ใช้ primary เท่านั้น; E1/E2 benign-only exact cutoff, E3 OR joint constraint, E4 AND ที่คู่ E3, E5 AND ที่เลือกแยก นับ comparator >= จริงและ integer FP ทุกกลุ่ม
- การจัดอันดับค่าเฉลี่ย Recall ใช้ความละเอียด 12 ตำแหน่งทศนิยมเพื่อไม่ให้ floating-point summation noise เลือกผู้ชนะของ tie แต่เก็บ metrics ไม่ปัดเพื่อรายงานและตรวจซ้ำ
- Blocked sensitivity ใช้ valid-row rank ภายในแต่ละ source file กันหนึ่งในห้า blocks และ gap 1,000 ต่อด้านออกจาก calibration ทั้ง benign และ attack ห้ามนำ held/gap scores เข้า axes/objective; ประเมิน held rows ครบ ตรวจขั้นต่ำ benign 1,000 ต่อ calibration group
- เก็บ full calibration กับ held-block metrics แยกจากผลอิสระ ชื่อ argmax/gated และ behavior groups แยกจาก detection; รายงาน FP/FN รายอุปกรณ์/รายคลาสและ overlap float64/float32 โดยไม่ลบแถว
- ตรวจ roundtrip ของ RF binary/RF11/AE/scaler, model seals และ shared row/AE identity พร้อมประเมิน Pilot gate ที่ประกาศเดิม; ไม่ตีความ never-alert ว่าผ่านประโยชน์

## การทดสอบและขอบเขต

ทดสอบด้วยข้อมูลจำลองเก้าอุปกรณ์/115 features/11 classes รวมทั้ง pipeline จริงของ runner ตั้งแต่ prepare → fit → freeze → calibrate → blocked evaluation → reload โดยลด trees/epochs/caps/gap เฉพาะ config synthetic ในโฟลเดอร์ทดสอบชั่วคราว ห้ามใช้ config synthetic กับ dataset จริง

ตรวจผล vectorized joint search เทียบ brute-force บนคะแนนจำลอง, class order, ties/inf, equal-device objective, C1 isolation, gap/held completeness, seal tamper, test guard และ deterministic paired sampling รันเฉพาะ synthetic execution ในรอบนี้

บันทึก raw dataset 25 ไฟล์และ artifacts ก่อนหน้าไม่เปลี่ยน เมื่อทดสอบผ่านจึงสร้าง preparation จริงและล็อก source รุ่นนี้ สถานะพร้อมรัน Pilot ไม่ใช่ผล Pilot หรือการอนุญาตให้รันในรอบนี้ การสั่ง Pilot ภายหลังไม่อนุญาต full benchmark/test โดยอัตโนมัติ

ข้อจำกัด provenance HH_jit และการเคยเห็น binary test results ต้องคงอยู่ในทุก manifest/report ห้ามอ้างว่าข้อมูลชุดเดิมกลับเป็น unseen test
