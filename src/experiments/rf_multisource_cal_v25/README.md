# Source-only multisource CAL — รุ่น25

ใช้coverageRF11รุ่น24ที่เก็บไว้ตามSHA ไม่มีtrainer/fit/newmodel เปลี่ยนเฉพาะthresholdบนglobalCALรุ่น23 ไม่เปิดoutervalidation/test

```powershell
python project.py -m unittest tests.experiments.rf_multisource_cal_v25.test_calibration -v
python project.py -m src.experiments.rf_multisource_cal_v25.run prepare
python project.py -m src.experiments.rf_multisource_cal_v25.run run
python project.py -m src.experiments.rf_multisource_cal_v25.audit
```

ผลรุ่นนี้ตรึงแล้ว prepare/runปฏิเสธการเขียนทับ ใช้results/rf_multisource_cal_v25/final_verify.pyแบบread-onlyสำหรับตรวจdeliveryที่ปิดแล้ว

common.pyตรึงparent/model/inputs/params/protocol; calibration.pyคำนวณpooled/device_max/block_maxโดยรับCALเท่านั้นและrejectheld/attack/EVALrole; runตรึง3cohortsก่อนscore/5CALreferencesก่อนcuts/8cutsก่อนre-evaluation; auditpredictซ้ำ5CAL+2EVAL ตรวจthresholds/metrics/bootstrapและSHAเดิม Primaryblock_maxใช้4sources×5blocksต่อheld เกณฑ์recallเทียบcoverage-single-sourceเดิม วิธีรองไม่ใช้เลือกย้อนหลังจากEVAL

Modelเก็บที่results/rf_group_holdout_v24/models/coverage10k/model.joblib SHA9c7a71fc4880b7db9c7fa9b3d30ae80f8c034aba7bea7938b685529acd258ec1 ยังเป็นresearchcandidate การทดลองนี้ไม่มีการเลื่อนรุ่นอ้างอิงหรือactivatecutoffในระบบใช้งาน ค่าcutoffเต็มพร้อมnextafterในcutoffs.json

[สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/EXPERIMENT_REPORT_TH.md) · [protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_MULTISOURCE_CAL_V25_PROTOCOL_TH.md)
