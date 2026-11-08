> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/DECISION_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# การตัดสินใจจากรุ่น13

**candidateวิจัยที่แนะนำ: mask / sqrt**

คงRF11mask/sqrtรุ่น10แบบunweightedเป็นcandidateวิจัยหลัก เพราะweightedยังไม่ดีกว่าตามเกณฑ์advancementที่ตรึงก่อนfit

**โมเดลที่ผ่านเกณฑ์pilotครบ: ไม่มี**

ยังไม่มีfamilyผ่านเกณฑ์ครบ จึงไม่มีqualified/deployedmodelใหม่และไม่ขยายfolds/seedsในรอบนี้

เกณฑ์originalV6/V10และpreservationรุ่น12คงเดิม เปลี่ยนfamilycandidateเป็นweightedเท่านั้น คัดadmissibleจากRecall/macro/type/coverage/usefulmarginsเดิมเทียบcurrentmaskและworstdevice/blockFPRห้ามสูงขึ้น แล้วใช้worstcommontargetRecall,commonmacroRecall,-worstdeviceFPRตามลำดับ เสมอเก็บcontrol ไม่มีfallbackอ้างผ่าน ไม่มีdeployอัตโนมัติ

ผลpreservation: actual_unmatched_recall, common_unmatched_recall; admissible=False

ดู [การตีความและคู่ที่มีปัญหา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_masked_weights_v13/INTERPRETATION_TH.md) และ [model referencesที่แนะนำ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/research_recommendation.json) ไม่ได้deploy
