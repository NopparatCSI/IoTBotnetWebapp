> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/DECISION_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# การตัดสินใจจากรุ่น12

**ข้อเสนอวิจัย: mask / sqrt**

คงRF11maskเดิมที่max_featuressqrtเป็นcandidateวิจัยหลัก รุ่น0.30ยังไม่ดีกว่าตามเงื่อนไขadvancementที่ตรึงไว้

**โมเดลที่ผ่านเกณฑ์pilotทั้งหมด: ไม่มี**

ยังไม่มีfamilyผ่านเกณฑ์ครบ จึงไม่เลือกโมเดลใช้งานและไม่ขยายfolds/seedsในรอบนี้

กฎถูกตรึงก่อนfit: originalguardsเหมือนV6/V10; candidateต้องรักษาRecall/macro/type/coverage/usefulเทียบcurrentmaskด้วยmarginsเดิม และworstdevice/worstblockFPRห้ามสูงขึ้น จึงเข้ากลุ่มadmissibleสำหรับadvancement จากนั้นใช้objectiveworstcommontargetRecall,commonmacroRecall,-worstFPRตามลำดับ เสมอกันเก็บcurrentmask ไม่ตัดสินจากค่าเฉลี่ยอย่างเดียว และไม่ผ่อนguardsหลังเห็นผล

ผลpreservation: macro_recall, class_recall, actual_unmatched_recall, common_unmatched_recall, type_F1; no_worse_worst_FPR=True; admissible=False

ไม่แทนโมเดลเดิมอัตโนมัติ ไม่เลือกoraclecutoff ไม่เปิดoutertest ไม่ฝึกหลายfolds/seedsต่อในรอบนี้ หากยังไม่qualifiedต้องแก้เหตุที่ไม่ผ่านก่อนconfirmation

ดู [เหตุผลเชิงตัวเลขและกรณีMiraiUDP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_max_features_v12/INTERPRETATION_TH.md) และ [referenceโมเดลวิจัยที่แนะนำ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/research_recommendation.json) ไม่มีการdeploy
