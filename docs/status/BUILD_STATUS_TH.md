# สถานะพัฒนา ML1 — อัปเดต 26 ตุลาคม 2026

**ตรวจความครอบคลุมรุ่น14เสร็จแล้ว:** TCP/UDP หลัง mask มีตัวแทนรูปแบบในแถวฝึกเพียง4.61%/2.80% เมื่อรวมแยกตามไฟล์ แม้ครอบคลุมแถวส่วนที่เหลือประมาณ99.9% รูปแบบที่ตกหล่นพบน้อย1–2ครั้ง คง RF11mask/sqrt รุ่น10 ไม่แก้ dataset หรือฝึกใหม่ ดู [สรุป](./results/coverage_diagnostics_v14/SUMMARY_SIMPLE_TH.md) และ [ข้อเสนอทดลองถัดไป](./results/coverage_diagnostics_v14/NEXT_STEP_PROPOSAL_TH.md)


**ยืนยันรุ่นอ้างอิงปัจจุบัน:** ใช้ RF11mask/sqrt รุ่น10 โดยไม่เพิ่มน้ำหนักตามรูปแบบข้อมูลเป็นฐานวิจัยต่อ ตรวจโมเดลและไฟล์อ้างอิงครบ10ชุดตรง SHA แล้ว ดู [รายการอ้างอิง](./CURRENT_RESEARCH_REFERENCE.json) รุ่น max_features=0.30 และรุ่น weighted ไม่ถูกเลือก ดู [ผลทดลองล่าสุด](./results/rf_masked_weights_v13/INTERPRETATION_TH.md) ยังไม่มีการนำไปใช้งานจริง


**ล่าสุด — ทดลองRF11mask max_featuresรุ่น12เสร็จและตรวจรับผ่านแล้ว:** fold04/seed44,10newRF11/20scorebundles/60routeevaluations เปลี่ยนsqrt→0.30 ลดFPRเฉลี่ยเพียง1.295→1.281% แต่FNรวมการประเมินซ้ำ4,947→56,728, commonUDPRecall76.73→74.86%, typeF198.250→97.694% จึงเลือกคงcurrentRF11mask/sqrtรุ่น10เป็นcandidateวิจัยหลัก ไม่เลือก0.30 ไม่มีqualifiedmodelใหม่ ไม่แทนโมเดลเดิม/ขยายseeds/เปิดoutertest dataset/AEเดิมคงเดิม อ่าน [สรุป](./results/rf_max_features_v12/SUMMARY_SIMPLE_TH.md), [การเลือกและเหตุผล](./results/rf_max_features_v12/INTERPRETATION_TH.md) และ [รายงานพร้อมกราฟ](./results/rf_max_features_v12/EXPERIMENT_REPORT_TH.md)


**ล่าสุด — ตรวจRF11maskscore/cutoffรุ่น11เสร็จและตรวจรับผ่านแล้ว:** fold04/seed44 mask20คู่+baseline20คู่ ใช้40scorebundlesเดิม พบmaskมีช่วงผ่านsource/target/Recallcomponentcounts14/20 อีก5คู่ไม่มีtargetFP+Recallintervalและ1คู่ติดsourcebudget จึงไม่สามารถแก้ให้ผ่านครบด้วยcutoffอย่างเดียว เสนอทดลองmax_features0.30ของRF11maskหนึ่งปัจจัย (ยังไม่เริ่มฝึก) คงdataset/โมเดล/AE/cutoffใช้งานเดิม ไม่เปิดoutertest หัวข้อความเสถียรยังไม่ปิด อ่าน [สรุป](./results/rf11_transfer_v11/SUMMARY_SIMPLE_TH.md), [การตีความ/งานต่อ](./results/rf11_transfer_v11/INTERPRETATION_TH.md) และ [รายงานพร้อมกราฟ](./results/rf11_transfer_v11/DIAGNOSTIC_REPORT_TH.md)


**ล่าสุด — ทดลองmaskMI_dir/Hรุ่น10เสร็จและตรวจรับผ่านแล้ว:** fold04/seed44,20newRF/40scorebundles/80routeevaluations RF11 FPRเฉลี่ย8.52→1.29%, commonTCPRecall59.11→87.42%, UDP53.16→76.73%, typeF1 94.66→98.25% แต่worstFPR6.09%,block12.20%และRecallบางคู่ลด จึงยังไม่eligible BinaryFPRเฉลี่ย8.59→4.29%แต่worst59.28% ไม่แทนbaseline/ขยายseeds ขั้นถัดไปตรวจscore/cutofftransferของRF11maskในคู่ที่ยังมีปัญหา ไม่แก้dataset/AE/โมเดลหรือcutoffใช้งานเดิม ไม่เปิดoutertest อ่าน [สรุป](./results/rf_group_mask_v10/SUMMARY_SIMPLE_TH.md), [การตีความ/งานต่อ](./results/rf_group_mask_v10/INTERPRETATION_TH.md) และ [รายงานพร้อมกราฟ](./results/rf_group_mask_v10/EXPERIMENT_REPORT_TH.md)


**ล่าสุด — ตรวจfeaturesรุ่น9เสร็จแล้ว:** ครบ115features/16กรณีเดิม fold04/seed44 พบFPต่างเด่นในMI_dir/H และcommonTCP/UDPที่พลาดมีHH_jitmeanสูงกว่าค่ากลางbenignมาก ความต่างยังอยู่เมื่อให้patternเท่ากัน เป็นassociationไม่ใช่causality เสนอgroupablationmaskMI_dir/Hชั่วคราวเป็นปัจจัยเดียว ยังไม่เริ่มฝึก ไม่แก้dataset/AE/โมเดล/cutoffเดิมและไม่เปิดoutertest หัวข้อความเสถียรยังไม่ปิด อ่าน [สรุป](./results/feature_diagnostics_v9/SUMMARY_SIMPLE_TH.md), [รายงานพร้อมกราฟ](./results/feature_diagnostics_v9/FEATURE_REPORT_TH.md) และ [ข้อเสนอทดลอง](./results/feature_diagnostics_v9/NEXT_EXPERIMENT_PROPOSAL_TH.md)


**ล่าสุด — ตรวจคะแนนหลัง leaf รุ่น8เสร็จแล้ว:** 16กรณีจาก32score bundles เฉพาะDanmini/Ecobee→Ennio fold04/seed44 พบbenign score shiftและcommon TCP/UDPทับซ้อนกับbenignEnnio การเพิ่มจุดตัดลดFPแต่RF11oracleTCPเหลือ0/89ครบ8กรณี จึงยังไม่แก้ด้วยcutoff/leafอย่างเดียว ขั้นถัดไปตรวจfeaturesของกลุ่มFPและTCP/UDPที่พลาดก่อนกำหนดการทดลองปัจจัยเดียว ไม่fit/inferenceใหม่ ไม่แก้dataset/AE/โมเดล/cutoffเดิม ไม่เปิดoutertest หัวข้อความเสถียรยังไม่ปิด อ่าน [สรุป](./results/score_shift_v8/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/score_shift_v8/EXPERIMENT_REPORT_TH.md)


## ล่าสุด: ข้อ2รุ่น7เสร็จแล้ว — leaf5/20ยังไม่ผ่าน

Single-factor conditionalpilotบนfold04seed44/fit3rotationเดิม คงactualrows/115features/300trees/maxdepth20/maxfeaturessqrt/classweight/seed เปลี่ยนเฉพาะmin_samples_leafจาก1เป็น5/20 ไม่เพิ่มsampleweights ฝึก40modelsและทำนายใหม่80bundles ประเมิน80candidateroutesพร้อม80refoutcomesเดิมครบแล้ว ไม่มีcandidateผ่านทั้งBinary/RF11 ไม่แทนโมเดลเดิม/ขยายseeds หัวข้อความเสถียรยังไม่ปิด

FPRเฉลี่ยheldของBinary baseline8.59%→leaf5 9.59%/leaf20 9.22%; FN1,708→2,011/2,470 RF11baseline8.52%→9.07%/9.12%; FN2,209→2,331/2,476 แม้RF11AUCบางcommonTCP/UDPดีขึ้นเล็กน้อย แต่operatingpointผลแย่ลง ไม่ใช้AUCหรือtypeF1ดีขึ้นชดเชยFPR/Recallguards ตัวเลขเป็นinnerfit3ใน1stressfold ไม่ใช่fullfit5/C4

ผ่าน8tests ตรวจ40models/parametersต่างเฉพาะleaf,12,000treesมีleafขั้นต่ำตามค่าตั้ง,80scores/rows/masksตรงv6,400calibrationgroups,2,640classcountrecords,40typeF1checks,80refmetricsexactcopy/guardsเดิมและAUCเทียบsklearn416ครั้ง Dataset25/89และผลv6/v4คงเดิม ไม่มีAE/โมเดลเต็ม/cutoffเดิม/testchange ขั้นถัดไปควรวินิจฉัยDanmini→EnnioและEcobee→Ennioด้วยคะแนน/feature/แถวFPที่มี ก่อนเลือกปัจจัยใหม่ อ่าน [สรุป](./results/rf_leaf_v7/SUMMARY_SIMPLE_TH.md), [รายงาน](./results/rf_leaf_v7/EXPERIMENT_REPORT_TH.md) และ [protocol](./RF_LEAF_V7_PROTOCOL_TH.md)

## ล่าสุด: ขั้น1รุ่น6เสร็จแล้ว — โครงสร้างผ่าน คุณภาพยังไม่ผ่าน

นำร่องfold04/seed44เพียง1งาน stress-testแบบเลือกใหม่:5held×4calchoices=20directionsต่อfamily/arm รวม80evaluations ใช้10uniquefitsets/40modelsโดยreusev4เดิม20และfitเพิ่ม20 ทำนายfull-deviceใหม่60ชุด/reuse20ชุด ทุกrouteใช้model/cutoffของตัวเอง Commonunmatchedตรึงเป็นintersectionข้าม4fit3rotationsของheld นับtargetcoverageตามuniqueheld ไม่ใช่จำนวนrotations ไม่ได้poolrawscoresคนละโมเดล

ไม่มีcandidateผ่านครบทั้งBinary/RF11: FPRเฉลี่ยheld baseline/weighted Binary8.59/7.99%, RF118.52/8.07% deviceFPRเกิน1.2%ใน7/8/9/10จาก20directionsตามลำดับ เป็นinnerfit3stresspilot ไม่ใช่ผลโมเดลเต็มfit5/C4 การเพิ่มdirectionsไม่ใช่การปรับโมเดลให้ดีขึ้น และcalrotationเปลี่ยนfitcompositionด้วย

ผ่าน9testsและตรวจซ้ำ40models,80scorebundles,400calibrationgroups,2,640classcountrecords,20fit-onlyweights,20commonintersectionchecks,40present-classF1และ20legacyv4exactreproductions Dataset25/89ไฟล์และv4/v5/pairedเดิมไม่เปลี่ยน ไม่แก้AE/โมเดลเต็ม/thresholdเดิม/outertest ขั้น1ออกแบบและpilotเสร็จ หัวข้อความเสถียรยังไม่ปิด ขั้นต่อไปคือทดลองปรับการฝึก/คะแนนRFแบบจำกัดด้วยvalidationกรอบนี้ก่อนขยายfolds/seeds อ่าน [สรุป](./results/rf_rotation_v6/SUMMARY_SIMPLE_TH.md), [รายงาน](./results/rf_rotation_v6/EXPERIMENT_REPORT_TH.md) และ [protocol](./RF_ROTATION_V6_PROTOCOL_TH.md)

## ล่าสุด: จับคู่โมเดลfit2/fit3จากผลเดิมเสร็จ — ยังไม่ปิดหัวข้อความเสถียร

ตรวจ60คู่/120โมเดลในfolds01/04/05 seed44 ยืนยันactualfit2nestedในfit3, แถวheld/sourcecalibrationตรงทุกแถว, parameters/seedเหมือนกัน และตรึงcommon-unmatchedจากfit3referenceเดียวกันทั้งคู่ Binarybaseline TCP AUC0.7521→0.8972, UDP0.7660→0.8853; RF11baseline0.7554→0.9042และ0.7691→0.9003 Weightedมีแนวโน้มเฉลี่ยเช่นเดียวกัน ดีขึ้น10–12/15คู่ต่อtargetclass ไม่ทุกคู่ การเพิ่มdeviceเพิ่มจำนวนแถวด้วยจึงยังแยกสองสาเหตุเชิงเหตุผลไม่ได้

พบoperating-point transferร่วมด้วย เช่นRF11baseline Ecobee sourceFN223,625/859ในfit2/fit3 แต่diagnostic oracleFN367/59 ใช้targetbenignซ้ำไม่ใช่holdout/cutoffใช้งาน ภายใต้งบtarget1% commonTCP/UDP Recallยังจำกัด จึงแนะนำรักษาfit3เป็นbenchmarkและออกแบบการเลือก/calibrationที่ไม่ลดfitเหลือ2อย่างเดียว ก่อนปรับคะแนนและขยายseeds

ผ่าน5tests ตรวจ120models/15nestedrow-reference rounds/30sharedweightchecks/1,200benigngroups/10,560classcounts และAUCเทียบsklearn432ครั้ง ข้อมูล25/89ไฟล์และผลv4/v5เดิมไม่เปลี่ยน ไม่มีfit/inference/testใหม่ อ่าน [สรุป](./results/fit_device_comparison_v1/SUMMARY_SIMPLE_TH.md), [รายงาน](./results/fit_device_comparison_v1/EXPERIMENT_REPORT_TH.md) และ [protocol](./FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md)

## ล่าสุด: ข้อ1–2 รุ่น5เสร็จแล้ว — ยังไม่ปิดหัวข้อความเสถียร

ตรึง protocol/source/runtime/splits ก่อนfit ใช้2fit/2calibration/1evaluationภายในtrain5 อุปกรณ์ เทียบจุดตัดone/twoบนโมเดลfit2เดียวกัน ฝึกครบ60RFใน3folds01/04/05 seed44 เลือกcandidateที่ผ่านและมีประโยชน์0/3ทั้งBinary/RF11 จึงไม่เปิดขั้น3seeds42/43ตามเกณฑ์ก่อนรัน ไม่fallbackbaselineราวกับผ่านคุณภาพ งานทดลองจบแต่ปัญหายังไม่แก้สำเร็จ

ภายในfit2controlนี้ Binary baseline FPRเฉลี่ย22.2937→2.7148%, FN2,878→3,838; weighted22.0436→2.4572%, FN2,450→3,485 RF11 baseline21.6564→3.1220%, FN308,992→310,341; weighted20.9210→1.6502%, FN382,707→384,053 ตัวเลขนี้ไม่ใช่ผลโมเดลเต็มfit5 ห้ามเทียบข้ามกับv4fit3เพื่ออ้างผลcalibrationเพียงอย่างเดียว พบunmatchedTCPบนDanmini Binary weighted82/89→0/89 และRF11baseline UDP87/107→0/107 บางอุปกรณ์ยังFPRสูง

ผ่านtestsใหม่9และregression10+5 ตรวจ60models,15disjointsplits/reference masks,30weights,600two-device calibrationgroups,30present-classF1 และ6selections/expansionruleซ้ำ ยืนยันdataset25/89ไฟล์และv3/v4/diagnosticเดิมไม่เปลี่ยน ไม่แก้AE/โมเดลเต็ม/thresholdเดิม/outertest อ่าน [สถานะหัวข้อ1](./TOPIC1_STATUS_TH.md), [สรุป](./results/rf_multical_v5/SUMMARY_SIMPLE_TH.md), [รายงาน](./results/rf_multical_v5/EXPERIMENT_REPORT_TH.md) และ [protocol](./RF_MULTICAL_V5_PROTOCOL_TH.md)


## ล่าสุด: ตรวจการถ่ายโอนจุดตัดระหว่างอุปกรณ์ — ยืนยันปัญหาและข้อแลกเปลี่ยน

ตรวจคะแนนที่บันทึกไว้ของ 60 inner models จาก 15 รอบใน folds01/04/05 seed44 เปรียบเทียบต้นทาง/ปลายทางด้วยโมเดลเดียวกันซึ่ง fit3 อุปกรณ์ พบต้นทางผ่านงบ 1% ทุก benign block 300/300 แต่ปลายทาง FPR เกิน 1.2% Binary 7/15 และ RF11 8/15 รอบ ทั้ง baseline/weighted ตัวอย่าง Danmini→Philips: Binary baseline FPR 86.4654%, RF11 baseline 77.3625% เป็นผลโมเดลย่อย ไม่ใช่โมเดลเต็ม fit5

Diagnostic target-benign oracle คุม FP ทุก block <=1% ได้โดยใช้ benign ปลายทางซ้ำ จึงไม่ใช่ผล holdout และไม่นำ threshold ไปใช้ เมื่อยกจุดตัด RF11 baseline/weighted บน Philips พบ unmatched TCP 85/85→0/85 และ UDP 101/103→0/103 แม้ Recall รวมยังเกือบ100% ข้อค้นพบนี้ชี้ว่าต้องตรวจ FPR transfer ควบคู่ novel-input Recall ก่อนทดลอง calibration หลายอุปกรณ์ ไม่อ้างว่าปรับ cutoff เพียงอย่างเดียวแก้ได้

ผ่าน tests ใหม่ 5 รายการ ตรวจซ้ำ 60 คู่คะแนน/โมเดล, 600 กลุ่ม benign ต้นทาง+oracle, 2,640 class-count records, AUC เทียบ sklearn 100 ครั้ง และ KS เทียบ scipy 60 ครั้ง ยืนยันผล/โมเดลรุ่น4และ dataset25/89ไฟล์ไม่เปลี่ยน ไม่มี fit/inference ใหม่ ไม่มี outer test และไม่เปลี่ยน cutoff เดิม อ่าน [รายงานพร้อมกราฟ](./results/threshold_transfer_diagnostics_v1/SUMMARY_SIMPLE_TH.md) และ [protocol](./THRESHOLD_TRANSFER_DIAGNOSTIC_PROTOCOL_TH.md)

## ล่าสุด: วิธีเลือกข้ามอุปกรณ์ภายใน train รุ่น 4 — นำร่องเสร็จ ยังไม่ใช้แทนเดิมโดยรวม

ทดลอง folds 01/04/05, seed 44 รวม 15 inner splits และ 60 RF ใหม่ หมุน 5 อุปกรณ์เดิมใน train โดยแยก 3 fit / 1 benign calibration / 1 full-device evaluation เลือก baseline/weighted จาก inner results เท่านั้นและตรึงครบก่อนเทียบ development results ของโมเดลเต็มเดิม คงค่าตั้ง RF ที่เคยเลือกจาก VM จึงยังไม่ใช่การค้นค่าตั้งใหม่ทั้งหมดภายใน train

ทุกงานเลือก baseline ทั้งสองแขน เพราะ weighted ยังไม่ผ่าน FPR และบางงาน Recall guard การกลับ baseline ไม่ได้หมายความว่า baseline ผ่าน inner FPR พบปัญหาถ่ายโอนทั้งสองรุ่น โดยเฉพาะ Danmini→Philips ในโมเดลย่อยที่ฝึก 3 อุปกรณ์ ผลบน 3 งานเดียวกัน RF11 FN 43,678→7,515 และ FPR 0.4207→0.4149% แต่ Binary FN 1,203→30,335 และ FPR 0.3460→0.4035% เกณฑ์หลักผ่านทั้งคู่ 2/3 เท่าเดิม ยังไม่ขยาย 27 งานหรือแทนโมเดลเดิม

ผ่าน tests 10 รายการ ตรวจโมเดล 60 ตัว, การแยกอุปกรณ์/กลุ่ม input 15 รอบ, calibration 300 กลุ่ม, จำลองผลเลือกซ้ำ 6 ครั้ง และเทียบผลภายนอกตรงเดิม 396 records ตรวจ SHA dataset ต้นทาง 25/25 และ CSV 89/89 ตรงเดิม โมเดล/ผลรุ่น 3 ไม่เปลี่ยน ไม่แก้ AE และไม่ประเมิน outer test เพิ่ม อ่าน [สรุป](./results/rf_inner_device_v4/SUMMARY_SIMPLE_TH.md), [รายงาน](./results/rf_inner_device_v4/EXPERIMENT_REPORT_TH.md) และ [protocol](./RF_INNER_DEVICE_V4_PROTOCOL_TH.md)

## ล่าสุด: ทดลอง RF pattern weighting v3 ครบ 9 งาน — ยังไม่แทน baseline

ฝึกใหม่18RFบนfolds01/04/05×seeds42–44 ใช้actual training rowsเดิม1,406,310 instances ถ่วงความถี่patternเฉพาะtrainภายในfileน้ำหนัก0.25–4/mean1 เลือกweighted7/9งานแต่ละRFแขนบนVMพร้อมnovel/typeguardsแล้วตรึงก่อนcalibration ใช้C4เดิมทุกโมเดล Binaryที่เลือกFN32,327→2,921,FPR0.4102→0.3719% แต่worstFPR3.1242%และnovelguardไม่ผ่าน3/9 RF11ที่เลือกFN88,325→124,416,unmatchedUDPplain97.11→95.53% Originalgateผ่านทั้งคู่4/9เท่าเดิม เก็บbinaryเป็นcandidateพัฒนาต่อ แต่ยังไม่แทนbaseline/ขยาย27/ปรับAEหรือtest อ่าน [สรุป](./results/rf_pattern_v3/SUMMARY_SIMPLE_TH.md) และ [รายงาน](./results/rf_pattern_v3/EXPERIMENT_REPORT_TH.md)

## ล่าสุด: ทดลอง threshold transfer รุ่น 2 ครบแล้ว — ยังไม่แทน baseline

ใช้ RF เดิมครบ 27 งาน nested calibration-only recipe selection 324 contexts ตรึง selections ก่อน outer evaluation ผ่าน gate เดิมทั้งสองแขน 10→18/27; held mean FPR binary 0.4040→0.1593%, RF11 0.3566→0.1416% แต่ FN เพิ่ม 1,145/3,958 evaluation instances และ RF11 unmatched TCP/UDP Recall ลดเป็น 17.17/12.62% worst held FPR ยัง 4.1885/3.7235% และ maximum score-group sensitivity ไม่ลด จึงเก็บเป็นผลทดลอง ไม่เปลี่ยน baseline และยังไม่เริ่มขั้นปรับ RF/AE อ่าน [สรุป](./results/threshold_transfer_v2/SUMMARY_SIMPLE_TH.md) และ [รายงาน](./results/threshold_transfer_v2/EXPERIMENT_REPORT_TH.md)

## ล่าสุด: วัดเพิ่มเติม 4–6 เสร็จแล้ว

ROC/PR/AP ครบ 27 งานและตรวจ exact overall curves 243 กราฟกับ sklearn; ประเมิน rf_train ทุกแถวของ 5 งานที่มีปัญหา รวม 759,900 evaluation instances พร้อม AE fit/stop และตรวจ training identities 15 ชุด; คำนวณช่วงสำรวจความไม่แน่นอนแบบจัดกลุ่ม 192 ช่วงและ paired contrasts 18 รายการ ไม่มี fit/refit/dataset/cutoff change/outer test เกณฑ์เดิมและผล gate 10/27 ยังเหมือนเดิม อ่าน [สรุป](./results/multidevice_measurements_4_6_v1/SUMMARY_SIMPLE_TH.md) และ [รายงาน](./results/multidevice_measurements_4_6_v1/MEASUREMENTS_REPORT_TH.md)

## ล่าสุด: วัดเพิ่มเติม 1–3 ครบแล้ว ก่อนทดลองปรับรุ่น

แยก AE increment ที่ RF cutoff คงเดิม, ตรวจ cutoff-neighbor groups ครบ 27 งาน และแยก matched/unmatched เทียบ actual RF/AE fit/stop references ทั้งสอง precision ผ่าน unit tests 11 และ independent recounts ดู [สรุป](./results/multidevice_measurements_v1/SUMMARY_SIMPLE_TH.md) และ [รายงาน](./results/multidevice_measurements_v1/MEASUREMENTS_REPORT_TH.md) ไม่มี fit/refit/actual threshold change/dataset change/outer test ใหม่

## ล่าสุด: ข้อ 1–2 เสร็จครบ 27 development jobs และวิเคราะห์ FP/FN

ตรวจและเก็บผลครบ 27/27 งานด้วย batch lock เดิม ไม่ประเมิน outer test ไม่ปรับสถาปัตยกรรมหรือเกณฑ์หลังเห็นผล ตรวจทุก archive, source identity 25/89 และโมเดลเดิมผ่าน วิเคราะห์ตัวอย่างผิด 9,630 รายการและ inference บน actual training samples โดยไม่ refit เพิ่ม พร้อมกราฟ 5 รูปที่ตรวจภาพแล้ว

C4/RF-only held FPR เฉลี่ยรายอุปกรณ์ binary 0.4040% / RF11 0.3566% แต่ worst blocks 7.1447% / 4.6394% ผ่าน gate ทั้งสองแขน 10/27 งาน class issue สำคัญ mirai_udpplain และ AE+RF11 มีประโยชน์กระจุกในบางงาน ต้องรายงาน tradeoff/ความแปรปรวน ไม่อ้างพร้อม deployment อ่าน [สรุป](./results/multidevice_development_analysis_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/multidevice_development_analysis_v1/DEVELOPMENT_REPORT_TH.md)


## ล่าสุด: เตรียมโปรแกรมคิว 27 งานและพื้นที่แล้ว — ยังไม่เริ่มทดลองเต็ม

เพิ่ม run_multidevice_batch.py และ multidevice_batch_v1 แยกจาก implementation ที่ล็อกเดิม รองรับ serial subprocess/resume/verified archive/restore/summary และ outer test หลัง freeze ด้วย explicit flag เพิ่ม ผ่าน tests ใหม่ 20 + regression 37; synthetic development/outer end-to-end และ interruption/recovery ผ่าน ล็อกใหม่ 30 ไฟล์ต่อจาก base lock 130 เดิม

จัดแคชเก่าที่สร้างซ้ำได้ 40 ไฟล์เป็น content-addressed gzip ตรวจคลายตรงทุกไบต์ก่อนลบสำเนาแคชเดิม D ว่างประมาณ 17.24 GB เทียบประมาณการรวม outer test 13.27 GB รวม reserve แล้ว Dataset ต้นฉบับ 25/25 และ CSV 89/89, old model seals/completions และ latest Pilot core/report ผ่าน ไม่มีการฝึกจริง/ประเมิน test จริงในรอบนี้ สถานะ prepared_not_executed 0/27 อ่าน [สรุป](./results/multidevice_batch_checks_v1/SUMMARY_SIMPLE_TH.md) และ [คู่มือพร้อมคำสั่ง](./results/multidevice_batch_checks_v1/BATCH_READINESS_REPORT_TH.md)

## ผลก่อนหน้า

## ล่าสุด: Pilot หลายอุปกรณ์ fold_01/seed_42 เสร็จแล้ว

ผู้ใช้สั่ง “ทำต่อได้เลย” หลังขั้นพัฒนา จึงรัน Pilot จริงหนึ่งงานโดยไม่เปิด test ตาม implementation lock เดิม เลือก RF binary/RF11 depth 20 leaf 5 และ AE 115→64→16→64→115 จาก candidates เดิม ใช้ RF rows เดียวกัน 177,640 และ shared AE/scaler ที่ฝึกจากห้า train devices ตรึงโมเดลก่อน primary และ C1 ก่อน secondary ตามลำดับ

ตรวจผลซ้ำ 1,560 detection points / 2,220 group constraints ผ่าน และ fresh-process roundtrip/old model seals/25 dataset source SHA-256 ผ่าน C4 ผ่าน engineering gate ทั้งสองแขน: worst held-block FPR binary 1.067887%, RF11 1.144165%; worst device aggregate 0.533821% / 0.488065%; Recall drop อยู่ในงบ แต่ final C4 บน Philips model-validation มี FPR binary 3.935745% / RF11 1.104200% จึงต้องเปิดเผยข้อจำกัดและยังไม่อ้าง deployment readiness

RF11 raw argmax accuracy: Philips 99.617995%, Ecobee 99.731539%, Provision 737 99.113563% C4 ลด FP รวมสอง held sets ของ RF11 จาก C1 283→175 แต่เพิ่ม FN 65→108 การเพิ่ม AE ใน OR จุดหลักไม่เพิ่มประโยชน์สุทธิ ไม่ปรับโมเดล/threshold หลังเห็นผล ไม่เปิด test/รันคิวเต็ม/เชื่อมเว็บ อ่าน [สรุปเข้าใจง่าย](./results/pilot_multidevice_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/pilot_multidevice_v1/MULTIDEVICE_PILOT_REPORT_TH.md)

ระหว่างรันมีพื้นที่ D เหลือประมาณ 1 GB จึงเก็บ raw64 caches เก่าที่ completion manifest ระบุ reconstructible/excluded เป็น gzip lossless ตรวจ decompression SHA-256 ตรงก่อนนำไฟล์แคชเดิมออก Dataset/extracted CSV/โมเดล/scores/metrics ไม่เปลี่ยน ดู [แคชและการกู้คืน](./results/archived_numeric_cache_v1/README_TH.md) ก่อนขยายหลาย folds ต้องเตรียม runner คิวเต็มและพื้นที่/นโยบายแคชก่อน

## ผลก่อนหน้า: พัฒนา runner และทดสอบ 5/1/2/1 ตามขั้น 1–2

เพิ่มโปรแกรมแยก run_multidevice.py, multidevice_v1/, tests_multidevice_v1/ และ configs/multidevice_runner_v1.json ตาม [Implementation protocol](./MULTIDEVICE_IMPLEMENTATION_PROTOCOL_TH.md) ไม่แก้ source ที่ผูกกับ binary/multiclass/development ผลเดิม รองรับ paired RF binary/RF11 + shared AE, model seal ก่อน calibration, C1 seal ก่อน secondary, C1–C4/E1–E5, blocked gap, class/behavior metrics, overlap และ Pilot gate

ผ่าน tests ใหม่ 24 และ regression เดิม 37 รวม 61 รายการ Synthetic end-to-end ฝึกเฉพาะ fixture จำลองและทวนผล 1,560 จุด + 2,220 group constraints ผ่าน สร้าง row manifests จริงจาก metadata ครบ 27 งานใน results/multidevice_preparation_v1/ ล็อก 130 source/config/runtime/row files Pilot แรกเตรียม RF train 177,640, AE fit 73,110 และ AE stop 19,530 แถว โดยยังไม่ใช้ features จริงฝึก/เลือกเกณฑ์และไม่มี results/pilot_multidevice_v1

ตรวจ dataset ต้นทาง 25/25 ไฟล์ protocol เดิม และโมเดล binary Pilot/27 benchmark jobs/multiclass Pilot/sensitivity เดิมไม่เปลี่ยน ขั้นถัดไปคือเริ่ม Pilot fold_01/seed_42 หนึ่งงานตามแผนใหม่แล้วพิจารณา gate ไม่เริ่มคิว 27 งาน/test/เว็บอัตโนมัติ อ่าน [สรุปเข้าใจง่าย](./results/multidevice_implementation_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมวิธีใช้](./results/multidevice_implementation_v1/IMPLEMENTATION_REPORT_TH.md)

## ผลก่อนหน้า: ตรวจ provenance เพิ่มและเตรียม multi-device calibration

เอกสาร N_BaIoT_dataset_description_v1.txt ใน dataset ตรงกับต้นฉบับ UCI ทุกไบต์ ยืนยันสายอ้างอิงตัวสกัดไป Kitsune/AfterImage ตรวจโค้ดผู้เขียนสี่รุ่นโดยตรึง commit ตั้งแต่ foundation ปี 2018 ถึงรุ่นปัจจุบัน พบ public vector 100 ค่าต่างจาก CSV 115 คอลัมน์ และ update path เริ่ม stream ด้วยเวลาปัจจุบัน จึงยังไม่ยืนยันที่มาของค่า epoch-like หรือ initialization bug ไม่มี pcap/extractor รุ่นที่สร้าง CSV ใน dataset ที่ได้รับ อ่าน [รายงานที่มา](./results/hhjit_provenance_multidevice_v1/PROVENANCE_REPORT_TH.md)

จัดทำ [แผนเกณฑ์หลายอุปกรณ์](./MULTIDEVICE_CALIBRATION_PLAN_TH.md) แยกจาก source/protocol เดิม ใช้ 5/1/2/1 โดยรักษา test/model-validation/primary threshold ของ multiclass split เดิม เพิ่ม secondary จาก original train ตามกฎล่วงหน้า ทุก fold ครอบคลุมคลาสครบและห้า train มีทุกคลาสรวม คิว 27 งานยัง planned_disabled ไม่มี row samples/runner ฝึกจริงรุ่นใหม่

เปรียบเทียบ C1 รุ่นเดียว, C2 pooled, C3 ทุกอุปกรณ์, C4 ทุกอุปกรณ์/ทุก benign block (primary) พร้อม direct OR/AND FPR constraint และ blocked gap 1,000 แถว ทดสอบตัวต้นแบบคะแนนจำลอง 14 รายการผ่าน ตรวจ metadata 27 jobs และ support/gap 90 ชุด กลุ่มเล็กที่สุดเหลือ 1,622 แถว ขั้นต่อไปต้องพัฒนา runner รองรับ train=5 และ synthetic end-to-end ก่อนเริ่ม Pilot หนึ่งงานเพื่อประเมิน gate ไม่เริ่ม full benchmark จากการเตรียมนี้ dataset 25/25 ไฟล์และโมเดลเดิมครบไม่เปลี่ยน อ่าน [สรุปเข้าใจง่าย](./results/hhjit_provenance_multidevice_v1/SUMMARY_SIMPLE_TH.md) และ [ผลเตรียมแผน](./results/hhjit_provenance_multidevice_v1/PREPARATION_REPORT_TH.md)

## ผลก่อนหน้า: ตรวจ precision และ threshold transfer ตามขั้น 1–2 เสร็จแล้ว

ทำตาม [protocol development ใหม่](./DEVELOPMENT_PRECISION_THRESHOLD_PROTOCOL_TH.md) แยกจากงานที่ล็อกเดิม อ่าน float64 จาก 78 CSV ของ train/validation และยืนยัน input เดิมครบ 2,151,721 แถว ฝึก sensitivity RF11 สองตัวด้วยแถว/ค่าตั้ง RF เดิม ไม่ฝึก AE เพิ่ม ผล scale ก่อน cast มีชื่อถูก 91.500869%/88.604889% และปิด HH_jit มีชื่อถูก 80.369117%/88.591729% (Philips/Ecobee) ต่ำกว่า RF11 reference 99.666872%/99.761089% จึงไม่ใช้ทั้งสองวิธีแทนของเดิม

ตรวจต้นทาง UCI/บทความ/โค้ดผู้เขียนแล้ว ยืนยันความหมาย HH_jit ได้ แต่ยังไม่ยืนยัน extractor commit หรือที่มาของค่า epoch-like จึงไม่สรุปว่าเป็น label ผิดหรือบั๊กของ dataset การแก้ float32 equality ด้วย scaler นี้ทำได้แต่ TCP ยังแย่แม้บน train การไม่มี input conflict ไม่รับรองว่าโมเดลจะเรียนรู้ได้

เกณฑ์ RF11 เดิม 0.10 ให้ FPR Philips/Ecobee 2.428099%/0.663464%; exact benign-only cutoff จาก Ecobee เพิ่ม Philips เป็น 2.719699% จึงไม่ใช่ grid อย่างเดียว เกณฑ์เข้มขึ้นคุมค่าเฉลี่ยทั้งสองชุดย้อนหลังได้แต่เพิ่ม FN และ blocked sensitivity บางช่วงยัง FPR >4% ไม่แก้ threshold ที่บันทึกเดิม

ผ่าน tests เพิ่ม 8 รายการ ตรวจ detection ซ้ำอิสระ 264 จุดและตรวจการกัน held blocks 180 records Dataset ต้นฉบับ 25/25 ไฟล์ binary Pilot/27 benchmark jobs และ multiclass Pilot models ไม่เปลี่ยน ไม่มี test inference เพิ่ม อ่าน [สรุปเข้าใจง่าย](./results/development_precision_threshold_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานละเอียดพร้อมกราฟ](./results/development_precision_threshold_v1/DEVELOPMENT_REPORT_TH.md) ขั้นถัดไปให้คง reference ตรวจ provenance และเตรียม calibration sensitivity หลายอุปกรณ์ก่อนพิจารณาส่วนขยายเต็ม

## ผลก่อนหน้า: Pilot RF binary เทียบ RF 11 คลาสเสร็จแล้ว

ดำเนินการตามคำสั่งผู้ใช้ให้เตรียมแผนและทดลอง Pilot ก่อนพิจารณารันเต็ม ล็อก protocol ใหม่แยกจากงานเดิม ใช้ fold_01/seed_42 บน multiclass splits และ RF training rows เดียวกัน 217,168 แถว ฝึก AE ใหม่ตาม split นี้ด้วยรูปแบบเดิมและใช้ร่วมทั้งสองแขนทดลอง ไม่มีการเปิด test features/predictions เพิ่มใน Pilot นี้ ผล binary benchmark ที่เคยเห็นก่อนหน้าได้รับการเปิดเผยใน protocol ว่าผลรอบนี้เป็น exploratory development

ความถูกต้องของชื่อแบบเลือกคะแนนสูงสุด: Philips 99.666872%, Ecobee 99.761089%; เมื่อใช้เกณฑ์แจ้งเตือนแล้วเลือกชื่อ: 99.311354% และ 99.765037% ตามลำดับ RF 11 คลาสลด FPR จาก 4.154303% เป็น 2.428099% บน Philips และจาก 0.869366% เป็น 0.663464% บน Ecobee แต่ FN เพิ่มจาก 4 เป็น 12 ในแต่ละชุด การเพิ่ม AE ไม่ได้เพิ่มการตรวจพบสุทธิที่จุดหลัก

พบว่า input float32 ทำความต่างบางค่าของ TCP/UDP หายไป ทั้งที่ fingerprint ต้นฉบับ float64 ไม่มีความขัดแย้งข้าม label ใน train/validation ที่ตรวจ จัดเก็บตัวอย่างตรวจย้อนถึง CSV และเพดาน accuracy ภายใต้ input นี้แล้ว ข้อค้นพบไม่ใช่หลักฐานว่า label ผิด และไม่ได้แก้ dataset

ผ่าน 37 tests และตรวจอิสระครบ 60 จุดตรวจจับ พร้อมทวนรายคลาส การโหลดโมเดลกลับ source/config 76 ไฟล์ dataset ต้นทาง 25/25 ไฟล์ และโมเดล binary เดิมครบ อ่าน [สรุปเข้าใจง่าย](./results/pilot_multiclass_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/pilot_multiclass_v1/MULTICLASS_PILOT_REPORT_TH.md) ขั้นถัดไปควรตรวจความละเอียด input และความเสถียรของเกณฑ์บน development data ก่อนรันส่วนขยายครบ 27 งาน ยังไม่เลือก deployment model หรือเชื่อมเว็บ

## วิเคราะห์สาเหตุจาก train/validation เสร็จแล้ว

ตรวจ AE history 54 candidates, frozen selected models 27 งาน และ validation ทั้งสองครบ 54 บริบท สร้างกราฟ 6 ชุดและตรวจตัวอย่าง benign RF FP 255 รายการซ้ำผ่าน อ่าน [รายงานวินิจฉัย](./results/development_diagnostics_v1/DIAGNOSTIC_REPORT_TH.md) ข้อค้นพบหลักคือ error ของ Gafgyt TCP/UDP ต่ำกว่าจุดแจ้งเตือนมาก ขณะที่ RF มีการถ่ายโอน cutoff ที่คุม FPR ได้ต่างกันระหว่างอุปกรณ์ ไม่แก้ dataset/โมเดล/threshold เดิมและไม่ใช้ test features/predictions เพิ่ม

## ผล Benchmark: เสร็จครบ 27/27 งาน

ผู้ใช้สั่งเริ่มขั้น Benchmark หลังเตรียมแผนแล้ว รันคิวหลักครบ 9 อุปกรณ์ × seeds 42,43,44 ไม่มีงานล้มเหลว ตรวจผลใน process แยกครบ 405 จุดและ overlap อีก 108 checks ผ่าน ตรวจ source/config lock 277 ไฟล์ยังตรงเดิม dataset ต้นทาง 25/25 ไฟล์และโมเดล Pilot ไม่เปลี่ยน อ่าน [รายงานฉบับเต็ม](./results/benchmark_binary_v1/summary/BENCHMARK_REPORT_TH.md)

ผลหลักที่งบ FPR validation 1% เฉลี่ยอุปกรณ์: RF Recall 99.989560%, FPR 1.855715%; AE Recall 55.112589%, FPR 2.131575%; OR Recall 99.989574%, FPR 2.138609% OR เพิ่มการตรวจพบสุทธิ 3 ครั้ง แต่เพิ่ม FP สุทธิ 1,708 ครั้งจากการประเมิน 27 งานรวมกัน ยังไม่พบประโยชน์พอเสนอ OR แทน RF ในการทดลองนี้

ผลอยู่ใน results/benchmark_binary_v1/summary/ และ artifacts แยก fold/seed/attempt ครบทุกงาน ยังไม่เลือก deployment model ไม่รันส่วนขยายครบ 27 งาน และไม่เชื่อมเว็บ ส่วน RF 11 คลาสมีผล Pilot ล่าสุดแยกด้านบน recording independence ยังไม่ยืนยัน รายละเอียดการเตรียมและผลก่อนหน้านี้ด้านล่างเป็นประวัติ

## เพิ่มเติม: เตรียม Benchmark ข้อ 1–2

เพิ่ม BENCHMARK_PROTOCOL_TH.md, configs/benchmark_binary_v1.json และ run_experiment.py สำหรับ prepare/verify/run/resume/summarize พร้อมแยก fit-development ออกจากการเปิด test ด้วย artifact seal มีคิวหลัก binary 27 งานและคิวสำรองสำหรับ binary บน multiclass splits อีก 27 งาน โดยยังไม่รันการทดลองจริง ไม่ฝึกข้อมูลจริงใหม่ และไม่เปลี่ยน dataset หรือ architecture

ตรวจด้วยข้อมูลจำลองทั้ง pipeline รวมเปลี่ยน test แล้ว models/scaler/thresholds ไม่เปลี่ยน, ปฏิเสธ test ก่อน seal, ตรวจ hashes ก่อน resume และสรุปเมื่อครบ grid เท่านั้น ผลตรวจและข้อจำกัดอยู่ใน [PREPARATION_REPORT_TH.md](./results/benchmark_checks_v1/PREPARATION_REPORT_TH.md) หลักฐานล็อกอยู่ใน results/benchmark_preparation_v1/protocol_lock.json

คำสั่งที่ใช้ได้ตอนนี้: ใช้ Python environment nongpla เรียก `run_experiment.py verify` เพื่อตรวจ lock โดยไม่โหลด dataset features ส่วน `run_experiment.py run --execute` เป็นการเริ่ม Benchmark จริงในขั้นถัดไป ไม่ได้เรียกในรอบเตรียมนี้ รายละเอียดสถานะ 22 ตุลาคมด้านล่างคงไว้เป็นประวัติ

**ผล Pilot วันที่ 22 ตุลาคม:** exploratory pilot ตาม PILOT_OVERLAP_ADDENDUM_TH.md เสร็จแล้วใน `results/pilot_binary_v1/` ฝึก RF binary + AE จริง เลือก candidate และ calibrate thresholds เฉพาะ train/validation ไม่มีการอ่าน test features ในรอบ Pilot โหลดโมเดลกลับตรวจผ่าน อ่าน [รายงาน Pilot](./results/pilot_binary_v1/PILOT_REPORT_TH.md) ผล audit/smoke และสถานะหยุดก่อนเริ่ม Pilot ด้านล่างเป็นประวัติเดิม

**การตรวจล่าสุดหลังผู้ใช้เปลี่ยน dataset:** ชุดใหม่อยู่ใต้ `DatasetsIoTBotnet/detection+of+iot+botnet+attacks+n+baiot/` มี benign CSV 9 ไฟล์และ RAR 16 ไฟล์ คลายลง `results/new_dataset_recheck_v1/extracted_dataset/` เพื่อการตรวจโดยไม่แก้ต้นฉบับ ยืนยัน SHA-256 ของ CSV ทั้ง 89 ไฟล์ตรงกับเนื้อหาชุดเดิมทั้งหมด และอ่านเทียบช่วงซ้ำทั้งช่วงจากสำเนาที่เพิ่งคลายแล้ว ปัญหาซ้ำจึงยังอยู่ ดู [ผลตรวจชุดใหม่และหลักฐาน](./results/new_dataset_recheck_v1/RECHECK_TH.md) ผลเชิงข้อมูลด้านล่างยังใช้กับเนื้อหาเดียวกัน แต่พาธข้อมูลเก่าที่ผู้ใช้ลบไม่ใช่พาธนำเข้าปัจจุบัน

อ่าน PLAN_TH.md, MULTICLASS_PLAN_TH.md, IMPLEMENTATION_CHECKLIST.md และ WEBAPP_PLAN_TH.md แล้ว เริ่มจาก audit ตาม M1 และสร้างโค้ดพื้นฐาน RF/AE โดยยังคงแผนหลักเดิม ไม่มีการเปลี่ยน split เพื่อให้ผลโมเดลดีขึ้น

## ผลที่ทำจริง

| รายการ | ผล |
| --- | --- |
| ข้อมูลต้นทางสำหรับ ML | `DatasetsIoTBotnet/` โฟลเดอร์นี้เท่านั้น |
| CSV ข้อมูล | 89 ไฟล์ / 9 อุปกรณ์ |
| ขนาดรวม | 8,140,823,834 bytes |
| จำนวนแถว | 7,062,606 แถว |
| จำนวน features | 115 ชื่อและลำดับตรงกันทุกไฟล์ |
| แถวใช้ได้ | 7,062,606 |
| แถวผิดรูปแบบ / ค่าที่แปลงไม่ได้ / NaN / Inf / float32 overflow | 0 |
| ไฟล์ทั้งไฟล์ที่ SHA-256 ตรงกัน | ไม่พบ |
| การตัดข้อมูลซ้ำออกจาก test | ไม่ทำ |
| ผลโมเดลบน test | ยังไม่เปิด |

`demonstrate_structure.csv` ไม่ใช้ฝึกหรือประเมิน อ่านแบบ chunks ครั้งละ 5,000 แถว และใช้ไฟล์แบ่งกลุ่มลายนิ้วมือชั่วคราวเพื่อลด RAM ใช้เวลาตรวจทั้งชุดประมาณ 300 วินาทีบนเครื่องนี้ ไฟล์ชั่วคราวของ audit ถูกลบหลังสรุปแล้ว

## ประเด็นที่ต้องแก้ก่อนฝึกข้อมูลจริง

พบ 1,891,636 กลุ่มลายนิ้วมือแถวที่มีตัวอย่างซ้ำ โดย 1,871,053 กลุ่มปรากฏข้ามอุปกรณ์ ตัวเลขนี้คือ **จำนวนค่าลายนิ้วมือที่ซ้ำ ไม่ใช่จำนวนแถวทั้งหมดหรือจำนวนเหตุการณ์** ภายในไฟล์มีแถวซ้ำที่นับเกินตัวแรก 157,779 แถว

การตรวจเริ่มจาก BLAKE2b-128 บนค่าตัวเลข float64 ที่ปรับ signed zero ให้ตรงกัน แล้วตรวจยืนยันกับข้อความ CSV จริง ตัวอย่างที่เก็บไว้ครอบคลุม 27 ชุดไฟล์ / 70 คู่การเปรียบเทียบ ทุกคู่มีแถวต่อเนื่องตรงกัน 65 แถวในช่วงที่ตรวจ (`-32..+32` รอบแถวตัวอย่าง) จึงไม่ใช่เพียงข้อสันนิษฐานจาก hash อย่างเดียว อย่างไรก็ดี ยังไม่มีหลักฐานระบุต้นทางการ capture ทางกายภาพ

ตัวอย่าง Mirai SYN:

| source_file | row_index (เริ่ม 0) | CSV line |
| --- | ---: | ---: |
| Ecobee_Thermostat/mirai_attacks/syn.csv | 67790 | 67792 |
| SimpleHome_XCS7_1002_WHT_Security_Camera/mirai_attacks/syn.csv | 69893 | 69895 |
| SimpleHome_XCS7_1003_WHT_Security_Camera/mirai_attacks/syn.csv | 64767 | 64769 |

แถวกลางมี SHA-256 เดียวกัน `c8e408c0b2b06ab8c4ff54cc999e1fae05e37acc88826fd626f86f844f9e5778` และแถวข้างเคียงตรงกันด้วย นอกจากนี้มีตัวอย่าง Gafgyt ที่พบช่วงตรงกันในชื่ออุปกรณ์ทั้ง 9 รุ่น หลักฐานครบอยู่ใน `results/audit_v1/provenance_review.json`

ตรวจเพิ่มตามคำขอดูตัวอย่าง: ส่งออก 65 แถวของทั้งสามอุปกรณ์แล้วใน [ตัวอย่างและค่าจริง](./results/duplicate_example_v1/EXAMPLE_TH.md) ค่าครบ 115 คอลัมน์ตรงกันทุกแถว แต่แต่ละแถวในหน้าต่างมีค่าต่างกัน 65 แบบ และมี 80 features เปลี่ยนค่าภายในหน้าต่าง เมื่อขยายตรวจ ±1,000 แถว พบลำดับตรงกันครบ 2,001 แถวในทั้งสามไฟล์ จึงเป็นขอบล่างของช่วงซ้ำ ไม่ใช่ความยาวสูงสุดที่ยืนยันแล้ว `65` ในรายงานเดิมคือขนาดหน้าต่างตรวจ ตัวอย่างนี้มี label โจมตี `mirai_syn` ตามชื่อไฟล์ ไม่ใช่ benign และไม่ใช่ผลทำนายของโมเดล

ตรวจขอบเขตเต็มและจำนวนรายคลาสแล้วใน [รายงานขอบเขตและข้อมูลที่เหลือ](./results/duplicate_extent_v1/DUPLICATE_EXTENT_TH.md): พบแถวแชร์ค่าข้ามอุปกรณ์ 6,408,420 แถว (90.74%) หากกันออกทุก occurrence จะเหลือ 654,186 แถว (benign 555,926 / attack 98,260) หรือ 611,623 ค่าไม่ซ้ำหลังลดค่าซ้ำภายในส่วนที่เหลือด้วย หากเพียงเก็บตัวแทนต่อค่าและคลาสจะได้ 2,482,676 แถว แต่ไม่ใช่การแก้ device split โดยอัตโนมัติ ผลทั้งหมดเป็นสมมติฐานการนับ ยังไม่มีการลบข้อมูลหรือเปลี่ยนแผน

ขอบเขตตัวอย่าง Mirai SYN เดิม: Ecobee กับ SimpleHome 1002 ตรงกันต่อเนื่อง 116,788 แถว และ Ecobee กับ SimpleHome 1003 ตรงกัน 113,770 แถว ตรวจทุกแถวจากข้อความจริงแล้ว ขอบซ้ายแถวก่อนหน้าต่างกัน ขอบขวาชนท้ายไฟล์ Ecobee ไฟล์ shared_intervals.csv แสดงช่วงแถวที่มีค่าแชร์กับอุปกรณ์อื่นครบ 116 ช่วง ส่วน aligned_witness_boundaries.csv แสดง alignment ของตัวอย่างเดิม ไม่ได้ enumerate ทุกคู่ alignment ที่เป็นไปได้

หลังกันแถวแชร์ออก gafgyt_junk และ gafgyt_tcp เหลือคลาสละ 2 อุปกรณ์ ทำให้ไม่สามารถมีคลาสครบทั้ง train/validation_model/validation_threshold โดยกันอุปกรณ์คนละชุดตามเงื่อนไข 11 คลาสได้ ต้องปรับ protocol หรือเพิ่มแหล่งบันทึกอิสระก่อนประเมินหลัก

ตรวจ CSV Mirai SYN ทั้งสามไฟล์ข้างต้นเทียบกับ entry `syn.csv` ในไฟล์ RAR ต้นทางที่เก็บในเครื่องใต้ `D:/ProjectFinal4Y1T/Datasets/detection+of+iot+botnet+attacks+n+baiot/` แล้ว SHA-256 ตรงกันทั้งสามไฟล์ ข้อมูลซ้ำส่วนนี้จึงมีอยู่ใน archive ท้องถิ่นด้วย ไม่ได้เกิดจากโค้ด audit/การ sampling ที่เพิ่งสร้าง การตรวจนี้ไม่ได้ดาวน์โหลดหรือยืนยัน archive กับผู้เผยแพร่ภายนอก และไม่ได้นำสำเนาเหล่านั้นมารวมเป็นข้อมูลฝึก ผลอยู่ใน `archive_comparison.json`

PLAN_TH.md ข้อ 4 ระบุว่า:

> หากพบไฟล์/การบันทึกเดียวกันซ้ำข้ามกลุ่ม ต้องแก้การจัดกลุ่มจาก provenance ก่อนประเมิน

จึงบันทึกสถานะ `training_data_ready=false`, `benchmark_allowed=false` ไว้ในผล provenance และ protocol lock ปัจจุบัน การกันชื่ออุปกรณ์คนละชุดยังไม่เพียงพอที่จะยืนยันว่าเนื้อหาข้อมูลเป็นอิสระกัน **ยังไม่ผ่าน M1 ในแง่ความพร้อมเริ่มการทดลองหลัก** และยังไม่มีผล Recall/FPR จริงให้รายงาน

งานถัดไปต้องระบุแหล่งบันทึก/ช่วงข้อมูลที่ใช้ร่วมกันและกำหนด protocol เวอร์ชันใหม่ก่อนฝึก หากการจัดกลุ่มตามแหล่งบันทึกทำให้แบ่ง 6/1/1/1 ไม่ได้ ต้องใช้ข้อมูลอิสระเพิ่มหรือเปลี่ยนคำถามวิจัยอย่างชัดเจน การฝึกเพื่อสำรวจด้วย split เดิมต้องระบุว่ามีข้อมูลทับซ้อนและไม่นำไปอ้างเป็นผล unseen-device ที่ปราศจาก leakage

## โค้ดและผลที่พร้อมตรวจ

- `src/data_inventory.py`: นับแถว ตรวจ schema/numeric/finite/range, SHA-256 ต่อไฟล์, invalid identities, numeric duplicate fingerprints ทั้งก่อน sampling
- `src/check_provenance.py`: ยืนยันแถวและช่วงข้างเคียงจาก CSV ต้นทาง เก็บตำแหน่งและ hash ของหลักฐาน
- `src/prepare_splits.py`: ตรวจ 9 folds, สร้าง binary/multiclass split, class coverage, duplicate overlap ข้ามบทบาท และ row identities สำหรับ seeds 42/43/44
- `src/preprocessing.py`: signed-log + StandardScaler เฉพาะ benign-fit ที่สมดุลทุกอุปกรณ์ ไม่ clip และไม่ refit ตอน transform
- `src/train_rf.py`, `src/train_ae.py`: RF และ pooled AE, early stopping เฉลี่ยเท่ากันทุกอุปกรณ์, restore best weights
- `src/decision_policy.py`: 4 กลุ่มด้วย `>=`; คะแนนหาย/ไม่ finite เป็นประเมินไม่ได้; ยังไม่มีการ calibrate threshold จริง
- `run_smoke.py`: ฝึก RF binary, RF 11 คลาส และ AE บนข้อมูลจำลองเท่านั้น บันทึกและโหลดกลับ เปรียบเทียบคะแนน RF แบบ exact และ AE ที่ `rtol=1e-6, atol=1e-7`

เตรียม row manifests รวม 54 ชุด (binary/multiclass × 9 folds × 3 seeds) ใน `results/splits_v2/` โดยยังเป็น **diagnostic manifests** การสุ่ม RF สมดุลภายใน device/class ที่มีข้อมูล และ AE fit/stop ใช้จำนวนเท่ากันทุกอุปกรณ์ เก็บ gap ตามลำดับแถวดิบ 1,000 แถว รวมถึงส่วนที่ไม่ถูกสุ่มด้วย raw spans; validation/test อ้างทุกแถวที่ใช้ได้ ไม่มี cap

Multiclass split เลือก validation สองอุปกรณ์แรกแบบวงกลมที่มีครบทุกคลาสตามส่วนขยาย แยกจาก binary split เดิม หากเปรียบเทียบ binary กับ multiclass ต้องรัน binary ซ้ำบน multiclass split เดียวกัน ยังไม่ได้ทำการเปรียบเทียบนั้น

ผ่าน automated tests 10 รายการ และ synthetic smoke การทดสอบครอบคลุม input เสีย, schema สลับลำดับ, ไฟล์สำเนา, อุปกรณ์ทับกัน, gap, การสุ่มซ้ำได้, การเปลี่ยน row count ของ test ไม่เปลี่ยน train identities, signed-log/zero variance/no clipping, scaler fit เฉพาะ benign-fit, AE stop เฉพาะ benign, class order จริง และสถานะคะแนนขาดหาย

ทำเพิ่มใน Pilot แล้ว: candidate selection บน validation_model, calibration/search thresholds ที่ 3 budgets, policy ทดลอง, E1–E5 บน validation และรายงาน overlap กับแถวที่ใช้จริง ยังไม่เสร็จ: benchmark/test 9×3, RF 11 คลาส, deployment bundle ที่ประเมินอิสระแล้ว และเว็บ

## คำสั่งที่รันได้ (PowerShell)

เริ่มจากโฟลเดอร์โครงการ และใช้ Python environment ที่มีไลบรารีโมเดลอยู่แล้ว:

```powershell
Set-Location 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
$mlPython = 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe'
& $mlPython -m unittest discover -s tests -v
```

ผล smoke ที่มีอยู่คือ `results/smoke_v1/smoke_report.json` หากต้องการทดสอบซ้ำ ให้ใช้ชื่อ output ใหม่เพื่อรักษาผลเดิม:

```powershell
& $mlPython run_smoke.py --output results/smoke_v2
```

คำสั่งสำหรับ audit รอบใหม่และสร้าง diagnostic manifests โดยไม่อ่านผล test:

```powershell
& $mlPython -m src.data_inventory --output results/audit_v2 --chunk-rows 5000
& $mlPython -m src.check_provenance --audit results/audit_v2
& $mlPython -m src.prepare_splits --audit results/audit_v2 --output results/splits_v3
```

ชื่อโฟลเดอร์ output ต้องยังไม่มีอยู่ โปรแกรมไม่เขียนทับผลเก่า Python หลักของเครื่องมี NumPy แต่ไม่มี scikit-learn/PyTorch จึงใช้ environment `nongpla` สำหรับโมเดล โดยไม่ได้ติดตั้งหรืออัปเกรดแพ็กเกจใด รอบ smoke ใช้ Python 3.11.15 / NumPy 1.26.4 / scikit-learn 1.8.0 / PyTorch 2.11.0+cpu / joblib 1.5.3 ส่วน audit รอบแรกใช้ Python 3.13.11 / NumPy 2.5.3

ไฟล์โมเดลใน `results/smoke_v1/artifacts/` เป็นโมเดลจำลองสำหรับทดสอบระบบ **ห้ามใช้เป็นโมเดลตรวจทราฟฟิกจริง** ส่วนข้อมูลต้นทางและแผนการทดลองเดิมไม่ได้ถูกเปลี่ยนแปลง
