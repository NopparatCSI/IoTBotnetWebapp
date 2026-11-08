# ตรวจfeatures/ความครอบคลุมข้อมูลฝึก — รุ่น20

ใช้10kเดิมของfit_07และfit_06 ตรวจ85activefeaturesของbenignFP/TNและTCP/UDP/mirai_scanกลุ่มใหม่ เปรียบเทียบselected/fullpoolของfit3เท่านั้น ไม่ฝึกหรือscoreโมเดลใหม่

```powershell
python project.py -m unittest tests.experiments.feature_coverage_v20.test_methods -v
python project.py -m src.diagnostics.feature_coverage_v20.main prepare
python project.py -m src.diagnostics.feature_coverage_v20.main run
python project.py -m src.diagnostics.feature_coverage_v20.audit
python results/feature_coverage_v20/derive_findings.py
python project.py -m results.feature_coverage_v20.exact_examples
python results/feature_coverage_v20/count_hard_patterns.py
python results/feature_coverage_v20/render.py
python results/feature_coverage_v20/report.py
```

ผลที่ปิดแล้วห้ามรันprepare/runทับ หากทำซ้ำในที่ใหม่ต้องกำหนดปลายทางและตรึงlockใหม่ก่อนอ่านผล เก็บต้นฉบับโค้ดและinputbindingsไว้ในdiagnostic_lock/source_snapshot

ค่าระยะทางเป็นmidrankpercentileที่เรียนจากactualfit3เท่านั้น ข้อมูลสำหรับระยะทางเลือกสูงสุด256แถวต่อgroupแบบdeterministicและรายงานsample/population แถวทั้งหมดใช้ในcoverage/range/featureprofiles กลุ่มน้อยกว่า20ไม่จัดอันดับfeature Profileเป็นassociation ไม่ใช่causality โมเดลอ้างอิงและmaskจริงคงเดิม

ตรวจรับผ่าน2กรณี/1,598,315แถวhash/1,615featureprofiles/7,874nearestdistancesพร้อมprovenance และตรวจ39sourcevectors115คอลัมน์ตรงกันจริง ไม่ใช้targetเป็นreference ไม่แตะoutervalidation/test

กลุ่มเสี่ยง40แถวมี34patternsไม่ซ้ำข้ามสองอุปกรณ์ ประกอบด้วยFNจริง9แถวกับTPที่จะหลุดที่oracle31แถว ไม่อ้างเป็น40actualFNหรือ40เหตุการณ์อิสระ

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/FEATURE_COVERAGE_V20_PROTOCOL_TH.md) · [สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/DIAGNOSTIC_REPORT_TH.md)
