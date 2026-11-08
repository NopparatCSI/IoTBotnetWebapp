> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# RF pattern weighting v3 — รายงานการทดลอง

[Protocol ที่ตรึงก่อนfit](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_PATTERN_V3_PROTOCOL_TH.md) และ experiment_lock.json ระบุ9งาน,18fits,น้ำหนัก/guards/เกณฑ์ก่อนรัน เปรียบเทียบ V0 selected baseline เดิม, V1 clone RFที่เปลี่ยนเฉพาะ sample weights และ validation_guard_selectedที่เลือกก่อน calibration

## ผล held

| แขน / วิธี | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall การตรวจโจมตี | FP | FN |
|---|---:|---:|---:|---:|---:|
| RF binary / เดิม | 0.4102% | 3.1242% | 99.8063% | 2,964 | 32,327 |
| RF binary / ฝึกถ่วงน้ำหนัก | 0.3777% | 3.1498% | 99.9802% | 2,662 | 2,841 |
| RF binary / เลือกบน validation | 0.3719% | 3.1242% | 99.9795% | 2,712 | 2,921 |
| RF11 / เดิม | 0.3819% | 1.2739% | 99.5030% | 2,873 | 88,325 |
| RF11 / ฝึกถ่วงน้ำหนัก | 0.3851% | 1.2586% | 99.6793% | 2,992 | 55,752 |
| RF11 / เลือกบน validation | 0.3824% | 1.2586% | 99.2961% | 2,973 | 124,416 |

![Held FPR and Recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3/figures/01_held_results.png)

## รูปแบบที่ไม่ซ้ำ actual train

| แขน / คลาส | เดิม | Weighted ที่ฝึกใหม่ | เลือกบน validation | จำนวนครั้งประเมิน |
|---|---:|---:|---:|---:|
| RF binary / gafgyt_tcp | 57.80% | 58.46% | 56.80% | 1,532 |
| RF binary / gafgyt_udp | 49.38% | 52.62% | 50.88% | 1,763 |
| RF binary / mirai_udpplain | 98.29% | 99.99% | 99.99% | 1,217,826 |
| RF11 / gafgyt_tcp | 58.99% | 63.04% | 62.93% | 1,532 |
| RF11 / gafgyt_udp | 54.29% | 57.85% | 57.85% | 1,763 |
| RF11 / mirai_udpplain | 97.11% | 97.80% | 95.53% | 1,217,826 |

![Unmatched patterns](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3/figures/02_unmatched.png)

เกณฑ์subgroup guardใช้supported>=20ต่อjob/device/classหลังรวมheld5blocks และloss<=1ppเทียบV0 ค่าเฉลี่ยในตารางรวมsupportที่มีจริงและแสดงsupportในCSV ไม่ตีความN/Aเป็น0 การใช้weightsไม่ได้ลบแถวหรือพิสูจน์ว่าoverlapเป็นข้อมูลรั่วไหล

## การเลือกบน validation

- RF binary เลือก weighted 7/9 งาน; subgroup guard ผ่าน 6/9; exploratory success ตามทุกเงื่อนไข 3/9
- RF11 เลือก weighted 7/9 งาน; subgroup guard ผ่าน 6/9; exploratory success ตามทุกเงื่อนไข 4/9

![Validation decisions and guards](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3/figures/03_selection_guards.png)

เลือกmodelบนvalidation_modelเท่านั้น ด้วยprovisionalcutoffสูตรเดิมที่งบ1%เพื่อเปรียบเทียบcandidateทิ้งcutoffนั้นก่อนfinalcalibration guardsคุ้มครองloss overallMacroRecall0.1pp,ทุกclass1pp,ทุกsupportedunmatchedclass1pp และRF11closedsetMacroF1 1pp objectiveคือworsttargetunmatchedRecallแล้วnovelMacroRecall ต้องเพิ่มจริงจึงเลือกweighted รายละเอียด model_selection.json ของแต่ละงาน

## ข้อสรุปหลังเห็นผล

Binary validation-selected ลดFN32,327→2,921และFP2,964→2,712 แต่worstFPRยัง3.1242% และnovelguardไม่ผ่าน3งาน: Ecobee TCP seed43 fold01 support88 (เสีย2แถว), SimpleHome1002 TCP seed42 fold04 support79 (เสีย1แถว), Provision838 TCP seed44 fold05 support79 (เสีย4แถว) เป็นกลุ่มเล็กแต่ไม่ย้อนผ่อนguard

RF11 validation-selected FNเพิ่ม88,325→124,416ผลเสียหลักคือfold04seed44: baselineFN7,405 / weighted43,609 ซึ่งถูกเลือกจากVM ขณะที่seed42 baseline33,419 / weighted8,349และseed43 baseline47,065 / weighted3,471ถูกfallbackbaselineจากVMguards จึงเกิดกรณีเลือกแล้วแย่กว่าค่าเฉลี่ยของfixedweighted การเห็นheldนี้ไม่ใช่เหตุผลให้เลือกweightedย้อนหลัง

Seed44 Provision737 UDPplainunmatchedมีsupport56,681ทั้งสองโมเดล Recall93.4669→46.8570% C4 cutoffbaselineอยู่0.866667ส่วนweighted0.900000–0.903333ตามheldblock คะแนนและcutoffเปลี่ยนร่วมกันในโมเดลใหม่ จึงไม่สรุปว่าเกิดจากthresholdอย่างเดียว เป็นหลักฐานว่าการฝึก/เลือก/ถ่ายโอนคะแนนยังไม่เสถียร ดู failure_diagnostics.json และ per-job metrics/thresholds

RF11held argmax MacroF1เฉลี่ยbaseline95.2278% / weighted94.8168% / validation-selected95.2261% ส่วนgated94.9169/94.6789/94.7626% ตามลำดับ ต้องแยกจากdetectionRecallเสมอ

BinarymaximumclassRecalljumpจากone-score-group probesลด43.807→0.653ppแต่FPRjump0.891→1.299pp ส่วนRF11selectedclassjump8.363→22.001pp นโยบายฝึกนี้จึงช่วยบางด้านแต่ไม่แก้worstcaseทุกมิติ

ข้อเสนอคือเก็บbinaryweightedเป็นcandidateโดยยังไม่แทนbaseline และแก้failurecases/normalFPRก่อนขยาย27 ส่วนRF11ต้องพัฒนาการเลือกจากหลายtrain-device innerholdoutsเพื่อประเมินtransferพร้อมกันกับVMguard ไม่ใช้thresholdheldlabelsย้อนกลับไปfitหรือเลือกmodel และยังไม่ปรับAEในรอบนี้

## กลไกน้ำหนักและการกันข้อมูล

คำนวณmultiplicityในactual rf_trainภายในfileเท่านั้นและตรวจtrainingidentityตรงbaseline; weights=clip(lambda*m^-0.5,.25,4) เลือกlambdaให้source mean1 ทุกแถวคงอยู่ ใช้weightsเดียวกันสำหรับbinary/RF11 sklearn1.8.0คูณsample_weightกับbalanced_subsample class weights ไม่เปลี่ยนbootstraprowdrawให้เป็นuniformpattern ดู [API รุ่น1.8](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.RandomForestClassifier.html) และhashของimplementationที่ตรึงในlock ไม่อ้างว่ากลไกนี้จะช่วยnewrecordingsแน่นอน

Stagedcacheอ่านเฉพาะtrain/VMrequestsก่อนfit และเปิดthresholdroleหลังall_models_frozen9งานเท่านั้น guardทุกjob/roleแม้sourceเดียวกันเคยเป็นบทบาทอื่นในอีกfold ไม่อ่านtestของjobนั้น featurevalue/index/schema/rawSHA/float32fingerprintsต้องตรงเดิม ไม่มีmetadataเป็นfeatures

## Calibration, sensitivity และ classification

ใช้C4 exact benign-only group cutoffสูตรเดิมทั้งสองโมเดล งบ1%และheldgap1000/ขั้นต่ำ1000; C1single-deviceเป็นcontrolสำหรับengineeringgateเดิม Originalgateและadditionalnovelguardรายงานแยก ไม่ปรับpass/failรุ่นก่อน modelใหม่เปลี่ยนสเกลคะแนนได้จึงไม่ใช้ตัวเลขcutoffเก่าแทนcutoffที่calibrateจากmodelนั้น

![Threshold sensitivity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3/figures/04_sensitivity.png)

RF11type_metrics.json มีclosedsetargmax/gatedconfusionsและMacroF1แยกจากattackdetection ตารางnovelRecallไม่ได้หมายถึงทายชื่อattackถูก ดู RF11_type_summary.csv paired_intervals.jsonใช้crosseddevice/fold/seedweighting10,000ครั้งตามวิธีข้อ6 เป็นexploratoryconditionalintervalsไม่ใช่populationCI

## การตรวจรับและข้อจำกัด

Unit tests10ผ่าน การตรวจคืนmodel serializationและweights/train identityทำก่อนfreezeทุกjob baselinecalibrationcutoffs/metrics/gatesต้องตรงเดิม independentrecounts/oldfileSHAอยู่integrity.json ภาพตรวจด้วยตาก่อนส่ง

ข้อค้นพบนี้ยังไม่ใช่การทดสอบอิสระ ทั้งสามfoldเลือกจากปัญหาที่เห็นแล้ว มีเพียง3seedsและอุปกรณ์validationบางรุ่น ไม่ขยายครบ27โดยอัตโนมัติ ไม่ปรับAE ไม่deployหรือแทนbaseline ต้องรายงานweightedที่ไม่ถูกเลือกด้วยเพื่อเห็นว่าการฝึกเปลี่ยนผลอย่างไร
