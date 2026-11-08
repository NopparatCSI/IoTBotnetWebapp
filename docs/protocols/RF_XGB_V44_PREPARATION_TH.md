# รุ่น44 — ตรวจความพร้อมการเทียบ RF11/XGBoost11 บนแถว36

29 ตุลาคม 2026 · ตรึงก่อนอ่าน selected FIT metadata ของงานนี้

## คำถามและการตัดสินใจ

ต้องการลด mean-device FPR โดยรักษา guards เดิม การทดลองที่เตรียมเป็น learner comparison ภายใต้ **fixed per-row weightsเดียวกัน** จึงเพิ่ม RF fixed-weight control (params36แต่class_weight=None) และ XGBoost11 คง historical36/A-source2CAL4/practical30CAL2เป็น guards เพิ่มทั้งหมด ไม่สรุปว่า XGBชนะจากการชนะ RFcontrolที่อ่อนลง

ไม่ใช้ผลผิดพลาดรายแถว43เลือก weights/features/rows การใช้ FIT36และ learner familyมาจากข้อเสนอที่ประกาศก่อนวินิจฉัย43 ผล43ใช้บันทึกข้อจำกัดและ regressionเท่านั้น ไม่ถือว่าพิสูจน์แล้วว่า XGBแก้ปัญหา

## P0 metadata feasibility

อ่านเพียง selected rows.npz ของ36สามfold, global groups role/hash metadata และ file assignment metadataตามรายการSHAที่ตรึง ไม่อ่าน feature arrays/FITvalues/CAL/EVALscores/outer4 numericalarrays ไม่โหลดโมเดล

ยืนยัน rows identity SHAจาก36manifest, labelsครบ11, sourcecodes/fileclassตรงinventory, ทุกgroupมีrole FIT=0, fileassignmentยืนยันrow/group/block/role และไม่มี helddevice จากนั้นสรุปclass×sourceทั้งrowsและgroups

ลองแบ่งภายในเฉพาะ metadata: devคือsourceหนึ่งเครื่อง และ trainคือเครื่องอื่นที่เอา globalgroupsร่วมกับdevออกทั้งหมด รายงานทุกsourceของทั้ง3fold ได้แก่ train/dev support/groupsต่อclass, missingclass, overlapหลังแยกต้อง0 และขั้นต่ำ20groups/classในdevเป็น feasibility criterionที่ประกาศก่อนอ่าน (ไม่ใช่ final qualification)

เนื่องจากบางfoldมีMiraiเพียงsourceเดียวและบางsourceไม่มีคลาสโจมตีครบ ไม่สมมติว่าการแบ่งครบ11คลาสเป็นไปได้ หากไม่ผ่านให้ **fixed configurationหนึ่งแบบ ไม่ tune/earlystop** สำหรับpilotแรก ไม่ย้ายofficialCAL/EVALมาช่วยเลือกพารามิเตอร์ และไม่ใช้proxyที่ขาดคลาสเป็นผลผ่านอิสระ

## Recipe ที่ประกาศไว้ก่อนฝึก (ยังไม่ใช่ training execution lock)

- แถว/ลำดับ/source quotas/classslotsจาก36เดิมทุกตำแหน่ง 115float32 mask0..29เป็น0 เหลือ85active ไม่scale/log/addfeatures ไม่เปลี่ยนlabel11 ไม่มีAE
- Fixed weights float64: w_i=N/(11*n_class_i) จากเต็มselectedFITในfoldนั้น ใช้classcountก่อนfit ทั้งRFและXGBตรงกันทุกแถว RFไม่ใส่class_weightซ้ำ ไม่binarize ไม่เพิ่มbenign weightตามEVAL
- RF paramsตาม36ทั้งหมด ยกเว้นclass_weight=None; seed44/n_jobs1
- XGBoost: objective=multi:softprob,num_class=11,tree_method=hist,device=cpu,n_estimators=300,max_depth=6,learning_rate=0.05,min_child_weight=1,gamma=0,subsample=1,colsample_bytree=1,reg_alpha=0,reg_lambda=1,max_bin=256,random_state=44,n_jobs=1,eval_metric=mlogloss ไม่มีearly_stopping/eval_set/gridsearch
- 300เป็นboostingroundsของXGB ไม่ใช่จำนวนต้นเทียบRFโดยตรง ไม่อ้างcapacity/computeเท่ากัน บันทึกseconds/RSS/size/probabilitydtype/configmodelจริง
- XGBversionต้องเลือกจากwheelที่มีจริง บันทึกwheel SHA/requirements/runtimeแยก ไม่upgradeenvเดิม source/tests/weights/rows/config/runtimeต้องlockอีกครั้งก่อนfit

## P1–P5 ก่อนยอมรับผล

P1: พัฒนาและทดสอบtarget/head/probabilities/weights/SHA/roles/calibration/guards/save-load parityบนsyntheticก่อนข้อมูลจริง ใช้ตัวตรวจอิสระ float32probabilityต้องตรวจผลรวมด้วยtoleranceที่ประกาศและcastเป็นfloat64ก่อน1−Pbenign ไม่ตีความเป็นcalibratedrisk

P2: role/SHA-aware FITreaderยืนยันข้อมูล115float32กับ36raw_feature_shaและmaskedfingerprints ตรวจweights independently;freezeinputs/modelsplan/runtimeก่อนfit

P3: ฝึก3RFfixed+3XGBจากแถว36เดิม เก็บartifactใหม่ไม่ทับ36/42 ตรวจallclasses/maskinvariance/save-load/fullpredictscore reproduction independenthead checksก่อนตรึงCALscores

P4: แต่ละmodel/foldตั้งcutของตนเองจากofficialsourceCAL4×5blocksเดิม max-block nextafter rank/budgetfloor1%/minimum1000, alert>=cut ตรึงทั้งหมด6cutsก่อนเปิดheldEVALfeaturesหรือscoresของรอบใหม่ ห้ามreuseเลขcutRFเพื่อXGB

P5: EVAL3foldตามบทบาทเดิม paired rows/patterns/device/class/block ตรวจguardsอิสระทั้ง4comparisons: XGBvsRFfixed และ historical36/A/30ครบทุกข้อ FPRdevice<=1.2%,block<=2%,meanFPRลดจริง; lostalerts/class<=floor(1%*support),balancedmacroattackrecalldrop<=0.1pp,presentclassclosedF1drop<=1pp,targetsupportครบ,missing/NaN fail closed เก็บconditionalgroupbootstrap2000แบบเดิมเมื่อผลคะแนนครบ แต่ไม่ใช้CIค้นcandidate

หากcandidateตกไม่promote/ขยายseedsเพื่อหาseedที่ผ่าน หากผ่านเสนอindependentconfirmationหลังทบทวนaccesshistory ไม่เปิดouter4เอง development EVALเดิมถูกใช้แล้วหลายรอบจึงไม่อ้างpristine

## งานเสริมและขอบเขตการเตรียม

ต้องมี dependency isolation, probabilitycontractของXGB, fixed-weightRFcontrol และ leakage-safe readerก่อนเริ่มP3 ไม่เพิ่มtargetCALหรือเปลี่ยนdataset/reference งานP0นี้ไม่ใช่ผลฝึกและไม่อนุญาตข้ามP1/P2ที่ยังไม่ผ่าน

สำหรับWebApp (ข้อ3) คง36prototype/shadowและhandoffเดิม ตรวจgoldenfeature/replayparityก่อนlive; ไม่เปลี่ยนbundle/activepointer/auto-blockจากผล43หรือความพร้อม44

หลักอ้างอิง: [XGBoost parameters](https://xgboost.readthedocs.io/en/stable/parameter.html), [XGBoost sklearn interface](https://xgboost.readthedocs.io/en/stable/python/sklearn_estimator.html), [แผนก่อน43](../../deliverables/after_v42_next_step_review_2026-10-29_v1/NEXT_RECOMMENDATION_AFTER_V42_TH.md)
