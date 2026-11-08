> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3/SUMMARY_SIMPLE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลองข้อ 2: RF pattern weighting รุ่น3

ฝึก RF ใหม่18โมเดล ครบ9งาน (folds01,04,05 × seeds42–44) ใช้ actual training rows เดิม รวม 1,406,310 evaluation instances; ไม่ลบ/แก้ dataset หรือ labels/features โมเดลเดิมและ AE ไม่เปลี่ยน ไม่ประเมิน test

**Binary ได้ผลดีขึ้นชัดด้านลดการตรวจพลาด แต่ยังไม่ผ่านความเสถียรทุกงาน ส่วน RF11 ที่เลือกบน validation ยังแย่ลงบน held จึงยังไม่ใช้รุ่นนี้แทน baseline**

## สิ่งที่เปลี่ยน

ปรับ sample weights ให้ pattern ที่พบไม่บ่อยใน actual train มีอิทธิพลเพิ่ม โดยนับความซ้ำภายใน device/class เท่านั้น น้ำหนักอยู่0.25–4และเฉลี่ย1ในแต่ละ source file โครงสร้าง/parameters RF ใช้ของ selected baseline เดิม ไม่ขยาย gridหรือเลือกจาก threshold devices

เลือก V0/V1 บน validation-model พร้อมคุ้มครอง overall/class/unmatched Recall และ RF11 Macro F1 จากนั้นตรึงทุกโมเดลก่อน calibration ใช้วิธี C4 เดิมทั้งรุ่นเก่าและใหม่ (ค่าจุดตัดคำนวณแยกตามคะแนนแต่ละโมเดล) จึงไม่ปะปนกับ threshold-transfer-v2

## ผลบน held blocks ของ9งานนี้

| แขน / วิธี | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall การตรวจโจมตี | FP | FN |
|---|---:|---:|---:|---:|---:|
| RF binary / เดิม | 0.4102% | 3.1242% | 99.8063% | 2,964 | 32,327 |
| RF binary / ฝึกถ่วงน้ำหนัก | 0.3777% | 3.1498% | 99.9802% | 2,662 | 2,841 |
| RF binary / เลือกบน validation | 0.3719% | 3.1242% | 99.9795% | 2,712 | 2,921 |
| RF11 / เดิม | 0.3819% | 1.2739% | 99.5030% | 2,873 | 88,325 |
| RF11 / ฝึกถ่วงน้ำหนัก | 0.3851% | 1.2586% | 99.6793% | 2,992 | 55,752 |
| RF11 / เลือกบน validation | 0.3824% | 1.2586% | 99.2961% | 2,973 | 124,416 |

ผ่าน original engineering gate ทั้งสองแขนพร้อมกัน: **baseline 4/9 → validation-selected 4/9** ต้องเทียบกับ9งานชุดเดียวกัน ไม่เทียบจำนวนนี้ตรง ๆ กับ10/27หรือ18/27รุ่นก่อน

- RF binary เลือก weighted 7/9 งาน; subgroup guard ผ่าน 6/9; exploratory success ตามทุกเงื่อนไข 3/9
- RF11 เลือก weighted 7/9 งาน; subgroup guard ผ่าน 6/9; exploratory success ตามทุกเงื่อนไข 4/9

subgroup guard รุ่นนี้แยกจาก original gate: supported unmatched class>=20 ต้อง Recall ไม่เสียเกิน1ppทุกdevice/class; exploratory success ยังต้องผ่าน engineering gate และ targeted unmatched Recall เพิ่มด้วย การ fallback baseline ไม่ถือว่าโมเดลใหม่ชนะ

## กลุ่ม features ไม่ซ้ำ actual RF train

| แขน / คลาส | เดิม | Weighted ที่ฝึกใหม่ | เลือกบน validation | จำนวนครั้งประเมิน |
|---|---:|---:|---:|---:|
| RF binary / gafgyt_tcp | 57.80% | 58.46% | 56.80% | 1,532 |
| RF binary / gafgyt_udp | 49.38% | 52.62% | 50.88% | 1,763 |
| RF binary / mirai_udpplain | 98.29% | 99.99% | 99.99% | 1,217,826 |
| RF11 / gafgyt_tcp | 58.99% | 63.04% | 62.93% | 1,532 |
| RF11 / gafgyt_udp | 54.29% | 57.85% | 57.85% | 1,763 |
| RF11 / mirai_udpplain | 97.11% | 97.80% | 95.53% | 1,217,826 |

ตัวเลขเป็น equal-device Recall สำหรับตรวจว่าเป็นโจมตี ไม่ใช่ทายชื่อชนิดถูก กลุ่มไม่ซ้ำมีขนาดเล็กกว่ากลุ่มซ้ำมาก ดู support ใน novel_input_summary.csv และ subgroup_guards.json แถวเดิมอาจถูกประเมินซ้ำข้ามseeds/folds

## สิ่งที่ได้เรียนรู้และข้อเสนอถัดไป

- **Binary เป็น candidate ที่ควรเก็บพัฒนาต่อ:** รุ่นที่เลือกบน validation ลด FN 32,327→2,921 ครั้ง พร้อม FPR เฉลี่ย0.4102→0.3719% และ unmatched UDPplain Recall98.29→99.99% แต่ worst-block FPRยัง3.1242% เกินเกณฑ์2% และมี3/9งานไม่ผ่าน novel subgroup guard ตัวอย่าง TCP ของกลุ่ม support79–88แถวเสีย1–4การตรวจพบ ไม่ผ่อนเกณฑ์หลังเห็นผล
- **RF11 ยังไม่ควรแทน baseline:** รุ่นที่เลือกบน validation มี FN88,325→124,416 และ unmatched UDPplain Recall97.11→95.53% แม้ TCP/UDPเฉลี่ยเพิ่ม จึงไม่ได้ดีขึ้นทุกคลาส
- **การเลือกจาก validation-model อุปกรณ์เดียวมีข้อจำกัด:** fold04/seed44 ผ่าน guardsบนVM แต่บน Provision737 held กลุ่ม UDPplainไม่ซ้ำtrain support56,681ครั้ง Recall93.47→46.86% ขณะที่ weightedของseed42/43ช่วยheld detection แต่ถูกปฏิเสธจากVMเพราะtype Macro F1เสีย3.90/8.16pp (seed43ยังเสียnovel classRecallด้วย) จึงไม่เปลี่ยนไปเลือกweightedทุกงานย้อนหลังจากผลheld
- **ขั้นถัดไปที่แนะนำ:** คงbinary weightedเป็นcandidate แล้ววิเคราะห์/แก้กรณีTCPguardไม่ผ่านและnormalFPRสูงก่อนขยาย27งาน สำหรับRF11ให้ทดลองวิธีเลือกโมเดลที่ตรวจการถ่ายโอนข้ามอุปกรณ์ในinner splitsของtrain โดยคงvalidation/threshold/testแยกเดิม เพื่อไม่พึ่งVMอุปกรณ์เดียว ยังไม่เพิ่มAEหรือปรับหลายปัจจัยพร้อมกัน รอบนี้ยังไม่ได้เริ่มขั้นถัดไป

ด้านscore ties: binaryมีmaximum classRecall jumpลด43.81→0.65pp แต่maximum FPR jumpเพิ่ม0.891→1.299pp; RF11ที่เลือกมีclassRecall jump8.36→22.00pp จึงยังสรุปว่าเสถียรขึ้นทุกด้านไม่ได้

## ข้อจำกัด

นี่เป็น diagnostic experiment9งานที่เลือกจากปัญหาเดิม ไม่ใช่ผลครบ27งานหรือ independent final test validation-model เคยใช้เลือก baseline มาก่อน มี shared training/recordings และ HH_jit provenance ยังไม่ยืนยัน เก็บ paired grouped uncertaintyและclassification F1แยก ไม่อ้าง population coverage

[รายงานละเอียดและกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_pattern_v3/EXPERIMENT_REPORT_TH.md)
