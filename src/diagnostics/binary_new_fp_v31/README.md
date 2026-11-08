# Binary new FP diagnostic รุ่น31

ใช้คะแนน/โมเดล6ตัว/cutsรุ่น30เดิม ตรวจ413newFP(Ennio234/SimpleHome128/Ecobee51)+413blockmatchedstableTN+ACK1 เก็บpatterns348แบบ ไม่fit/predict/เปลี่ยนcut/dataset/reference

```powershell
python project.py -m unittest tests.experiments.binary_new_fp_v31.test_methods -v
python project.py -m src.diagnostics.binary_new_fp_v31.run prepare
python project.py -m src.diagnostics.binary_new_fp_v31.run run
python project.py -m src.diagnostics.binary_new_fp_v31.audit
python results/binary_new_fp_v31/final_verify.py
```

prepare/runปฏิเสธเขียนทับเมื่อเสร็จ ใช้final_verifyสำหรับdeliverycheckอ่านอย่างเดียว runใช้seed[44,31,fold_index,block]เลือกcontrolsจากstableTNทั้งสองโมเดลไม่เตือน BasisคือselectedFITbenignของ2sourceในแต่ละfoldไม่ใช่held/CAL Referencesselected/fullFITbenign,CALall/binarytail,selectedFITattack หนึ่งตัวแทนต่อgroupในแต่ละreference/queries

methods.pyranktiesใช้integersearchsorted sums/quantilesfloat64เพื่อหลีกเลี่ยงfloat32midpoint rounding; locateใช้file+rawrow runส่งออกoriginalCSV413+ACK1พร้อมfeature/scores/cuts auditตรวจ2550rankeffectsเทียบSciPyfloat64/3995assigneddistances/120bruteforce/414CSVstrings/roles/hash/modelbytes ไม่มีlocalcausalclaim

ผลเป็นdiagnosticposthocและnearestpercentiledistanceไม่ใช่หลักฐานlabelผิดหรือแถวซ้ำ ไม่ใช้413EVALเลือกweights/cuts ใหม่

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/BINARY_NEW_FP_V31_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/SUMMARY_SIMPLE_TH.md) · [แผนยังไม่รัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/NEXT_EXPERIMENT_PLAN_TH.md)
