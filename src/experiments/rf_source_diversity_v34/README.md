# RF11 source diversity รุ่น34

ฝึกsource4ใหม่3RF11จากแถวV33ที่ตรึง เทียบsource2RF11รุ่น30ด้วยCAL4เดียวกัน และpracticalกับรุ่น30/CAL2เดิม 21newscores+9reuse ไม่มีauto-promote ไม่เปลี่ยนdataset/AE/outer4

```powershell
python project.py -m unittest tests.experiments.rf_source_diversity_v34.test_methods -v
python project.py -m src.experiments.rf_source_diversity_v34.run prepare
python project.py -m src.experiments.rf_source_diversity_v34.run run
python project.py -m src.experiments.rf_source_diversity_v34.audit
```

prepareปฏิเสธเขียนทับผลเดิม runresumeเฉพาะsealedstagesและpreservepartialstages Worker2CPUfit/1CPUscore กระบวนการผ่านproject.pyทีละงาน Freezeinputs/scores/cutsก่อนmetricsตามลำดับ Auditตรวจfullprediction30bundles/pairedseeds-bootstrap/guardsemantics/2bootstrap2000

[กติกา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_SOURCE_DIVERSITY_V34_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v34/SUMMARY_SIMPLE_TH.md)
