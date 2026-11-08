> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1/ANALYSIS_SPEC_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ขอบเขตวิเคราะห์หลังครบ 27 งาน

เริ่มวิเคราะห์จริงหลัง queue complete 27/27 ใน development-only เท่านั้น ไม่ประเมิน outer test ไม่ fit/refit และไม่เปลี่ยน cutoff หรือเลือกผู้ชนะจากผลรอบนี้โดยอัตโนมัติ รุ่นทดลองใหม่ต้องเตรียมแยก

1. ตรวจทุก archive และ identity/scope, completion/verification และ data-access logs ห้ามมี test ทุกงาน อ่าน selected candidate, AE fit/stop history, C1–C4 metrics และ score bundles ที่บันทึกไว้
2. รายงาน C4/E1/1% เป็นหลัก แยก model-validation (เคยเลือกโมเดล), held blocks (calibrate จากช่วงอื่น พร้อม gap) และ calibration reuse (ใช้ตรวจข้อกำหนด ไม่อ้าง generalization) คงเปรียบเทียบ C1 เพื่อดู tradeoff และ E2/E3 เพื่อวัดประโยชน์สุทธิของ AE
3. ทวน FP/FN จาก scores กับ cutoff ของแต่ละ held block/role เทียบ persisted metrics จำนวนแถวแต่ละครั้งเป็น evaluation instances อุปกรณ์/แถวเดิมอาจซ้ำหลาย seed/fold จึงไม่อ้างเป็นตัวอย่างอิสระใหม่
4. เก็บตัวอย่าง FP 20, FN สูงสุด 10 ต่อคลาสโจมตี, TN 100 และ TP สูงสุด 10 ต่อคลาส ต่อ arm/role/job โดยสุ่มกำหนดซ้ำได้จาก job/arm/role/class เฉพาะ C4/E1/1% เก็บ source_file/raw row/CSV line, score, cutoff และ AE error ไม่ลบหรือแก้แถวต้นฉบับ
5. เพื่อเปรียบเทียบ train/validation แบบวินิจฉัย: สุ่มเฉพาะแถวที่ถูกใช้ฝึกจริง ไม่เกิน 100 ต่อ RF train file/class และ 100 ต่อ AE fit/stop file/device ใช้โมเดล/scaler ที่ frozen แล้วคำนวณคะแนนเท่านั้น ไม่มี fit เพิ่ม รายงานว่า sampled train ไม่ใช่ผลเต็ม และใช้ผล validation เต็มเป็นหลัก
6. อ่าน features เฉพาะ row IDs ใน sample manifest ที่พิสูจน์ role เป็น train/validation ของ job นั้นก่อนเปิดไฟล์ ตรวจ schema และ raw-byte SHA/count ตาม inventory อ่านไฟล์ได้ใช้เฉพาะแถวอนุญาต อุปกรณ์หนึ่งอาจเป็น test ในอีก fold แต่ไม่ใช้บทบาท test ของ fold นั้นในการวิเคราะห์
7. เปรียบเทียบลักษณะตัวอย่างผิดกับ TN และ benign train ผ่านตัวแปลง frozen เดิม รายงาน median/quantile และ feature importance แบบ descriptive ไม่อ้างสาเหตุเชิง causal ไม่ตัด HH_jit/แถวซ้ำและไม่สร้าง recording independence จาก fingerprint
8. รายงานค่าเฉลี่ยรายอุปกรณ์/seed/fold, worst blocks, class misses, raw/gated class confusion, AE rescue vs extra FP พร้อมกราฟ AE history และ score distributions จัดลำดับการทดลองถัดไปจากหลักฐาน โดยยังไม่ดำเนินการปรับโมเดล
