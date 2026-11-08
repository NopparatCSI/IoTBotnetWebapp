# RF11mask/sqrt + pattern weightsหลังmask — รุ่น13

26ตุลาคม2026 userสั่งกลับใช้รุ่น10 RF11mask/sqrtและทำขั้น1ต่อ เป็นdevelopmentpilotจากผลรุ่น11–12 ไม่ใช่independentconfirmation

## หนึ่งปัจจัยที่ทดลอง

คงPipelineMaskMIH30columnsเป็น0บน115inputเดิม อีก85columnsคงเดิม, actualtrainingrows/labels/seed44, RF300trees/depth20/leaf1/max_featuressqrt/bootstrapTrue/class_weightbalanced_subsampleและparamsอื่นเทียบcontrolรุ่น10เหมือนเดิม เปลี่ยนเฉพาะsample_weightที่ส่งเข้าRFผ่านrf__sample_weight ไม่ปรับmax_features0.30 ไม่ฝึกBinary

นับความถี่fingerprint115float32หลังmaskภายในsourcefileแต่ละfit3เท่านั้น (ไฟล์แยกdevice/class) ใช้1/sqrt(frequency),clip0.25–4และnormalizemean1ต่อfileด้วยสูตรpattern_weightsรุ่น3ที่ตรวจไว้ คงทุกแถว ไม่resample/ลบduplicates/แก้CSV/labels; มวลsampleweightsต่อfileคงเดิม class_weightbalanced_subsampleเดิมยังคูณในแต่ละbootstrap ต้องบันทึกsampleweightvectorsและauditeffectivebootstrapweightproduct

สร้างและตรึงweightsทั้ง10fitsetsก่อนเริ่มfitmodelใด weightsไม่ใช้sourcecalibration/held/testของfitsetนั้น แม้deviceจะเปลี่ยนroleในrouteอื่น ห้ามนับfrequencyรวมoutertrain5เพื่อคำนวณweightsให้fit3 บันทึกrowidentity/hashspace/weightsSHAและsummaryต่อfile sourceid/devicelabelใช้ตรวจgroupingไม่เป็นmodelinput

## ขอบเขตและcutoff

fold04/seed44,10fitsets/20directions fit3/cal1/held1เดิม ฝึก10newRF11/20full-device scorebundles เทียบunweightedRF11mask/sqrt20routesและbaseline115เดิม20 รวม60routeevaluations ทั้งหมดroleoutertrain ไม่เปิดoutertest ไม่แทนoldmodels/AEหรือdataset ไม่มีcandidateอื่น/หลายfolds/seedsอัตโนมัติ

ตรึงmodels/scoresทั้งหมดก่อนcalibration เลือกcutoffแต่ละnewmodelเองจากbenigncaldeviceที่กันออกเท่านั้น max5valid-row-rankblocks/n>=1000/floor1%/>=/nextafterสูตรเดิม ไม่ยืมcutoffcontrol ไม่ใช้heldlabelsหรือoracleรุ่น11เลือกcutoff/weights/rows บล็อกไม่ใช่timewindows

primaryoverall/actual/common-unmatchedอิง115float32และactualRFtrainreferenceเดิมเพื่อเทียบแถวตรงกัน effectiveoverlapอิงmaskspaceเดิม ต้องตรงรุ่น10 ใช้fixed-effectivecohortเดียวกันกับbaselineคะแนน115เพื่อcontext ไม่เรียกcohort115ทั้งหมดว่าunseenหลังmask

## เกณฑ์ประเมิน/เลือกก่อนfit

reuseoriginalguardsV6/V10เทียบbaseline115: deviceFPR<=1.2%,block<=2%,macroRecallloss<=0.1pp,perclass/actual/commonRecallloss<=1ppผ่านintegerfloor(novel n>=20),present-classargmaxF1loss<=1pp,targetcoverage>=2uniqueheldต่อTCP/UDP/UDPplain,usefulเดิม

reusepreservation/researchselectionรุ่น12โดยเปลี่ยนfamilycandidateเท่านั้น: ต้องรักษาRecall/macro/type/coverage/usefulเทียบcurrentmaskด้วยmarginsเดิม และworstdevice/worstblockFPRห้ามสูงขึ้น จึงadmissible; เลือกobjectiveworstcommontargetRecall,commonmacroRecall,-worstdeviceFPRตามลำดับ เสมอกันเก็บcurrentmask Candidatequalifiedต้องผ่านoriginalguardsและpreservationด้วย ไม่มีunqualifiedfallbackหรือdeployอัตโนมัติ

รายงานทุกclass/route โดยเฉพาะMiraiUDPที่รุ่น12เสียมาก รวมFP/FN,mean/worstFPR,original/effectivecommonRecall/AUC,typeF1 ไม่ตัดสินจากค่าเฉลี่ยFPR/AUCอย่างเดียว จำนวนรวมข้ามrotationsเป็นrepeatedevaluationsไม่ใช่uniqueincidents mean metricsเฉลี่ยcalrotationsภายในheldแล้วให้heldเท่ากัน hierarchyMacroเดิม

## ตรวจรับ

ตรึงsource/protocol/libraries/parent/currentreferenceก่อนweightsและfit testsfrequencyในmaskedspace/fileisolation/normalizationclip/Pipelineweight routing/rootweightedmass/serialization/selectorpreservation

audit10fitsets weightsจากfit3จริงตรงhashprojection/rowidentity ทุกfilemean1/bounds/frequencyorderingตรง,10modelsparamsเหมือนcontrol/maxfeatures10,3000treesไม่มีmaskedfeature split,30bootstraprootsยืนยันsampleweights×bootstrapcounts×balanced_subsampleตรงweighted_n_node_samples,full20scorebundlesทำซ้ำตรง,100sourcecalblocks/counts/F1/AUC/selectorตรง ตรวจSHAparentV4/V6/V10/V11/V12และdataset25supplied+89extractedก่อนหลัง ตรวจPNGก่อนตรึงREPORT_MANIFEST

ผลเก็บแยกresults/rf_masked_weights_v13 หัวข้อความเสถียรยังไม่ปิดเพียงเพราะpilotเสร็จและไม่ถือweightingที่เคยทดสอบก่อนmaskว่าพิสูจน์candidateนี้แล้ว
