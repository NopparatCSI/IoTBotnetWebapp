> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4/AGGREGATION_NOTE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ชี้แจงลำดับการเฉลี่ยใน inner selector

ถ้อยคำเรื่องลำดับ class/device ใน protocol อาจอ่านได้สองแบบ สูตรที่ใช้จริงตั้งแต่ source lock ก่อน fit คือ:

1. Overall Macro Recall guard: สำหรับแต่ละ attack class เฉลี่ย Recall ของ inner-eval devices ที่มี support ของ class นั้น แล้วเฉลี่ย attack classes ที่มี support ไม่ใส่0ให้classที่ไม่มีข้อมูล
2. Novel Macro Recall objective: เฉลี่ย Recall ระหว่าง devices ที่มี unmatched support>=20 ภายในแต่ละ class แล้วเฉลี่ย classes ที่มีข้อมูล
3. Worst target objective: ค่าต่ำสุดของ Recall จากทุก eligible device/class pair ของ TCP/UDP/UDPplain ไม่ใช่ต่ำสุดของค่าเฉลี่ยclass
4. RF11 type guard: คำนวณ Macro F1 ของเฉพาะ true classes ที่มี support แยกแต่ละ held device แล้วตรวจ loss ต่อ device ไม่ใช้ canonical11-class F1 ที่ใส่0ให้missing true classesเป็นเกณฑ์หลัก
5. Outer replay ใช้การเฉลี่ยแบบเดียวกับv3: รวมheld blocksภายในjob/deviceก่อนหาอัตรา แล้วเฉลี่ยcontextsภายในdeviceและเฉลี่ยdeviceเท่ากัน

นี่เป็นการชี้แจงสูตรของ methods.choose ที่ตรึงไว้แล้ว ไม่เปลี่ยน source, aggregation, weights, guards หรือคำตัดสินย้อนหลังหลังเห็นผล ลำดับการเฉลี่ยมีความสำคัญเพราะ Ennio/Samsung มี6trueclasses แต่อุปกรณ์อื่นมี11classes
