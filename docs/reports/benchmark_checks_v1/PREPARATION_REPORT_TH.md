> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_checks_v1/PREPARATION_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# สรุปการเตรียม Benchmark — ข้อ 1–2

วันที่ 23 ตุลาคม 2026 (Asia/Bangkok)

**ทำข้อ 1–2 เสร็จแล้ว: ล็อกแผนและพัฒนา/ตรวจโปรแกรมด้วยข้อมูลจำลอง ยังไม่รัน Benchmark จริง ไม่เปิดผล test ของ dataset และไม่แก้ dataset หรือสถาปัตยกรรมเดิม**

## สิ่งที่ได้

| รายการ | ผล |
| --- | --- |
| แผนที่ล็อก | BENCHMARK_PROTOCOL_TH.md / ML1-PlanE-benchmark-v1 |
| คิวหลัก RF binary + AE | 9 folds × seeds 42,43,44 = 27 งาน |
| คิวสำรองสำหรับ binary baseline บน multiclass splits | 27 งาน เตรียมไว้แยก ไม่ถูกเรียกโดยคำสั่งรันหลัก |
| ไฟล์ที่ผูก checksum ใน lock | 277 ไฟล์ รวม source/config/docs/audit/schema/splits/row identities และสำเนา source |
| ตรวจ lock ซ้ำด้วย process ใหม่ | ผ่าน |
| Automated tests | 28 ผ่าน, 0 failures, 0 errors, 0 skipped |
| ตรวจ dataset ต้นทางหลังเตรียม | SHA-256 ตรงเดิม 25/25 ไฟล์ |
| experiment_plan.json เทียบ snapshot ก่อน Pilot | ตรงเดิม |
| โมเดลและ artifacts ของ Pilot | checksum ตรงเดิมทั้งหมด |
| Benchmark จริงที่รันในรอบนี้ | 0 งาน ไม่มีโฟลเดอร์ results/benchmark_binary_v1 |

## ข้อ 1: ล็อกแผน

คง dataset, 115 features, การแบ่งอุปกรณ์หลัก, การสุ่มแถว, RF 4 candidates และ AE 2 architectures จากแผนเดิม เลือก candidate ใหม่ตาม validation ของแต่ละ fold/seed ไม่ยึดโมเดลที่ชนะ Pilot เป็นคำตอบทุกอุปกรณ์ ไม่ปรับแผนเพื่อให้ OR ชนะ RF

ตรึงเกณฑ์เลือกโมเดล/threshold/tie-break และงบ FPR 0.1%,0.5%,1% ไว้ก่อนเปิด test กำหนดให้ทดสอบ E1–E5 บนทุก valid row เดียวกัน รายงาน overlap ทั้ง float64 และ float32 เทียบแถว train/validation ที่ใช้จริง พร้อมผล matching/nonmatching ภายใต้โมเดลและ threshold เดิม ไม่ลบแถวเพื่อทำให้คะแนนดีขึ้น

ตรวจ metadata และ row arrays ทั้ง 54 fold/seed manifests แล้ว: บทบาทอุปกรณ์ไม่ทับกัน, หมุน test ครบ 9 อุปกรณ์, entries ตรง audit, evaluation ใช้ทุก valid row, แถวสุ่มเรียงและไม่ซ้ำในแต่ละ use, ไม่เกินขอบเขตไฟล์, AE fit/stop/gap ถูกช่วงและสมดุลรายอุปกรณ์

ชุดหลักมีช่อง class coverage ที่ไม่มีข้อมูลใน validation 20 ช่อง (นับ fold × role × class; ไม่ใช่ 20 แถวข้อมูลเสีย) เป็นข้อจำกัด Mirai ที่ประกาศไว้ คง split หลักเดิม ส่วนชุด multiclass สำรองไม่มีคลาสขาดใน validation ทั้งสองของทุก fold ยังต้องพัฒนา config/objective และ RF 11-class แยกก่อนเริ่มการเปรียบเทียบนั้น การเตรียม split นี้ไม่เท่ากับฝึกโมเดล 11-class แล้ว

## ข้อ 2: โปรแกรมและผลตรวจ

- `run_experiment.py` มี prepare, verify, run และ summarize; การรันจริงต้องระบุ `run --execute` ชัดเจน คำสั่งนั้นไม่ได้ถูกเรียกในรอบนี้
- เลือกโมเดลจาก validation_model แล้วตรึง weights/scaler/schema ก่อน calibration จาก validation_threshold หลัง calibration สร้าง pre-test seal ผูก models, thresholds, policy และ fold/seed/row identities ก่อนอนุญาตอ่าน test
- รันงานจริงแต่ละ fold/seed ใน process แยก มี completion marker และตรวจ checksum ก่อนข้ามงานเดิม หากงานล้มเหลวใช้ attempt ใหม่ ไม่เขียนทับหรือเลือก retry ที่คะแนนดีที่สุด สรุปหลักเมื่อครบ 27 งานเท่านั้น
- ส่งออกคะแนน/คำตัดสิน/เลขแถวเป็น partitioned NPZ แบบ lossless พร้อม inventory แทน Parquet ตามที่บันทึกไว้ใน protocol ใช้ dependencies เดิม ไม่กระทบ input หรือสถาปัตยกรรม
- ตัวรายงานครอบคลุม E1–E5 ทุกงบ, per-class, alert groups, AE rescue/extra FP, overlap/subgroups สอง precision, support/N/A, latency/ทรัพยากร และสรุป seed ก่อนเฉลี่ยอุปกรณ์ พร้อม micro counts และ worst-device metrics

การทดสอบใหม่ใช้ข้อมูลจำลอง 9 อุปกรณ์ × 11 คลาสเท่านั้น ทดสอบฝึก/เลือก/ปรับเกณฑ์/โหลดโมเดลกลับ/เปิด synthetic test/ส่งออกผลครบ pipeline รวมเปลี่ยนค่าของ synthetic test ทุกไฟล์เป็นค่าสุดขั้วแล้วฝึกซ้ำ: weights AE, คะแนน RF/AE, scaler และ thresholds ยังคงเดิม ตรวจด้วยว่าปฏิเสธ test ก่อนเปิดไฟล์เมื่อยังไม่มี seal และปฏิเสธการแก้ artifact/config/row identities/runtime หรือผลที่ใช้ resume

ตรวจ confusion counts ของกลุ่ม nonmatching ซ้ำจาก predictions ที่ส่งออก และตรวจว่าค่า FPR เป็น N/A เมื่อกลุ่มไม่มี benign ไม่ใช้ 0 แทน

## การรักษาข้อมูลและข้อจำกัด

การเตรียมแผนใช้ audit/metadata/row identities ที่มีอยู่ ไม่โหลด CSV features ของ dataset เพื่อฝึกหรือประเมิน test การตรวจความครบถ้วนท้ายงานอ่าน bytes ของต้นทางเพื่อ SHA-256 เท่านั้น ไม่แปลงเป็น features หรือคำนวณคำทำนาย ไม่มีการลบแถวซ้ำ แก้ค่า ย้ายไฟล์ dataset หรือเขียนทับผล Pilot

ยังไม่ยืนยันว่า recording ของแต่ละอุปกรณ์เป็นอิสระกัน ค่าตรงกันอาจเกิดจากรูปแบบที่เหมือนกันหรือแหล่งบันทึกที่เกี่ยวข้องกัน จึงไม่ถือ feature equality เป็นหลักฐานสรุป leakage และไม่ถือผลกลุ่ม nonmatching เป็นหลักฐาน recording independence

ยังไม่รัน 27 งานจริง ไม่ฝึก RF 11-class ไม่เชื่อมเว็บ และไม่รับรอง production โปรแกรมผ่านการตรวจด้วยข้อมูลจำลองและ manifest จริง แต่ประสิทธิภาพ/เวลา/พื้นที่ของ Benchmark เต็มต้องวัดเมื่อรันจริง ขั้นถัดไปคือ Benchmark ข้อ 3 ตามแผนที่ล็อก หลังผู้ใช้สั่งเริ่มขั้นนั้น

## หลักฐาน

- [ผลตรวจรวม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_checks_v1/preparation_verification.json)
- [ผล tests 28 รายการ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_checks_v1/unit_test_summary.json) และ [บันทึก tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_checks_v1/unit_tests.log)
- [checksum dataset และ Pilot หลังเตรียม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_checks_v1/source_integrity_after_preparation.json)
- [protocol lock](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_preparation_v1/protocol_lock.json)
- [คิวหลัก 27 งาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_preparation_v1/jobs.json)
- [คิวเปรียบเทียบสำรอง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_preparation_v1/reserved_comparison_jobs.json)
- [class coverage](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_preparation_v1/class_coverage.csv)
