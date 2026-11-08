# ทดลองเลือก RF ด้วย inner train-device holdouts รุ่น4

25 ตุลาคม 2026 — ผู้ใช้อนุญาตข้อ1 ปรับวิธีเลือกโมเดลให้ตรวจข้ามอุปกรณ์ภายในtrainก่อน

## ขอบเขตและตัวเทียบ

นำร่อง3งาน: fold01/04/05 seed44 บนouter splitเดิม เพื่อครอบคลุมกรณีPhilips,RF11UDPplainและrareTCPที่พบก่อนหน้า ไม่ใช่ผลครบ9/27หรือผลอิสระใหม่ เลือกไว้ก่อนรัน ไม่แก้dataset,labels,features,AE,outerrolesหรือoriginalgate

คงpoolสองตัวเลือกของv3: baseline RF กับpattern-weighted RF (300trees/raw115features/configurationเดิมต่อjob/arm) เปลี่ยนเฉพาะวิธีเลือกfamily เปรียบเทียบ baseline, VM-selected-v3 และ inner-selected-v4 ใช้full-five-device models/scores/thresholdsที่ตรึงแล้วจากv3ซ้ำ ไม่fitfullmodelsใหม่หรือแทนไฟล์เดิม

**ข้อจำกัดที่ต้องเปิดเผย:** RF configurationsเคยถูกเลือกบนVMในbaselineมาก่อน รอบนี้ตรึงconfigurationเหล่านั้นร่วมกันเพื่อแยกผลของfamily-selection จึงเป็นconditional comparison ไม่ใช่train-only hyperparameter searchตั้งแต่ต้น Outerdevelopment outcomesของpoolเคยเห็นแล้ว แม้v4selectorจะไม่รับVM/calibration/test metricsเป็นinputก็ตาม

## Inner split ภายในtrain5อุปกรณ์

หมุนอุปกรณ์ที่เว้นเป็นinner-evaluationครบ5ตัว ภายใน4ตัวที่เหลือเลือกinner-calibration1ตัวด้วยmetadataเท่านั้น: อุปกรณ์complete11classesตัวแรกถัดตามลำดับวนในรายชื่อtrainที่ไม่ใช่eval และ3fitdevicesที่เหลือต้องรวมครบ11classes ไม่ผ่านให้หยุด ไม่เลือกจากscores อีก3อุปกรณ์เป็นinnerfit

จึงเป็น3fit/1inner-calibration/1inner-evaluation เหตุผลคือถ้าfit4แล้วใช้evaldeviceเลือกthresholdด้วยจะไม่แยกการเลือกจุดตัดจากการวัดtransfer ห้ามยืมoutervalidation/threshold/testมาทำinnercalibration

fitใช้เฉพาะactual rf_train rowsเดิมของ3fitdevices ไม่เพิ่ม/ลบ/เปลี่ยนค่าแถวfit ส่วนinner-evaluationใช้อุปกรณ์trainที่เว้น **ครบทุกvalidrow** เพราะactualsample2000แถวต่อattackfileมีnovelTCP/UDPเพียง0–5แถวต่ออุปกรณ์ ตรวจguard20แถวไม่ได้ Innercalibrationใช้ครบvalidbenignrowsของอุปกรณ์calibrationเท่านั้น

ข้อมูลไม่มีMiraiในEnnio/Samsungให้รายงานabsent/support/N/Aตามจริง ไม่คิดRecall/F1ที่ไม่มีclassเป็น0และไม่ใช้N/Aเป็นหลักฐานผ่าน ต้องมีeligibleunmatchedsupport>=20อย่างน้อย2inner-evaldevicesต่อtargetclass TCP/UDP/UDPplain เพื่อให้มีcoverageสำหรับเลือกweighted

## จำนวนและการฝึก

3jobs×5deviceholdouts×2RFarms×2families=60innerforests ใหม่ cloneเฉพาะconfiguration ไม่ใช้fittedtreesเดิม ทั้งสองfamilyมีfitrowidentitiesเดียวกันต่อinnerround ใช้same seed44/sampleorder V0ไม่มีsampleweightsเพิ่ม V1recomputepattern_weightsจากเฉพาะinnerfitและnormalizeภายในsourcefileเหมือนv3 (exponent.5,bounds.25–4,mean1) คงbalanced_subsample; ไม่มีheld/calibrationfrequencyในweights

Fingerprintreferencesสำหรับmatched/unmatchedต้องมาจากactual3-device innerfitเท่านั้น ไม่ใช้full5-device referenceที่มีevaldeviceรวมอยู่ ตรวจpredictionprobabilityorderและserializationroundtrip เก็บ60models/scoresไว้ในresults/rf_inner_device_v4แยก

## เลือกจุดตัดและวัดinnertransfer

หลังfitแต่ละmodel ใช้innercalibration benignที่ไม่อยู่ในfitแบ่ง5blocksตามvalidrowrank เลือกmax exact cutoffของ5blocks งบ1%และ>=เหมือนC4 แต่มีหนึ่งcalibrationdeviceเพราะทรัพยากรtrain5ตัว ทุกblockต้องbenign>=1000 ถ้าไม่พอหยุด ไม่ลดขั้นต่ำหรือยืมevalrows ไม่มีattacklabelsช่วยเลือกcutoff

ประเมินinnerhelddeviceทุกclassทุกvalidrowที่cutoffนั้น เก็บFP/FN/FPR/MacroRecall,normalblockFPR,classificationconfusionsสำหรับRF11,subgroupsและsupport แถวinnerheldไม่ถูกใช้fitหรือcalibrateในroundเดียวกัน MissingclassesแสดงN/A; RF11typeguardใช้MacroF1เฉพาะtrueclassesที่มีsupport พร้อมเก็บcanonical11F1เป็นdiagnostic

## กฎเลือกfamilyจากinnerresultsก่อนouterreplay

Weightedต้องผ่านทุกข้อ:

- maximuminnerheldblockFPR<=2% และaggregateFPRทุกinnerhelddevice<=1.2%,useful=trueทุกdevice
- supported-class MacroRecallเฉลี่ยclassแล้วdevice lossเทียบbaselineไม่เกิน.1pp
- ทุกinnerhelddevice/classที่มีsupport ต้องRecallไม่ลดเกิน1pp
- ทุกunmatcheddevice/classที่support>=20 ต้องRecallไม่ลดเกิน1pp และtargetcoverageอย่างน้อย2devicesต่อTCP/UDP/UDPplain
- RF11present-class MacroF1ทุกinnerhelddeviceเสียไม่เกิน1pp

Recallclassguardsใช้integeralertloss<=floor(.01*support+1e-12) เพื่อไม่ให้การแทนfloatทำให้1ppพอดีเป็นการเกินguard ความสำเร็จยังต้องมีworsttargetunmatchedRecallดีขึ้น หรือworsttargetเท่าเดิมและsupportedunmatchedMacroRecallดีขึ้น(tol1e-12) จึงเลือกweighted มิฉะนั้นfallbackbaselineพร้อมบันทึกfailedguards ไม่อ้างว่าbaselineผ่านabsoluteinnergatesหากไม่ผ่านจริง

Inner-eval labelsใช้เลือกfamilyตามgroupedvalidation จึงเป็นsupervisedselection OuterVMในรอบนี้ใช้รายงานผล/เทียบv3 ไม่ใช้กลับมาเปลี่ยนfamily ตรึงselectionsครบ3jobsก่อนอ่านoutermetricspoolเพื่อreplayผล

## Outer replay และเกณฑ์ตรวจรับ

ใช้exactv3baseline/weightedmetricsที่เลือกตามfamilyfixedต่อjob/arm ทุกpointต้องcopy/recountตรงsourceพร้อมSHA ไม่ใช้outerresultsสลับfamilyย้อนหลัง Originalengineeringgateเดิมไม่เปลี่ยน รายงานadditionalv3unmatchedguard>=20/loss<=1ppแยกกัน และRF11argmax/gatedF1,gain/lossrareTCP/UDP/UDPplain

ผล3งานseedเดียวไม่รับรองความเสถียรข้ามseeds ไม่ทำbootstrapCIจากseedเดียวเพื่ออ้างpopulation ถ้าจะขยาย9/27ต้องเป็นรอบถัดไปที่ชัดเจน ไม่เริ่มอัตโนมัติ ไม่มีoutertest inferenceหรือตัวสกัดfeaturesใหม่

ตรวจunitguardsสำหรับdeviceisolation,coverage/missingclasses,inner-onlyweight/hashrefs,exacttiecutoff/integerloss,selectionfallback และpresent-classF1 ตรวจsource/rowidentity/probabilityroundtrip/calibrationbudget,fit-labelcoverage,60sealedmodels,oldv3models/resultsและdataset25/89ไม่เปลี่ยน ตรวจภาพก่อนส่งผล
