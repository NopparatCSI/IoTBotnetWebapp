# Signed margin trial รุ่น29

คงcoverageRF11เดิม คำนวณsigned=A−(1−S)จากcachedfloat64 ไม่fit/predict/แก้data/currentreference สูตรprimaryเดียว ไม่มีmax0/epsilon ตั้ง4cutsจาก4sourceCAL/20blocks1%integer รองรับthresholdลบ

```powershell
python project.py -m unittest tests.experiments.rf_signed_margin_v29.test_scoring -v
python project.py -m src.experiments.rf_signed_margin_v29.run prepare
python project.py -m src.experiments.rf_signed_margin_v29.run run
python project.py -m src.experiments.rf_signed_margin_v29.audit
python results/rf_signed_margin_v29/final_verify.py
```

ผลเสร็จแล้วprepare/runปฏิเสธเขียนทับ ใช้final_verifyสำหรับdeliveryread-only check scoring.pyรับsignedscore[-1,1]คุมCALintegerbudgetและtieด้วยnextafter;run.pyตรึง7bundlesและ4cutsก่อนmetrics/audit bootstrap2000; audit.pyตรวจสูตรอิสระ/orderstat/metadata/globalroles/confusion/classcounts/parentcontrol/bootstrap

Case04scoreเท่ากับbindingCALorderstatจึงexcludeด้วยnextafterตามprotocol ปัดทศนิยมจะดูเท่ากันแต่ลดcutกลับลงหนึ่งULPทำsourceFP42>budget41 ไม่เปลี่ยนepsilonเพื่อช่วยheldrow

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_SIGNED_MARGIN_V29_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/SUMMARY_SIMPLE_TH.md) · [ข้อเสนอถัดไปยังไม่ฝึก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/NEXT_STEP_TH.md)
