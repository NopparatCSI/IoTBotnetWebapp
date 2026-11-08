> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_rotation_v6/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ขั้น1: เลือกโมเดลโดยรักษาfit3และหมุนcalibration — รุ่น6

**ขั้น1พัฒนาและทดลองนำร่องเสร็จแล้ว** โครงสร้าง/ผลตรวจซ้ำดูintegrity.json ส่วนคุณภาพโมเดล: ยังไม่มีcandidateผ่านทั้งBinaryและRF11 จึงยังไม่แทนโมเดลเดิมหรือขยายหลายseeds

## แบบทดลองที่เปลี่ยน

นำร่องfold04/seed44เพียง1งานซึ่งเลือกจากกรณีปัญหาที่ทราบแล้ว เพื่อstress-testแบบการเลือก ไม่ใช่ตัวแทน9อุปกรณ์ ภายในoriginaltrain5 กันheld1ตัวคงไว้ หมุนอีก4ตัวเป็นcalibrationทีละตัว เหลือfit3ตลอด รวม20directionsต่อfamily/arm=80routeevaluations

Fit3เปลี่ยนสมาชิกตามcalchoice จึงมีทั้งtrainingcompositionและcalibrationdeviceเปลี่ยนพร้อมกัน ไม่เรียกผลrangeว่าเป็นเหตุจากcutoffอย่างเดียว จำนวนfitdevicesคง3แต่จำนวนแถวและcoverageแต่ละdeviceต่างกัน โมเดลแต่ละตัวเลือกcutoffจากbenignของcalibrationdeviceด้วยตัวเอง ห้ามpoolrawscoresข้ามโมเดล

20directionsมี10unique fitsets ใช้40models โดยreusev4เดิม20และfitใหม่20 คะแนนfull-device80ชุดreuse20และทำนายใหม่60 ไม่fitซ้ำเมื่อสลับบทบาทสองexcludeddevices แต่ยังคำนวณthresholdแยกตามcaldeviceของแต่ละdirection

## คุณภาพครบ20directions

| โมเดล / family | FPRเฉลี่ยheld | FPRdeviceแย่ที่สุด | FPRblockแย่ที่สุด | directionsที่deviceFPRเกิน1.2% | FNประเมินซ้ำ |
|---|---:|---:|---:|---:|---:|
| Binary / baseline | 8.59% | 64.92% | 89.07% | 7/20 | 1,708 |
| Binary / weighted | 7.99% | 64.94% | 89.05% | 8/20 | 1,649 |
| RF11 / baseline | 8.52% | 64.58% | 88.61% | 9/20 | 2,209 |
| RF11 / weighted | 8.07% | 64.03% | 87.76% | 10/20 | 2,101 |

FPRเฉลี่ยcalchoicesภายในheldก่อนแล้วเฉลี่ยheld5เท่ากัน จำนวนFN/FPใช้heldrowsเดิมซ้ำ4ครั้งต่อfamily/arm ไม่ใช่เหตุการณ์อิสระ ตัวเลขเป็นinnerfit3 ไม่ใช่ผลโมเดลเต็มfit5/C4

![FPRทุกคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_rotation_v6/figures/01_transfer_matrix.png)

## เหตุผลที่เลือกหรือไม่เลือกcandidate

เกณฑ์ก่อนรัน: deviceFPR<=1.2%,blockFPR<=2%ทุกdirection,MacroRecall loss<=0.1pp,class/actual-unmatched/common-unmatchedRecall loss<=1ppเทียบbaseline routeเดียวกัน,typeF1loss<=1pp,targetcommoncoverage>=2uniquehelddevicesต่อclass และusefulทุกdirection

| โมเดล / family | Eligible | เงื่อนไขที่ไม่ผ่าน |
|---|---|---|
| Binary / baseline | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR ช่วงเกิน2% |
| Binary / weighted | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR ช่วงเกิน2%, Actual-unmatched Recall เสียเกิน1pp, Common-unmatched Recall เสียเกิน1pp |
| RF11 / baseline | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR ช่วงเกิน2% |
| RF11 / weighted | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR ช่วงเกิน2%, Actual-unmatched Recall เสียเกิน1pp, Common-unmatched Recall เสียเกิน1pp |

![Selection](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_rotation_v6/figures/03_selection.png)

Baselineต้องผ่านabsolutegatesด้วย ไม่มีการfallbackbaselineราวกับผ่านคุณภาพ การเลือกในpilotนี้ไม่ใช่การเปลี่ยนproductionmodel/threshold และไม่ปรับguardsเพื่อให้ผลผ่าน

## Common-unmatched: กลุ่มแถวเดียวกันตลอดการหมุน

Commonไม่ตรงunionของactualfitreferencesทั้ง4rotations เท่ากับintersectionของactual-unmatchedทั้ง4 ใช้cohortนี้เปรียบเทียบfamilyและcalchoicesบนheldเดียวกัน ไม่ใช้unionreferenceเป็นtrainingdataของโมเดลใด และไม่ใช้attackrows/labelsเลือกcutoff

| โมเดล / family / class | แถวตามตำแหน่งต้นทางไม่นับซ้ำ4rotations | heldที่support>=20 | Recallเฉลี่ยheld | Recallrouteแย่ที่สุด |
|---|---:|---:|---:|---:|
| Binary / baseline / gafgyt_tcp | 432 | 5 | 65.03% | 4.65% |
| Binary / baseline / gafgyt_udp | 507 | 5 | 60.09% | 8.74% |
| Binary / baseline / mirai_udpplain | 250,063 | 3 | 100.00% | 99.99% |
| Binary / weighted / gafgyt_tcp | 432 | 5 | 66.23% | 11.63% |
| Binary / weighted / gafgyt_udp | 507 | 5 | 61.65% | 12.62% |
| Binary / weighted / mirai_udpplain | 250,063 | 3 | 100.00% | 99.99% |
| RF11 / baseline / gafgyt_tcp | 432 | 5 | 59.11% | 0.00% |
| RF11 / baseline / gafgyt_udp | 507 | 5 | 53.16% | 2.91% |
| RF11 / baseline / mirai_udpplain | 250,063 | 3 | 100.00% | 99.98% |
| RF11 / weighted / gafgyt_tcp | 432 | 5 | 60.68% | 0.00% |
| RF11 / weighted / gafgyt_udp | 507 | 5 | 56.45% | 3.88% |
| RF11 / weighted / mirai_udpplain | 250,063 | 3 | 100.00% | 99.98% |

จำนวนอุปกรณ์นับuniqueheld ไม่เอา4rotationsเป็น4อุปกรณ์ กลุ่มMiraiที่ไม่มีในEnnio/Samsungเป็นN/A ไม่คิดเป็นRecall0 รายงานactualfit3unmatchedแยกในclass_metrics.csv

![Recall spread](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_rotation_v6/figures/02_recall_spread.png)

![Support](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_rotation_v6/figures/04_support.png)

## ความไวต่อคู่fit/calibration

| โมเดล / family | Held | FPRต่ำสุด–สูงสุดจาก4calchoices | Calที่ทำให้FPRสูงสุด |
|---|---|---:|---|
| Binary / baseline | Danmini | 0.00%–0.58% | Ecobee |
| Binary / baseline | Ecobee | 0.00%–0.73% | SimpleHome1003 |
| Binary / baseline | Ennio | 1.75%–64.92% | Ecobee |
| Binary / baseline | Samsung | 0.01%–5.88% | Danmini |
| Binary / baseline | SimpleHome1003 | 0.00%–1.02% | Danmini |
| Binary / weighted | Danmini | 0.00%–0.68% | Ecobee |
| Binary / weighted | Ecobee | 0.00%–0.27% | Danmini |
| Binary / weighted | Ennio | 1.44%–64.94% | Ecobee |
| Binary / weighted | Samsung | 0.01%–5.98% | Danmini |
| Binary / weighted | SimpleHome1003 | 0.00%–1.61% | Danmini |
| RF11 / baseline | Danmini | 0.00%–0.32% | SimpleHome1003 |
| RF11 / baseline | Ecobee | 0.00%–2.62% | SimpleHome1003 |
| RF11 / baseline | Ennio | 5.05%–64.58% | Ecobee |
| RF11 / baseline | Samsung | 0.00%–6.18% | Danmini |
| RF11 / baseline | SimpleHome1003 | 0.00%–2.28% | Danmini |
| RF11 / weighted | Danmini | 0.00%–0.26% | SimpleHome1003 |
| RF11 / weighted | Ecobee | 0.00%–4.24% | SimpleHome1003 |
| RF11 / weighted | Ennio | 1.46%–64.03% | Ecobee |
| RF11 / weighted | Samsung | 0.00%–6.27% | Danmini |
| RF11 / weighted | SimpleHome1003 | 0.00%–2.35% | Danmini |

ทุกคู่source/heldใช้คะแนนจากmodelเดียวกัน แต่เมื่อหมุนcalตัวfit3ก็เปลี่ยน จึงเป็นsensitivityของvalidationrouteทั้งชุด ไม่ใช่การทดลองcalibrationล้วน ข้อมูลนี้ช่วยหาfailurecasesสำหรับปรับการฝึก/คะแนนในขั้น2

## เทียบกับv4อย่างถูกต้อง

Legacy5directions/20evaluationsที่ซ้ำv4ต้องได้threshold,TP/FP/TN/FNและactual-unmatchedperclassตรงเดิมทุกค่า ตรวจในintegrity.json คะแนนcommoncohortเป็นนิยามใหม่ที่คงที่ตลอด4rotations จึงไม่เอาcommonของv6ไปเรียกเป็นunmatchedของv4

aggregate_summary.csvแยกlegacy5กับfull20เพื่อแสดงcoverageที่เพิ่ม ไม่อ้างว่าค่าเฉลี่ยต่างกันคือการปรับmodelดีขึ้น เพราะจำนวนdirections/สมาชิกfitsetsต่างกัน

## ขั้นต่อไป

ขั้น1คือการพัฒนาและตรวจวิธีเลือกที่รักษาfit3 ซึ่งทำครบในpilotนี้แล้ว **หัวข้อความเสถียรยังไม่ปิด** ขั้น2ควรทดลองปรับวิธีฝึก/คะแนนRFแบบจำกัดและตรึงก่อนรัน เช่นregularizationหรือการให้น้ำหนักpattern โดยใช้baseline/115features/actualrowsและguardเดิม เปลี่ยนทีละปัจจัยและประเมินครบทุกdirectionของแบบใหม่นี้ ไม่เลือกเพียงcalibrationที่ได้ผลดี

คงค่าตั้งเดิมไว้เป็นreference และระบุชัดว่าการเลือกค่าตั้งใหม่จะทำเฉพาะinnertrain หากผ่านpilotทั้งFPRและRecallรายกลุ่มจึงขยายfolds/seeds แล้วตรวจข้อมูลอิสระ/featureextractorก่อนใช้งานจริง ในขั้น1นี้ยังไม่เริ่มปรับarchitecture/ค้นhyperparametersใหม่ทั้งหมดหรือรันครบ27งาน

## ขอบเขตและตรวจรับ

RFconfigเดิมเคยเลือกจากVMและผลv4/v5/pairedเคยเห็นแล้ว งานนี้เป็นdevelopmentpilot1foldseed44เท่านั้น ไม่ใช่fresh test ไม่มีCIpopulationจากrowsที่ซ้ำ sourcecalibrationเป็นbenign-only5blocksmin1000budget1%กับ>= ไม่อ่านoutertestfeaturesหรือประเมินtestเพิ่ม

ตรวจ40models/SHA/parameters,actualfitidentity,fit-onlyweights/refs,80scorebundles,commonintersection,400calibrationgroups,legacyv4reproduction,independentmetrics/typeF1/selection และdataset25/89/ผลเก่าคงเดิมในintegrity.json ภาพตรวจด้วยตาก่อนส่ง

Datasetยังครบ9อุปกรณ์ labels/features/AE/โมเดลเต็ม/thresholdเดิมไม่เปลี่ยน [Protocolก่อนfit](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_ROTATION_V6_PROTOCOL_TH.md)
