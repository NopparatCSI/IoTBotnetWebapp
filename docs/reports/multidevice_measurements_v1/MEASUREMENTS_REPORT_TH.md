> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_v1/MEASUREMENTS_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานการวัดเพิ่มเติม 1–3

## วิธีและขอบเขต

ใช้ scores/thresholds/row manifests ของ 27 development jobs เดิม ตรวจ checksum ของผลเดิมก่อนเริ่ม C4/1% เป็นหลัก งบ 0.1% และ 0.5% เป็นผลประกอบข้อ 1–2 ไม่ fit/refit ไม่เลือก cutoff ใหม่ไปใช้จริง ไม่ประเมิน outer test การประเมิน model-validation เคยใช้เลือกโมเดลแล้ว; held blocks ใช้ cutoff จากช่วงอื่นพร้อม gap และตรวจ calibration source identity ตรง frozen record

## AE ที่คง RF cutoff

เปรียบเทียบ E1-RF กับ RF-only ที่ RF cutoff ของ E3 แล้วจึงเพิ่ม AE ด้วย AE cutoff ของ E3 ตรวจสมการ ΔTP และ ΔFP: ผลเลื่อน RF + ผลเพิ่ม AE = OR − E1 ทุกจุด แยก both/RF-only/AE-only/neither รายคลาส ทวน E1/E3 ให้ตรง metrics เดิม บันทึก ae_fixed_RF_by_job.csv, ae_fixed_RF_summary.csv และ ae_only_class_contribution.csv

![AE attribution](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_v1/figures/01_AE_attribution.png)

## ความไวของจุดตัด

ใช้คะแนน calibration สร้างจุดตรวจรอบ E1-RF, E2-AE และแต่ละองค์ประกอบ E3 เมื่ออีกองค์ประกอบคงเดิม การผ่อนรวมกลุ่มคะแนนก่อนเกณฑ์หนึ่ง/สองกลุ่ม การเข้มขึ้นตัดกลุ่มคะแนนที่เดิมรวมหนึ่ง/สองกลุ่มด้วย comparator >= คำนวณ calibration constraints แบบ integer FP budget ที่แต่ละจุด บันทึก sensitivity_neighbor_groups.csv และ sensitivity_summary.csv พร้อม per-class metrics เต็มใน jobs/*/sensitivity.json ไม่มีการเลือกจุดจากผล held และไม่มีการเปลี่ยน frozen cutoff

![Sensitivity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_v1/figures/02_threshold_sensitivity.png)

## Overlap subgroups

สร้าง BLAKE2b-128 fingerprint ของ features 115 ตัวแบบ raw float64 และ input float32 ตามโค้ดเดิม normalize signed zero guard ทุก source/row request ว่าเป็น train/validation ใน job นั้นก่อนอ่าน features เก็บ fingerprint ตาม raw row index จึงไม่เลื่อนแถว invalid ตรวจ schema/count/SHA256 และความครบถ้วนของ requested rows ทุก source

ใช้ actual rf_train/ae_fit/ae_stop rows ของแต่ละ job โดย ae_stop เป็นข้อมูลที่ใช้ early stopping ไม่ใช่แถว fit เพิ่ม fit_union และ exposure_union_including_stop แยกชัดเจน จำนวน matching รายคลาสของทั้งสอง precision ต้องตรง overlap.csv เดิมทุกจุดก่อนรายงาน subgroup metrics ไม่ dedup แถว evaluation และไม่ใช้ overlap เลือกโมเดลหรือ cutoff

![Matched and unmatched](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_v1/figures/03_overlap_recall.png)

overlap_subgroup_summary.csv มี counts และอัตรารวม; overlap_by_class.csv มี support/alert rate รายคลาสและค่าเฉลี่ยอุปกรณ์น้ำหนักเท่ากัน ภายในอุปกรณ์รวม counts ของบริบทที่เกี่ยวข้องก่อน matched_unmatched_comparison.json เปรียบเทียบเฉพาะคลาสที่มี support ทั้งสองกลุ่ม กลุ่มไม่มี normal ทำให้ FPR เป็น N/A ไม่ใช่ 0 ค่าเฉลี่ยของกลุ่มที่มีคลาสไม่เหมือนกันไม่ควรเปรียบเทียบโดยตรง

## ข้อจำกัด

จำนวนรวมเป็น evaluation instances แถวอาจซ้ำหลาย seed/fold และอุปกรณ์ train ใน fold หนึ่งอาจมีบทบาทอื่นในอีก fold แต่ไม่ใช้ test role ของ job นั้น ไม่มีการประเมิน recording อิสระใหม่; unmatched ไม่ยืนยัน independence และ matched ไม่ยืนยัน shared recording/leakage แหล่งสร้าง HH_jit ตรงรุ่นยัง unresolved และเคยเห็นผล binary test เดิมแล้ว ผลจึงเป็น exploratory ทุกข้อเสนอปรับรุ่นต้องสร้างการทดลองแยก ไม่แก้ artifacts เดิม

## การตีความผลหลังตรวจทาน

### AE contribution ที่แยกผล RF cutoff แล้ว

ใน held scope ของ RF11 การเลื่อน RF cutoff จาก E1 ไป E3 ทำให้ TP ลด 3,323 และ FP ลด 1,121 จากนั้น AE ที่ RF cutoff คงเดิมเพิ่ม TP 18,729 และ FP 605 จึงรวมเป็น TP +15,406 / FP −516 ตามผลเดิม AE ไม่ได้ลด FP ด้วยตัวเองในกฎ OR ผล FP สุทธิที่ลดลงมาจากส่วน RF cutoff ส่วน binary มี RF shift TP −56 / FP −670 แล้ว AE เพิ่ม TP 24 / FP 795 รวมเป็น TP −32 / FP +125

AE increment เป็นบวกด้าน TP ใน 5/27 งานของ RF11 และ 4/27 งานของ binary จึงต่างจากจำนวนงานที่ผล OR สุทธิเทียบ E1 เป็นบวก (3/27 ทั้งสองแขน) RF11 ได้ประโยชน์ส่วนใหญ่ใน mirai_syn 16,237 และ mirai_ack 2,434 ครั้ง; mirai_udpplain เพิ่มเพียง 26 ครั้ง ผลนี้เฉพาะ frozen E3 pairs ที่วัด ไม่ยืนยันว่า AE จะดี/ไม่ดีทุกจุดทำงาน

### ความไวต่อกลุ่มคะแนนใกล้ cutoff

RF-only เมื่อข้ามกลุ่มคะแนน calibration หนึ่งกลุ่ม FPR ใน held context เปลี่ยนสูงสุด binary 0.890845 pp / RF11 1.234303 pp; Macro Recall เปลี่ยนสูงสุด 4.385843 / 1.568996 pp และรายคลาสสูงสุด 43.807339 / 8.362738 pp กลุ่มคะแนนข้างเคียงอาจมีแถวจำนวนมาก จึงต้องดูข้อจำกัด FP และ Recall รายคลาสร่วมกัน ไม่แก้ด้วย arbitrary epsilon และไม่แทน cutoff เดิมจากผล held

### Overlap, dtype และขนาดกลุ่ม

RF train matched float32 มี 12,442,277 evaluation instances โดยเป็น benign เพียง 23 ครั้ง (3 อุปกรณ์) ส่วน benign unmatched มี 3,897,730 ครั้ง จึงไม่ใช้ FPR ของ normal matched จำนวนน้อยนี้แทนข้อสรุปความเสถียรของข้อมูลปกติทั่วไป Raw float64 matched มี 2,860,009 ครั้ง ความต่างระหว่าง precision สนับสนุนว่าการ cast ทำให้ input equality เพิ่มขึ้น ซึ่งไม่เท่ากับ shared recording

RF11 E1 บน unmatched Gafgyt TCP/UDP มี Recall เฉลี่ยอุปกรณ์น้ำหนักเท่ากัน 38.6996% / 31.3627% ด้วย support 4,556 / 5,298 evaluation instances เทียบ matched support 5,047,405 / 5,645,700 ครั้ง ทั้งคู่มี support ใน 7 อุปกรณ์ แต่ขนาดและความถี่ของรูปแบบต่างกันมาก ค่า common-class Macro Recall matched 99.9964% / unmatched 86.6481% จึงควรอ่านคู่กับ per-class support อุปกรณ์และบริบทที่มี support อาจต่างกันสำหรับคลาสอื่น และไม่ใช่ causal estimate ของการจำ training data

### สิ่งที่ควรทดลองต่อ

คงทั้งข้อมูลและผลเดิมไว้ วางรุ่นทดลองแยกที่พิจารณา worst-device FPR และ Recall รายคลาส/กลุ่ม novel-input โดยเน้น Gafgyt TCP/UDP เพิ่มจาก mirai_udpplain และควบคุมผลของ score ties ส่วน AE ให้ประเมินผลเพิ่มจริงที่ RF cutoff คงเดิมและแยกรายอุปกรณ์ อย่าลบแถวซ้ำหรือผ่อนเกณฑ์ตรวจรับเพื่อให้ผ่านจากผลนี้ การยืนยันสุดท้ายยังต้องแยกจากข้อมูลพัฒนาและใช้ recording ใหม่เมื่อมี

## ตรวจรับและประวัติการแก้โปรแกรมวัด

ผ่าน unit tests 11 รายการ ตรวจทวนจุด frozen 7,128 จุด, ตรวจความเป็น monotonic ของ sensitivity 34,424 จุด, ตรวจ subgroup partitions 17,820 กลุ่ม และจำนวน overlap รายคลาสตรงเดิม 5,346 จุด Dataset ต้นฉบับ 25 ไฟล์ / extracted CSV 89 ไฟล์ ตลอดจนโมเดลและผลเดิมผ่าน checksum ครบ ดู integrity.json

ระหว่างพัฒนาโปรแกรมวัดพบชื่อช่อง fingerprint precision ชนกับ classification precision ก่อนบันทึกงานแรก แก้โดยแยก fingerprint_precision และเพิ่มการทดสอบ เก็บ lock/snapshot แรกและประวัติ repair ไว้ ใช้ fingerprint index ที่ตรวจ checksum/authorized rows แล้วต่อ ไม่มีการฝึกใหม่หรือแก้ input/model/cutoff โปรแกรมต้นฉบับที่ใช้ฝึก 27 งานไม่เปลี่ยน ภาพทั้งสามผ่านการตรวจและเพิ่ม padding เฉพาะภาพ AE attribution เพื่อให้ป้ายตัวเลขอ่านได้
