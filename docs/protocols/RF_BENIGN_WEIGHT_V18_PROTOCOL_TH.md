# ทดลองbenign sample weight2บนแถว10kเดิม — รุ่น18

27ตุลาคม2026 · ผู้ใช้อนุญาตทดลองbenign2เท่าบน10krowsเดิม ตามข้อเสนอรุ่น17

## สมมติฐานและขอบเขต

การให้ต้นทุนกับbenignมากขึ้นช่วยลดFPของรุ่น10kโดยรักษาประโยชน์ด้านFN/Recallได้หรือไม่ เป็นcandidateเดียวที่กำหนดล่วงหน้า ไม่ใช่การแก้classweightbugหรือปรับตามแถวFPที่เห็น

ใช้fold04/seed44 original-train5อุปกรณ์ fit3/cal1/held1 ครบ10fitsets/20ทิศทาง RF11อย่างเดียว ฝึก10โมเดลใหม่/20full score bundles เทียบ10kcontrolและcurrent2k รวมoriginal115referenceตามqualityframeworkเดิม ไม่อ่านouter validation/test features ไม่เปลี่ยนCSV/labels/AE/โมเดลเก่า และไม่เปลี่ยนCURRENT_RESEARCH_REFERENCEอัตโนมัติ

## หนึ่งปัจจัยและการตรึงinput

ใช้rows_10000.npz/labels/device/file IDs/order/rawX/schema/maskจากรุ่น16ตรงทุกค่า ไม่มีsampling/replacement/การเพิ่มจำนวน คงRF300trees/max_depth20/min_samples_leaf1/max_featuressqrt/bootstrapTrue/random_state44/class_weightbalanced_subsample คงfit2threads/score1thread

น้ำหนักfloat64=2สำหรับtrainingclass0benign และ1สำหรับattackclass1–10ทุกแถว ผ่านPipeline.fitด้วยrf__sample_weight ไม่ทำpattern rarity weighting ไม่เพิ่มน้ำหนักcalibration/heldหรือเปลี่ยนการนับmetrics ตรึงweights.npy/rowsSHA/inputidentity/classcounts/weightshashครบ10fitsetsก่อนfitแรก ยืนยัน39339benignต่อfit3และไม่มีheldข้อมูลเข้าการกำหนดน้ำหนัก

Cloneเฉพาะconfigurationจาก10kcontrol ไม่ใช้fittedtreesเดิม ค่าseedเดียวกันและจำนวน/ลำดับแถวเหมือน10kทำให้bootstrap seed/index generationเหมือนcontrol ยืนยันRFparams/seed/tree max_features10/ไม่มีmasked split/roundtrip/mask invariance และrawX/weightsไม่ถูกแก้ระหว่างfit

คาดeffectiveclassmassbenign2/12=16.67%,attackแต่ละclass1/12เมื่อbootstrapมีครบ11classes ตรวจnormalizedrootmassครบ3,000treesและคำนวณbootstrapcounts×sampleweight×balanced_subsampleclassweightอิสระ30trees ไม่ใช้เพียงการตรวจว่าตั้งparameterแล้ว ในcontrolเดิมbenignmass1/11=9.09%คงเดิม

## Calibrationและcohorts

ตรึงโมเดลและ20scoresก่อนเลือกcandidatecutoffs ใช้sourcecalibrationbenignของcandidateเอง comparator>=,งบ1%แบบinteger,5valid-rank blocks,ขั้นต่ำ1000benignต่อblock,cut=maxexactnextafterเดิม ไม่ยืมcutoff2k/10k ไม่เลือกtargetoracle ไม่ปรับbudget/guardย้อนหลัง

เพราะtraininginputsเหมือน10kทุกค่า ใช้fixedraw/jointraw/jointeffectivecohortsจากรุ่น16ร่วมกันทุกfamilyโดยไม่เปลี่ยนhashesหรือdenominators ตัวอย่างTCP308/UDP346joint effectivecommonยังใช้ร่วมกัน ต้องรายงานsupportและcoverageตามจริง ตรวจprimaryFPกลุ่มที่รุ่น17พบเฉพาะเพื่ออธิบายผล ไม่ใช้แถวเหล่านั้นกำหนดน้ำหนักหรือselecttrainingrows

## เกณฑ์ตัดสินที่ตรึงก่อนเห็นผล

ทุกviewใช้qualityselectorรุ่น6/13: deviceFPR<=1.2%,ทุกblock<=2%,supportedmacroRecallloss<=0.1pp,per-class loss<=floor(1%×support)โดยnoveln<20ไม่ใช้ยืนยัน, present-class typeF1loss<=1pp,targetsTCP/UDP/UDPplain support>=20ในอย่างน้อย2helddevices และuseful guardเดิม

เทียบoriginal115/ฐาน2k/candidateด้วยselectorเดิม และเพิ่มpreservationต่อ10kcontrolทุกviewสำหรับmacroRecall/per-class/actual-unmatched/common-unmatched/typeF1/coverage/useful guards ให้ชัดเจน การลดFPต้องไม่เกิดจากทำRecall/FNของ10kเสียเกินmarginที่ตรึงไว้

Researchpreferenceต้องผ่านpreservationต่อ2kและ10kทุกview,no worseworstdevice/blockFPRต่อcurrent2kและfixedobjectiveเดิมดีขึ้น: worstcommontargetRecall,commonmacroRecall,-worstdeviceFPR Qualifiedcandidateต้องผ่านabsolutequalityทุกviewและ10kpreservationด้วย ไม่มีunqualifiedfallback ไม่ใช้FPรวม/FPRเฉลี่ยเพียงค่าเดียว ไม่scanmultipliersหรือเปลี่ยนseed/foldจากheld

## ตรวจรับและทรัพยากร

ก่อนprepare: unit testsweights/invalidlabels/labelimmutability/จริงPipelineweight routing+bootstraprootmassบนsyntheticdata/guard10kpreservation พร้อมread-onlypreflightบน10inputsets และnoop10kไม่advance/การกลับไปใช้2kpredictionsไม่ถูกอ้างว่ารักษา10kRecall

หลังฝึก: ตรวจ10inputidentities/270fit-source groups,weightsทุกแถวและparametersเท่าcontrol,3,000trees masks/seeds/rootclassmass,30bootstrapclassweightproducts,20full scoresทำซ้ำจากโมเดลที่บันทึก,100calibrationblocks,60reference recordsตรงเดิม,6,160class countsและtypeF1sklearn80ครั้ง/AUCตามsupport/selectorซ้ำ พร้อมchecksumdataset/parent/sourceก่อนหลัง

ทุกfit/scoreใช้workerใหม่ วัดPipelinefit/score time,Windowspeakworkingsetและjoblibcompression3modelsize นิยามเดียวกับรุ่น16 Peakรวมimports/input/modelและตรวจตามขั้นงาน Controlsใช้ค่าประวัติพร้อมป้าย ไม่อ้างว่าbenchmarkพร้อมกันหรือมีRAMfit2kที่ไม่เคยวัด ไม่รวมpacketextraction/web

เก็บresults/rf_benign_weight_v18แยกจากเดิม รายงานไทยละเอียด/มือใหม่/CSV/JSON/3กราฟ ตรวจภาพจริงก่อนsealmanifest อัปเดตcurrentdocsพร้อมpreserveฉบับก่อนหน้า หากไม่ผ่านคงreferenceและเก็บผลทดลอง ไม่ขยายfolds/seedsหรือdeployอัตโนมัติ ไม่ทดลองfactorอื่นต่อเองในรอบนี้
