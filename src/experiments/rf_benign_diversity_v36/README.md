# RF11 benign-only source diversity รุ่น36

HybridBใช้benignsource4ที่ตรึงV33และattacksource2เดิมทุกslot เปรียบprimaryกับA/source2CAL4 และpracticalกับรุ่น30/CAL2;C/source4เต็มV34เป็นcontext ไม่ใช้เลือกตัวควบคุมแทน

```powershell
python project.py -m unittest tests.experiments.rf_benign_diversity_v36.test_methods -v
python project.py -m src.experiments.rf_benign_diversity_v36.run prepare
python project.py -m src.experiments.rf_benign_diversity_v36.run run
python project.py -m src.experiments.rf_benign_diversity_v36.audit
```

Prepare/runปฏิเสธเขียนทับผลเสร็จ Resumeเฉพาะsealedstagesและpreservepartialstage ไม่รันproject.pyพร้อมกัน Worker2CPUfit/1CPUscore Freeze11inputs/15newscores+30reuseก่อน3CAL4cuts60constraints แล้ว2pairedcomparisons2000bootstrap ไม่มีauto-promote ไม่แก้dataset/AE/outer4

[กติกา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_DIVERSITY_V36_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/SUMMARY_SIMPLE_TH.md)
