# ตรวจคะแนนและจุดตัด — รุ่น19

วินิจฉัยจาก12ชุดคะแนนเดิมของ2คู่ Danmini→Samsung/ SimpleHome เทียบ2k,10k,10k benign×2 ไม่มีfit/inferenceใหม่ คงcurrent reference2kรุ่น10

```powershell
python project.py -m unittest tests.experiments.score_threshold_v19.test_methods -v
python project.py -m src.diagnostics.score_threshold_v19.main prepare
python project.py -m src.diagnostics.score_threshold_v19.main analyze
python project.py -m src.diagnostics.score_threshold_v19.main audit
python results/score_threshold_v19/report.py
python results/score_threshold_v19/render_v19_1.py
```

ห้ามรันprepare/analyzeทับผลที่เสร็จแล้ว การทำซ้ำในที่ใหม่ต้องแก้ปลายทางและตรึงprotocol/lockใหม่ก่อนดำเนินการ

รายงานtarget gate oracleและfloor/ceilingเป็นขีดจำกัดเชิงวินิจฉัยที่ใช้heldbenign/labelsชุดเดียวกับที่วัด ไม่ใช่ผลทดสอบอิสระ ไม่ให้นำไปเป็นcutoffใช้งาน การไม่มีช่วงเป็นข้อพิสูจน์บนcomponent count constraintsที่ระบุ; การมีช่วงไม่รับรองglobalmacro/type/coverageและเกณฑ์รวม

ตรวจรับdirectcounts990รายการ, AUC225รายการด้วยทั้งscipyและsklearn, KS6, boundary/feasibility996 และtransition/examples584รายการ ข้อสรุป10kทั้งสองคู่ยังไม่มีจุดตัดเดียวที่คุมFPRตามเกณฑ์และรักษาการตรวจจับรายกลุ่มตามเงื่อนไขที่วัดได้

กราฟครั้งแรกมีtitle/legendซ้อนกัน แก้เฉพาะpresentationเป็นrender_v19_1.pyพร้อมเก็บไฟล์เดิมในpresentation_beforeและdiff/SHA ไม่แก้analysisที่ตรึงแล้ว

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/SCORE_THRESHOLD_V19_PROTOCOL_TH.md) · [สรุปมือใหม่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/DIAGNOSTIC_REPORT_TH.md)
