# Binary source-device inner holdouts รุ่น30

3innerfoldsกันsourceของfit07ทีละเครื่อง ฝึกRF11/binaryบนselectedV24coverageของsource2เหมือนกัน คงMask85/RFparams เปลี่ยนlabelsและbalanced_subsampleclassweightsตาม2เทียบ11classes จึงไม่ใช่purelossablation

```powershell
python project.py -m unittest tests.experiments.rf_binary_inner_v30.test_methods -v
python project.py -m src.experiments.rf_binary_inner_v30.run prepare
python project.py -m src.experiments.rf_binary_inner_v30.run run
python project.py -m src.experiments.rf_binary_inner_v30.audit
python results/rf_binary_inner_v30/final_verify.py
```

ผลเสร็จแล้วprepare/runปฏิเสธเขียนทับ ใช้final_verifyอ่านdeliveryอย่างเดียว runรองรับresumeเฉพาะstagesที่sealแล้วและpreservepartialstage data.pyfreeze4samples/10CAL-EVALcohortsก่อนfit;workerfreshprocess2CPUsต่อfit/1CPUscore;methods.pytargets/canonicalprobabilitypadding/pairedguards;run.pyfreeze6models/18scoresแล้ว6source-onlycutsก่อนmetrics conditionalconfirmation1binarymodel+7scoresเฉพาะinnerผ่าน ใช้RF11V24controlเดิมเมื่อถึงconfirmationเท่านั้น

auditตรวจselectedslots/metadata/featureidentity/role/sourceexclusion/treebalancedroots/mask และfullscorepredictionreproduction18bundles/independentorderstats/confusion/CI ไม่มีauto-promote Classnamesเมื่อbinaryalertยืมpairedRF11เท่านั้น

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BINARY_INNER_V30_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/SUMMARY_SIMPLE_TH.md)
