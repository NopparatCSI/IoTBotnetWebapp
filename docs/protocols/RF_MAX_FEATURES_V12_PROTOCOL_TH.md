# RF11mask max_features0.30 เทียบsqrt — รุ่น12

26ตุลาคม2026 userอนุญาตทดลองและประเมินว่าดีขึ้นไหม หลังผลdiagnosticsรุ่น11 เป็นdevelopmentpilot ไม่ใช่independentconfirmation

## ปัจจัยที่ตรึง

เฉพาะRF11 fold04/seed44,10fitsets/20directions fit3/cal1/held1เดิม ฝึก10newforests/20newfull-device scorebundles เปลี่ยนmax_featuresของRFในPipelineจากsqrtเป็น0.30เพียงตัวเดียว เทียบcurrentRF11mask_mihรุ่น10แบบpaired และbaseline115เดิมเพื่อcontext รวม60routeevaluations

คงMaskMIH30คอลัมน์เป็น0ในPipelineที่บันทึกพร้อมRF คง115columnschema/85remainingfeatures/actualtrainingrows/labels/seed44/300trees/max_depth20/min_samples_leaf1/bootstrap/class_weightbalanced_subsampleและparamsอื่น ไม่มีsampleweightsเพิ่ม Threadfit2/score1เป็นruntimeเดิม max_featuresที่เกิดในtreeคาด10→34ตาม115inputcolumns (constant30ยังอยู่ในschema) ตรวจค่าจริงหลังfit

ไม่แก้dataset/cache/labels/featuresต้นฉบับ ไม่ปรับAE ไม่ฝึกBinary ไม่ใช้heldเลือกtrainrows/weights/parametersเพิ่มเติม ไม่แทนoldmodelหรือเปิดoutertest ไม่ขยายfolds/seedsอัตโนมัติ

## จุดตัดและoverlap

หลังโมเดล/คะแนนทั้งหมดตรึงแล้ว จึงเลือกsourcecalibrationbenigncutoffของแต่ละnewmodelเอง max5valid-row-rankblocks/n>=1000/floor1%/>=/nextafterเหมือนเดิม ไม่ยืมcutoffcontrol ไม่ใช้heldหรือoracleจากรุ่น11calibrate

primaryoverall/actual-unmatched/common-unmatchedใช้115float32fingerprintsและactualRFtrainingreferenceเดิม แถวเหมือนcontrolทุกroute; auxiliaryeffectiveoverlapใช้mask30เดิม จึงต้องตรงกับรุ่น10 ไม่เรียกprimarycommonทั้งหมดว่าunseenหลังmask ไม่มีการเปลี่ยนcohortเมื่อเห็นผล

## ประเมินและเลือก

originalqualityguardsเทียบbaseline115V6เหมือนเดิม: deviceFPR<=1.2%,blockFPR<=2%,supportedmacroRecallloss<=0.1pp,perclass/actual/commonRecallloss<=1ppด้วยintegerguard(novel support>=20),RF11present-classargmaxF1loss<=1pp,targetcoverage>=2uniqueheldต่อTCP/UDP/UDPplain,usefulเดิม

เพิ่มเติมเพื่อรักษาผลดีของcurrentmaskก่อนเลือกcandidateวิจัย: ตรวจRecall/macro/typeF1/coverage/usefulด้วยmarginเดิมเทียบcurrentmask และworstdevice/worstblockFPRห้ามสูงกว่าcurrentmask ถ้าผ่านpreservationนี้จึงเป็นadmissibleสำหรับadvancement ไม่ผ่อนoriginalguards

researchpreferenceในกลุ่มadmissibleใช้objectiveเดิม: worstcommontargetRecall,commonmacroRecall,-worstdeviceFPRตามลำดับ เสมอกันเก็บcurrentmask Candidatequalifiedต้องผ่านoriginalguardsและpreservationด้วย ถ้าไม่มีqualifiedfamilyให้selected=None ไม่fallbackอ้างว่าผ่าน

รายงานทุกด้านแม้ไม่ได้ใช้เลือก: FPRเฉลี่ยheld/FP/FNรวม/Recallรายclass/originalและeffectivecommon/AUC/typeF1/pairedroutes ค่าเฉลี่ยไม่แทนworstcase FN/FPรวมเป็นrepeatedevaluationsไม่ใช่independentincidents macro/typeF1ตามhierarchyเดิม ไม่อ้างproductionพร้อมจาก1fold/seed หากผลmixedต้องอธิบายtradeoffและระบุresearchpreferredแยกจากqualified/deployed

## ตรวจรับ

ก่อนfitตรึงsource/protocol/parentbindings ตรวจtests1factor/mask/rawcopy/serialization/tree.max_features/selectorpreservation/ties หลังfitตรวจ10pipelines/3000treesใช้max_features34และไม่มีmaskedfeature split,raw/fitidentity/paramsอื่นตรงcontrol,full20scorebundlesทำซ้ำตรง,sourcecal100blocks/counts/F1/AUC/selectorตรงกับเกณฑ์เดิม ตรวจSHAparentV4/V6/V10/V11รวมโมเดล/คะแนน/cacheและdataset25supplied+89extractedก่อนหลัง ตรวจกราฟก่อนตรึงREPORT_MANIFEST

ผลเก็บแยกresults/rf_max_features_v12 ไม่มีการเลือกcutoffจากtargetหรือทดลองตัวเลือกอื่นเพิ่มหลังเห็นผลโดยอัตโนมัติ หัวข้อความเสถียรยังไม่ปิดจากการรันpilotเสร็จอย่างเดียว
