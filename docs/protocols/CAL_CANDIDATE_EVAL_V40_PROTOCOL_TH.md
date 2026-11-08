# ขั้นประเมิน candidate รุ่น40 ด้วย EVAL ที่ตรึงเดิม

วันที่29ตุลาคม2026 (เริ่มเตรียมต่อเนื่องจาก28ตุลาคม) · ผู้ใช้อนุญาตประเมินcandidateตามแผน · ไม่เปลี่ยนprotocolcalibration/จุดตัด/controls/guards

## Freezeก่อนประเมิน

ใช้candidate3foldcutsที่ผ่านauditและตรึงใน `results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json` พร้อมไฟล์candidate_CAL_cutoffs.jsonเดิม float64ทุกบิต ไม่ใช้ตัวเลขที่ปัดในรายงาน ห้ามderive/ปรับcutจากEVAL ไม่เรียกcalibrate/fit/predictหรือสร้างdrawใหม่

ตรึงsource/tests/runtime/inputSHAและสำเนาcutfilesก่อนเปิดEVALarrays Outputใหม่ `results/cal_tail_protocol_v40/stage_B_EVAL_001/` ไม่เขียนทับCAL/implementation/ผลเก่า

## ข้อมูลและrouteที่ประเมิน

3innerfoldsเดิมกันEcobee/Ennio/SimpleHome1003 ไม่เปิดouter4 อ่าน9uniqueEVALscorebundlesที่ผูกSHAไว้ตั้งแต่ผลเก่า: รุ่น37coverage3, รุ่น36hybrid3 และรุ่น34source2ที่reuseRF11รุ่น30เดิม3

แต่ละfoldประเมิน5routes: candidate40ที่cutCALใหม่, D37ที่officialcut37เป็นwithin-modelcontext, primaryB36/CAL4, anchorA-source2/CAL4 และpracticalRF11-source2/V30-CAL2 Anchor/practicalใช้scorebundleเดียวกันแต่cutเดิมต่างกัน ไม่เอาsource4contextมาแทนcontrol

ตรวจmetadata6fieldsทุกแถวเท่ากัน, classes0–10, scoresfinitefloat64[0,1], cachedclosed_set/candidate_class, globalroleEVAL=2 และnormalblocks0–4เดิม ยึดroworder/groupIDsและcohort metadataเดิม ไม่อ่านrawCSV/feature/matrix/model

## Metricsและguards

ใช้semanticsเดิมจากรุ่น37: rowและpatternweighted detection, perclasssupport/alerts/recall, normalblockFPRทุกblock, closedtypeF1จากclassheadตรงและgatedtypeF1เป็นsecondary Primary/anchor/practicalใช้classheadของแต่ละโมเดล ไม่ใช้headcontrolแทนcandidate

ต้องผ่านFPR≤1.2%ทุกdevice/≤2%ทุกnormalblock; perclassRecallลด≤floor(1%×support)แถว; class-balanced/device-balancedmacroattackRecallลด≤0.1pp; present-classclosedF1ลด≤1pp; meanFPRลดจริง; targetGafgytTCP/UDP/MiraiScan/UDPplainมีsupport≥20ใน≥2devices และผ่านทั้งสามcomparisons ไม่ผ่อนguard/เปลี่ยนcontrolเมื่อเห็นผล

คืนcontrol/context12routesให้ตรงoldroute_metricsรุ่น37ก่อนยอมรับcandidate3routes เปรียบD37oldcutกับcandidateบนscoreเดียวกัน ตรวจmonotonicityว่าcutเพิ่มแล้วFPไม่เพิ่ม/TPไม่เพิ่มและclosedheadF1คงเดิม เก็บchangedrowsเพื่ออธิบายเท่านั้น ไม่ป้อนกลับไปเลือกcut/แถวฝึก

รายงานpointmetricsและexactintegerguards ไม่ทำbootstrap/RNGใหม่หรือใช้CIเป็นgateในรอบนี้ Independent auditทวนclasscounts/confusionmatrix/F1/row-patternmetrics/75normalblockratesและguarddecisionsโดยตรงจากcachedrows

## สถานะและผลลัพธ์

รันevaluationครั้งเดียวด้วยcutที่freezeไว้แล้ว Auditก่อนcompletion หากไม่ผ่านguardใดให้รายงานfailและคงreference10 ไม่promoteหรือค้นcutใหม่ หากผ่านทั้งสามก็ยังไม่รับรองproduction ต้องประเมินเสถียรภาพตามแผนถัดไป

ยังเป็นdevelopment/posthocเพราะโครงการเห็นEVALหลายรอบแล้ว ไม่อ้างindependentconfirmation เก็บsource/input/cut/metric/auditlocksและoldresultsครบ ทุกการทดลองอัปเดตHistorychatและSummarySimpleเป็นrevisionใหม่พร้อมเก็บฉบับเดิม
