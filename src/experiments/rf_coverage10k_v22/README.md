# เตรียมเลือกแถว10k — รุ่น22 (ไม่มีการฝึกใหม่)

ยืนยันconfigurationเดิม: currentreference2kรุ่น10,developmentcontrol10kรุ่น16เดิม maskMI_dir/H30คอลัมน์/active85/HH_jit_L0.01_meanใช้งาน/ไม่มีextraweights ตรวจ20โมเดลเดิมSHA/mask/params/rootmassแล้ว ตัวชี้และโมเดลเดิมคงbytesเดิม

```powershell
python project.py -m unittest tests.experiments.rf_coverage10k_v22.test_sampling -v
python project.py -m src.experiments.rf_coverage10k_v22.main prepare
python project.py -m src.experiments.rf_coverage10k_v22.main run
python project.py -m src.experiments.rf_coverage10k_v22.audit
python results/rf_coverage10k_v22/report.py
python results/rf_coverage10k_v22/render.py
python project.py -m src.experiments.rf_coverage10k_v22.main readiness
```

`run`ในpackageนี้สร้างรายการแถว/references/cohortsเท่านั้น ไม่มีtrainerและไม่เรียกmodel.fitหรือpredict คำสั่งreadinessแสดงsupportและคืนexit2ถ้าข้อมูลใหม่ไม่พอ เป็นการปฏิเสธความพร้อมตามแผน ไม่ใช่ข้อผิดพลาดของsampler ห้ามรันprepare/runทับผลที่ปิดงานแล้ว

Samplerเลือกจากhash85ของsourcefileในfit3เท่านั้น รักษาตัวแทนpatternเดิม เพิ่มหนึ่งตัวแทนต่อmissingpatternโดยแทนdonorsที่ซ้ำ จำนวนmin(10000,validrows)เท่าเดิม คงslotของแถวไม่ถูกแทน Seed[44,file_id,22] ไม่รับheldfeatures/labels/scores/FP/FN/metrics คงbenignและคลาสอื่นไว้เหมือนเดิม

ผ่าน11unit tests ตรวจ10samples/78targetfile choices/270file groups/20cohortsและfulltargethashes13ไฟล์ แทน1,407source rowsใน13ไฟล์ (8,442replacementsเมื่อsourceถูกใช้ซ้ำใน10fitsets)

ผลpreflight: genuine-common85 TCP308→2แถว,UDP346→1 จึงมีheldsupport>=20เป็น0ทั้งสองคลาส ไม่ผ่านเกณฑ์เดิมอย่างน้อย2held ต้องเตรียมแผนประเมินรูปแบบใหม่ที่เพียงพอหรือข้อมูลใหม่ก่อนfitเพื่ออ้างgeneralization `fit_authorized=false`; ไม่มีโมเดล/คะแนนคุณภาพใหม่

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_COVERAGE10K_V22_PROTOCOL_TH.md) · [สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/SUMMARY_SIMPLE_TH.md) · [ข้อเสนอประเมินถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/EVALUATION_NEXT_STEP_TH.md)
