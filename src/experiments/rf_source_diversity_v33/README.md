# RF11 source diversity รุ่น33 — ตรวจความพร้อมเท่านั้น

ตรวจงบ class/source และเลือกแถว source4 จาก V23 FIT เท่านั้น โดยรักษา canonical target slots รุ่น30ทุกตำแหน่ง เทียบ source2 เดิมแบบไม่ฝึก ไม่ทำนาย ไม่ตั้งจุดตัดใหม่ ตรวจ45CSV/cache/selected feature fingerprints และกัน FIT/CAL/EVAL groups ครบ3folds มี source2/source4 metadata6ชุด ไม่สำเนา feature matrix ลง dataset

```powershell
python project.py -m unittest tests.experiments.rf_source_diversity_v33.test_methods -v
python project.py -m src.experiments.rf_source_diversity_v33.prepare prepare
python project.py -m src.experiments.rf_source_diversity_v33.audit
```

prepareปฏิเสธเขียนทับ output เดิม Auditตรวจซ้ำได้ เมื่อผลผ่านจึงพร้อมเริ่มพัฒนาโปรแกรมฝึกในขั้น2 ต้องสร้าง experiment lock สำหรับ fit แยกต่างหาก ไม่เปลี่ยน preparation_lock ที่ fit_authorized=false ให้เป็นงานฝึกย้อนหลัง

[ข้อกำหนด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_SOURCE_DIVERSITY_V33_READINESS_TH.md) · [ผลตรวจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v33/SUMMARY_SIMPLE_TH.md)
