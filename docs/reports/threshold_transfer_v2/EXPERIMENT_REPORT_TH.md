> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานทดลอง threshold transfer v2

[Protocol ที่ตรึงก่อนรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/THRESHOLD_TRANSFER_V2_PROTOCOL_TH.md) ระบุ 5 candidate families, nested selection, gaps/support และ gate เดิม experiment_lock.json ผูก numerical source/config/runtime/selections การเลือก 324 job/arm/outer contexts เกิดก่อน outer evaluation ใด ๆ ด้วย selections_frozen.json และ per-job checksums

## ผลหลัก

| RF binary / เดิม | 0.4040% | 7.1447% | 99.8587% | 16,313 | 37,524 |
| RF binary / เลือกกฎใหม่ | 0.1593% | 4.1885% | 99.8559% | 9,631 | 38,669 |
| RF 11 คลาส / เดิม | 0.3566% | 4.6394% | 99.6365% | 16,416 | 95,313 |
| RF 11 คลาส / เลือกกฎใหม่ | 0.1416% | 3.7235% | 99.6211% | 9,560 | 99,271 |

Baseline gate 10/27, selected 18/27 ดู gate_results.json รายงานทั้ง fixed candidates และ nested_selected โดยผลหลักคือ nested_selected ที่เลือกจาก calibration เท่านั้น policy_summary.csv มี held และ model-validation แยก scopes ไม่อ้าง fixed candidate winner จาก outer outcomes

![FPR and gate](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2/figures/01_FPR_gate.png)

## Tradeoff และ Recall

- binary: FP เปลี่ยน -6,682 / FN เปลี่ยน +1,145 ครั้ง
- multiclass: FP เปลี่ยน -6,856 / FN เปลี่ยน +3,958 ครั้ง

![FP/FN changes](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2/figures/02_tradeoff.png)

คะแนน RF และสถาปัตยกรรมไม่เปลี่ยน cutoff ทุก family >= C4 เดิม ดังนั้น monotonic FP/FN เป็นคุณสมบัติของกฎ ไม่ใช่หลักฐานว่าจัดอันดับดีขึ้น ต้องดู support/Recall ของ TCP,UDP,UDPplain และกลุ่ม unmatched ใน novel_input_summary.csv คำว่า unmatched หมายถึง input float32 ไม่ตรง actual RF train ตาม 115 features ไม่ยืนยัน recording ใหม่ กลุ่ม rare unmatched มี support น้อยและซ้ำข้ามงาน

| RF binary / gafgyt_tcp | 49.88% | 36.54% | 4,556 |
| RF binary / gafgyt_udp | 38.87% | 29.86% | 5,298 |
| RF 11 คลาส / gafgyt_tcp | 38.70% | 17.17% | 4,556 |
| RF 11 คลาส / gafgyt_udp | 31.36% | 12.62% | 5,298 |

ตารางข้างต้นคือกลุ่ม unmatched โดยเฉพาะ RF11 TCP 38.70%→17.17%, UDP 31.36%→12.62% ลดลงมาก ขณะที่ all-input macro Recall เปลี่ยนน้อย การผ่าน gate เพิ่ม 8 งานและไม่เสียงานที่เคยผ่าน จึงเป็นผลบวกด้านเกณฑ์เดิม แต่เกณฑ์นั้นไม่คุ้มครอง unmatched subgroup โดยตรง ยังไม่แนะนำแทน baseline จากผลนี้ ห้ามย้อนเพิ่มข้อกำหนดใหม่แล้วเปลี่ยนผล pass/fail รอบนี้

![Unmatched class Recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2/figures/03_unmatched.png)

## ความไวต่อคะแนนเสมอ

ตรวจขยับหนึ่งกลุ่มคะแนนใกล้ cutoff โดยจุด probe สร้างจาก outer calibration เท่านั้น ถือเป็น diagnostic hypothetical ไม่ใช้กลับไปเลือก cutoff จาก outer eval ดู sensitivity_summary.csv และ per-job sensitivity.json

ค่าสูงสุดบน held ไม่เปลี่ยนทั้ง FPR และรายคลาส (binary 0.891/43.81 pp; RF11 1.234/8.36 pp ตามลำดับ) จึงยังไม่ถือว่าแก้ความไวของ worst-case ties สำเร็จ แม้ model-validation FPR sensitivity สูงสุดลดลง

![Cutoff sensitivity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2/figures/04_sensitivity.png)

## Selection และข้อจำกัด

มี fallback 189/324 contexts; ข้าม inner block splits 72 ชุดตาม support metadata พร้อมบันทึกเหตุผล โดยคง gap1000 และ minimum1000 โค้ดภายในรับเฉพาะ outer calibration scores/labels แต่การเลือก family ใช้ทั้ง normal และ attack labels เพื่อควบคุมการเสีย Recall เป็น supervised calibration recipe selection ไม่ใช่ benign-only pipeline

inner C1 ถูก fit ใหม่จาก primary ที่ยังอยู่ใน inner fit (ถ้าเว้น primary ใช้อีกอุปกรณ์) เพื่อเทียบ inner gates ขณะที่ final outer gate เทียบ original frozen C1 ตามแผนเดิม model-validation เคยใช้เลือกโมเดลจึงเป็น selection-reuse development results ไม่ใช่ข้อมูลอิสระใหม่

ช่วงผลต่างแบบจับคู่อยู่ paired_intervals.json ใช้ crossed factor weighting แบบเดียวกับข้อ6 ไม่มี row bootstrap; 7อุปกรณ์/9 folds/3seeds และ shared training ทำให้ไม่อ้าง 95% population coverage ผลเดิมเคยถูกใช้พัฒนาและเห็น binary test มาก่อน HH_jit exact provenance ยังไม่ยืนยัน จึงไม่อ้าง deployment readiness

## ตรวจรับ

Unit tests11 ผ่าน baseline cutoffs/metrics/gates ต้องตรงเดิมทุก job; actual RF train overlap counts ตรงเดิมทุก class; integer FP budgets ทุก final/inner fit; old artifacts/data/checksums ตรวจใน integrity.json และภาพตรวจด้วยตาก่อนส่ง งานนี้ไม่ fit/refit ไม่อ่าน CSV features/test scores ไม่แทน threshold ในโมเดลเดิม ไม่เริ่มขั้นปรับ RF/AE ต่อโดยอัตโนมัติ
