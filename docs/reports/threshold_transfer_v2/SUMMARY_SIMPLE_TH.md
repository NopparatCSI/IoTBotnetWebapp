> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2/SUMMARY_SIMPLE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลองข้อ 1: วิธีเลือกจุดตัดข้ามอุปกรณ์ รุ่น 2

ทำครบ 27 งานโดยใช้โมเดลและ scores เดิม เลือกกฎจาก calibration เท่านั้นและตรึง selections ทุกงานก่อนประเมิน outer held/model-validation ไม่ฝึกใหม่ ไม่แก้ dataset หรือ cutoff เดิม ไม่ประเมิน outer test

**ผลคือ ลดการเตือนผิดและผ่านเกณฑ์เดิมได้มากขึ้น แต่ตรวจรูปแบบ Gafgyt ที่ไม่ซ้ำกับ train ได้แย่ลงมาก จึงยังไม่แนะนำให้นำกฎใหม่นี้แทน baseline**

## ผลหลักบน held blocks

| แขน / กฎ | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall เฉลี่ยอุปกรณ์ | FP รวม | FN รวม |
|---|---:|---:|---:|---:|---:|
| RF binary / เดิม | 0.4040% | 7.1447% | 99.8587% | 16,313 | 37,524 |
| RF binary / เลือกกฎใหม่ | 0.1593% | 4.1885% | 99.8559% | 9,631 | 38,669 |
| RF 11 คลาส / เดิม | 0.3566% | 4.6394% | 99.6365% | 16,416 | 95,313 |
| RF 11 คลาส / เลือกกฎใหม่ | 0.1416% | 3.7235% | 99.6211% | 9,560 | 99,271 |

ผ่าน engineering gate เดิมทั้งสองแขนพร้อมกัน: **baseline 10/27 → nested_selected 18/27 งาน** เกณฑ์เดิมครอบคลุม worst block, aggregate device FPR และ Recall loss เทียบ C1 ไม่ใช้ค่าเฉลี่ยอย่างเดียว

ผ่านเพิ่ม 8 งาน และไม่มีงานที่เดิมผ่านแล้วกลับไม่ผ่าน แต่ยังเหลือ 9 งานที่ไม่ผ่าน ช่วงเตือนผิดสูงสุดยังเกินขอบเขต 2% ของเกณฑ์เดิมทั้งสองแขน

- binary: FP เปลี่ยน -6,682 / FN เปลี่ยน +1,145 ครั้ง
- multiclass: FP เปลี่ยน -6,856 / FN เปลี่ยน +3,958 ครั้ง

จำนวนรวมเป็น evaluation instances แถวเดิมอาจถูกประเมินซ้ำข้าม fold/seed ช่วงแย่ที่สุดและจำนวนผ่าน gate มาจาก held blocks ไม่ใช่ model-validation

Recall รายคลาสในรอบนี้หมายถึงตรวจพบว่าเป็นโจมตี ไม่ใช่ทายชื่อชนิดโจมตีถูกต้อง เพราะรอบนี้ปรับเฉพาะจุดตัด normal/attack

## จุดอ่อนที่ค่าเฉลี่ยและ gate เดิมยังกลบอยู่

Recall เฉลี่ยอุปกรณ์ของกลุ่ม input float32 ไม่ตรง actual RF train:

| แขน / คลาส | เดิม | เลือกกฎใหม่ | จำนวน evaluation instances |
|---|---:|---:|---:|
| RF binary / gafgyt_tcp | 49.88% | 36.54% | 4,556 |
| RF binary / gafgyt_udp | 38.87% | 29.86% | 5,298 |
| RF 11 คลาส / gafgyt_tcp | 38.70% | 17.17% | 4,556 |
| RF 11 คลาส / gafgyt_udp | 31.36% | 12.62% | 5,298 |

กลุ่มเหล่านี้มีขนาดเล็กกว่ากลุ่มซ้ำมาก จึงทำให้ Macro Recall รวมเปลี่ยนไม่มากแม้ Recall ในกลุ่มย่อยลดแรง เกณฑ์เดิมไม่ได้กำหนด guard สำหรับ unmatched subgroups โดยเฉพาะ การผ่าน gate เพิ่มจึงไม่รับรองว่ารูปแบบที่ไม่ซ้ำกับ train ดีขึ้น และจำนวนที่นับอาจซ้ำข้าม fold/seed

ความไวสูงสุดต่อการข้ามหนึ่งกลุ่มคะแนนบน held blocks ยังไม่ลด: FPR เปลี่ยนสูงสุด binary 0.891 / RF11 1.234 จุดเปอร์เซ็นต์ ส่วน Recall รายคลาสเปลี่ยนสูงสุด 43.81 / 8.36 จุดเปอร์เซ็นต์ตามลำดับ ปัญหา score ties ที่หนักที่สุดยังอยู่

## วิธีที่ทดลอง

เทียบ C4 เดิมกับ safety reserve ภายใน 0.5%,0.25%,0.1% และการข้าม benign score group อีกหนึ่งกลุ่ม เลือกกฎด้วย inner leave-one-device-out และ leave-one-block-out ภายใน calibration พร้อม Recall guards ทุก family เป็น cutoff ที่เข้มขึ้นหรือเท่าเดิม จึงคาดว่า FP ไม่เพิ่มและ FN ไม่ลดบน score ชุดเดิม ต้องดูว่าการแลกนี้คุ้มและผ่าน gate หรือไม่ ไม่ตีความ FP ลดลงอย่างเดียวว่าโมเดลดีขึ้น

มี outer calibration contexts 324 ชุด ใช้ baseline fallback เพราะไม่มี inner candidate ผ่าน 189 ชุด ข้าม inner LBO ที่ normal support ต่ำกว่า1000 หลัง gap 72 ชุด ไม่ลด gap/ขั้นต่ำ การเลือก family ใช้ attack labels ของ calibration เพื่อคุม Recall จึงเป็น supervised recipe selection ส่วน cutoff ของแต่ละ family fit จาก benign เท่านั้น

## ช่วงสำรวจผลต่างแบบจับคู่

หน่วยจุดเปอร์เซ็นต์ ค่าลบของ FPR หมายถึงเตือนผิดน้อยลง ส่วนค่าลบของ Recall หมายถึงตรวจพบลดลง

| แขน / ค่าวัด | ผลต่างเฉลี่ย selected−baseline | ช่วงสำรวจ 95% |
|---|---:|---:|
| binary / fpr | -0.24467 | -0.54105 – -0.08007 |
| binary / macro_attack_recall | -0.00271 | -0.00537 – -0.00090 |
| multiclass / fpr | -0.21504 | -0.38313 – -0.07902 |
| multiclass / macro_attack_recall | -0.01542 | -0.03512 – -0.00442 |

มีเพียง 7 validation devices/9 folds/3 seeds ช่วงนี้เป็น conditional exploratory uncertainty ไม่รับรอง population coverage หรืออุปกรณ์ใหม่ ผลยังใช้พัฒนาและไม่ใช่ independent final test

## ตีความและขั้นต่อไป

วิธีใหม่มีประโยชน์ด้านลดการเตือนผิด แต่ยังแลกด้วยการตรวจพลาดที่เพิ่ม โดยเฉพาะ unmatched Gafgyt TCP/UDP และ worst-case score ties ยังไม่ดีขึ้น จึงคง baseline เดิมไว้ ผลนี้สนับสนุนให้ทำขั้นถัดไปคือปรับวิธีเลือก/ฝึก RF โดยติดตาม rare unmatched subgroups อย่างชัดเจน เพื่อปรับ score ordering ให้แยกกลุ่มปัญหาได้ดีขึ้น ไม่อาศัยการยก cutoff อย่างเดียว

หากเพิ่มเกณฑ์คุ้มครอง subgroup ในรุ่นถัดไป ต้องประกาศเป็นเกณฑ์ใหม่สำหรับการทดลองใหม่ก่อนรัน ไม่ย้อนเปลี่ยน gate หรือเลือก fixed family ที่ดูดีจาก outer results ของรอบนี้ รุ่นใหม่ยังไม่ได้เริ่มฝึก และ AE/OR ยังไม่ถูกปรับ

[รายงานละเอียดและกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/threshold_transfer_v2/EXPERIMENT_REPORT_TH.md)
