# ข้อ2: ทดลองปรับRFทีละปัจจัยภายใต้กรอบfit3หมุนcalibration — รุ่น7

26 ตุลาคม 2026 ผู้ใช้อนุญาตดำเนินข้อ2 หลังข้อ1รุ่น6เสร็จ งานนี้เป็นdevelopment pilotที่ทราบผลเดิมแล้ว ไม่ใช่การยืนยันอิสระใหม่

## สมมติฐานและการเปลี่ยนเพียงปัจจัยเดียว

ทดสอบว่าเพิ่มจำนวนตัวอย่างขั้นต่ำในใบต้นไม้ช่วยลดกฎย่อยที่ไม่ถ่ายโอนข้ามอุปกรณ์ได้หรือไม่ โดยอาจแลกกับการตรวจรูปแบบโจมตีหายาก จึงต้องรักษาRecallguardsรายกลุ่ม ไม่รับรองล่วงหน้าว่าจะดีขึ้น

ตัวเทียบหลักคือ **baselineไม่เพิ่มsampleweights, min_samples_leaf=1** ของรุ่น6 คง RF300trees,max_depth20,max_features=sqrt,class_weight=balanced_subsample,bootstrap,seed44และparametersอื่นทุกค่า คงactualfitrows/115rawfloat32featuresเดิม

- candidate leaf5: min_samples_leaf=5 เพียงค่าเดียว
- candidate leaf20: min_samples_leaf=20 เพียงค่าเดียว
- weighted/minleaf1จากv6นำมารายงานเป็นcontext referenceเดิม ไม่ใช่controlที่ต่างจากcandidateเพียงปัจจัยเดียว Candidateใหม่ไม่เพิ่มpattern/sample weightsและไม่เปลี่ยนclass_weight

ตรวจget_paramsหลังfitเทียบcontrolว่าต่างเพียงmin_samples_leaf การใช้fit2threads/score1threadเป็นruntimeสูตรเดียวกับreference ไม่เปลี่ยนcriterion,max_depth,max_features,จำนวนtreesหรือเพิ่มarchitecture

## ขอบเขตและการแยกอุปกรณ์

คง **fold04/seed44เพียง1stress-pilot** และdesignรุ่น6ทั้งหมด 5originaltraindevices: fit3/cal1/held1 กันheldเสมอ หมุนcal4ตัวต่อheld รวม20directionsต่อarm/candidate มี10uniquefitsetsและ2arms

Candidateใหม่2ระดับ×10fitsets×2arms=**40forestsใหม่** แต่ละmodelทำนายสองexcludeddevicesครบvalidrows=80full-device scorebundlesใหม่ หนึ่งmodelใช้ได้ทั้งสองdirectionsเมื่อสลับcal/heldเพราะfitเดิม ส่วนbaseline/weightedเดิมreuseผล80routeevaluationsจากv6แบบexact ไม่fitrefซ้ำ รวม160routeevaluationsในรายงาน

ทุกfitรวมครบ11classes calใช้benignเท่านั้น Sourcecutoffmax5validrankblocksงบfloor(.01*n+1e-12),>=,min1000ตามv6 ทุกdirectionใช้cal/heldscoresของmodelเดียวกัน ไม่poolrawscoresข้ามmodel ไม่นำheldbenignหรือattacklabelsไปเลือกcutoff

## Cohortsและการเลือก

Actualunmatchedอ้างactualfit3rowsเดิม Commonunmatchedอ้างintersectionทั้ง4rotationsของheldเหมือนv6 เนื่องจากแถวฝึกไม่เปลี่ยน mask/rowidentity/supportต้องตรงbaselineทุกcandidate Missingclass=N/A และtypeF1ใช้presenttrueclassesเหมือนเดิม

เกณฑ์คุณภาพตรงv6: ทุก20directions deviceFPR<=1.2%,blockFPR<=2%,useful; MacroRecall loss<=0.1pp; ทุกsupportedclass/all loss<=1pp; actual/commonunmatched support>=20 loss<=1ppเทียบbaseline routeเดียวกัน; RF11presentclassF1loss<=1pp; targetcommoncoverage>=2uniquehelddevices/class ใช้integeralertloss floor(.01*n+1e-12) ไม่ลดเกณฑ์หลังเห็นผล

เลือกเฉพาะcandidate/referenceที่ผ่านทุกข้อ จัดอันดับworstcommon-targetRecall,commonMacroRecall,worstdeviceFPRต่ำที่สุด และtieลำดับbaseline,weighted,leaf5,leaf20 หากไม่มีผ่านให้no_eligible_candidate ไม่fallbackbaselineราวกับผ่านคุณภาพ Frozenbaseline/weightedcandidateguard resultsต้องตรงv6เดิมทุกค่า

## การรายงานและข้อจำกัด

แยกผลscoretrainingจากsourcecutoffที่recalibrateตามคะแนนcandidate (calrows/budgetเดิม) ไม่อ้างว่าเปลี่ยนcutoffเพียงอย่างเดียวหรือแยกทุกสาเหตุได้ แสดงFPRทุกroute/ทุกblock,Recallclass/actual/commonและsupport,typeF1,pairedchangesเทียบbaselineบนrowsเดียวกัน ทั้งดีขึ้น/แย่ลง

ตรึงsource/runtime/protocol/design/candidatelevelsก่อนfit ไม่เพิ่มระดับleafหรือผสมweightsหลังเห็นผล ไม่ใช้ผลเฉพาะบางcalที่ดูดีแทนทุกdirection ไม่เลือกใช้งานจากผล1fold/seed44 RFparametersอื่นเคยเลือกจากVM งานนี้จึงเป็นsingle-factor conditionalstudy ไม่ใช่hyperparameter searchใหม่ทั้งหมดภายในtrain

เมื่อcandidateผ่านpilotจึงพิจารณาขยายfolds/seedsในขั้นถัดไป **ไม่ขยายงานหรือปรับarchitectureโดยอัตโนมัติในข้อ2นี้** ไม่ประเมินoutertest ไม่refitfull5-device deploymentmodels ไม่แก้CSV/labels/features/AE/source/models/thresholdเดิม เก็บoutputใหม่แยก

## ตรวจรับ

ผ่านtestsก่อนล็อก ตรวจ40models/parametersต่างเฉพาะleaf/actualrows/classcoverage/roundtrip,80scorebundlesกับreferenceidentitiesและmasks,sourcecalibrationbudget400groupsใหม่,160routemetrics(80refexactcopy+80candidate),class/directcounts/typeF1,selectionreproduction/oldguardsunchanged และoldv6manifest/dataset25/89unchanged ตรวจภาพก่อนส่ง การทดลองเสร็จไม่เท่ากับหัวข้อความเสถียรผ่าน
