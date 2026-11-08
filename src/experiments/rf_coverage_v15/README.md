# RF11 training-row coverage trial — รุ่น15

เปลี่ยนเฉพาะวิธีเลือกแถว Gafgyt TCP/UDP ภายในอุปกรณ์ที่ใช้ฝึก คง 2,000 แถวต่อไฟล์และค่าตั้งโมเดลรุ่น10 เปรียบเทียบด้วยแถวอ้างอิงเดิม พร้อมแยกกลุ่มที่ยังไม่ตรงข้อมูลฝึกทั้งสองรุ่นจริงหลัง mask

เรียกจาก root ของ ML1byPlanE โดยใช้ environment nongpla:

```powershell
python project.py -m unittest tests.experiments.rf_coverage_v15.test_sampling -v
python project.py -m src.experiments.rf_coverage_v15.preflight
python project.py -m src.experiments.rf_coverage_v15.run prepare
python project.py -m src.experiments.rf_coverage_v15.run run
python project.py -m src.experiments.rf_coverage_v15.report
python project.py -m src.experiments.rf_coverage_v15.audit audit
python project.py -m src.experiments.rf_coverage_v15.render
```

prepare/run ใช้ output รุ่นนี้เพียงครั้งเดียว โปรแกรมรักษา artifact เดิมและหยุดหากพบผลที่ยังไม่สมบูรณ์ ไม่เขียนทับโมเดลอ้างอิง หลังตรวจกราฟจริงและบันทึก visual_review.json จึงเรียก `python project.py -m src.experiments.rf_coverage_v15.audit finalize` เพื่อปิด manifest

- [กติกาที่ตรึง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_COVERAGE_V15_PROTOCOL_TH.md)
- [ผลรุ่น15](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage_v15)

แต่ละ fitset ใช้ fit3/cal1/held1 ภายใน outer-train5 อุปกรณ์เท่านั้น ไม่อ่าน outer validation/test และไม่เปลี่ยน CSV ต้นฉบับ การผ่านตรวจโปรแกรมหรือ audit ไม่ได้หมายความว่าโมเดลผ่านเกณฑ์คุณภาพ

## การตรวจรับหลังรันจริง

auditต้นฉบับที่ตรึงไว้พบlocal variableชื่อkeyชนชื่อฟังก์ชันก่อนเริ่มตรวจ จึงเก็บต้นฉบับตามเดิมและตรวจผ่านสำเนาที่เปลี่ยนเฉพาะชื่อlocal variable ดู [บันทึกการซ่อม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage_v15/audit_repair_r1.json) คำสั่งตรวจ/ปิดงานที่ใช้จริงคือ:

```powershell
python project.py -m results.rf_coverage_v15.run_audit_repair audit
python project.py -m results.rf_coverage_v15.run_audit_repair finalize
```

สำหรับกราฟใช้render_repair_r1.pyเพื่อเลื่อนlegendที่บังค่าตัวเลข โดยเก็บรูปเดิมและsourceเดิมไว้ ไม่ต้องรันprepare/runอีกเมื่อผลชุดนี้ปิดmanifestแล้ว
