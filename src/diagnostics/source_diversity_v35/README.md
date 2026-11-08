# วิเคราะห์ Ennio226FP และโจมตีหลุดหลังรุ่น34 — รุ่น35

วินิจฉัยcachedscores/cuts/features/modelรุ่น34 แยกlost13/recovered3/netFN+10 วิเคราะห์Ennio226FP/69patternsเทียบstableTN226blockmatched/CAL/FITenvelopesและnearestpattern ใช้source4FITbenignpercentilebasis แยกscore/cutด้วยcutsที่มีอยู่เดิม ไม่หาจุดตัดใหม่

```powershell
python project.py -m unittest tests.experiments.source_diversity_v35.test_methods -v
python project.py -m src.diagnostics.source_diversity_v35.run prepare
python project.py -m src.diagnostics.source_diversity_v35.run run
python project.py -m src.diagnostics.source_diversity_v35.audit
```

ไม่มีfit/newscorebundle/cut อนุญาตrecomputeprobabilitiesจากfrozenmodelsเฉพาะ29queryrows×2models=58model-rowpairsและตรวจcache+300treeaverage ไม่แก้modelหรือdataset Auditตรวจrankeffects/nearestfloat64bruteforceและ239CSVstrings original prepare/runปฏิเสธเขียนทับผลเสร็จ

[กติกา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/SOURCE_DIVERSITY_V35_DIAGNOSTIC_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/source_diversity_v35/SUMMARY_SIMPLE_TH.md)
