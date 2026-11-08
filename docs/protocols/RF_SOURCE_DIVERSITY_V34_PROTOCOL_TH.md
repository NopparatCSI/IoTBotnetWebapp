# RF11 source2 เทียบ source4 — การทดลองรุ่น34

วันที่28ตุลาคม2026 ผู้ใช้อนุญาตให้ฝึกใหม่3โมเดลและเทียบทั้ง CAL4เดียวกันกับฐานรุ่น30/CAL2เดิม ใช้ selected rows ที่ตรึงและตรวจพร้อมรุ่น33เท่านั้น ไม่สุ่มใหม่ ไม่แก้ preparation_lock รุ่น33ที่ fit_authorized=false

## คำถามและขอบเขต

เพิ่ม source จาก2เป็น4ใน original train5 ช่วยลด FPRข้ามอุปกรณ์โดยรักษา Recall/การจำแนกคลาสหรือไม่ กันEcobee/Ennio/SimpleHome1003ทีละเครื่องตาม3innerfoldsเดิม Danmini/Samsung เปลี่ยนจากpilotconfirmationเป็นdevelopmentsourceอย่างเปิดเผย ไม่เป็นconfirmationอิสระ ไม่มี outer validation/test4เครื่อง ไม่มีการเพิ่มbinaryหรือฝึกAE

คง FIT155198/205198/155198แถวต่อแบบ benign5198ทุกfold และจำนวนแต่ละcanonicalclass/targetslotตรงกัน source2 reuse RF11รุ่น30 source4ฝึกใหม่3โมเดล RF300/depth20/sqrt/leaf1/seed44/balanced_subsample/bootstrapเหมือนเดิม ไม่มีextra sampleweight MaskMI_dir/H30รับ115ใช้85features ตรวจseed/300bootstrapdraws/rootbalancedmassตรงคู่ source2/4

## ลำดับตรึงหลักฐาน

1. ตรวจV33manifest/rowsและsource CSV/cache/referenceเดิม ผูกsource/tests/แหล่งคำนวณตัววัด/ไลบรารี/runtimeในexperimentlockใหม่ก่อนfit
2. Freeze6FITsamples/8CAL-EVALcohortsก่อนfit ตรวจraw-featureSHA/fingerprints/roles/sourceexclusion/groupoverlap0 ตรงรุ่น33/30
3. source2 reuse3โมเดล+9scorebundlesเดิม(CAL2และEVALต่อfold) เพิ่มCALDanmini/Samsungอีก6bundles; source4ใหม่3โมเดลและ15scorebundles รวม21new+9reuse=30scorebundles ไม่เขียนทับรุ่น30 Freezeทั้งหมดก่อนตั้งcut
4. แต่ละarmตั้งcutจากCAL benign4sourceชุดเดียวกันทุกแถว แบ่ง5blocksต่อsource รวม20constraintsต่อcut ใช้maxของcutที่คุมงบfloor(1%×N)ทุกblock minimum1000 ใช้>=และnextafterตามนโยบายรุ่น25เดิม ไม่มีhelddeviceในCAL ตรึง6cutsก่อนEVALmetrics
5. คำนวณ3วิธี source2/CAL4, source4/CAL4, source2รุ่น30/CAL2 โดยRF11แต่ละโมเดลให้closed/candidateclassของตนเอง คะแนนโจมตี1-Pbenignเหมือนเดิม ตรวจตัวเลขรุ่น30เดิมทำซ้ำได้ทุกค่า

## เกณฑ์ที่ตรึง

Primary source4/CAL4เทียบsource2/CAL4 และpractical source4/CAL4เทียบsource2รุ่น30/CAL2 ต้องผ่านทั้งคู่: candidateFPR≤1.2%ทุกเครื่อง/≤2%ทุกblock; per-class Recallที่มีsupportลดได้ไม่เกินfloor(1%×support)แถว; class-balanced/device-balanced macro attack Recallลด≤0.1pp; present-class closed-type macroF1ลด≤1pp; mean deviceFPRลดจริง และอย่างน้อย2เครื่องมีsupport≥20ของgafgyt_tcp/gafgyt_udp/mirai_scan/mirai_udpplain คงguardsemanticsรุ่น30/32 ไม่เลือกจากFP/FNรวม

รายงานrow-weighted/pattern-weighted ทุกคลาส/5normalblocksและpairedglobalgroupbootstrap2000ด้วยseedเดิมสำหรับทั้งprimary/practical ข้ามarm/deviceใช้groupmultiplicitiesร่วมกันตามรุ่น24 CIsเป็นconditionalบนmodels/cuts/splitที่ตรึง ไม่แทนความเสถียรหลายseed และไม่สรุปว่าทุกเหตุการณ์อิสระ

## Auditและการตัดสิน

ทำนายซ้ำเต็ม30bundlesรวม9reusedจากโมเดลจริง ตรวจ6source2/4modelidentities/900pairedtreebootstrapdraws/roots/mask ตรวจcutsอิสระจากorderstatisticsและintegerbudget ตรวจconfusion/classcounts/blocks/closedF1อิสระ และrecomputepairedmetrics/guards/CI ตรวจparent/cache/CSV/referenceSHAไม่เปลี่ยน

ทุกผลเก็บแยกรุ่น34 ไม่มีauto-promote หากทั้งคู่ผ่านจึงแนะนำหลายseeds/foldsภายในtrain5 ถ้าไม่ผ่านคงรุ่นอ้างอิงเดิม ไม่เปลี่ยนseed/cut/เกณฑ์ย้อนจากEVAL เพื่อให้ผ่าน รุ่น33พบจำนวนuniqueFITgroupsแบบ4เครื่องลดลงทุกfold จึงต้องเปิดเผยทั้งtrainingcoverageและผลจริง ไม่อ้างว่าsourceมากขึ้นแปลว่าครอบคลุมกว่าเสมอ
