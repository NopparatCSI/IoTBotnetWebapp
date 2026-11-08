# Class-confidence score experiment รุ่น27

ใช้coverageRF11รุ่น24เดิม ไม่fit/predictหรือเปลี่ยนข้อมูล/weights/mask/AE/reference คำนวณscoresจากcachedoutputsและตั้งthresholdใหม่จาก4sourceCALเท่านั้น

```powershell
python project.py -m unittest tests.experiments.rf_class_confidence_v27.test_scoring -v
python project.py -m src.experiments.rf_class_confidence_v27.run prepare
python project.py -m src.experiments.rf_class_confidence_v27.run run
python project.py -m src.experiments.rf_class_confidence_v27.audit
python results/rf_class_confidence_v27/final_verify.py
```

ผลรุ่นนี้ตรึงแล้วprepare/runปฏิเสธการเขียนทับ ใช้final_verifyสำหรับread-onlydeliverycheck scoring.pyกำหนด4สูตรก่อนEVALและtransitions; common.pyตรึงparent/source/cache/protocol; run.pyสร้าง7derivedbundlesแล้ว8cutsก่อนmetrics; audit.pyตรวจสูตรอิสระ/metadata/roles/CALconstraints/controlV25/metrics/bootstrap

Scoreattack_sum=S,primarymax_attack=A,margin=max(A−(1−S),0),confidence=A×(Pattack1−Pattack2) ทุกscoreคุมnormalCAL1%integerใน20blocksไม่รวมheld ไม่ใช่scoreทุกตัวเป็นcalibratedprobability Classcandidate/closedargmaxคงเดิม Secondarymethodsไม่ถูกเลือกย้อนหลังจากEVAL ไม่มีauto-promote

Margincut=5e−324ในtrialนี้ บางcachedPbenignที่reconstructจาก1−Sต่างจากoriginalP0หนึ่งULP มี2benignrowsเกิดtinypositive margin;บันทึกไว้ไม่ปรับสูตร/cutภายหลัง การทดลองเสถียรตัวเลขเป็นงานแยกก่อนproduction และcandidateนี้ยังfailRecall

[ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/SUMMARY_SIMPLE_TH.md) · [protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_CLASS_CONFIDENCE_V27_PROTOCOL_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/EXPERIMENT_REPORT_TH.md)
