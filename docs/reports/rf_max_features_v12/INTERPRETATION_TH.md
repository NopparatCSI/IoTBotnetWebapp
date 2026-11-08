> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/INTERPRETATION_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลประเมินและรุ่นที่แนะนำหลังทดลอง max_features

**เลือกคง RF11mask รุ่น10ที่ใช้ max_features=sqrt เป็นcandidateวิจัยหลัก ไม่เลือก0.30** ตามเงื่อนไขที่ตรึงก่อนfit ทั้งoriginalqualityguardsและการรักษาผลดีของcurrentmask

| ตัววัด | RF11mask sqrt เดิม | RF11mask0.30 |
|---|---:|---:|
| FPRเฉลี่ยเท่ากันheld | 1.295% | 1.281% |
| FPRแย่สุดรายdevice | 6.088% | 5.494% |
| FPRแย่สุดรายblock | 12.196% | 11.505% |
| commonTCPRecallเฉลี่ย | 87.42% | 87.12% |
| commonUDPRecallเฉลี่ย | 76.73% | 74.86% |
| present-classmacroF1เฉลี่ยheld | 98.250% | 97.694% |
| FNรวมการประเมินซ้ำ | 4,947 | 56,728 |

FPRดีขึ้นเล็กน้อยและworstFPRลดลง แต่ยังเกินเกณฑ์device1.2%/block2% ส่วนRecall/F1แย่ลงและไม่ผ่านpreservationที่ประกาศก่อนfit จึงไม่คุ้มเลือก0.30เป็นตัวแทนcurrentmask ผลยังจำกัดfold04/seed44 ไม่ใช่ข้อพิสูจน์ว่า0.30จะด้อยกว่าเสมอในทุกข้อมูล

## จุดที่ทำให้FNเพิ่มมาก

คู่Samsung→Danmini fit_07: FNทุกattack134→52,004 โดยMiraiUDPจาก20→51,879แถวในsupport237,665แถว ตรวจrawrowidentity/ค่าฟีเจอร์/labelsตรงcontrolและreproduceคะแนนจากserializedmodelแล้ว ไม่ใช่การเปลี่ยนdataset

cutoffที่เลือกจากbenignSamsungเพิ่ม0.38667→0.54333ตามสูตรเดิม ขณะเดียวกันF1การจำแนกชื่อคลาสของDanminiลด97.93→93.73% และMiraiUDPจำนวนมากถูกargmaxเป็นbenignในcandidate (รายละเอียดcritical_case.json) จึงมีการเสียคุณภาพการจำแนกด้วย ไม่สรุปว่าเกิดจากcutoffสูงเพียงอย่างเดียว และไม่ใช่เหตุผลให้นำcutoffcontrolไปยืมใช้กับcandidateที่scaleคะแนนต่างกัน

MiraiUDPเป็นคนละclassกับGafgytUDPในตารางcommonUDP การดูเฉพาะTCP/UDPcommonหรือAUCเฉลี่ยจะไม่เห็นความเสียหายก้อนใหญ่นี้ AUCของcommonTCP/UDPดีขึ้นใน0.30แต่Recallที่sourcecutoffและคลาสMiraiUDPแย่ลง แสดงว่าต้องดูทุกclass/routeร่วมกัน

FNรวม56,728เป็นrepeatedevaluationsข้าม20directions ไม่ใช่56,728เหตุการณ์อิสระ ก้อนMiraiUDPที่ระบุเป็นจำนวนแถวของกรณีเดียว ไม่ยืนยันจำนวนการโจมตีจริงหรือrecordingsอิสระ

## รุ่นที่เก็บและสถานะ

- เก็บcurrentRF11maskรุ่น10 sqrtเป็นcandidateวิจัยหลัก มีreference10fitsetsในresearch_recommendation.json ไม่ได้copyทับหรือdeployโมเดล
- เก็บผล0.30เป็นผลทดลองลบเพื่ออ้างอิง ไม่เพิ่มค่าอื่นหรือฝึกseeds/foldsต่ออัตโนมัติ
- ยังไม่มีfamilyผ่านqualityครบในpilotนี้ จึงไม่มีqualified/deployedmodelใหม่ หัวข้อความเสถียรยังไม่เสร็จ
- หากปรับต่อ ควรใช้currentmaskเป็นcontrolและตั้งสมมติฐานใหม่จากกลุ่มที่เสีย/ไม่ผ่าน ไม่เพิ่มmax_featuresต่อจากค่าเฉลี่ยFPRที่ดีขึ้นเพียงเล็กน้อย

ฝึกครบ10โมเดล/20scorebundles เปรียบเทียบ60routeevaluations ตรวจรับ3000trees/100calblocks/counts/F1/AUC/selectorผ่าน Dataset/labels/cache/AE/โมเดลและcutoffใช้งานเดิมคงเดิม ไม่เปิดoutertest
