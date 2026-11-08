# ตรวจ features และความครอบคลุมข้อมูลฝึก — รุ่น20

27 ตุลาคม 2026 · งานวินิจฉัยต่อจากรุ่น19 · ไม่ฝึก/scoreโมเดลใหม่ ไม่แก้dataset/labels/AE/reference/threshold

ขอบเขตfit_07 Danmini→Samsung และfit_06 Danmini→SimpleHome รุ่น10kเดิม mask/sqrt ใช้ข้อมูลเฉพาะoriginal-train5ตามsplitเดิม อ้างคะแนน2kเพื่อแบ่งbenignที่เพิ่งเป็นFPหลังเพิ่มแถว ห้ามใช้calibration/heldเป็นreferenceหรือbasisสำหรับระยะทาง

ตรึงcode/tests/protocol/แถว10k/cohorts/คะแนน2kและ10k/จุดตัดเดิมและoracleเชิงวินิจฉัยรุ่น19/parent manifests/cache identitiesและarrays/model/schema/currentreferenceก่อนวิเคราะห์ เก็บsource snapshot ตรวจhashก่อนและหลัง ข้อมูลfeaturesอ่านจากcacheที่ผ่านการเทียบCSVต้นฉบับ float32ตามที่RFได้รับจริง

กลุ่มbenign: FP10k, TN10k, addedFP2k→10k, FPที่oracleยังเตือน, FPที่oracleแก้คืน ส่วนโจมตีเน้นTCP/UDP/mirai_scanในjoint_effective_commonรุ่น16เดิม: FNที่sourcecut, TPที่หลุดเมื่อยกเป็นoraclecut และTPที่oracleยังตรวจพบ เก็บsupport/ข้อจำกัดกลุ่มเล็กเสมอ ทุกgroupเป็นposthocdiagnostic ไม่ให้ย้ายheldผิดพลาดเข้าtrainหรือเลือกfeature/cutoffใช้งานจากกลุ่มเหล่านี้

ตรวจ85activefeaturesจริงเท่านั้น และรายงานmask30featuresเดิมไม่ถูกsplit ตรวจactualRFsplitcounts/impurityimportanceจากโมเดล10kเดิมเป็นข้อมูลประกอบ ไม่มีcausalinterpretation

ความครอบคลุมรายกลุ่มใช้ทุกแถว: exacthashทั้งraw115และmasked85 เทียบselectedsameclass/fullsameclassของfit3 และbenign/attackที่เลือกฝึก ตรวจช่วงminmaxและq01–q99ของsameclassselected/full ไม่อ้างว่าการอยู่ในช่วงรายfeatureพิสูจน์ว่าครอบคลุมการจับคู่ทุกมิติ ตรวจจำนวนแถว/unique patternsที่เลือกเทียบfullpoolแยกอุปกรณ์/คลาส และชี้ส่วนfullpoolที่ยังไม่เคยเลือก

ระยะทางเชิงสำรวจ: fit-onlyempiricalmidrankpercentileจากแถว10kจริงทุกคลาส ใช้85มิติเท่ากัน คำนวณEuclidean/sqrt(85) โดย2threadsระหว่างqueryกับunique85patternsในreference (แต่ละreferenceเป็นselectedbenign/fullbenign/selectedattack/selectedsameclass/fullsameclassจากfit3เท่านั้น) สเกลแต่ละมิติอยู่0..1 ไม่หารด้วยIQRจิ๋ว Targetนอกช่วงจะsaturateที่0/1 จึงต้องดูrangechecksแยก ไม่อ้างว่าระยะทางเป็นRFprobabilityหรือพิสูจน์density/สาเหตุ การเพิ่มpoolทำให้nearestdistanceลดได้ตามนิยาม ไม่ใช่หลักฐานว่าretrainingจะดีขึ้น

queryสำหรับระยะทางเลือกแบบdeterministicสูงสุด256แถวต่อgroup; ใช้unionเพื่อลดงานซ้ำ กลุ่มเล็กใช้ครบทุกแถว รายงานsample_n/population_nเสมอ ไม่อ้างdistanceบนsampleว่าเป็นสถิติครบประชากร ข้อมูลcoverageและfeatureprofilesใช้ทุกแถวของgroupจริง

featurecontrast: benignFPเทียบTN, addedFPเทียบTN, oraclepersistentFPเทียบTN; แต่ละattackFNหรือlostTPเทียบoracleTPของคลาสเดียวกัน ใช้rawmedians/zero fractions/fitpercentilegap/KS/absrankbiserialที่คิดties ไม่จัดอันดับความน่าเชื่อถือเมื่อmin(group,control)<20 และไม่ใช้featureassociationเป็นคำสั่งลบfeatureโดยตรง ไม่ใช้p-valuesเลือกfeature กลุ่มน้อยยังส่งdescriptiveprofilesพร้อมsmall_groupflag

ตรวจรับ: metadata/คะแนน/cohortsกับรุ่น19ตรงทุกค่า; fitselectedตรงmetadata/rawX identityรุ่น16; referencesทั้งหมดfit3only; fullpoolรวมselectedทุกแถว; exacthashจากXเทียบhashcache; directrange/coveragecounts; percentileและnearestด้วยindependentreferenceอย่างน้อยกรณีตรวจตัวอย่าง; featureสถิติเทียบdirectcalculationและscipy; source/models/cache/dataset/parent artifactsไม่เปลี่ยน เก็บตัวอย่างmetadata/nearestreferenceจากtrainพร้อมระยะทางและข้อจำกัด ไม่บันทึกthresholdใหม่สำหรับinference

ปิดงานด้วยรายงานไทยละเอียด/มือใหม่/กราฟที่ตรวจภาพจริง/updatecurrentdocsพร้อมเก็บก่อนแก้/manifest ข้อเสนอfitถัดไปต้องอิงหลักฐานแต่ไม่เริ่มfitในงานนี้ ห้ามเพิ่มน้ำหนัก/เปลี่ยนจำนวนฝึก/mask/สถาปัตยกรรมโดยอัตโนมัติ
