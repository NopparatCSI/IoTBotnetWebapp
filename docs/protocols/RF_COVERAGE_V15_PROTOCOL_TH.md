# ทดลองปรับการเลือกแถว TCP/UDP ภายใต้งบเดิม — รุ่น15

จัดทำเริ่ม26ตุลาคม2026 / ตรึงเพื่อรัน27ตุลาคม2026 · ผู้ใช้อนุญาตให้ทดลองขั้น1และขอสรุปว่าพร้อมขั้น2หรือยัง ไม่เริ่มขั้น2อัตโนมัติ

## คำถามและขอบเขต

การมีตัวแทนรูปแบบที่พบน้อยในข้อมูลฝึกช่วยRF11mask/sqrtหรือไม่ คงงบ2,000แถวต่อsource fileของGafgyt TCP/UDP เปลี่ยนเฉพาะrow selection ไม่เปลี่ยนCSV/labels/benign/คลาสอื่น/class weights/RF parameters/schema/MI_dir-H mask/วิธีcalibration ไม่เพิ่มsample weights

ใช้fold04/seed44เดิม ภายในouter-train5อุปกรณ์มี10fitsets แต่ละชุดfit3/cal1/held1รวม20ทิศทาง ฝึกRF11ใหม่10โมเดล ทำนายเต็ม20device score bundles เทียบmask/sqrtรุ่น10และoriginal115รุ่น6โดยใช้scoresเดิมของreferences ไม่ใช้outer validation/test ไม่เปลี่ยนAEหรือเขียนทับโมเดลเดิม

## วิธีเลือกแถวที่ตรึงก่อนfit

1. ทำแยกภายในsource fileของอุปกรณ์fit3เท่านั้น ใช้fingerprintfloat32หลังmask30คอลัมน์ตามpipelineเดิม อ้างfull valid-row cache/hashของรุ่น14ที่ตรวจchecksumแล้ว
2. ใช้default_rng([44,file_id,15]) เรียงpatternด้วยnp.uniqueตามnumpyรุ่นที่ล็อกไว้ ไม่ใช้score/error/held labelsเลือกรูปแบบหรือตัวแทน
3. จากsampleเดิม เลือกkeeperแบบสุ่ม1แถวต่อpatternที่มีอยู่แล้ว จากpatternที่ยังไม่ถูกแทน เลือกตัวแทนแบบสุ่ม1แถวต่อpattern
4. ถ้าเพิ่มMแถว ให้สุ่มเอาออกMแถวจากsampleเดิมที่ไม่ใช่keepers แถวอื่นเดิมคงไว้ เรียงraw row indicesตามเดิม ให้ครบ2,000โดยไม่มีrow indexซ้ำและครอบคลุมทุกeffective patternในsource file
5. ถ้ารูปแบบมากกว่างบหรือทำตามเงื่อนไขไม่ได้ ให้หยุด ไม่มีsampling-policy fallback เป้าหมายทั้ง10ไฟล์จากข้อมูลที่ตรวจเดิมมี93–110patternsจึงทำได้ในงบเดิม
6. คงลำดับsource-file blocks,labels,device IDs,file IDsและจำนวนแถวแต่ละไฟล์เหมือนcontrol เปลี่ยนเฉพาะrow indicesและค่าที่อ่านจากแถวเหล่านั้น ตรึงรายการเข้า/ออก identity/raw-X SHA และreference hashesครบ10fitsetsก่อนfitแรก

## โมเดลและcalibration

Cloneเฉพาะconfigurationจากpipelinecontrolของfitsetนั้น ไม่ใช้fitted treesเดิม ฝึกด้วยfit3ใหม่ ไม่ส่งsample_weight ใช้300trees/max_depth20/leaf1/max_features=sqrt/bootstrapTrue/class_weightbalanced_subsample/random_state44เดิม fit2threadsแล้วscore1thread ยืนยันparametersหลังฝึกตรงcontrol

เมื่อโมเดลและ20score bundlesถูกตรึงแล้ว จึงหาจุดตัดจากbenignของcalibrationdeviceของแต่ละrouteตามกฎเดิม: >=,งบ1%แบบinteger counts,5valid-rank blocks,อย่างน้อย1,000benignต่อblock,cutoff=max(nextafterของแต่ละกลุ่ม) Reference cutoffsคงจากผลเดิม ไม่ยืมtarget oracleหรือcutoffcontrolมาใช้กับcandidate

## เปรียบเทียบแถวอย่างยุติธรรมและไม่อ้างnoveltyเกินหลักฐาน

รายงาน3viewแยกกันโดยใช้prediction/cutoffเดียวกัน:

- **Fixed V10 reference:** คงraw115 unmatched/common masksจากcontrolรุ่น10 เป็นแถวชุดเดียวกับรายงานก่อนหน้า ใช้เทียบprimary FP/FN/Recall/typeF1กับผลเดิม คำว่าunmatchedในviewนี้ไม่รับรองว่าcandidateยังไม่เคยเห็นinputนั้น
- **Joint raw:** ต่อfitsetใช้unionของactual train references control+candidate; commonใช้unionข้ามfitsetsที่ไม่fitอุปกรณ์held เปรียบเทียบทุกfamilyบนmaskแถวเดียวกัน
- **Joint effective:** เช่นเดียวกับjoint rawแต่ใช้inputหลังmaskจริง เพื่อไม่เรียกแถวที่ตรงหลังprojectionว่าunseen

บันทึกactual-unmatched/commonของแต่ละfamilyแยกเป็นdiagnostics เนื่องจากtraining referencesต่างกันไม่ใช้ต่างdenominatorsมาเทียบguardโดยตรง กรณีcandidateครอบคลุมรูปแบบหายากแล้วjoint cohortเหลือน้อย ต้องรายงานsupportตามจริง ไม่ตีความN/Aเป็น100%หรือผ่าน

## เกณฑ์เลือกที่ตรึง

ใช้selector/quality guardsรุ่น6และpreservationเทียบcontrolตามรุ่น13โดยเปลี่ยนชื่อcandidateเท่านั้น บนแต่ละview: deviceFPR<=1.2%,ทุกblock<=2%,macro Recall loss<=0.1pp,per-class/actual-unmatched/common Recall lossตามinteger floor(1%×n)เมื่อnoveln>=20,typeF1 loss<=1pp,targetcoverageอย่างน้อย2held devicesต่อTCP/UDP/UDPplainและuseful

เปรียบเทียบresearch objectiveเดิม worst-common-target Recall,common macroRecall,-worst deviceFPR โดยเสมอกันคงcontrol เพิ่มการยืนยันการตีความดังนี้: เลือกcandidateเป็นresearch preferenceเมื่อfixed-cohortดีขึ้นตามกฎและผ่านpreservation/coverageบนjoint rawและjoint effectiveด้วย Qualified candidateต้องผ่านคุณภาพทุกview ไม่ใช้กลุ่มnovelที่supportไม่พอเป็นช่องให้advance ไม่มีunqualified fallback และไม่มีdeployอัตโนมัติ

## ตรวจรับ

ทดสอบsampling/minimal swaps/reproducibility/invalid budget/ไม่สูญเสียpatternเดิม/การปฏิเสธunsupported novelty ก่อนรัน ตรึงsource/protocol/inputsก่อนสร้างsamples ตรึงsamples10ชุดก่อนfit

ตรวจทุกsource fileและfitset: แถวvalidและอยู่fit3,2,000ต่อtarget file,ไม่มีrow IDซ้ำ,ยืนยันทุกeffective patternมีตัวแทน,จำนวนเพิ่ม=ลบ=จำนวนmissing patterns,non-targetrowsเดิม,labels/order/budgetsเดิม ตรวจhashes/projectionจากcacheที่ยืนยันกับCSVแล้ว

ตรวจRF parameters10โมเดล,3000trees max_features10/ไม่splitคอลัมน์mask,roundtrip/mask invariance,bootstrap-class-weight root mass30trees,ทำซ้ำfull20score bundles,sourcecalibration100blocks,countsทุกclass/cohort,typeF1และAUCตามมีsupport ตรวจselectorซ้ำและsource/model/dataset checksumก่อนหลัง

เก็บผลใหม่ที่results/rf_coverage_v15 แยกจากเดิม จัดรายงานไทยแบบอ่านง่ายและแบบละเอียด พร้อมCSV/กราฟ/manifest หลังตรวจครบแล้วค่อยแนะนำข้อ2: การเพิ่มปริมาณข้อมูลต้องเป็นการทดลองใหม่ที่ตรึงแผน ไม่เริ่ม5,000/10,000แถวหรือขยายfolds/seedsในรอบนี้
