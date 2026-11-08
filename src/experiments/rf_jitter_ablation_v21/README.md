# RF11ปิดHH_jit_L0.01_mean — รุ่น21

Candidateหนึ่งปัจจัย: zero-maskคอลัมน์78เพิ่มจากMI_dir/H30คอลัมน์ คง115inputcolumns เหลือ84active ใช้แถว10kรุ่น16/labels/order/RFparams/seed/class_weightเดิมทุกค่า ไม่ใช้extra sample weightsและไม่แก้CSV

```powershell
python project.py -m unittest tests.experiments.rf_jitter_ablation_v21.test_ablation -v
python project.py -m src.experiments.rf_jitter_ablation_v21.run prepare
python project.py -m src.experiments.rf_jitter_ablation_v21.run run
python project.py -m results.rf_jitter_ablation_v21.report
python results/rf_jitter_ablation_v21/delivery_analysis.py
python results/rf_jitter_ablation_v21/render.py
python project.py -m src.experiments.rf_jitter_ablation_v21.audit
```

ก่อนfitแรกตรึงhash84ของ45trainfiles/10fitreferences/5commonreferences/20cohorts พร้อมsource snapshotและlock เมื่อต้องเทียบความใหม่จริงใช้shared84cohortsซึ่งพิสูจน์ว่าเป็นsubsetของnovel85/rawของcontrols ไม่อ้างกลุ่ม85เดิมว่าunseenหลังmaskเพิ่ม

ฝึก10RF11ใหม่/20fullscore bundlesในfold04/seed44 ใช้fit3/cal1/held1ภายในoriginaltrain5 Source-onlycalibrationกฎ1%integer/5blocks/min1000/>=/nextafterเดิม Models/scoresครบก่อนcalibratecandidate ไม่ใช้heldlabelsเลือกcut

ผ่าน8unit testsรวมpipelineจริง/rootmass/serialization/inputnonmutation/projection/coverage-and-preservation guards การauditโมเดลจริงตรวจ3000ต้น/bootstrapseeds/31mask/rootclassmass1/11,fullscore20ชุด,84hashes/cohorts,100calibrationblocks,6160classcountsและAUC/F1

ห้ามรันprepare/runทับผลที่ปิดงานแล้ว ไม่เปลี่ยนcurrentreferenceหรือdeployอัตโนมัติ Candidateมาจากposthocdevelopmentfeaturesและต้องผ่านข้อจำกัดsupport/qualityเดิม ไม่ปรับเกณฑ์ให้ผ่าน

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_JITTER_ABLATION_V21_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21)

ผลตรวจรับ27ตุลาคม2026: **ไม่รับcandidateนี้** FPRเฉลี่ย1.401%→3.894%,FP10,443→19,488,FN2,720→3,262 เทียบ10kเดิม ตรวจโมเดล10ชุด/3000ต้นไม้/fullscore20ชุด/84hash45ไฟล์/100calibrationblocks/6160classcountsผ่าน คงfeatureเดิมในโมเดลอ้างอิง และcurrentreferenceยังเป็น2kรุ่น10 อ่าน [การตีความ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/INTERPRETATION_TH.md)
