# ทดลองmaskกลุ่มMI_dir/Hหนึ่งปัจจัย — รุ่น10

26ตุลาคม2026: userอนุญาตทดลองตามข้อเสนอรุ่น9 เป็นdevelopmentpilotหลังเห็นผลรุ่น9 ไม่ใช่independentconfirmation

## ปัจจัยและขอบเขต

candidateเดียวmask_mih: ทำสำเนาinputfloat32แล้วแทน30คอลัมน์ที่ชื่อเริ่มMI_dir_หรือH_ด้วย0 ทั้งtrainและinferenceในPipelineที่บันทึกพร้อมRF ยังรับ115คอลัมน์เดิม อีก85คอลัมน์คงเดิม rawdataset/cache/labelsไม่เปลี่ยน ไม่เพิ่มsampleweights ไม่ปรับRFparams/AEพร้อมกัน

fold04/seed44 ใช้fitsets/routesV6เดิม10fitsets×Binary/RF11=20newforests,40newfull-device predictions; fit3/cal1/held1หมุน20directionsต่อarm เทียบbaselineunweightedleaf1เดิม40routeevaluations รวม80 ข้อมูลทุกdeviceเป็นoriginaloutertrain ไม่มีoutertest ไม่มีbaselineweighted/leaf5/20เป็นcandidate

actualtrainingrows/115columnorderและRFparamsเหมือนbaselineแต่ละfitset:300trees,max_depth20,min_samples_leaf1,max_featuressqrt,bootstrapTrue,class_weightbalanced_subsample,random_state44;ใช้2threadsตอนfitแล้ว1ตอนscore maskอาจเปลี่ยนการเลือกsplitของต้นไม้ เป็นส่วนหนึ่งของablation ไม่อ้างว่าต้นไม้เดิมไม่เปลี่ยน

## จุดตัดและguards

เลือกจุดตัดจากbenigncalibrationdeviceที่RFนั้นไม่เคยfitเท่านั้น: max5valid-row-rankblocks,แต่ละblockn>=1000,งบfloor(1%×n),nextafterเหนือboundary,ตัดสิน>= ไม่รวมคะแนนหรือยืมcutoffข้ามโมเดล ไม่ใช้heldเพื่อปรับcutoff

ใช้selector/gatesV6เดิมครบทุก20directions: deviceFPR<=1.2%,blockFPR<=2%,supportedmacroRecallloss<=0.1pp,perclass/actual-unmatched/common-unmatchedRecallloss<=1pp (integerguard,support>=20สำหรับnovel),RF11present-classargmaxmacroF1loss<=1pp,targetcoverage>=2uniquehelddevicesต่อTCP/UDP/UDPplainและusefulเดิม ใช้objectiveเดิมเมื่อมีeligiblefamilyเท่านั้น ไม่มีunqualifiedbaselinefallback ไม่แก้guardsให้ผ่านย้อนหลัง

หากpilotcandidateไม่ผ่าน ห้ามขยายfolds/seedsอัตโนมัติ หากผ่าน งานนี้ยังจบเพียงpilotและเสนอconfirmationแยก ไม่แทนโมเดลเดิมอัตโนมัติ

## การวัดและoverlap

primaryoverall/actual-unmatched/common-unmatchedใช้115float32fingerprintของแถวต้นฉบับและreferenceactualRFtrainเดิม เพื่อเทียบแถวเดียวกันทุกmodel ไม่เรียกการไม่ซ้ำตาม115featuresว่าไม่ซ้ำตามinputหลังmask

รายงานauxiliaryeffective_matched/effective_common_unmatchedจากfingerprintinputที่maskแล้ว แยกชัด ไม่ใช้ปรับguard/cohortหลัก; commonreferenceคือunionactualRFtrainของpotential4fitdevicesexcludingheld ตรวจtrainingpatternsและlabelcollisionsก่อน/หลังmask ทั้งbinary/multiclass เพื่ออธิบายการสูญเสียinformation การพบinputเท่ากันไม่พิสูจน์recordingเดียวกัน

รายงานFPR/FP/FN,Recallรายclass/overlap,commonTCP/UDP/UDPplainAUCและRecall,RF11present-classargmaxF1; descriptiveAUCไม่ใช่selectionobjective จำนวนFP/FNบวกข้ามroutesเป็นrepeatedevaluationsไม่ใช่uniqueincidents meanFPRเฉลี่ยcalrotationsภายในheldแล้วเท่ากัน5held; cohortsupportuniqueheldไม่บวกซ้ำ4calrotations

## ตรวจรับ

ก่อนfitตรึงsource/protocol/dependenciesและตรวจtests maskcopy/85unchanged/schemawidth/serialization/maskinvariance/selector/scoreties หลังfitตรวจactualrowidentity,RFparams,6000treesไม่มีsplitบนmaskedindices,rawinputไม่ถูกแก้,roundtrip20models;reproduce40newscorebundlesบนmaskpipeline,calgroups200,metrics/counts/argmaxF1/AUC/selectionตรง ตรวจSHAผล/โมเดล/cacheเดิมและ25supplied+89extracteddatasetก่อนหลัง

เก็บผลresults/rf_group_mask_v10 ตรวจกราฟก่อนตรึงREPORT_MANIFEST ไม่มีการลบข้อมูล/แทนโมเดล/เปิดoutertest งานหัวข้อความเสถียรยังไม่เสร็จจนผ่านหลักฐานยืนยันที่เหมาะสม
