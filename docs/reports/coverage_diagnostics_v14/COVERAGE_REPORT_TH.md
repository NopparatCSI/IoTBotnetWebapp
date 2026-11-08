> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/COVERAGE_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ความครอบคลุมของข้อมูลที่ใช้ฝึก — รุ่น14

อ่าน [สรุปเข้าใจง่ายและข้อค้นพบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/coverage_diagnostics_v14/SUMMARY_SIMPLE_TH.md) และ [ข้อเสนอขั้นถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/coverage_diagnostics_v14/NEXT_STEP_PROPOSAL_TH.md)

**ตรวจข้อมูลเสร็จแล้ว ไม่มีการฝึกหรือทำนายใหม่** ใช้รุ่น RF11mask/sqrt รุ่น10เดิม ตรวจ45ไฟล์ของ5อุปกรณ์ outer-train รวม 3,435,722 แถว ใน fold04/seed44 และตรวจ reference แยก10ชุดฝึกที่ใช้3อุปกรณ์ต่อชุด

## แถวฝึกครอบคลุมรูปแบบมากแค่ไหน

รูปแบบในตารางหมายถึงค่า float32 ตรงกันทุกคอลัมน์ที่โมเดลใช้ ก่อน mask คือ115คอลัมน์ หลัง mask คือ85คอลัมน์ที่ยังมีข้อมูล ตารางรวมจำนวนรูปแบบแบบแยก source file จึงไม่ได้รวมรูปแบบข้ามอุปกรณ์เป็นหนึ่งเดียว ตัวเลขไม่ใช่ Recall/FPR หรือความแม่นยำ

| คลาส | แถวฝึก / แถวทั้งหมด | รูปแบบที่พบก่อน mask | รูปแบบที่พบหลัง mask | แถวส่วนที่เหลือที่ตรงกับแถวฝึกหลัง mask |
|---|---:|---:|---:|---:|
| benign | 65,565 / 173,439 | 40.14% | 40.14% | 8.47% |
| gafgyt_combo | 10,000 / 283,811 | 3.52% | 3.52% | 0.00% |
| gafgyt_junk | 10,000 / 144,895 | 6.90% | 6.90% | 0.00% |
| gafgyt_scan | 10,000 / 141,733 | 7.06% | 7.18% | 34.52% |
| gafgyt_tcp | 10,000 / 484,556 | 4.54% | 4.61% | 99.90% |
| gafgyt_udp | 10,000 / 528,195 | 2.72% | 2.80% | 99.90% |
| mirai_ack | 6,000 / 322,667 | 1.86% | 1.87% | 28.17% |
| mirai_scan | 6,000 / 194,551 | 3.08% | 7.21% | 99.67% |
| mirai_syn | 6,000 / 361,859 | 1.66% | 1.65% | 25.71% |
| mirai_udp | 6,000 / 546,230 | 1.10% | 1.09% | 29.49% |
| mirai_udpplain | 6,000 / 253,786 | 2.36% | 2.38% | 34.96% |

อัตราครอบคลุมรูปแบบ = จำนวนรูปแบบที่มีตัวอย่างฝึก / รูปแบบทั้งหมด ส่วนอัตราครอบคลุมแถวที่เหลือไม่นับแถวที่ถูกใช้ฝึกแล้ว ข้อมูลส่วนที่เหลือยังเป็นข้อมูลของอุปกรณ์ฝึก ไม่ใช่ test อิสระ

## TCP/UDP รายอุปกรณ์หลัง mask

| อุปกรณ์ / คลาส | งบแถวเดิม | รูปแบบทั้งหมด | รูปแบบที่มีใน sample | รูปแบบที่ยังไม่มี | แถวที่เหลือซึ่งยังไม่ตรง | ครบทุกแบบได้ในงบเดิมหรือไม่* |
|---|---:|---:|---:|---:|---:|---|
| Danmini / gafgyt_tcp | 2,000 | 93 | 5 | 88 | 89 | ได้ |
| Danmini / gafgyt_udp | 2,000 | 107 | 4 | 103 | 104 | ได้ |
| Ecobee / gafgyt_tcp | 2,000 | 94 | 5 | 89 | 90 | ได้ |
| Ecobee / gafgyt_udp | 2,000 | 107 | 5 | 102 | 103 | ได้ |
| Ennio / gafgyt_tcp | 2,000 | 98 | 5 | 93 | 94 | ได้ |
| Ennio / gafgyt_udp | 2,000 | 107 | 2 | 105 | 106 | ได้ |
| Samsung / gafgyt_tcp | 2,000 | 96 | 4 | 92 | 93 | ได้ |
| Samsung / gafgyt_udp | 2,000 | 110 | 2 | 108 | 109 | ได้ |
| SimpleHome / gafgyt_tcp | 2,000 | 96 | 3 | 93 | 94 | ได้ |
| SimpleHome / gafgyt_udp | 2,000 | 105 | 2 | 103 | 104 | ได้ |

*เป็นขอบเขตเชิงทฤษฎีของ exact-pattern coverage ภายในไฟล์ ไม่ได้เลือกแถวใหม่ และไม่รับรองว่าเลือกหนึ่งแถวต่อรูปแบบแล้วโมเดลจะดีขึ้น การเปลี่ยนสัดส่วนข้อมูลอาจเพิ่ม FP หรือทำให้ Recall เสียได้

## รวม3อุปกรณ์ฝึกแล้วช่วยครอบคลุมกันหรือไม่

แต่ละแถวต่อไปนี้เป็นจำนวนแถวส่วนที่เหลือของ3 fit devices ที่ยังไม่ตรงกับแถวฝึก class เดียวกัน หลัง mask ช่วงต่ำสุด–สูงสุดข้าม10 fitsets ไม่นับ calibration/held มาช่วย reference

| คลาส | แถวที่ยังไม่ตรง ต่ำสุด–สูงสุด | อัตราครอบคลุมแถวที่เหลือ ต่ำสุด–สูงสุด |
|---|---:|---:|
| benign | 29,145–92,966 | 3.61%–12.96% |
| gafgyt_tcp | 256–273 | 99.91%–99.91% |
| gafgyt_udp | 296–313 | 99.90%–99.90% |
| mirai_udpplain | 44,774–158,621 | 30.61%–44.02% |

หลัง mask พบ fingerprint ที่มีทั้ง benign/attack มากสุด 0 รูปแบบต่อ fit pool และ fingerprint ที่มีหลาย class มากสุด 3 รูปแบบต่อ fit pool รายละเอียดทุกชุดอยู่ใน fit_summary.json ไม่ตีความ fingerprint เท่ากันว่าเป็นเหตุการณ์เดียวกัน

## วิธีอ่านผลและขอบเขต

- ค่าไม่ตรงกันทุกคอลัมน์เกิดได้ตามปกติในข้อมูลต่อเนื่อง จึงไม่ใช่หลักฐานว่าโมเดลเรียนรู้ไม่ได้ ควรอ่านคู่กับขอบเขตค่าแต่ละ feature และผลจำแนกเดิม
- feature_range_coverage.csv ตรวจ min/max จาก sample แล้วนับแถวส่วนที่เหลือที่อยู่นอกช่วง แยก115คอลัมน์เดิมกับ85คอลัมน์หลัง mask แต่การอยู่ในช่วงทุกคอลัมน์ไม่ได้แปลว่าครอบคลุมความสัมพันธ์ร่วมทุกมิติ
- frequency_coverage.csv แยกรูปแบบที่พบครั้งเดียว/2–5/6–20/21–100/101–1000/>1000 ครั้ง ส่วน block_coverage.csv แบ่งตามลำดับ valid-row rank ไม่ใช่เวลาที่พิสูจน์แล้ว
- missing_examples.json มีค่าทั้ง115พร้อมไฟล์/เลขแถวต้นทาง (raw row index เริ่ม0; CSV line เริ่ม2สำหรับข้อมูลแถวแรก) เป็นตัวอย่างเชิงวินิจฉัย ไม่ใช่รายชื่อที่จะใช้เพิ่มเข้า training
- ไม่มีการเปิด outer validation/test features ไม่มีการเลือกโมเดล/จุดตัด/แถวฝึกใหม่ ไม่เปลี่ยนไฟล์ dataset หรือแผนแบ่งข้อมูลเดิม

![ความครอบคลุมรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/01_class_coverage.png)

![ช่องว่าง TCP/UDP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/02_tcp_udp_patterns.png)

ข้อมูลละเอียด: [รายไฟล์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/file_coverage.csv), [รายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/class_summary.csv), [รายชุดฝึกและคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/fit_class_coverage.csv), [ช่วงค่า feature](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/feature_range_coverage.csv), [ตัวอย่าง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/missing_examples.csv)
