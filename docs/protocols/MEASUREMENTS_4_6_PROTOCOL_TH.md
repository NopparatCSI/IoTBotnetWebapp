# ข้อกำหนดวัดเพิ่มเติม 4–6 — 25 ตุลาคม 2026

งานนี้วิเคราะห์ development ของ 27 งานเดิมเท่านั้น ไม่ fit/refit ไม่แก้ dataset หรือสถาปัตยกรรม ไม่เปลี่ยน cutoff จริง และไม่ทำนาย outer test เก็บผลใน results/multidevice_measurements_4_6_v1 แยกจากผลเดิม ตรวจ SHA ของโปรแกรม ผลเดิม และข้อมูล ก่อนรัน/หลังรัน

## 4. ROC/PR และ AP

ใช้คะแนนเดิมของ RF binary, RF11 (1−P(benign)) และ AE reconstruction error ที่สูงหมายถึงผิดปกติ บน validation-model และ threshold-primary/secondary แยกอุปกรณ์และงาน ไม่รวมคะแนนดิบต่างโมเดล/seed เข้ากราฟเดียวกันเพราะสเกลอาจต่างกัน แต่ละ curve รวมคะแนนเสมอกันครบกลุ่ม และคำนวณ ROC AUC ด้วย trapezoid, Average Precision แบบผลรวม ΔRecall×Precision (ไม่ใช่ trapezoid PR AUC) ตรวจผลรวมทุกกราฟกับ sklearn

รายงาน all-attack vs benign และแต่ละชนิดโจมตี vs benign (ไม่ใช่การวัดจำแนกชนิดแบบ class-vs-all) พร้อม prevalence และ AP เมื่อถ่วง benign/attack ให้ prior 50/50 สำหรับเทียบความสามารถจัดอันดับ PR/AP ขึ้นกับสัดส่วนโจมตี จึงไม่อ่าน AP สูงเป็นหลักฐานพร้อมใช้งาน จุดเฉลี่ย TPR ในช่วง FPR 0–1% เป็นพื้นที่ ROC หาร .01 และใช้ interpolation ระหว่าง ties เพื่อวิเคราะห์เท่านั้น ไม่ใช่ cutoff ที่ใช้งานได้จริง เก็บกราฟ exact ของ all-attack; per-class metric ใช้ทุกแถวและทุกกลุ่มคะแนนแต่ไม่เก็บทุกกราฟรายคลาส ไม่สร้าง scalar ranking ของ OR โดยพลการ

validation-model เคยใช้เลือกโมเดล ส่วน threshold devices เคยใช้ calibration และ held evaluation จึงไม่ใช่ผลทดสอบอิสระใหม่ ห้ามนำ curve บนข้อมูลประเมินกลับไปแทน cutoff จริง

## 5. ผลบน actual training rows ทั้งหมดในกรณีปัญหา

เลือกกรณีจากผลเดิมก่อนทำนาย: งานที่ validation-model FPR สูงสุดของแต่ละแขน, บริบทที่ mirai_udpplain Recall ต่ำสุดของแต่ละแขน และงานที่ RF11 unmatched Gafgyt TCP/UDP ต่ำสุด โดยรวม held blocks ก่อนเลือก กรณีที่ตรงกันทำครั้งเดียว รายการ/เหตุผลตรึงใน measurement_lock.json การเลือกนี้เป็นการตรวจหาสาเหตุหลังเห็นผล ไม่ใช้เป็นการประเมิน unbiased

อ่านเฉพาะ actual rf_train/ae_fit/ae_stop rows ของงานนั้น ตรวจ role ก่อนอ่าน features, raw-row index, schema, SHA และ float32 fingerprints เทียบ index ที่ตรวจไว้แล้ว ประเมิน rf_train ทุกแถวด้วย RF binary, RF11 และ AE; ae_fit/ae_stop ประเมิน AE ครบทุกแถว โดย ae_stop คือแถวใช้ early stopping ไม่ใช่ fit ตรวจ identity digest ทั้งชุดตรง training_identity.json ของโมเดล ไม่ใช่เพียงตัวอย่างสุ่ม

ใช้ cutoff C4/1% เดิมทั้ง full-calibration และ held-specific เปรียบเทียบ train/validation ที่ cutoff เดียวกัน เก็บ detection รายคลาส/อุปกรณ์, RF11 closed-set/gated metrics และ AE error/FPR บน normal train/stop ช่องว่าง train/validation อาจเกิดจากความต่างอุปกรณ์ รูปแบบ ข้อมูล หรือการเลือกโมเดล ไม่สรุปเป็น overfit เพียงสาเหตุเดียว

## 6. ช่วงความไม่แน่นอนแบบจัดกลุ่ม

รวม 5 held blocks เป็น counts ต่อ job/device ก่อนวัดอัตรา ไม่ถือว่าแถว seed หรือ blocks เป็นตัวอย่างอิสระ รายงาน mean-context ภายใน device แล้วเฉลี่ย device น้ำหนักเท่ากัน แยก scope, แขน, วิธี และคลาส

ใช้ multiplier weighting ปัจจัยไขว้ device/fold/seed: สุ่มน้ำหนัก Exp(1) แยกแต่ละระดับของทั้งสามปัจจัย 10,000 ครั้ง seed 20261025 context ใน fold/seed เดียวกันใช้ weight เดียวกัน คำนวณ weighted context mean ภายในอุปกรณ์ด้วย product fold×seed แล้วเฉลี่ยด้วย device weights น้ำหนักบวกช่วยให้ sparse incidence ไม่มี denominator ศูนย์ ผลต่าง RF11−binary / OR−RF ใช้ paired contexts และ weights ชุดเดียวกัน เก็บ percentile 2.5–97.5% พร้อม device-only cluster bootstrap และ leave-one-device/fold ranges

แนวคิด factor weighting อ้าง Owen & Eckles, Bootstrapping data arrays of arbitrary order (2012): https://arxiv.org/abs/1106.2125 สูตร normalized equal-device ratio นี้เป็นการประยุกต์เพื่ออธิบายความไวของผล ไม่อ้าง coverage ที่พิสูจน์ไว้สำหรับค่าเฉลี่ยประเภทอื่น

เรียกว่า exploratory conditional uncertainty interval ไม่รับรองเป็น population 95% CI: มี validation เพียง 7 อุปกรณ์, 9 folds และ 3 seeds; training sets ของ folds ทับกันและมีการเลือกโมเดลจาก validation แล้ว ไม่รวมความไม่แน่นอนจาก recording ใหม่/feature generator/HH_jit ที่ยังไม่ทราบที่มาตรงรุ่น ไม่ใช้การ bootstrap แทน independent outer test หรือข้อมูลใหม่

## เกณฑ์ตรวจรับ

โปรแกรมทดสอบ ties/AP และสัดส่วน class, guard, equal-device/paired uncertainty; ตรวจ exact all-attack ROC/AP กับ sklearn ครบ; training identity ครบทุกกรณี; แฟ้มข้อมูล 25+89 และ prior REPORT_MANIFEST ไม่เปลี่ยน; ตรวจภาพก่อนส่ง ไม่เปลี่ยนเกณฑ์ผ่าน/ไม่ผ่านเดิมจากผลที่เห็น
