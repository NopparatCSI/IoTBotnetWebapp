# ตรวจแถวปกติที่รุ่น10kเตือนผิดเพิ่ม — รุ่น17

27ตุลาคม2026 · post-hoc development diagnosisหลังlearning curveรุ่น16 · ผู้ใช้อนุญาตให้ทำขั้นตรวจที่แนะนำ ไม่ใช่การอนุญาตทดลองฝึกถัดไปโดยอัตโนมัติ

## ขอบเขตและคำถาม

คงรุ่น10/2kเป็นฐานวิจัย ใช้scoresที่ตรึงไว้ของ2k/5k/10kจากfold04/seed44 ภายในouter-train5อุปกรณ์เท่านั้น ตรวจ20ทิศทางทั้งหมดโดยกำหนดคู่หลักล่วงหน้า fit_07: Danmini calibration→Samsung held ไม่เลือกเฉพาะคู่ที่สนับสนุนสมมติฐาน ไม่มีfit/refit/model inferenceใหม่ ไม่ปรับdataset/labels/AE/โมเดลเก่า ไม่เปิดouter validation/test features และไม่เลือกcutoffใช้งานใหม่

คำถามคือแถวปกติใดที่เปลี่ยน2kTN→10kFP คะแนนเปลี่ยนอย่างไร จุดตัดเดิมของแต่ละcapถ่ายโอนข้ามอุปกรณ์ได้หรือไม่ และรูปแบบbenignของแถวเหล่านั้นมีอยู่แล้วในselected fit benignหรือfull benign poolของfit3หรือไม่

## กลุ่มแถวและคะแนน

ต่อrouteใช้normal rowsเดียวกันและcutoffจากรุ่น16เดิม comparator>= แบ่ง4กลุ่ม disjoint/exhaustive: added FP, resolved FP, persistent FP, stable TN ตรวจnewFP-oldFP=added-resolved รายงานผลรวมข้ามroutesพร้อมระบุแถวเดิมถูกนับซ้ำเมื่อหมุนcalibration

2k/5k/10kใช้source calibration/held scoresเดิม ตรวจmetadata/row IDsกับbenign feature cache ทุกแถว เก็บquantiles0/1/25/50/75/90/95/99/99.5/99.9/100%,mean,FP/FPRแยกoverallและ5valid-rank blocks ตรวจsourcebudget1%แบบintegerครบ300cap-route-blocks ไม่เปลี่ยนthreshold

เปรียบเทียบempiricalCDF/KSพร้อมทิศทาง ไม่ใช้p-valueหรือการสมมติว่าแถวอิสระ Source-tail fractionนับtiesแบบ>= ใช้แสดงตำแหน่งคะแนนheldเทียบsourceของโมเดลนั้น เป็นdiagnostic percentile ไม่ใช่p-valueหรือscoreใช้งานใหม่

## บัญชีคะแนน/ตัวเลขcutoff

เฉพาะค่าจุดตัดที่มีอยู่เดิม: ต่อcandidate5k/10kนับFP4กรณี oldscore/oldcut,newscore/oldcut,oldscore/newcut,newscore/newcut บันทึกการแบ่งdifferenceสองลำดับและค่าเฉลี่ยสองลำดับที่บวกคืนdeltaจริง

คะแนนต่างโมเดลไม่จำเป็นมีscaleเดียวกัน Counterfactualเหล่านี้จึงเป็นบัญชีเชิงคณิตศาสตร์ ไม่ใช่causal attribution ไม่ใช้เลือกthresholdหรือclaimว่าการหยิบcutของอีกโมเดลผ่านsource budget ไม่searchtarget oracle/ไม่เสนอdeploycounterfactual

## Coverageและfeature diagnostics

ต่อfitsetอ่านrowsจริงของ2kและ10k ยืนยันbenign labels/devices/file IDs/row IDsตรงกัน Selected benign referenceมาจากแถวฝึกจริง ส่วนfull benign referenceคือvalid benignทั้งหมดของfit3เท่านั้น ไม่รวมcalibration/held สร้างhashesของraw115และeffectiveหลังmask30คอลัมน์ตามpipelineจริง ตรวจheldgroupsว่าตรงselectedbenign/fullfitbenign/trainattack2k/trainattack10kหรือไม่ รวมcross-label pattern ambiguityที่selectedbenignตรงattack ไม่ลบ/เปลี่ยนlabelแถวที่ตรงกัน

วัดจำนวนactivefeatures85ที่อยู่นอกselected/full min-max และq01-q99 ใช้ช่วงต่อfeature ไม่ใช่การรับรองOODหรือความสัมพันธ์หลายมิติ Exact patternไม่ตรงไม่ได้แปลว่าต้องเพิ่มจำนวนbenign และfullpoolmatchเป็นเพียงโอกาสให้ตรวจsamplecoverage ไม่ใช่หลักฐานว่าฝึกเพิ่มแล้วคุณภาพจะดีขึ้น

Featureprofilesสำหรับ4transitiongroups/heldall/calibrationall ใช้signed-log1pเฉพาะการแสดงผล ไม่เปลี่ยนinputRF แสดงrawmedian/logquantiles/สัดส่วนพ้นช่วง เปรียบเทียบadded FPกับstable TNเมื่อทั้งคู่n>=20เท่านั้น จัดอันดับabsolute median signed-log gapหารIQRselectedfitbenign; ถ้าIQR<=1e-12ใช้q99-q01 ถ้ายังศูนย์ใช้scale1 ตัด30maskedfeaturesออกจากranking/rangecounts ความต่างเป็นassociation ไม่ใช่RFfeature importanceหรือcausality

## ตัวอย่างและตรวจรับ

คู่หลักส่งออกไม่เกิน12แถวต่อtransitiongroupโดยเลือกตำแหน่งกระจายเท่า ๆ กันตามลำดับแถวเดิม ไม่ใช้เป็นsampleสถิติอิสระหรือfuturetrainingselection บันทึกraw row index0-based,data row1-basedและCSVphysical line1-based=row index+2 พร้อมscores/cuts/coverageและ115features ส่งออกอีกCSVที่เก็บnumeric stringsเดิมจากCSVต้นทางและตรวจfloat32cacheตรงกัน

ก่อนprepareทดสอบpartition/threshold ties/KS direction/counterfactual identity/masked range/constantfeatures/ตัวอย่างและsmallgroup guard ตรึงsource/protocol/inputsก่อนวิเคราะห์ เก็บsource snapshot/lock/route/reference seals ตรวจ60benign score vectors,300sourceblocks,20transitionpartitions,160coveragevectors,10fitreferences/envelopesและattackrefsจากfeaturesจริง,ตัวอย่างrawCSV,KSด้วยscipy,source/parent/datasethashesก่อนหลัง

เก็บผลใหม่results/benign_shift_v17 พร้อมรายงานไทยอ่านง่าย รายละเอียดCSV/JSONและ3กราฟ ตรวจภาพจริงก่อนsealmanifest ไม่แก้รายงานเก่าที่ตรึงไว้ อัปเดตเอกสารปัจจุบันพร้อมเก็บฉบับก่อนเปลี่ยน แล้วแนะนำการทดลองหนึ่งปัจจัยถัดไปจากหลักฐานโดยไม่เริ่มfitหรือปรับcutoffอัตโนมัติ
