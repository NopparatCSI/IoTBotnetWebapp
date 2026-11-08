> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1/RECHECK_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลตรวจ dataset ที่นำมาลงใหม่

ตรวจชุดข้อมูลที่ผู้ใช้ระบุเมื่อ 22 ตุลาคม 2026 โดยไม่แก้ไขหรือลบไฟล์ต้นฉบับ

**ผล: CSV ที่ได้จากชุดใหม่ทั้ง 89 ไฟล์มีเนื้อหาเหมือนข้อมูลเก่าทุกไฟล์ ยืนยันด้วย SHA-256 ทั้งไฟล์ ดังนั้นปัญหาข้อมูลซ้ำที่ตรวจไว้ยังคงอยู่**

## ตำแหน่งและวิธีตรวจ

- ข้อมูลใหม่ที่ผู้ใช้ให้: `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE\DatasetsIoTBotnet\detection+of+iot+botnet+attacks+n+baiot`
- โครงสร้างที่นำมา: benign CSV 9 ไฟล์ และ attack archives .rar 16 ไฟล์
- พื้นที่คลายสำเนาสำหรับตรวจ: `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE\results\new_dataset_recheck_v1\extracted_dataset`
- คลาย CSV โจมตี 80 ไฟล์จาก archive ใหม่จริง เก็บ SHA-256 ของทั้ง archive และ CSV ที่คลาย ตรวจจำนวนแถวจากข้อมูลที่คลายด้วย
- ตรวจ benign CSV ใหม่ทั้ง 9 ไฟล์แบบ chunked: จำนวนแถว schema ค่าที่แปลงไม่ได้ NaN/Inf และ float32 overflow
- เทียบ SHA-256 ของ CSV ทั้ง 89 ไฟล์กับบัญชี audit เดิม ทุกไฟล์ตรงกัน ไม่ได้เทียบเพียงชื่อไฟล์ ขนาด หรือวันที่
- ข้อสรุปคุณภาพตัวเลขของ attack และจำนวนข้อมูลซ้ำอ้างจากผลตรวจเต็มเดิมที่ยืนยันแล้วว่าใช้กับเนื้อหาเดียวกัน ไม่ได้อ้างว่าได้คำนวณ duplicate counts รอบใหม่ทั้งหมด

## สรุป

| รายการ | ผล |
| --- | ---: |
| อุปกรณ์ | 9 |
| CSV ข้อมูลหลังคลาย | 89 |
| CSV ที่ SHA-256 ตรงกับชุดเก่า | 89 / 89 |
| CSV ที่เนื้อหาเปลี่ยน | 0 |
| จำนวนแถวที่นับจากชุดใหม่ | 7,062,606 |
| Features | 115 ชื่อ/ลำดับตรงกันทุกไฟล์ |
| แถวผิดรูปแบบหรือไม่ finite | 0 ตามผลตรวจที่ใช้กับเนื้อหาเดียวกัน |
| แถวที่มีค่าซ้ำข้ามอุปกรณ์ | 6,408,420 (90.74%) |
| หากกันทุก occurrence ที่แชร์ข้ามอุปกรณ์ออก | เหลือ 654,186 แถว (สมมติ ยังไม่ได้ลบ) |

demonstrate_structure.csv และไฟล์คำอธิบายไม่ใช้เป็นข้อมูลฝึกหรือประเมิน

## ยืนยันช่วงซ้ำจากไฟล์ที่เพิ่งคลายใหม่

อ่านเทียบข้อความจริงทุกแถวในแต่ละช่วง และตรวจแถวก่อนช่วงกับท้ายไฟล์ใหม่อีกครั้ง

| ไฟล์ A | CSV line A | ไฟล์ B | CSV line B | จำนวนแถวตรงกัน |
| --- | ---: | --- | ---: | ---: |
| Ecobee_Thermostat/mirai_attacks/syn.csv | 21–116808 | SimpleHome_XCS7_1002_WHT_Security_Camera/mirai_attacks/syn.csv | 2124–118911 | 116,788 |
| Ecobee_Thermostat/mirai_attacks/syn.csv | 3039–116808 | SimpleHome_XCS7_1003_WHT_Security_Camera/mirai_attacks/syn.csv | 16–113785 | 113,770 |

แถวก่อนเริ่มแต่ละช่วงต่างกัน และช่วงสิ้นสุดตรงท้ายไฟล์ Ecobee ผลนี้ยืนยันข้อมูลซ้ำในชุดที่เพิ่งนำมา ไม่ได้ระบุสาเหตุการ capture หรือยืนยันว่าผู้เผยแพร่คัดลอกข้อมูลอย่างไร

## ผลต่อการเริ่มฝึก

การเปลี่ยนโฟลเดอร์หรือคลายจาก archive ใหม่ครั้งนี้ไม่ได้เปลี่ยนเนื้อหา CSV จึงยังต้องทบทวน protocol เรื่องข้อมูลแชร์ข้ามอุปกรณ์ การกันข้อมูลแชร์ออกทั้งหมดทำให้ gafgyt_junk และ gafgyt_tcp เหลือคลาสละ 2 อุปกรณ์ ไม่พอให้ครบทั้ง train, validation_model และ validation_threshold ที่กันอุปกรณ์ออกจากกัน
ยังไม่ฝึกโมเดลด้วยข้อมูลจริง ไม่เปิดผล test และไม่เปลี่ยนแผนแบ่งข้อมูล

## หลักฐาน

- [SHA-256 และจำนวนแถวทุก CSV](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1/csv_comparison.csv)
- [ผลสรุปแบบ JSON](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1/recheck_summary.json)
- [หลักฐานช่วงซ้ำที่ตรวจใหม่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1/fresh_sequence_verification.json)
- [จำนวนรายคลาสที่ใช้กับเนื้อหาเดียวกัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1/counts_by_class.csv)
- [บัญชีไฟล์ต้นทางและ SHA-256](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1/supplied_source_manifest.json)

ไฟล์ใน extracted_dataset เป็นสำเนาสำหรับตรวจเท่านั้น ไม่รวมซ้ำกับข้อมูลต้นทางเป็นข้อมูลเพิ่ม ไม่ได้เขียนทับผล audit รอบเก่า
