# ส่งต่องานหลังเตรียม protocol41 ข้อ1


29ตุลาคม2026 · ข้อ1เสร็จแล้ว: เตรียมและตรึง protocol41 สำหรับตรวจรับการถ่ายโอน CAL ระหว่าง source ยังไม่รันข้อ2 รุ่นฝึกล่าสุด37 ผลวินิจฉัย/ประเมินที่เสร็จล่าสุด40 และ reference10เดิม

พบว่าการกันCALsourceออกทีละเครื่องทำครบ24กรณีในรุ่น38แล้ว จึงแก้ข้อเสนอเดิมให้ตรวจรับและใช้ผลเก่า ไม่รันซ้ำอ้างเป็นผลใหม่ ส่วนเพิ่มที่กำหนดไว้คือแยกกลุ่ม input ของsourceที่กันออกว่าซ้ำกับ CAL3sourcesที่เหลือหรือไม่ โดยใช้ diagnostic cutsเดิม ไม่ตั้งcutแยกกลุ่ม

เตรียมรายการ24cachedCALscorebundlesของ36/37และmetadata11ไฟล์พร้อมSHAเท่านั้น ยังไม่เปิด numerical arrays ไม่คำนวณcut/FPR/Recall/F1/partitionใหม่ ไม่สร้างrunner/analysis_001 ไม่สุ่ม/fit/predict ไม่เปลี่ยนdataset/AE/selector/officialcuts/reference และไม่อ่านEVALเพื่อเลือกวิธี

sourceที่กันออกจาก CALยังอยู่ใน FIT ของโมเดลเดิม จึงไม่ใช่การรับรองเครื่องที่โมเดลไม่เคยเห็น กลุ่มsource-specificหมายถึงไม่อยู่ในCAL3sourcesที่เหลือเท่านั้น ผลCALbenignไม่วัดattackRecall/F1 และไม่ทำให้candidate40ที่ไม่ผ่านกลายเป็นผ่าน

ข้อ2ต้องตรวจโปรแกรมก่อนรัน ทวน120originalblockcuts/24leave-sourcecasesให้ตรง38ก่อนรับตารางpartition ตรวจroles/metadata/groupidentityและcountsอิสระ หากไม่ตรงให้หยุดและเก็บข้อผิดพลาด หากไม่มีหลักฐานเพิ่มให้สรุปว่าไม่มีcandidateใหม่รองรับ ไม่เปิดEVAL/ฝึก/เปลี่ยนข้อมูลอัตโนมัติ

ขั้นต่อไป: รอขั้นพัฒนาและตรวจโปรแกรมข้อ2ตามprotocolที่ตรึงก่อน จึงค่อยตรวจรับผล38เดิมและคำนวณคำอธิบายgroup-overlapในCAL การทำข้อ1เสร็จไม่ใช่การอนุญาตให้รันข้อ2ต่อในรอบนี้

เก็บฉบับเอกสารก่อนแก้10ไฟล์และผลเก่าไว้ครบ ผลล่าสุด40ยังFP479/FN12และไม่ผ่านทั้งสามคู่ ไม่มีผลวินิจฉัยใหม่41

[protocol41](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [แผนที่ตรึง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/preparation/protocol_plan.json) · [ขอบเขตที่แก้จากข้อเสนอเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/preparation/scope_review.json) · [ผล38เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/CAL_leave_source_sensitivity.json)
