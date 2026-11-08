> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7/REPORTING_NOTE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# การวัดเสริมเพื่ออ่านผลคะแนน

กำหนดหลังล็อกcoreprotocolและเริ่มfit แต่ก่อนประเมินcutoff/candidateoutcomesของรุ่น7: เพิ่มROC AUCของcommon-unmatched TCP/UDP/UDPplainเทียบกับallbenignของhelddeviceชุดเดียวกัน เพื่อแยกการจัดอันดับคะแนนออกจากผลของoperatingpoint

เป็นdescriptive reportingเสริมเท่านั้น ไม่ใช้เลือกcandidate ไม่เปลี่ยนsourcecutoff/guards/objective/ระดับleaf ข้อมูลsupportและcohortคงตรงรุ่น6 AUCคำนวณด้วยMann–Whitney/tiesครึ่งหนึ่งและตรวจเทียบsklearnในaudit ทั้งsourceและtargetdatasetเคยใช้developmentแล้ว จึงไม่อ้างผลยืนยันอิสระ
