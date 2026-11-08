# RF11 / binary fixed canonical row weights รุ่น32

3sourceinnerfolds / 6newmodels18scores คงV30selectedslots/CAL/EVAL/85features/RFparamsแต่class_weight=None ส่งsampleweightsN/(11*Ncanonicalclass)เดียวกันทุกslotก่อนbinarize เปรียบobjectiveภายใต้weights/300treeseeds/bootstrapdrawsเดียวกัน

```powershell
python project.py -m unittest tests.experiments.rf_equal_weights_v32.test_methods -v
python project.py -m src.experiments.rf_equal_weights_v32.run prepare
python project.py -m src.experiments.rf_equal_weights_v32.run run
python project.py -m src.experiments.rf_equal_weights_v32.audit
python results/rf_equal_weights_v32/final_verify.py
```

prepare/runปฏิเสธเขียนทับผลเสร็จ ใช้final_verifyอ่านdeliverycheck runresumeได้เฉพาะsealedstagesและpreservepartial stage data.pyfreeze3samples+weightsและ6cohortsก่อนfit Worker2CPUfit/1score streambootstrapindicesSHAและweightedrootsตามsample_weightจริง ไม่บังคับroot1/11ทุกbootstrap Class_weightNoneป้องกันdoubleclassbalancing

PrimarybinaryfixedเทียบRF11fixed/namingfixedRF11;practicalbinaryfixedเทียบRF11V30/namingRF11V30 ต้องผ่านทั้งสองguardsetsและmeanFPRreduce/support ไม่มีconfirmationอัตโนมัติ score/cutของV30reuseทุกค่าตรวจreproduce bootstrap2000สำหรับprimary/practical old413FP/ACKเป็นsecondaryเท่านั้น

auditใช้FITcountsคำนวณweightsอิสระและRandomState(seed).randintสร้างdrawsตรวจclassweightedrootmass1800trees/pairedweights-seeds-drawSHA/fullscores18/cutorderstats/confusion/CI ไม่แก้datasetหรือreference

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_EQUAL_WEIGHTS_V32_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/SUMMARY_SIMPLE_TH.md)
