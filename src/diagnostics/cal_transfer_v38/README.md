# CAL-to-held transfer รุ่น38

Read-onlycachedscores36/37 รวม30bundles ตรวจกระจายscore/120sourceCALblocks/held30blocks/bindingcut/24leaveCALsource/120leaveblock และFP/FNdecompositionบนcutsเดิม ไม่มีfit/predict/newscorebundle/เลือกcutใหม่

```powershell
python project.py -m unittest tests.experiments.cal_transfer_v38.test_methods -v
python project.py -m src.diagnostics.cal_transfer_v38.run prepare
python project.py -m src.diagnostics.cal_transfer_v38.run run
python project.py -m src.diagnostics.cal_transfer_v38.audit
```

SourceCALholdoutยังมีsourceนั้นอยู่ในmodelFIT ไม่ใช่unseenmodeldevice ทุกderivedcutใช้CALเท่านั้น ไม่ประเมินบนheldEVALเพื่อเลือกpolicy Scores/cuts/samplingของparentตรึงเดิม Prepare/runปฏิเสธเขียนทับผลเสร็จ ไม่รันproject.pyพร้อมกัน

[กติกา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_TRANSFER_V38_DIAGNOSTIC_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/SUMMARY_SIMPLE_TH.md)
