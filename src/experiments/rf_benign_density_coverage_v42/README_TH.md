# โปรแกรม selector42 — ผ่านขั้น P1 ด้วยข้อมูลสังเคราะห์

`selector.py` รับPoolในหน่วยความจำ ตรวจsource/role/metadata/115features แล้วคำนวณgeometry85, coverageanchors, nearestcells, exactHamiltonสองระดับ และเลือกrawrowsตามprotocol42 ไม่มีdata/model loaderและไม่ฝึกRF

`audit.py` ไม่importselectorหรือcontracts ใช้Counterสร้างmidranks, scalartraversalตรวจfarthest/cells, Fractionตรวจintegerquotas และสร้างselectedidentitiesใหม่ทั้งชุด มีการทดสอบเมื่อปิดproductionhelpersและทดสอบแก้ผลให้ผิดเพื่อยืนยันว่าจับmismatchได้

`contracts.py` มีslot/group/fold/scoring/CAL/guard/bootstrap/geometrydiagnostic invariantsที่ทดสอบบนfixturesเท่านั้น ยังไม่มีend-to-endrealtraining/evaluationrunnerหรือการreproduceoldcontrolsจากข้อมูลจริง

`stages.py` มีP1AccessGateปฏิเสธrealFIT/CAL/EVALทุกกรณี รวมsealedstage/hash/runtimechecks ขั้นP2ต้องมีrevisionและloaderที่ตรวจmanifest/rolesก่อนเปิดจริง ไม่ส่งrawarraysจากทางอื่นเพื่อข้ามgate

`run_synthetic.py` รันทดสอบT01–T42ผ่านprojectlauncher มีaudit hookปฏิเสธprojectCSV/NPZ/NPY/joblib/packetอ่านจริงระหว่างimporttestsและtestexecution จำกัดprojectwritesของtestsให้อยู่tools/_runtime/rf42_synthetic และเขียนreceiptปลายทางแบบexclusiveหลังtestsเท่านั้น

ทดสอบด้วยPython3.11.15, numpy1.26.4, sklearn1.8.0, joblib1.5.3, scipy1.17.1, threadpoolctl3.6.0 ไม่ติดตั้งหรือupgradeในรอบนี้

คำสั่งที่ใช้จริงจากprojectroot:

```powershell
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py -m src.experiments.rf_benign_density_coverage_v42.run_synthetic --output results/rf_benign_density_coverage_v42/revisions/P1_implementation_001/unit_test_attempt_003.json
```

ไฟล์receiptนี้มีอยู่แล้วและห้ามเขียนทับ หากต้องรันซ้ำต้องสร้างโฟลเดอร์revisionใหม่และเลือกชื่อoutputใหม่ก่อน คำสั่งไม่สร้างโฟลเดอร์revisionให้โดยอัตโนมัติ

อ่าน [รายงานP1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/revisions/P1_implementation_001/READINESS_REPORT_TH.md) และ [protocol42ที่คงเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_DENSITY_COVERAGE_V42_PROTOCOL_TH.md)
