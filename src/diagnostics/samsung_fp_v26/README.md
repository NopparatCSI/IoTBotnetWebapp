# Samsung persistent FP diagnostic รุ่น26

ใช้scoresและ85activefeaturesของ397FP/TN20400/CAL4sourcesบนV23roles ไม่มีfit/predict/thresholdใหม่ modelcoverage/CSV/AE/referenceเดิมคงไว้

```powershell
python project.py -m unittest tests.experiments.samsung_fp_v26.test_methods -v
python project.py -m src.diagnostics.samsung_fp_v26.run prepare
python project.py -m src.diagnostics.samsung_fp_v26.run run
python project.py -m results.samsung_fp_v26.audit_verified
python results/samsung_fp_v26/final_verify.py
```

prepare/runผลนี้ตรึงแล้วปฏิเสธการเขียนทับ ใช้final_verifyสำหรับread-onlydeliverycheck ตัวตรวจเดิม audit.pyถูกเก็บbytesตามlock มีprecisionmismatchของfloat32medianและfloat32scipyUเมื่อเทียบquantiles/int64ranks จึงใช้audit_verifiedแยกที่castเฉพาะตัวตรวจเป็นfloat64 ไม่เปลี่ยนผลanalysis ดูaudit_precision_correction.json

commonตรึงparents/scores/cache/protocol; methodsกำหนดcohort/blockmatching/rankbiserial; runเปรียบเทียบrows/patterns/features/envelopesและnearest5referencesในFIT-benignpercentilebasisพร้อมexport397แถว; auditตรวจซ้ำข้อมูล/nearest/profiles sourceเดิม ตัวตรวจที่แก้precisionอยู่resultsแบบversioned ไม่มีโมเดลclassifierใหม่หรือpredictionใหม่

results/enrich.pyตรวจCSVต้นฉบับพร้อมเก็บข้อความตัวเลขเต็ม สร้างคู่ซ้ำ170คู่/offsetsและperfeatureenveloperates CSVfeaturesอีกไฟล์เป็นค่าที่pipelineอ่านfloat32ก่อนmask ต้องแยกจากข้อความCSVต้นฉบับ 30maskedcolumnsในexportไม่ใช่featuresที่RFใช้

Nearestqueries784uniquegroups mapกลับFP397/matchedTN397/resolved322 References: selectedFITbenign7473groups/fullFIT13246/CALall42679/CALtail54/selectedFITattack108474 Distancesnormalized85-spaceเป็นdescriptiveไม่ใช่modelscore/causality

[สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/DIAGNOSTIC_REPORT_TH.md) · [protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/SAMSUNG_FP_V26_PROTOCOL_TH.md)
