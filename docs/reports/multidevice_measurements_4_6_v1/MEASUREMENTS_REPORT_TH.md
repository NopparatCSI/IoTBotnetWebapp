> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_4_6_v1/MEASUREMENTS_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานการวัด 4–6

ขอบเขตและสูตรตรึงไว้ใน [protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/MEASUREMENTS_4_6_PROTOCOL_TH.md) และ measurement_lock.json ก่อนรัน ผลเก็บแยกจากรุ่นก่อน ไม่มี fit/refit, source-data change, cutoff replacement หรือ outer-test inference

## 4. Ranking

คำนวณครบ 2,673 metric contexts (27 งาน × 3 validation slots × 3 scores × 11 เป้าหมาย) เก็บ exact overall curves 243 กราฟ ตรวจ ROC AUC และ AP กับ sklearn รวม 486 ครั้ง ทุก curve รวม ties ก่อนคำนวณ AP ใช้ step integral ของ Precision ตาม Recall; ต่างจาก trapezoidal PR AUC

RF11 score คือ 1−P(benign) ผลรายคลาสใน ranking_metrics.csv คือ class-vs-benign ด้วย attack score ไม่ใช่ class posterior-vs-rest หรือ multiclass classification accuracy แยก score ของแต่ละโมเดล/seed ไม่ pool raw scores ข้ามงาน ไม่มี scalar OR score ที่กำหนดโดยพลการ exact curves อยู่ ranking/*/*.npz และไม่ได้ใช้ curve เลือก threshold ใหม่

threshold-device ranking ใช้ score ทั้งอุปกรณ์เพื่ออธิบายความสามารถจัดอันดับ แต่ข้อมูลนั้นเคยใช้ calibration/held development แล้ว จึงไม่ใช่ independent test AP 50/50 เปลี่ยนน้ำหนัก positive/negative เพื่อแสดงผลของ prevalence ไม่ใช่ probability calibration การเชื่อม ROC แบบเส้นตรงอาจแทนการสุ่มตัด ties ซึ่งระบบ deterministic >= ไม่ได้ทำจริง

AUC ใกล้ 1 เป็นการจัดอันดับภายในแต่ละ score context ไม่ใช่คำรับรองว่า threshold เดียวจะถ่ายโอนข้ามอุปกรณ์ได้ ค่าเฉลี่ยรวมยังกลบ rare unmatched patterns ได้ ดูผลแยก TCP/UDP และ matched/unmatched จากข้อ 1–3 คู่กัน

![ROC/PR failure cases](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_4_6_v1/figures/01_ROC_PR.png)

![Ranking summary](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_4_6_v1/figures/02_ranking_summary.png)

## 5. Actual training rows

เลือกกรณี 5 งานจาก extrema ของผลเดิมก่อนอ่าน features มี reasons ใน measurement_lock.json เป็น diagnostic case selection หลังเห็นผล ประเมินทุก actual rf_train/ae_fit/ae_stop row ของงานนั้น ตรวจ identity digest 15 ชุดตรง fitted artifact, ตรวจ raw SHA/schema และ float32 fingerprint ของ input ตรง index เดิม ไม่ใช้ชุดสุ่ม 100/source แทน full-train metrics

full_train_metrics.json เก็บทุกอุปกรณ์/คลาส/วิธี สำหรับ full-calibration และ held-specific C4/1% คู่กับ train_validation_comparison.csv ซึ่ง train และ validation ใช้ cutoff เดียวกัน เก็บ RF11 argmax/gated class confusion และ per-class Precision/Recall/F1 ใน training/*/RF11_type_metrics.json; AE fit/stop เป็น normal เท่านั้นจึงวัด error/FPR ไม่อ้าง Recall การโจมตีบน AE fit

![Full train vs validation](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_4_6_v1/figures/03_full_train.png)

กลุ่มข้อมูล train กับ validation อาจต่างอุปกรณ์และความถี่ pattern มาก รวมถึง dtype equality จึงไม่สรุปว่า gap เป็น overfit เพียงอย่างเดียว และไม่ได้ทดลองพิสูจน์ causal effect ของ HH_jit/duplicates/domain shift ในรอบนี้

กรณี unmatched RF11 Gafgyt UDP ที่เลือกคือ fold_04_seed_42 / Provision737 held: 0/98 alerts; TCP คือ fold_04_seed_43 / Provision737 held: 0/95 alerts ส่วน full rf_train ด้วย full-calibration cutoff ในงานนั้นได้ UDP 9,988/10,000 (99.88%) และ TCP 9,995/10,000 (99.95%) ตามลำดับ cutoff full-calibration ต่างจาก held-specific และกลุ่ม unmatched มีจำนวนน้อย จึงรายงานเป็นหลักฐานประกอบเชิงพรรณนา ไม่คำนวณ causal gap จากคู่ตัวเลขนี้ รายละเอียด full train ที่แต่ละ held-specific cutoff อยู่ใน metrics.json

## 6. Uncertainty

มี 192 ช่วงและ 18 paired contrasts แยก scopes ไม่ปะปน model-validation ที่ใช้เลือกโมเดลกับ held blocks สูตรค่าเฉลี่ย: ภายในแต่ละ job/device รวม class counts ของ 5 held blocks ก่อนหาอัตรา จากนั้นเฉลี่ย context ภายใน device และเฉลี่ย device น้ำหนักเท่ากัน อาจต่างเล็กน้อยจากรายงานที่ pool counts ข้าม contexts ก่อนหาอัตรา ต้องอ่าน estimand กำกับ

weights ของ fold และ seed ใช้ร่วมข้ามทุก context ที่ตรงกัน และ weights ของอุปกรณ์ใช้ร่วมทั้งชุด บล็อกไม่ถูก bootstrap แยกและไม่สุ่มแถวอิสระ ผลต่างคำนวณ paired ก่อน bootstrap ไม่เอาช่วงคนละแขนมาลบกัน มี companion device-only cluster bootstrap และ leave-one-device/fold ranges ใน uncertainty_intervals.json

ช่วงของ mean-context ไม่ใช่ช่วงของ worst device/block และไม่เปลี่ยนผล gate เดิม (ผ่านทั้งสองแขน 10/27 งาน) ค่า FPR เฉลี่ย RF11−binary มีช่วงคร่อมศูนย์ จึงยังไม่มีหลักฐานสม่ำเสมอว่าดีกว่าทุกอุปกรณ์จากผลนี้

แนวคิด independent factor reweighting อ้าง [Owen & Eckles (2012)](https://arxiv.org/abs/1106.2125) วิธี equal-device normalized ratio ที่ใช้เป็นการประยุกต์เพื่อสำรวจความไว ไม่อ้างทฤษฎี coverage ของค่าเฉลี่ยอื่น มีเพียง 7 validation devices, 9 overlapping training folds และ 3 seeds อิทธิพล shared training หรือ recording ที่ไม่ทราบอาจยังเหลือ ช่วง percentile ไม่ครอบคลุม distribution shift/feature provenance ใหม่ และไม่ใช้แทน final test

![Grouped intervals](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_4_6_v1/figures/04_uncertainty.png)

ผลต่างค่าบวกหมายถึงแขน/วิธีแรกมีค่าวัดสูงกว่า หน่วยจุดเปอร์เซ็นต์: FPR ต่ำลงดีกว่า ส่วน Recall สูงขึ้นดีกว่า ช่วงคร่อมศูนย์ยังไม่ชี้ความได้เปรียบที่สม่ำเสมอในกรอบการสุ่มนี้

| ผลต่าง / ค่าวัด | ค่าเฉลี่ย (pp) | ช่วงสำรวจ 95% (pp) |
|---|---:|---:|
| RF11_minus_binary / fpr | -0.0474 | -0.2333 – +0.0722 |
| RF11_OR_minus_RF / fpr | -0.0106 | -0.0865 – +0.0569 |
| binary_OR_minus_RF / fpr | +0.0013 | -0.0098 – +0.0188 |
| RF11_minus_binary / macro_attack_recall | -0.2222 | -1.3114 – +0.1642 |
| RF11_OR_minus_RF / macro_attack_recall | +0.0559 | +0.0003 – +0.2665 |
| binary_OR_minus_RF / macro_attack_recall | -0.0001 | -0.0003 – +0.0002 |
| RF11_minus_binary / recall_mirai_udpplain | -0.8333 | -7.1749 – +3.0584 |
| RF11_OR_minus_RF / recall_mirai_udpplain | -0.0141 | -0.0834 – +0.0000 |
| binary_OR_minus_RF / recall_mirai_udpplain | +0.0000 | +0.0000 – +0.0000 |

## ข้อจำกัดและการตรวจรับ

เคยเห็นผล binary test เดิมแล้ว HH_jit exact generator/recording provenance ยังไม่ยืนยัน ผลทั้งหมดเป็น exploratory development การนับแถวรวมเป็น repeated evaluation instances ไม่ใช่ independent packets ทั้งหมด ไม่ลบ duplicates หรือเปลี่ยนเกณฑ์ผ่านจากผลที่เห็น

ผ่าน unit tests 8 รายการ, overall ROC/AP independent library checks 486 ครั้ง, actual-training identity checks ครบ 15 ชุด (ตามจำนวนงานจริงใน findings.json), prior manifests/locks และ dataset SHA ตรวจท้ายใน integrity.json ภาพตรวจด้วยตาก่อนส่งผล ผลวัด 1–3 และผลเก่าเก็บเหมือนเดิม
