> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/MULTICLASS_PILOT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผล Pilot RF 11 คลาส เทียบ RF binary + AE

วันที่ 24 ตุลาคม 2026

**Pilot และการตรวจ artifacts สำเร็จ ใช้ train/validation เท่านั้นในรอบนี้ ไม่รัน Benchmark เต็ม และไม่เปลี่ยน dataset ต้นฉบับ**

## สิ่งที่ทดลอง

- เป้าหมาย RF 11 คลาสคือ benign 1 คลาสและ attack 10 คลาส เปรียบเทียบกับ RF binary บนตัวอย่างฝึกและ validation ชุดเดียวกัน
- ใช้ multiclass split ที่เตรียมไว้ก่อน binary Benchmark: fold_01/seed_42; validation_model=Philips, validation_threshold=Ecobee; Danmini เป็น test และถูกบล็อกในรอบนี้
- Train devices: Ennio, Provision 737/838, Samsung, SimpleHome 1002/1003 คง 115 features และ row identities เดิม ไม่ลบค่าซ้ำ
- RF train 217,168 แถวต่อแขน; AE-fit 87,732; AE-stop 23,436 แถว จำนวนของ RF/AE อาจทับกันจึงไม่บวกเป็นตัวอย่างอิสระ
- Model validation 1,098,677 แถว และ threshold validation 835,876 แถว ใช้ทุก valid row และมีครบทั้ง 11 คลาส
- ฝึกใหม่ RF 4 candidates ต่อแขน และ AE 2 architectures เดิม รวม 10 fits ไม่เพิ่มชั้น/epochs ของ AE AE ที่เลือกหนึ่งตัวใช้ร่วมทั้งสองแขนและตรวจ hash/คะแนนตรงกัน
- ผล test ของ binary Benchmark ก่อนหน้านี้ถูกเปิดแล้ว งานนี้ระบุเป็น exploratory development pilot ไม่อ้างว่าเป็นการประเมินอิสระใหม่

## การเลือกโมเดล

RF 11 คลาสเลือกตามลำดับที่ล็อกก่อนฝึก: provisional macro attack recall ภายใต้งบ FPR 1% สูงกว่า → closed-set Macro-F1 11 คลาสสูงกว่า → RF nodes น้อยกว่า → candidate order เดิม Macro-F1 เป็นเกณฑ์รอง ไม่ใช่ objective ที่มีน้ำหนักเท่ากัน

| Candidate | Provisional macro attack recall | Provisional FPR | Closed-set Macro-F1 | RF nodes |
| --- | ---: | ---: | ---: | ---: |
| rf11_depth_20_leaf_1 **เลือก** | 99.995247% | 0.962680% | 0.996678 | 123,860 |
| rf11_depth_20_leaf_5 | 99.993559% | 0.985506% | 0.996253 | 99,698 |
| rf11_depth_None_leaf_1 | 99.995247% | 0.963821% | 0.996664 | 124,856 |
| rf11_depth_None_leaf_5 | 99.993869% | 0.994065% | 0.996247 | 100,052 |

Selected binary RF: `rf_depth_20_leaf_5`; selected RF 11 คลาส: `rf11_depth_20_leaf_1`; shared AE: `ae_115_64_32_64_115`

ตัวเลขในตารางเลือก candidate มาจาก model validation และ provisional cutoff เท่านั้น จากนั้นเลือก final thresholds ใหม่แยกแต่ละแขนบน threshold validation ตามแผนเดิม ไม่ยืม cutoff ของ binary ไปให้ RF 11 คลาส

## การตรวจว่าเป็นโจมตีหรือไม่ ที่งบ validation FPR 1%

ตัวเลขต่อไปนี้ใช้ final thresholds เดียวกันของแต่ละวิธีกับทั้งสอง validation datasets; threshold validation เป็นชุดเลือก cutoff ส่วน model validation เคยใช้เลือก candidate ทั้งคู่เป็น development results

### Philips — model validation

| วิธี | Recall | Macro attack recall | FPR | FN | FP |
| --- | ---: | ---: | ---: | ---: | ---: |
| RF binary | 99.999567% | 99.999622% | 4.154303% | 4 | 7,280 |
| RF 11 คลาส | 99.998701% | 99.998839% | 2.428099% | 12 | 4,255 |
| Shared AE | 45.008701% | 45.629172% | 3.008446% | 507,810 | 5,272 |
| Binary RF OR AE | 99.999567% | 99.999622% | 4.183976% | 4 | 7,332 |
| RF 11 คลาส OR AE | 99.998701% | 99.998839% | 2.489728% | 12 | 4,363 |

### Ecobee — threshold validation

| วิธี | Recall | Macro attack recall | FPR | FN | FP |
| --- | ---: | ---: | ---: | ---: | ---: |
| RF binary | 99.999514% | 99.999618% | 0.869366% | 4 | 114 |
| RF 11 คลาส | 99.998541% | 99.998835% | 0.663464% | 12 | 87 |
| Shared AE | 51.866212% | 49.080718% | 0.907496% | 396,027 | 119 |
| Binary RF OR AE | 99.999514% | 99.999618% | 0.869366% | 4 | 114 |
| RF 11 คลาส OR AE | 99.998541% | 99.998835% | 0.663464% | 12 | 87 |

![Paired detection](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/figures/02_paired_detection.png)

ในจุดหลักนี้ RF 11 คลาสลด FP บน Philips จาก 7,280 เป็น 4,255 แถว และบน Ecobee จาก 114 เป็น 87 แถว แต่ FN เพิ่มจาก 4 เป็น 12 แถวในแต่ละชุด จึงเป็น trade-off ไม่ใช่ชนะทุกตัวชี้วัด ส่วน OR ไม่เพิ่มการตรวจพบสุทธิในจุดหลัก แต่เพิ่ม FP บน model validation อีก 52 แถวสำหรับ binary และ 108 แถวสำหรับ RF 11 คลาส

ผล E1–E5 ที่งบ 0.1%,0.5%,1% ครบทั้งสองแขนอยู่ใน detection_comparison.csv ความต่างของ FPR/Recall ใน Pilot นี้ไม่เท่ากับผลยืนยันข้ามอุปกรณ์ทั้ง 9 รุ่น และไม่ควรเทียบกับตัวเลข test 27 งานเดิมเป็นผลเปลี่ยน target เพียงอย่างเดียว เพราะ train/validation split ต่างกัน

## ความสามารถแยกชื่อ 11 คลาส

Closed-set argmax เลือกชื่อที่คะแนนสูงสุดใน 11 คลาส ส่วน gated class ใช้ RF attack score เทียบ final cutoff ก่อน: ไม่เตือนให้ benign; เตือนให้ attack candidate ที่คะแนนสูงสุด ทั้งสองเป็นผลวิจัย ไม่ใช่ชื่อโจมตีที่ผ่าน rejection/เกณฑ์ยืนยันชื่อสำหรับเว็บแล้ว

| ชุด | วิธีใส่ชื่อ | Accuracy | Macro-F1 | Weighted-F1 |
| --- | --- | ---: | ---: | ---: |
| Model validation | Raw argmax 11 คลาส | 99.666872% | 0.996678 | 0.996664 |
| Model validation | Gated ที่ RF final threshold | 99.311354% | 0.993623 | 0.993108 |
| Model validation | กลุ่มพฤติกรรม 8 กลุ่ม | 99.671878% | 0.996885 | 0.996699 |
| Threshold validation | Raw argmax 11 คลาส | 99.761089% | 0.997603 | 0.997610 |
| Threshold validation | Gated ที่ RF final threshold | 99.765037% | 0.997873 | 0.997649 |
| Threshold validation | กลุ่มพฤติกรรม 8 กลุ่ม | 99.773770% | 0.997570 | 0.997731 |

Macro-F1 ให้น้ำหนักคลาสเท่ากัน ส่วน accuracy/weighted-F1 ได้รับอิทธิพลจากจำนวนแถวของแต่ละคลาส ไม่เรียก Macro-F1 ว่าเปอร์เซ็นต์ความมั่นใจ การรวมเป็นกลุ่มพฤติกรรมอาจทำให้บางความสับสนข้าม family หายไป จึงรายงานแยกจาก 11-class accuracy

![Multiclass confusion](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/figures/01_multiclass_confusion.png)

### คู่คลาสที่สับสนมากที่สุด (raw argmax)

**Model validation**

| True class | Predicted class | แถว |
| --- | --- | ---: |
| gafgyt_tcp | gafgyt_udp | 3,109 |
| benign | mirai_ack | 225 |
| gafgyt_udp | benign | 87 |
| gafgyt_tcp | benign | 54 |
| mirai_udpplain | mirai_udp | 50 |
| mirai_ack | mirai_udp | 43 |
| gafgyt_combo | benign | 13 |
| mirai_udp | mirai_scan | 13 |

**Threshold validation**

| True class | Predicted class | แถว |
| --- | --- | ---: |
| gafgyt_tcp | gafgyt_udp | 1,675 |
| gafgyt_udp | benign | 87 |
| mirai_udp | mirai_udpplain | 60 |
| gafgyt_tcp | benign | 55 |
| mirai_udpplain | mirai_udp | 46 |
| mirai_syn | benign | 15 |
| mirai_udp | mirai_scan | 11 |
| gafgyt_combo | gafgyt_junk | 8 |

![Type confusion pairs](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/figures/03_type_confusion_pairs.png)

Confusion matrices, Precision/Recall/F1/support รายคลาส และ behavior matrices แยกสอง validation ชุดอยู่ในโฟลเดอร์ multiclass/ ไม่ใช้ binary ground truth มาอ้างเป็นการทำนายชนิด และไม่เรียก AE ว่าเป็นตัวระบุชื่อโจมตี

## ค่าคุณลักษณะที่ตรงกันแต่มีหลาย label

ตรวจเพื่ออธิบายข้อจำกัดเท่านั้น ไม่ใช้เปลี่ยน labels, sampling หรือโมเดล; ไม่มีการลบแถว

| ชุด | Precision | แถวในกลุ่มที่มีหลาย label | จำนวนผิดขั้นต่ำตาม fingerprint | Row-accuracy ceiling ตาม fingerprint |
| --- | --- | ---: | ---: | ---: |
| rf_train | float64 | 0 | 0 | 100.000000% |
| rf_train | float32 | 12,285 | 298 | 99.862779% |
| validation_model | float64 | 0 | 0 | 100.000000% |
| validation_model | float32 | 108,784 | 3,110 | 99.716932% |
| validation_threshold | float64 | 0 | 0 | 100.000000% |
| validation_threshold | float32 | 106,359 | 1,676 | 99.799492% |

Ceiling นี้คำนวณจากการเลือก label ส่วนใหญ่ต่อ fingerprint บนแถวชุดนั้น โดยสมมติว่า fingerprint แทนความเท่ากันของ 115 features ใช้กับ deterministic row classifier เท่านั้น ไม่ใช่ขอบเขตของ Macro-F1 หรือข้อมูลทดสอบใหม่ ตัวอย่างกลุ่มขัดแย้ง float32 ตรวจเทียบค่าตัวเลขครบคอลัมน์โดยตรงแล้ว

float32 คือ input ที่ RF ใช้จริง ส่วน float64 คือ fingerprint ของค่าก่อนลด precision การมีค่าตรงกันไม่พิสูจน์ shared recording/label ผิด และการไม่มี conflict ก็ไม่ยืนยัน recording independence ดู fingerprint_label_conflicts.json สำหรับตัวอย่างและ source row witnesses

### ประเด็นสำคัญ: ความต่างบางส่วนหายเมื่อแปลงเป็น float32

ใน train/validation ของ Pilot นี้ไม่พบกลุ่มที่ features ตรงกันแบบ float64 แต่มีหลาย label ทว่าเมื่อเป็น float32 พบกลุ่ม `gafgyt_tcp`/`gafgyt_udp` ที่ input เหมือนกันครบ 115 คอลัมน์ ตรวจค่าจริงทั้งกลุ่มแล้ว ไม่ใช่ดู hash อย่างเดียว ไม่ได้แก้ค่าหรือไฟล์ต้นฉบับ การแปลง float32 เป็นขั้นตอนเดิมตามแผนและถูกใช้กับทั้งสองแขนเหมือนกัน

ตัวอย่างตรวจตรงจาก CSV ของ Philips: tcp.csv line 6 เทียบ udp.csv line 9 มีค่าต่างกัน 5 คอลัมน์ในกลุ่ม HH_jit mean แต่หลัง cast เป็น float32 กลายเป็นค่าเดียวกันทั้งหมด เช่น:

| Feature | ต้นฉบับ TCP (float64) | ต้นฉบับ UDP (float64) | ค่าร่วมหลัง float32 |
| --- | ---: | ---: | ---: |
| HH_jit_L5_mean | 1505913530.6284699 | 1505913421.1381981 | 1505913472 |

จึงมีข้อจำกัดของ input representation สำหรับการแยกชื่อสองคลาสนี้: บน Philips ต้องผิดอย่างน้อย 3,110 แถวตาม exact float32 groups ขณะที่ raw argmax ผิดจริง 3,660 แถว; บน Ecobee ต้องผิดอย่างน้อย 1,676 แถว และผิดจริง 1,997 แถว คู่ที่สับสนมากที่สุดคือ TCP ถูกทายเป็น UDP

ตัวเลขนี้ไม่ได้รับรองว่าการเปลี่ยนไปใช้ความละเอียดอื่นจะได้ 100% หรือ generalize ดีขึ้น ยังต้องตรวจความหมายของคอลัมน์และ provenance ด้วย งานถัดไปควรทดสอบการแทนค่าตัวเลขใน protocol ใหม่บน development data โดยคงต้นฉบับไว้ ไม่เปลี่ยน labels/ลบกลุ่มเหล่านี้เพื่อเพิ่มคะแนน และไม่ใช้ test เดิมจูนซ้ำ

[หลักฐานเทียบค่าต้นฉบับกับ float32](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/precision_witness.json)

## การตรวจรับและข้อจำกัด

- Automated tests ผ่าน 37 รายการก่อนรันจริง รวม synthetic end-to-end ของ paired pilot, probability class order, gating, objective และ test guard
- ตรวจ root protocol/source/config/row manifest lock ผ่านหลังจบ ไม่แก้ shared source ที่ผูกกับผล binary เดิม
- โหลดโมเดลใน process ใหม่และตรวจคำตัดสิน detection ซ้ำ 60 จุด ครบสองแขน/สอง validation ชุด/สามงบ/E1–E5
- ตรวจ class probabilities, argmax, candidate class/score/margin, gated labels, confusion matrices และ Macro/weighted-F1 ซ้ำด้วย sklearn
- สองแขนใช้ row identities และ AE errors ตรงกันทุกแถว พร้อมตรวจ shared AE weights/scaler/architecture hashes
- ตรวจ access log ไม่มี test และไม่มี test cache ในรอบนี้ models ถูกตรึงก่อน calibration
- Dataset ต้นทาง 25 ไฟล์ตรง SHA-256 เดิม โมเดล binary Pilot และ artifact seals ของ binary Benchmark ทั้ง 27 งานไม่เปลี่ยน
- ยังไม่ calibrate class rejection/เกณฑ์ยืนยันชื่อ ไม่เปิด type reporting สำหรับเว็บ ไม่ยืนยัน malware family หรือ unknown attack และ deployment_ready=false

เวลาภายใน Pilot รวม 18.95 นาที รายละเอียด inference comparison และขนาด RF อยู่ใน performance_comparison.csv/json เป็นการวัดบน validation references ไม่รวมอ่าน CSV/โหลดโมเดล/สกัด features จาก packets

## ข้อสรุปสำหรับขั้นถัดไป

Pipeline สำหรับ RF 11 คลาสและ paired baseline ทำงานครบและตรวจผ่านแล้ว ผลการจำแนกชนิดต้องอ่านคู่กับ detection/FPR และ confusion รายคลาส ก่อนรันเต็มแนะนำตรวจประเด็น precision และแผนการแทนค่าตัวเลขให้ชัด รวมถึงการถ่ายโอน FPR ข้ามอุปกรณ์ โดยตั้ง protocol ใหม่สำหรับการเปลี่ยนแปลง ไม่ปรับจาก test รอบเก่าแล้วอ้างว่าเป็นผลทดสอบอิสระใหม่
ยังไม่เริ่ม Benchmark 27 งานของส่วนขยาย ไม่เลือก deployment model และไม่เชื่อมเว็บในรอบนี้ คง raw dataset และ AE architecture เดิมไว้สำหรับงานต่อ

## ไฟล์สำคัญ

- [สรุปเข้าใจง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/pilot_multiclass_v1/SUMMARY_SIMPLE_TH.md)
- [ผลตรวจอิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/independent_verification.json), [config/split/run identity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/run_config.json)
- [ผล detection เปรียบเทียบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/detection_comparison.csv), [ผลเลือก RF11 candidates](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/multiclass/model_selection.csv)
- [Model-validation class metrics](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/multiclass/validation_model_classification_metrics.json), [Threshold-validation class metrics](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/multiclass/validation_threshold_classification_metrics.json)
- [Label conflicts](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/fingerprint_label_conflicts.json), [Shared AE identity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/shared_AE_identity.json)
- [Inference/resources](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/performance_comparison.csv), [Pilot summary](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1/pilot_summary.json)
- Artifacts ของทั้งสองแขนแยกใน binary_baseline/artifacts/ และ multiclass/artifacts/; probabilities มี class schema ชัดเจน ไม่มีการเขียนทับโมเดลเดิม
