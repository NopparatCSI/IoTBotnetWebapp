# ข้อ2: ทดลองจำนวนแถวฝึก RF11 — รุ่น16

ตรึงก่อนfitวันที่27ตุลาคม2026 · ผู้ใช้อนุญาตให้ทดลองข้อ2และขอคำแนะนำต่อเมื่อเสร็จ

## คำถามและขอบเขต

เมื่อคงวิธีสุ่มแบบเดิม การเพิ่มattack capต่อsource fileจาก2,000เป็น5,000และ10,000ช่วยคุณภาพข้ามอุปกรณ์เพียงใด และใช้ทรัพยากรเพิ่มเท่าใด ไม่ผสมcoverage samplingรุ่น15กับการเพิ่มจำนวน

คงRF11mask/sqrtรุ่น10เป็นcontrol: fold04/seed44 ภายในouter-train5อุปกรณ์ fit3/cal1/held1 หมุนครบ10fitsets/20ทิศทางต่อขนาด Reuse10control modelsและคะแนนเดิม ฝึก20RF11ใหม่ (10ต่อcapใหม่) สร้าง40score bundlesใหม่และทำซ้ำ20control bundlesเพื่อวัดต้นทุนภายใต้นิยามเดียวกัน ไม่เพิ่มBinary/AE ไม่แก้CSV/labels/โมเดลเก่า ไม่อ่านouter validation/test ไม่เปลี่ยนCURRENT_RESEARCH_REFERENCEอัตโนมัติ

## ตัวสุ่มแบบnestedที่ตรึง

1. ทำภายในsource fileของfit3เท่านั้น เริ่มจากraw row IDsจริงของRF11รุ่น10 ไม่ใช้คะแนน/ข้อผิดพลาด/labelsของheldหรือcalibrationเลือกแถว
2. Benign rowsเดิมทุกแถวคงเหมือนกันทุกขนาด Attack capใช้min(cap,valid_rows) ถ้าsourceมีน้อยกว่าcapให้ใช้ทุกvalid rowและรายงานจำนวนจริง ไม่มีrow indexซ้ำ
3. ใช้default_rng([44,file_id,16]) สุ่มตำแหน่งเพิ่มจากvalid positionsที่ยังไม่อยู่ในsampleเดิมโดยไม่คืนตัวอย่าง จำนวนเท่ากับmin(10000,pool_rows)-old_rows เก็บลำดับผลสุ่มไว้ ชุด5,000ใช้prefixที่ต้องเติม ชุด10,000ใช้ทั้งหมด แล้วเรียงraw row IDsภายในsourcefile
4. ชุด2,000ตรงcontrolทุกค่า ชุด5,000เก็บชุด2,000ครบ ชุด10,000เก็บชุด5,000ครบ ไม่มีการตัดแถวเก่าเพื่อรับรูปแบบที่เลือกเอง Seedต่อfileทำให้sourceเดียวกันได้ตัวอย่างตรงกันในทุกfitsetที่ใช้sourceนั้น
5. คงลำดับsource blocksและสร้างlabels/device/file IDsจากmetadataเดิม จำนวนlabelsเพิ่มตามจำนวนแถวโจมตีจริง ตรึงrows/identities/raw-X SHA/class counts/referencesครบทั้ง30fitset-cap combinationsก่อนfitใหม่ครั้งแรก

## โมเดลและจุดตัด

Cloneconfigurationจากpipelinecontrolแต่ละfitset ไม่ใช้fitted treesเดิม คง300trees/max_depth20/leaf1/max_features=sqrt/bootstrap/class_weight=balanced_subsample/random_state44เดิม fit2threads/score1thread ไม่ส่งsample_weightเพิ่ม สูตรclass weightingเดิมคงไว้ แต่ค่าน้ำหนักจริงตามbootstrap/class countsอาจเปลี่ยนเมื่อจำนวนข้อมูลเปลี่ยน ซึ่งเป็นส่วนหนึ่งของการเพิ่มcap

ตรึงโมเดลและscoresทุกขนาดก่อนคำนวณcutoffcandidate โดยใช้เฉพาะbenignของsource calibration device: comparator>=,งบ1%แบบinteger,5valid-rank blocks,อย่างน้อย1,000ต่อblock,cut=maxexactnextafterของแต่ละblock ไม่ใช้held oracle ไม่ยืมcutoffcontrol Reference cutoffsคงเดิม

## Cohortsสำหรับเปรียบเทียบ

- Fixed raw115 unmatched/commonใช้controlรุ่น10เดิม รายงานเพื่อเทียบแถวชุดเดิม แต่ไม่อ้างว่าcandidateยังไม่เคยเห็นแถวเหล่านี้
- Joint raw/effectiveใช้unionactualtrainทุกขนาด ก่อน/หลังmaskตามลำดับ เนื่องจากnestedจึงเท่ากับreference10,000 ต่อfitset ส่วนcommonใช้unionข้ามfitsetsที่ไม่fithelddevice เปรียบเทียบทุกfamilyบนmasksเดียวกัน
- เก็บactual unmatched/commonของแต่ละcapแยกdiagnostic ไม่ใช้ต่างdenominatorsเทียบquality guards
- ตรึงreference hashesและ20cohort bundlesก่อนfitแรก ทั้งหมดมาจากoriginal-train5เท่านั้น ไม่ใช้cohort supportย้อนกลับไปเลือกแถวฝึก รายงานnและอุปกรณ์support>=20ตามจริง ไม่ตีความN/A/แถวmatchedว่าเป็นunseen success

## เกณฑ์ตัดสินก่อนเห็นผล

แต่ละcandidateเทียบoriginal115 baselineและcurrentmaskตามselectorรุ่น6/13 บนfixed raw,joint raw,joint effective: deviceFPR<=1.2%,ทุกblock<=2%,supportedmacroRecall loss<=0.1pp,per-class lossไม่เกินfloor(1%×n) โดยnovelกลุ่มn<20ไม่ใช้ยืนยัน, present-class typeF1 loss<=1pp,targetsTCP/UDP/UDPplainมีsupport>=20ในอย่างน้อย2helddevices และuseful guardsเดิม

Qualifiedcandidateต้องผ่านทุกviewและpreservationเทียบcurrentmask Preferred researchcandidateต้องfixed objectiveดีขึ้นพร้อมjoint raw/effective preservation+coverage และworst device/blockFPRไม่แย่ลง Objectiveเรียงworst common targetRecall,commonmacroRecall,-worstdeviceFPR แล้วเสมอเลือกcapเล็กกว่า Predeclareทั้ง5kและ10k ไม่เลือกseed/fold/ขนาดเพิ่มเติมจากผล ไม่ยกระดับแบบunqualified fallback และไม่ปรับreferenceอัตโนมัติ

## ทรัพยากร

แต่ละfit/scoreรันในPython workerใหม่ วัดWindows PeakWorkingSetSizeจากGetProcessMemoryInfoโดยไม่ติดตั้งแพ็กเกจเพิ่ม fit_secondsจับเฉพาะPipeline.fit; peakfitworkerรวมimports/input/fit/บันทึกและโหลดกลับ Scoreทุกขนาดใช้chunk5,000,1threadและนิยามเดียวกัน วัดscore_secondsเฉพาะpipeline scoring,รายงานวินาทีต่อ100kแถว/throughput และpeakscoreworkerก่อนserializeคะแนนหรือโหลดreferenceมาเทียบ รวมimports/input/modelที่โหลดแล้ว

2kไม่fitใหม่ เวลาfitใช้ค่าhistoricalรุ่น10และติดป้ายชัดเจน RAMfit2kไม่มีค่าจึงN/A ไม่ประมาณแทน Score2kวัดใหม่20bundlesและตรวจตรงscoresเดิม โมเดลทุกขนาดใช้joblibcompression3และรายงานbytesจริง ค่าเวลา/RAMเป็นการวัดเครื่องนี้ ไม่ใช่packet extractionหรือweb endpoint benchmark

## ตรวจรับและรายงาน

- ก่อนprepare: unit testsnested/seed/invalid budget/coverage guards/Windows memory API และread-only preflightบน40attack sources/40reference routes พร้อมselectorกรณีผลเท่าเดิมไม่advance
- ตรวจ30samplesทุกไฟล์: แถวvalid,อยู่fit3,cap/minrule,nested,benignเดิม,labels/devices/file IDsถูกต้อง,sourceเดียวกันเลือกเหมือนกันในfitsets,control rawX/identityตรงเดิม ตรวจraw/effective fingerprintsกับinputจริง
- ตรวจ20models/6,000trees,parameters/seed/max_features10/ไม่splitmask,roundtrip/mask invariance,bootstrap class-weight root mass60trees โดยไม่มีextra sample weights
- ทำซ้ำfullคะแนนทุกขนาด60bundlesจากโมเดลที่บันทึกในfreshworkers (new40/control20) ตรวจFIELDS/closed_set/scoresตรงทุกแถว ตรวจcohort definitions/pooledreferences/directprojection และsourcecalibration200blocks
- ตรวจclass counts7groups×11classes×80routes=6,160,normalblocks,typeF1ด้วยsklearn80ครั้ง,AUCตามsupportและselectorซ้ำ ตรวจdataset/parentmodels/sourcehashesก่อนหลัง
- รายงานไทยแบบมือใหม่และแบบละเอียดพร้อมCSV/JSON/3กราฟ ตรวจภาพจริงแล้วsealmanifest เก็บresults/rf_learning_curve_v16แยกจากเดิม

เมื่อเสร็จให้แนะนำงานต่อจากผลจริง ถ้าpilotยังไม่ผ่านไม่ขยายfolds/seedsหรือเปิดoutertest และไม่เพิ่มขนาด/เปลี่ยนbenign/สถาปัตยกรรมอัตโนมัติ ผลหนึ่งfold/seedยังไม่รับรองเสถียรภาพหรือproduction
