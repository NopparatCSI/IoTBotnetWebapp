# RF11 learning curve — ข้อ2 รุ่น16

ทดลองเพิ่มattack capต่อsource fileแบบnestedจาก2,000เดิมเป็น5,000และ10,000 โดยคงแถวปกติและสูตรโมเดลรุ่น10 ใช้10fitsets/20ทิศทางต่อขนาดภายในouter-train5อุปกรณ์ Reuse10โมเดลเดิม ฝึกใหม่20โมเดล ไม่แก้CSV/labels/AEหรือreferenceเดิม

เรียกจากrootของML1byPlanEในenvironment nongpla:

```powershell
python project.py -m unittest tests.experiments.rf_learning_curve_v16.test_protocol -v
python project.py -m src.experiments.rf_learning_curve_v16.preflight
python project.py -m src.experiments.rf_learning_curve_v16.run prepare
python project.py -m src.experiments.rf_learning_curve_v16.run run
python project.py -m src.experiments.rf_learning_curve_v16.report
python project.py -m src.experiments.rf_learning_curve_v16.render
python project.py -m src.experiments.rf_learning_curve_v16.audit audit
```

prepareสร้างexperiment lockครั้งเดียว ส่วนrunกลับมาทำต่อได้เฉพาะunitที่ปิดsealแล้ว ไม่เขียนทับunitที่ค้าง โปรแกรมตรึงsamples30ชุดและcohorts20ชุดก่อนfitแรก Workerย่อยถูกเรียกภายใต้runtime compatibility viewของproject.py อย่าเรียกworkerนอกตัวเรียกนี้

หลังตรวจภาพและบันทึกvisual_review.jsonแล้วจึงเรียก `python project.py -m src.experiments.rf_learning_curve_v16.audit finalize` ไม่รันprepare/runซ้ำเมื่อมีREPORT_MANIFEST.jsonแล้ว

[กติกาที่ตรึง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_LEARNING_CURVE_V16_PROTOCOL_TH.md) · [ผลและหลักฐาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16)

เวลาฝึก2kเป็นhistoricalรุ่น10และRAMfit2kเป็นN/Aเพราะไม่fitใหม่ ส่วนscoreทุกขนาดวัดใหม่ในworkerแยกเหมือนกัน Peak RAMเป็นworking setรวมimports/input/model ไม่ใช่เฉพาะหน่วยความจำRF การผ่านtests/auditไม่เท่ากับผ่านเกณฑ์คุณภาพโมเดล

## คำที่ใช้ในรอบนี้

| คำ | ความหมาย |
|---|---|
| Learning curve | เทียบคุณภาพและต้นทุนเมื่อเพิ่มจำนวนตัวอย่างฝึก คนละกราฟกับlossตามepochของAE |
| Cap | เพดานแถวต่อsource fileโจมตี ไม่ใช่จำนวนแถวรวมทั้งโมเดล |
| Nested samples | ชุด5kเก็บ2kเดิมครบ และชุด10kเก็บ5kครบ จึงไม่มีการสุ่มชุดเล็กทิ้งแล้วเริ่มใหม่ |
| Fixed cohort | แถวเปรียบเทียบชุดเดิม แม้บางแถวอาจตรงtrainที่เพิ่มขึ้นแล้ว |
| Joint effective cohort | แถวที่ยังไม่ตรงtrainของทุกขนาดหลังmaskคอลัมน์ที่RFไม่อ่าน ใช้แถวชุดเดียวกันเปรียบเทียบทุกขนาด |
| Support | จำนวนแถวที่รองรับตัวเลขนั้น ต้องดูร่วมกับจำนวนอุปกรณ์ ข้อมูลน้อยอาจให้เปอร์เซ็นต์สูงแต่ไม่เสถียร |
| Median | ค่ากึ่งกลางของการวัด ไม่ใช่การเลือกโมเดลที่เร็วที่สุดหรือคะแนนดีที่สุด |
| Peak RSS / working set | หน่วยความจำจริงสูงสุดของworkerทั้งกระบวนการตามนิยามที่รายงาน ไม่ใช่เฉพาะตัวโมเดลหรือGPU |
| Historical / N/A | ค่าวัดจากงานเดิม / ไม่มีข้อมูลวัด ไม่ใช้N/Aแทนศูนย์ |
