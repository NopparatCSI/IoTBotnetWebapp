> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/DIAGNOSTIC_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# วิเคราะห์สาเหตุจาก train/validation

วันที่ 24 ตุลาคม 2026 — ใช้โมเดลและเกณฑ์เดิมจาก Benchmark ทั้ง 27 งาน

**ข้อค้นพบหลัก: AE เรียนรู้ให้สร้างข้อมูลกลับได้ตามปกติ แต่คะแนน reconstruction error ของ Gafgyt TCP/UDP ต่ำมากจนไม่ถูกแจ้งเตือน ส่วน RF มีปัญหาการถ่ายโอนเกณฑ์ระหว่างอุปกรณ์ที่มีการกระจายคะแนนปกติต่างกัน**

ขั้นนี้ไม่มีการฝึกใหม่ เปลี่ยน threshold เปลี่ยนสถาปัตยกรรม หรือลบ/แก้ dataset ไม่มีการอ่าน features หรือ predictions ของบทบาท test เพื่อวิเคราะห์เพิ่ม ผล test รอบเดิมเป็นข้อมูลที่เคยเห็นแล้ว จึงถือการวิเคราะห์นี้เป็นการวินิจฉัยฝั่ง development ไม่ใช่ผลทดสอบอิสระรอบใหม่

## ขอบเขตและวิธีอ่านตัวเลข

- ตรวจ history ของ AE ทั้ง 54 candidates และคำนวณคะแนนด้วย selected AE เดิม 27 โมเดลบน benign-fit/benign-stop
- อ่านคะแนน validation_model และ validation_threshold ครบทุกแถว รวม 54 บริบท (27 งาน × 2 บทบาท)
- ใช้ frozen E1 RF และ E2 AE ที่งบ validation FPR 1% เดิม เปรียบเทียบกับ provisional RF cutoff บน validation_model ที่บันทึกไว้ก่อน calibration เท่านั้น ไม่มีการค้นหา cutoff ใหม่
- ตาราง class separation เฉลี่ยเท่ากันระหว่างงานที่มีคลาสนั้น การวิเคราะห์บาง Mirai classes มี 21 งานต่อบทบาท เพราะ validation 6 งานไม่มี Mirai; ไม่แทนคลาสที่ขาดด้วยศูนย์
- ข้อมูล validation เคยใช้เลือกโมเดล/threshold แล้ว ตัวเลขเป็นหลักฐานอธิบายพฤติกรรม ไม่ใช่ค่าประสิทธิภาพที่ปราศจาก selection bias
- ชนิดโจมตีในรายงานนี้มาจาก ground truth ของ dataset ใช้แบ่งกลุ่มวินิจฉัย binary detector ไม่ใช่ผลทำนายชนิดจาก RF 11 คลาส

## 1. กราฟการฝึก AE: ไม่เห็นลักษณะ overfit รุนแรง แต่ยังชนเพดาน epoch

![AE learning curves](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/01_AE_learning_curves.png)

เส้นทึบเป็น loss ระหว่างอัปเดตโมเดลภายใน epoch ส่วนเส้นประเป็น loss บน benign-stop หลังจบ epoch จุดคือ best epoch ที่เลือกไว้เดิม ค่าในสองเส้นจึงวัดต่างจังหวะกัน ไม่ควรตีความช่องว่างเล็กน้อยเป็น overfit ทันที

| สิ่งที่ตรวจ | ผล |
| --- | ---: |
| Candidates ที่ฝึกครบเพดาน 100 epochs | 54/54 |
| Selected models ที่ best epoch อยู่ช่วงท้าย | ทั้ง 27 โมเดล; ช่วง 93–100 |
| ค่ามัธยฐาน best epoch | 99 |
| การลด best stop loss ในช่วง 10 epochs ท้าย ค่ามัธยฐาน | 2.42% |
| อัตราส่วน stop/fit error เมื่อคำนวณใหม่ด้วย frozen best weights ค่ามัธยฐาน | 1.036 |
| อัตราส่วน stop/fit สูงสุด | 1.087 |

Train และ benign-stop loss ลดลงใกล้กัน และเมื่อโหลด frozen weights กลับมาคำนวณ stop loss ใหม่ได้ตรงกับ best loss ใน history ครบ 27 โมเดล จึงมีหลักฐานว่าการโหลดโมเดลและการใช้ scaler ตรงกับที่บันทึกไว้

benign-stop มาจากอุปกรณ์ฝึกเช่นเดียวกับ benign-fit แม้จะแยกช่วงแถวและเว้น gap แล้ว กราฟที่ดีในส่วนนี้จึงยังไม่พิสูจน์การใช้กับ benign ของอุปกรณ์ใหม่ เมื่อเทียบคะแนนค่ากลาง benign validation กับ benign-fit ของแต่ละโมเดล อัตราส่วนมีค่ามัธยฐานข้ามงานประมาณ 7.10 เท่าสำหรับ model validation และ 7.73 เท่าสำหรับ threshold validation สอดคล้องกับการกระจายข้อมูลปกติที่ต่างกันข้ามอุปกรณ์

ยังมีเหตุให้ทดลองขยายเวลาเรียนรู้ในแผนใหม่ได้ เพราะ loss ยังลดต่อเมื่อครบ 100 epochs แต่กราฟนี้ **ยังไม่พิสูจน์ว่าเพิ่ม epochs แล้ว Recall จะดีขึ้น** โดยเฉพาะเมื่อปัญหาที่พบคือโจมตีบางชนิดมี error ต่ำอยู่แล้ว

ข้อมูล: [history ทุก candidate](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/ae_training_histories.csv), [selected model และ frozen loss](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/ae_selected_training.csv)

## 2. AE พลาด TCP/UDP เพราะคะแนนแยกจาก benign ได้ไม่ดี

![AE score distributions](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/02_AE_score_distributions.png)

แกนนอนเป็น error หารด้วย threshold ของโมเดลนั้น เส้นประสีส้มที่ 1 คือเกณฑ์แจ้งเตือน ค่าทางซ้ายยังไม่ถูกแจ้งเตือน เป็นอัตราส่วนคะแนน ไม่ใช่ความน่าจะเป็นของการโจมตี จุด/แถบแสดงค่ามัธยฐานข้ามงานของ quantile ภายในงาน ไม่ใช่ quantile ของข้อมูลที่นำมารวมกันหรือ confidence interval

ค่ากลาง error/threshold ของ `gafgyt_tcp` และ `gafgyt_udp` อยู่ประมาณ **0.032 เท่า** ของเกณฑ์ทั้งสองชุด validation จึงอยู่ห่างจากจุดแจ้งเตือนมาก ขณะที่ combo/junk อยู่ราว 3.35 เท่าของเกณฑ์

| ชนิด | AUROC บน model validation | Recall บน model validation | AUROC บน threshold validation | Recall บน threshold validation |
| --- | ---: | ---: | ---: | ---: |
| gafgyt_tcp | 0.3415 | 0.01669% | 0.2794 | 0.01653% |
| gafgyt_udp | 0.3416 | 0.01834% | 0.2794 | 0.01814% |
| gafgyt_combo | 0.9983 | 94.97163% | 0.9983 | 95.12215% |
| gafgyt_junk | 0.9981 | 94.67914% | 0.9982 | 94.59613% |
| gafgyt_scan | 0.9404 | 33.85639% | 0.9366 | 34.06344% |

AUROC 0.5 หมายถึงแยกลำดับคะแนนโจมตีกับ benign ไม่ได้โดยรวม ค่าต่ำกว่า 0.5 หมายถึงคะแนนโจมตีมักต่ำกว่า benign ในชุดนั้น ผลเฉลี่ยของ TCP/UDP ต่ำกว่า 0.5 แต่แต่ละอุปกรณ์แตกต่างกัน ไม่ได้ต่ำกว่า 0.5 ทุกกรณี

เกิน 99.94% โดยเฉลี่ยของ TCP/UDP ใน validation ยังมี error ไม่เกิน p99 ของ train benign-fit ของโมเดลนั้น จึงมีหลักฐานตรงว่า **reconstruction error ปัจจุบันไม่ตอบสนองต่อโจมตีสองกลุ่มนี้ดีพอ** ไม่ได้หมายความว่าแถวนั้นเป็น benign จริง หรือมี features เท่ากับ benign ทุกคอลัมน์

![AE AUROC and recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/03_AE_class_separation.png)

Scan เป็นอีกกรณีหนึ่ง: AUROC ค่อนข้างสูง แต่คะแนนหลายแถวยังอยู่ต่ำกว่า threshold ที่ต้องคุม benign FPR จึงมี Recall ต่ำกว่า combo/junk ภาพนี้แยกปัญหา “คะแนนแยกกลุ่มไม่ดี” ออกจาก “มีลำดับคะแนนพอใช้ แต่จุดทำงานเข้มงวด” ได้

ข้อสรุปที่รองรับ: AE สร้างคุณลักษณะของโจมตี TCP/UDP กลับได้ใกล้เคียง input จึงให้ error ต่ำ แม้ label เป็น attack ส่วนกลไกที่ทำให้สร้างกลับได้ดีนั้นยังต้องมีการทดลองเพิ่มเติม ไม่ควรสรุปจากภาพนี้ว่าสถาปัตยกรรมเล็กเกินไป หรือ dataset เสีย

ข้อมูล: [quantiles ทุกคลาส/งาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/score_distributions.csv), [AUROC และ Recall รายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/ae_class_separation.csv), [คะแนนฝั่ง train](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/train_score_distributions.csv)

## 3. RF เตือนผิดเพิ่มเมื่อใช้เกณฑ์ที่เลือกจากอีกอุปกรณ์

![RF threshold transfer](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/04_RF_threshold_transfer.png)

โมเดล RF เดียวกันให้การกระจายคะแนน benign ต่างกันระหว่างอุปกรณ์ การเลือก cutoff ให้ FPR ต่ำบน validation_threshold หนึ่งอุปกรณ์จึงไม่ได้คุมอัตราเตือนผิดของ validation_model อีกอุปกรณ์ให้ต่ำเท่ากัน

| บริบท | RF FPR เฉลี่ยเท่ากัน 27 งาน |
| --- | ---: |
| Model validation ที่ provisional cutoff ของตัวเอง | 0.84393% |
| Model validation เมื่อใช้ final cutoff จาก threshold validation | 1.65703% |
| Threshold validation ที่ final cutoff | 0.82732% |

Final cutoff ทำให้ model validation เกิน FPR 1% ใน 13/27 งาน ส่วน threshold validation ไม่มีงานเกินงบ เป็นผลที่สอดคล้องกับการเลือกเกณฑ์จากอุปกรณ์เดียว ไม่ใช่การรับรอง FPR ข้ามอุปกรณ์

ตัวอย่างที่เห็นชัดที่สุดจาก model validation เท่านั้น คือ **fold_06 / seed_43 / SimpleHome 1002**:

- Provisional cutoff ที่บันทึกจาก model validation = 0.80 ให้ FPR 0.92734%
- Final cutoff จาก threshold validation อีกอุปกรณ์ = 0.07
- เมื่อนำ final cutoff เดิมมาใช้กับ benign ของ SimpleHome 1002 ได้ FP 3,655 / 46,585 แถว หรือ **7.84587%**
- p99 ของ benign RF score บน SimpleHome 1002 = 0.79667 ซึ่งสูงกว่า final cutoff มาก

การเทียบสอง cutoff นี้เป็นการอธิบายคะแนนเดิม ไม่ได้เปลี่ยน cutoff กลับเป็น 0.80 และไม่ได้แนะนำให้ใช้ค่านั้นจริงโดยไม่ประเมินผลต่ออีกอุปกรณ์/ชนิดโจมตี

ข้อมูล: [ผลการถ่ายโอน cutoff ทั้ง 54 บริบท](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/validation_transfer.csv)

## 4. แถว benign ที่ RF เตือนผิดมีลักษณะต่างจากกลุ่มที่ไม่เตือนอย่างไร

![RF FP feature associations](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/05_RF_FP_feature_associations.png)

พิจารณาเฉพาะบริบทที่มี FP และ TN อย่างน้อยกลุ่มละ 10 แถว ได้ 49 บริบท พบว่า:

- 47/49 บริบท กลุ่ม FP มีค่ามัธยฐานจำนวน features ที่อยู่นอกช่วง p01–p99 ของ reference สูงกว่ากลุ่ม TN
- ค่ามัธยฐานข้ามบริบทของจำนวนคอลัมน์นอกช่วง: FP **16 คอลัมน์** เทียบ TN **2 คอลัมน์** จากทั้งหมด 115
- คอลัมน์ที่แสดงความแตกต่างของค่ากลาง FP/TN ชัดบ่อย ได้แก่ `HH_jit_L0.1_mean`, `HH_jit_L0.01_mean`, `HH_jit_L0.1_variance`, `HH_jit_L0.01_variance` และบางกลุ่ม weight

Reference ในส่วนนี้คือ **benign-fit ที่สมดุลรายอุปกรณ์ของ AE** และ z คือ signed-log/standardized value ตาม scaler เดิม ใช้เพื่อเปรียบเทียบความต่างระหว่าง features เท่านั้น RF ยังคงรับ raw features ตามแผน และช่วง reference นี้ไม่ใช่ช่วงทั้งหมดที่ RF เคยเห็น เพราะ RF สุ่ม benign จากช่วงกว้างกว่า AE-fit

คอลัมน์เหล่านี้มีความสัมพันธ์กัน การจัดอันดับจากความต่างค่ากลางเป็น descriptive association ไม่ใช่ local RF attribution และไม่พิสูจน์ว่า feature นั้นเป็นสาเหตุของคำตัดสินหรือของการโจมตี ไม่มีการใช้ช่วง p01–p99 นี้เป็นกฎแจ้งเตือนใหม่

![RF FP case distributions](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/06_RF_FP_case_distributions.png)

ตัวอย่างหนึ่งในกรณีข้างต้น ตาม label ของ dataset เป็น benign:

| รายการ | ค่า |
| --- | --- |
| ไฟล์ | SimpleHome_XCS7_1002_WHT_Security_Camera/benign_traffic.csv |
| CSV line / row_index | 1833 / 1831 |
| RF score / final cutoff | 0.86 / 0.07 |
| AE error | 1.3399463 |
| จำนวนคอลัมน์นอกช่วง reference | 31/115 |
| HpHp_L3_weight ของแถวนี้ / reference p99 | 133.3613 / 4.9690 |
| HpHp_L1_weight ของแถวนี้ / reference p99 | 348.2760 / 5.9563 |

ค่าดังกล่าวอธิบายว่าแถว benign นี้ต่างจาก reference มาก แต่ยังไม่พิสูจน์ว่า label ผิด ไฟล์เสีย หรือควรลบแถวนี้ออก และไม่แปลงค่า weight เป็น packets/second โดยไม่มี feature extractor/หน่วยที่ยืนยัน

ส่งออกตัวอย่าง FP รวม **255 แถวประเมิน** (ไม่ใช่ 255 แถวต้นฉบับที่ไม่ซ้ำกัน เพราะอาจซ้ำข้าม seed/บทบาท) เลือกไม่เกิน 5 แถวคะแนน RF สูงสุดต่อบริบท พร้อม source_file, row_index, CSV line, score และค่าคอลัมน์สำหรับตรวจย้อนกลับ

ข้อมูล: [ตัวอย่าง benign FP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/rf_FP_examples.csv), [สถิติ FP/TN รายคอลัมน์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/rf_FP_feature_comparisons.csv), [สถิติระดับแถว](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/rf_FP_row_summaries.csv)

## สิ่งที่สรุปได้และสิ่งที่ยังต้องทดลอง

| หลักฐาน | ข้อสรุปที่รองรับ |
| --- | --- |
| Loss ฝึก/หยุดใกล้กัน โหลด weights แล้ว loss ตรง history | ไม่เห็น overfit รุนแรงหรือความคลาดเคลื่อนจากการโหลดโมเดลในสิ่งที่ตรวจ |
| ครบ 100 epochs ทุก candidate และยังลด loss ได้ต่อ | ยังมีเหตุให้ทดลองเพิ่ม epochs แต่ยังไม่รู้ว่าจะเพิ่ม Recall หรือไม่ |
| TCP/UDP error ต่ำกว่า threshold มาก และ AUROC เฉลี่ยต่ำกว่า 0.5 | ปัญหาหลักอยู่ที่ความสามารถของ AE error ปัจจุบันในการแยกโจมตีสองชนิดนี้ |
| RF cutoff เดียวให้ FPR ต่างกันระหว่าง validation devices | การกระจายคะแนน benign และการเลือกเกณฑ์จากอุปกรณ์เดียวเป็นประเด็นสำคัญของ FP |
| FP มีหลายคอลัมน์ต่างจาก reference | มี association กับความต่างของ benign features; ยังไม่ใช่ causal explanation หรือเหตุผลให้แก้ label |

ลำดับงานที่ควรพิจารณาต่อคือเก็บ RF เป็น baseline แล้วออกแบบการทดลอง development เวอร์ชันใหม่เพื่อทดสอบความเสถียรของการเลือก threshold ระหว่างอุปกรณ์ ส่วน AE ให้ใช้ AUROC/Recall รายคลาสร่วมกับ loss ตัดสินผลของการฝึกต่อ การลด loss อย่างเดียวไม่ใช่หลักฐานว่าตรวจโจมตีดีขึ้น

การทดลองปรับปรุงหลังเห็นผล Benchmark ต้องแยกจากผลยืนยันเดิม ไม่ใช้ test รอบนี้จูนซ้ำแล้วอ้างว่าเป็น test อิสระใหม่ ผลการวิเคราะห์นี้ใช้ประกอบข้อจำกัดของ AE และการต่อยอด RF 11 คลาสตามแผนได้ โดยไม่จำเป็นต้องทำให้ AE ชนะ RF ก่อนจึงเดินหน้าส่วนอื่น

## การตรวจความถูกต้องและการรักษาต้นฉบับ

- คำนวณ stop loss ของ frozen selected AE ใหม่แล้วตรง history ครบ 27 โมเดล
- คำตัดสิน RF/AE จากคะแนน validation ตรงกับคำตัดสินที่บันทึกไว้ และ FP counts ตรงกับ metrics ทั้ง 54 บริบท
- ตัวอย่าง FP ทั้ง 255 แถวตรวจ source/row identity/benign label และคำนวณ RF score/AE error ใหม่ผ่าน
- Quantiles เรียงถูกต้อง คลาสที่ไม่มีข้อมูลคง N/A และ AUROC/Recall อยู่ในช่วงที่ถูกต้อง
- ตรวจ artifact seal ของ weights/scaler/schema/thresholds/policy ก่อน–หลังครบ 27 งาน ไม่เปลี่ยนแปลง
- ตรวจ SHA-256 dataset ต้นทางตรงเดิม 25/25 ไฟล์ และ source/config lock 277 ไฟล์ยังผ่าน
- กราฟสร้างใน dependency directory แยก ไม่ติดตั้งทับ environment ฝึกโมเดล; environment เดิมยังเป็น NumPy 1.26.4 และผ่าน runtime version check
- ดู [หลักฐาน scope/integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/integrity_and_scope.json), [ผลตรวจการวิเคราะห์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/diagnostic_checks.json), [สรุปตัวเลข](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/diagnostic_summary.json)

## กราฟและไฟล์สำหรับเปิดดู

กราฟทั้งหมดมี PNG และ SVG สำหรับขยายโดยไม่สูญเสียความคมชัด:

1. [กราฟฝึก AE](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/01_AE_learning_curves.svg)
2. [การกระจายคะแนน AE](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/02_AE_score_distributions.svg)
3. [AUROC/Recall รายชนิด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/03_AE_class_separation.svg)
4. [RF threshold transfer](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/04_RF_threshold_transfer.svg)
5. [ลักษณะคอลัมน์ที่สัมพันธ์กับ RF FP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/05_RF_FP_feature_associations.svg)
6. [การกระจาย features ในตัวอย่าง FP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/figures/06_RF_FP_case_distributions.svg)

Contribution ของ error ต่อ feature จากตัวอย่างสม่ำเสมอไม่เกิน 2,000 แถว/คลาส/บทบาท/งาน เก็บใน [ไฟล์เสริม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1/ae_residual_feature_contributions_sample.csv) เป็น sample-based reconstruction residual ไม่ใช่เหตุผลของ RF หรือข้อพิสูจน์เชิงสาเหตุ

หากสร้างผลซ้ำ ใช้ environment nongpla เรียก analyze_development.py และ check_diagnostics.py ในโฟลเดอร์นี้ ส่วน render_figures.py ใช้ dependency directory แยกที่ระบุใน plot_environment.json ทั้งหมดเป็นงานอ่านเพื่อวิเคราะห์ ไม่ฝึกโมเดลหรือปรับ threshold
