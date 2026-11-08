# RF11 FIT-only benign geometric coverage รุ่น37

คงattacksource2ทุกslotและbenignquota5198/source1299–1300 เลือกbenignFITด้วยsource-onlyempiricalmidrank85+center/farthest-firstหนึ่งแถวต่อgroup Rankingไม่เห็นCAL/EVAL/คะแนนโมเดล Percentileใช้เฉพาะselector ไม่เปลี่ยนRFfeatures/scaler/params

```powershell
python project.py -m unittest tests.experiments.rf_benign_coverage_v37.test_methods -v
python project.py -m src.experiments.rf_benign_coverage_v37.run prepare
python project.py -m src.experiments.rf_benign_coverage_v37.run run
python project.py -m src.experiments.rf_benign_coverage_v37.audit
```

เลือก/ตรึง5sourceFITrankingsและ3samplesก่อนCAL/EVALfeatureaudit Freeze11inputs/15newscores+45reuseก่อน3cuts ฝึก3โมเดล/2CPUfit/1CPUscore เทียบprimaryรุ่น36/anchorA-CAL4/practicalรุ่น30-CAL2 ต้องผ่านทั้ง3 guardsเดิม+3pairedbootstrap2000 prepare/runปฏิเสธเขียนทับผลเสร็จ Resumeเฉพาะsealedstages ไม่รันproject.pyพร้อมกัน

[กติกา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_COVERAGE_V37_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_coverage_v37/SUMMARY_SIMPLE_TH.md)
