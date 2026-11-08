> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลองปิดกลุ่ม MI_dir/H — รุ่น10

**ทดลองนำร่องเสร็จแล้ว** fold04/seed44 ฝึกใหม่20RF/40ชุดคะแนน ตรวจ20directionsต่อBinary/RF11 เทียบbaselineเดิมบนแถวเดียวกัน candidateยังไม่ผ่านเกณฑ์คุณภาพครบทั้งBinaryและRF11 จึงไม่เลือกแทนbaselineและไม่ขยายfolds/seedsในรอบนี้ หัวข้อความเสถียรยังไม่ปิด

ปิด30คอลัมน์MI_dir/Hด้วย0ในPipelineทดลองทั้งfitและscore ยังคง115คอลัมน์และค่าต้นฉบับในdataset อีก85คอลัมน์/actualtrainingrows/RFparamsคงเดิม

| โมเดล | FPRเฉลี่ยเท่ากัน5held | FPRแย่สุด | directionsเกิน1.2% | FPรวม* | FNรวม* |
|---|---:|---:|---:|---:|---:|
| Binary / baseline | 8.59% | 64.92% | 7/20 | 67,962 | 1,708 |
| Binary / mask_mih | 4.29% | 59.28% | 6/20 | 22,266 | 5,249 |
| RF11 / baseline | 8.52% | 64.58% | 9/20 | 66,224 | 2,209 |
| RF11 / mask_mih | 1.29% | 6.09% | 7/20 | 9,091 | 4,947 |

*FP/FNรวมเป็นผลประเมินซ้ำข้ามcalibrationrotations ไม่ใช่จำนวนเหตุการณ์หรือแถวอิสระใหม่

- Binary: FPเปลี่ยน-45,696, FNเปลี่ยน+3,541, FPRเฉลี่ยเปลี่ยน-4.30pp; candidateไม่ผ่านguardsครบ
- RF11: FPเปลี่ยน-57,133, FNเปลี่ยน+2,738, FPRเฉลี่ยเปลี่ยน-7.22pp; candidateไม่ผ่านguardsครบ

## ตรวจกลุ่ม input ไม่ซ้ำเดิม

ใช้กลุ่ม115featuresเดิมเพื่อเทียบbaselineตรงกัน ไม่เรียกว่าเป็นinputไม่ซ้ำหลังmask ผลหลังmaskจริงรายงานแยกในeffective_overlap.csv

| โมเดล | กลุ่ม | Recallเฉลี่ยเท่ากันheld | Recallแย่สุด | AUCเฉลี่ยheld |
|---|---|---:|---:|---:|
| Binary / baseline | gafgyt_tcp | 65.03% | 4.65% | 0.9421 |
| Binary / baseline | gafgyt_udp | 60.09% | 8.74% | 0.9347 |
| Binary / baseline | mirai_udpplain | 100.00% | 99.99% | 1.0000 |
| Binary / mask_mih | gafgyt_tcp | 87.01% | 72.94% | 0.9742 |
| Binary / mask_mih | gafgyt_udp | 76.71% | 46.46% | 0.9750 |
| Binary / mask_mih | mirai_udpplain | 99.94% | 99.66% | 1.0000 |
| RF11 / baseline | gafgyt_tcp | 59.11% | 0.00% | 0.9248 |
| RF11 / baseline | gafgyt_udp | 53.16% | 2.91% | 0.9091 |
| RF11 / baseline | mirai_udpplain | 100.00% | 99.98% | 1.0000 |
| RF11 / mask_mih | gafgyt_tcp | 87.42% | 75.58% | 0.9811 |
| RF11 / mask_mih | gafgyt_udp | 76.73% | 60.61% | 0.9808 |
| RF11 / mask_mih | mirai_udpplain | 99.95% | 99.68% | 1.0000 |

## ผ่านเกณฑ์หรือไม่

| โมเดล | eligible | guardsที่ยังไม่ผ่าน |
|---|---|---|
| Binary / baseline | ไม่ผ่าน | device_FPR, block_FPR |
| Binary / mask_mih | ไม่ผ่าน | device_FPR, block_FPR, actual_unmatched_recall, common_unmatched_recall |
| RF11 / baseline | ไม่ผ่าน | device_FPR, block_FPR |
| RF11 / mask_mih | ไม่ผ่าน | device_FPR, block_FPR, actual_unmatched_recall, common_unmatched_recall |

ขั้นถัดไปควรอ่านtradeoffและroutesที่เสียจากตารางpaired/classmetrics ร่วมกับeffectiveoverlap เพื่อแยกว่าการปิดกลุ่มนี้สูญเสียข้อมูลแยกคลาสมากเพียงใด แล้วกำหนดหนึ่งปัจจัยที่ปรับอิทธิพลอย่างจำกัดก่อนทดลองต่อ ไม่ถอดMI_dir/Hถาวรหรือแก้guardsย้อนหลัง

การทดลองนี้ทดสอบผลร่วมของการปิดMI_dir/Hกับการฝึกต้นไม้/เลือกจุดตัดใหม่ตามสูตรเดิม จึงไม่ใช่หลักฐานว่าfeatureใดตัวเดียวเป็นสาเหตุ และไม่ได้ยืนยันความเสถียรจากหนึ่งfold/seed

ไม่ได้แก้dataset/labels/featurecache/AE/โมเดลหรือcutoffใช้งานเดิม โมเดลทดลองแยกoutput และไม่เปิดoutertest

อ่าน [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_group_mask_v10/EXPERIMENT_REPORT_TH.md), [ผลรายdirection](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/route_summary.csv), [ผลรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/class_metrics.csv), [inputหลังmask](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/effective_overlap.csv) และ [ตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/integrity.json)

## คู่ที่ใช้ตั้งสมมติฐานจากรุ่น8–9

| คู่ / โมเดล | sourcecutoff | EnnioFPR | commonTCPพบ/ทั้งหมด | commonUDPพบ/ทั้งหมด |
|---|---:|---:|---:|---:|
| Ecobee→Ennio / Binary / baseline | 0.043333 | 64.92% | 86/89 | 90/100 |
| Ecobee→Ennio / RF11 / baseline | 0.093333 | 64.58% | 85/89 | 88/100 |
| Danmini→Ennio / Binary / baseline | 0.290000 | 28.42% | 50/89 | 58/100 |
| Danmini→Ennio / RF11 / baseline | 0.336667 | 22.91% | 44/89 | 54/100 |
| Ecobee→Ennio / Binary / mask_mih | 0.123333 | 1.73% | 85/89 | 92/100 |
| Ecobee→Ennio / RF11 / mask_mih | 0.193333 | 1.36% | 82/89 | 89/100 |
| Danmini→Ennio / Binary / mask_mih | 0.136667 | 10.09% | 83/89 | 97/100 |
| Danmini→Ennio / RF11 / mask_mih | 0.163333 | 2.27% | 82/89 | 91/100 |

## รายละเอียดการตีความ

- baseline: RF11present-classargmaxmacroF1เฉลี่ยheld=94.6557%
- mask_mih: RF11present-classargmaxmacroF1เฉลี่ยheld=98.2500%

F1นี้เป็นการตั้งชื่อclassแบบargmax ไม่ใช่detectionF1; ไม่ใช้แทนRecall/FPR เกณฑ์ทุกข้อเหมือนV6/V7 primarycommon-unmatchedเป็นinputไม่ตรงRFtrainingreferenceตาม115float32เดิม ไม่ยืนยันattackbehaviorใหม่หรือindependentrecording; maskedinputequality/collisionsเป็นauxiliary ไม่เปลี่ยนcohortหลักหลังเห็นผล

maskทำให้featureconstant บันทึกในPipelineเดียวกับRFเพื่อไม่ลืมapplyตอนscore; clonedRFparamsเดิม300trees/depth20/leaf1/max_featuressqrt/classweightbalanced_subsample/seed44 ไม่มีsampleweightsเพิ่ม maskอาจทำให้เส้นทางต้นไม้และลำดับสุ่มsplitเปลี่ยน เป็นส่วนหนึ่งของablation ไม่อ้างว่าต้นไม้เดิมคงรูป

Sourcecutoffเลือกจากbenigncaldeviceที่กันออกเท่านั้น max5blocks/floor1%/n>=1000/>=/nextafter Blocksเป็นvalid-row-rank ไม่ใช่เวลา scoreAUCเป็นdescriptive ไม่ใช้เลือกfamily meanFPR/Recall/AUCเฉลี่ยcalrotationsภายในheldแล้วให้น้ำหนักheldเท่ากัน; supportedmacroRecallตามhierarchyclass/held/rotationเดิม

การพบmaskedpatternมีlabelsต่างกันหมายถึงinformationลดเมื่อปิดfeatures ไม่ยืนยันlabelผิดหรือdatasetเสีย commonreferenceหลังmaskรวมactualtrainingreferenceของpotential4fitdevicesexcludingheld อาจมีinputตรงunionแม้ไม่ตรงfit3ปัจจุบัน จึงรายงานeffective-fitmatchedแยก

## กราฟ

![FPR](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/01_FPR.png)

![Recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/02_common_recall.png)

![Route FP-FN changes](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/03_FP_FN_changes.png)

![Pattern information](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/04_masked_patterns.png)

## การตรวจรับ

ดูintegrity.jsonสำหรับจำนวนที่ตรวจจริง:20serializedpipelines,40fullnewscorebundlesreproduced,6000treesไม่มีsplitบน30maskedindices,roundtrip/maskinvariance,actualrows/RFparamsตรงbaseline,sourcecalibration200groups,perclasscounts/argmaxF1/AUC/selectorและbaselineguardsเดิมตรงกัน ตรวจSHAผล/โมเดลเดิมและ25supplied+89extractedก่อนหลัง ไม่มีdataset/AE/outertestchange

ไม่ทำconfirmationหรือเปลี่ยนdeploymodelอัตโนมัติ protocol/sourceถูกตรึงก่อนfitในexperiment_lock.json ข้อเสนอเกิดหลังเห็นdiagnosticsรุ่น9 จึงเป็นdevelopmentpilot ไม่ใช่independentconfirmation


# การตีความผลรุ่น10และงานที่ควรทำต่อ

**แนวทางนี้ให้ผลบวกชัดในRF11 แต่ยังไม่ผ่านเกณฑ์ครบ** จึงควรเก็บเป็นcandidateวิจัยต่อ โดยยังไม่ใช้แทนbaseline ผลจากfold04/seed44เท่านั้น

| ตัววัด | RF11เดิม | RF11maskMI_dir/H |
|---|---:|---:|
| FPRเฉลี่ยเท่ากัน5held | 8.52% | 1.29% |
| FPRแย่สุดรายdevice | 64.58% | 6.09% |
| FPRแย่สุดรายblock | 88.61% | 12.20% |
| RecallcommonTCPเฉลี่ยheld | 59.11% | 87.42% |
| RecallcommonUDPเฉลี่ยheld | 53.16% | 76.73% |
| RF11present-classargmaxmacroF1เฉลี่ยheld | 94.66% | 98.25% |

นี่เป็นผลของการปิดกลุ่มร่วมกันทั้ง30featuresแล้วฝึกRFใหม่ พร้อมcalibrateตามสูตรเดิม ไม่ใช่การพิสูจน์สาเหตุของคอลัมน์ตัวเดียวหรือการบอกว่าทุกtaskควรลบกลุ่มนี้

## ผลที่ยังไม่ผ่าน

- RF11: deviceFPRยังเกิน1.2%ใน7/20directions และblockFPRเกิน2%ใน7/20directions เช่นDanmini→Samsung FPR6.09%,worstblock12.20% และDanmini→SimpleHome1003 FPR5.61%
- ค่าเฉลี่ยRecallcommonดีขึ้นแต่บางคู่ลดมาก: RF11/SimpleHome1003→Danmini commonUDPตรวจพบ91/102→62/102 หาย28.43pp; SimpleHome1003→Ecobee86/103→66/103 หาย19.42pp จึงไม่ผ่านguardที่ยอมเสียไม่เกิน1ppรายroute/class
- FNรวมของRF11เพิ่ม2,209→4,947 และBinary1,708→5,249 แม้GafgytTCP/UDPรวมลดลง เพราะMiraiและบางคลาสอื่นพลาดเพิ่ม ดูFN_class_changes.csv ตัวเลขรวมเป็นrepeatedevaluationsไม่ใช่uniqueincidents
- Binaryได้FPRเฉลี่ยดีขึ้น8.59→4.29% แต่กรณีDanmini→SimpleHome1003กลับแย่จาก1.02→59.28% และcommonTCP/UDP AUCคู่เดียวกันลด0.9899/0.9964→0.9202/0.8582 จึงมีปัญหาการแยกคะแนนจริงในคู่นี้ด้วย ไม่ควรใช้ค่าเฉลี่ยเลือกใช้Binarycandidate

## inputไม่ซ้ำหลังmask

cohortหลักคงเดิมเพื่อเทียบอย่างยุติธรรม แต่หลังmaskบางแถวจะตรงreference: commonTCPเดิม432แถวเหลือeffective-common429 และUDP507เหลือ497 (ไม่บวกซ้ำ4calrotations) ส่วนUDPplain250,063เหลือ164,076

การเพิ่มRecallTCP/UDPบนcohortเดิมเกิดในกลุ่มที่ส่วนใหญ่ยังไม่ตรงinputหลังmask อย่างไรก็ตามไม่อ้างว่าcohortเดิมทั้งหมดเป็นunseeninputของcandidate และไม่ใช้UDPplaincohortเดิมอ้างnovelperformanceหลังmaskโดยไม่แยกผลeffective

## แนะนำขั้นถัดไป

**ตรวจการถ่ายโอนจุดตัดจากคะแนนRF11maskที่บันทึกใหม่ก่อนทดลองปรับเพิ่มหรือขยายfolds/seeds** เน้นสองลักษณะปัญหา:

1. SourceDanmini→Samsung/SimpleHome1003: จุดตัดsource0.08333/0.11667ยังปล่อยFPปลายทางมาก ต้องดูbenignscore shiftและช่วงblockที่มีปัญหา
2. SourceSimpleHome1003→Danmini/Ecobee: จุดตัดcandidateสูง0.57667/0.62000 เทียบbaseline0.08667/0.10667 และcommonUDPRecallลดมาก แม้AUCcandidateUDPยัง0.9854/0.9803 จึงควรแยกscore rankingจากoperatingpointและตรวจคะแนนต้นทาง/ปลายทางก่อนเลือกวิธีcalibrationรุ่นถัดไป

ขั้นตรวจนี้ใช้โมเดล/คะแนนเดิม ไม่ต้องฝึกใหม่ ไม่เปลี่ยนcutoffใช้งานตามheldผลลัพธ์ การลองtarget-benignoracleถ้าจะทำต้องระบุdiagnosticonlyและใช้cohortซ้ำ ไม่อ้างเป็นวิธีdeploy ปัญหาไม่ได้ยืนยันว่าแก้ด้วยthresholdอย่างเดียวได้ทั้งหมด เพราะบางคู่AUCก็ลดลงด้วย

เมื่อกำหนดวิธีปรับจากหลักฐานแล้ว ค่อยตรึงหนึ่งปัจจัยและguardsเดิมก่อนทดลอง หากpilotผ่านครบจึงยืนยันหลายfolds/seeds หัวข้อความเสถียรยังไม่เสร็จ รอบนี้ไม่ได้เปิดการตรวจถัดไปหรือการฝึกรอบอื่นอัตโนมัติ

Dataset/labels/featurecache115คอลัมน์/AE/โมเดลและcutoffใช้งานเดิมคงเดิม โมเดลmaskอยู่ในnamespaceรุ่น10แยกไว้ ไม่เปิดoutertest
