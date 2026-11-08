# ทดลองคะแนนเตือนและความมั่นใจระดับคลาส — รุ่น27

28 ตุลาคม 2026 · ผู้ใช้อนุญาตทดลองscore/classconfidence · ใช้coverageRF11รุ่น24เดิม ไม่มีfit/predictใหม่

คงmodel.joblib SHAเดิม/active85/weights/CSV/labels/AE/V23globalrolesและcurrentreference2k ไม่เปิดoutervalidation/test ใช้cachedoutputsของmodelเดิมทั้งหมด7bundles (CAL5sources+EVAL2held) ในรุ่น24/25 ข้อมูลEVALเดิมเคยทราบผลและวิเคราะห์FPแล้ว งานนี้จึงเป็นposthocdevelopment ไม่อ้างfinalindependentconfirmation

## วิธีที่ตรึงก่อนคำนวณthreshold/ผลใหม่

ให้S=1−P(benign),A=maxP(attackclass),M=P(attackอันดับ1)−P(attackอันดับ2) ใช้ค่าที่เก็บในscores.npz ไม่predictเพิ่ม

1. **attack_sum — control**: S ตามรุ่น25 และ4source block_maxcutoffเดิม ต้องreproduceผล442FP/16FN
2. **max_attack — primary**: A ใช้ความมั่นใจของattackclassที่สูงสุดโดยตรง
3. **benign_margin — diagnostic**: max(A−P(benign),0) ใช้หลักฐานว่าattackclassเดี่ยวชนะbenignเพียงใด
4. **attack_confidence — diagnostic**: A×M ลงน้ำหนักตามช่องว่างระหว่างattackclassอันดับ1/2

ทุกscoreอยู่0..1แต่margin/productไม่ใช่probabilityที่calibrateแล้ว P(anyattack)สูตรเดิมคำนวณถูกต้อง วิธีใหม่เพียงเปลี่ยนลำดับ/ความหมายคะแนนเพื่อทดลองtradeoff ไม่มีgrid/น้ำหนักที่ปรับจากEVAL primaryถูกกำหนดเป็นmax_attackล่วงหน้า วิธีรองรายงานประกอบ ไม่เลือกย้อนหลังจากEVALหรือpromoteอัตโนมัติ

## ตั้งจุดตัด

แต่ละmethod/heldใช้เฉพาะCALbenignของอีก4อุปกรณ์ต้นทางตามรุ่น25 (fit3+caldeviceเดิม) ตัดhelddeviceออก ตั้ง1%integerbudget/nextafter/score>=thresholdแยก20device×rankblock constraints แล้วใช้cutสูงสุด(min1000ต่อblock) สูตรscoreเดียวกันต้องใช้ทั้งCALและEVAL ไม่ใช้cutตัวเลขเดียวกันข้ามscoreที่ความหมายต่างกัน ตรึง7derivedbundlesและ8cutoffsก่อนคำนวณEVALmetricsใหม่

## ประเมินและตัดสินใจ

ทั้งสองheldDanmini/Samsungใช้EVALrows/groupsเดิม เปลี่ยนเฉพาะscore/cutoff Candidateattackclassและclosed-setargmaxคงเดิม รายงานFP/FN/FPR/attackRecall/perclassalertRecall/closedและgatedtypeF1/5benignblockFPR ทั้งrowweightedและpatternweighted

Primaryผ่านเชิงpilotเมื่อทุกheldFPR<=1.2%,ทุกbenignblock<=2%,alertsโจมตีรายclassลดไม่เกินfloor(1%×support)เทียบattack_sumรุ่น25, class-balanced/device-balancedmacroattackRecallลด<=0.1percentagepoint,closedpresentmacroF1ลด<=1pp,มีrecallเป็นบวกและmeanFPRลดจริง ไม่เปลี่ยนเกณฑ์จาก397FPที่เคยเห็น การคงnetRecallไม่รับประกันว่าTPแต่ละแถวเหมือนเดิม จึงรายงานlostTP/recoveredFNรายclassและresolved/persistent/newFPเสมอ รวมการเปลี่ยนเฉพาะกลุ่ม397FPเดิมของSamsungแยกจากFPใหม่ทั้งชุด

คำนวณpairedclass-stratifiedglobal-groupbootstrap2,000ครั้งต่อmethodใหม่เทียบattack_sum: FPR/Recallbenign,TCP,UDP,Mirai_scan,UDPplain ทั้งrow/pattern ใช้multiplicityเดียวกันข้ามmethods/devices seed[44,24,2400,class_index] เป็นconditionalCIบนmodel/cut/splitเดิม ไม่ใช้เลือกmethod/cutoff ไม่ถือแถวซ้ำ/rotationsเป็นตัวอย่างอิสระ UDPplainในpilotมีเพียงDanmini จึงไม่qualifiedครบ5devicesแม้pilotผ่าน

## ตรวจรับ

ทดสอบสูตรด้วยกรณีbenignเป็นargmaxแต่Sสูง/attackties/margin0/ขอบเขต0..1/ไม่แก้input ตรวจderivedscoresด้วยสูตรอิสระและmetadataเทียบparent ตรวจglobalroles/heldexclusion/CALbenign/min1000,8cuts/sourceconstraints/8metricsและtransitions/decision/bootstrapซ้ำ Controlต้องตรงรุ่น25ทุกค่าและclosed-setF1ต้องคงเดิมทุกmethod ไม่มีmodel.joblibใหม่หรือpredictcall ใช้SHAพิสูจน์model/parent/cache/CSV/referenceเดิม เก็บรายงานไทย/กราฟ/currentdocsฉบับก่อนแก้และmanifestใหม่ ผลไม่ดีให้รายงาน tradeoff ไม่ผ่อนเกณฑ์หรือเลือกเฉพาะFPที่ดีขึ้น
