> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/PILOT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผล Pilot RF binary + pooled AE

**Pilot เสร็จแล้ว — fold_01, seed=42 ตาม ML1-PlanE-overlap-pilot-v2 ไม่มีการเปิดผล test และไม่มีการแก้ไขข้อมูลต้นฉบับ**

ผลบน validation_threshold ที่งบ FPR 1%: OR ให้คำตัดสินตรงกับ RF เดี่ยวทุกแถว AE ไม่เพิ่มการตรวจพบและไม่เพิ่ม FP ในจุดทำงานนี้ ผลดังกล่าวเป็น development/calibration result ไม่ใช่ประสิทธิภาพบนข้อมูลทดสอบอิสระ

## โมเดลและข้อมูลที่ใช้

- RF: 300 trees, max_depth=20, min_samples_leaf=1, max_features=sqrt, balanced_subsample; fit 2 threads, inference 1 thread
- AE: 115→64→16→64→115, ReLU/linear, Adam lr=.001, batch=512, ฝึกสูงสุด 100 epochs / patience=10 และโหลด best weights กลับ
- scaler ใช้ signed-log + StandardScaler ที่ fit จาก benign-fit 6 อุปกรณ์สมดุล ไม่ clip และไม่ refit รวม validation
- AE แบบ 16 เลือกจาก macro attack recall บน validation_model ที่สูงกว่าแบบ 32 ไม่ได้เลือกจาก reconstruction loss ที่ต่ำที่สุด

| บทบาท | อุปกรณ์/ขอบเขต | แถว |
| --- | --- | ---: |
| RF train | train 6 อุปกรณ์ ตาม row manifest | 227,168 |
| AE benign-fit | train 6 อุปกรณ์ รุ่นละ 14,622 แถว | 87,732 |
| AE benign-stop | train 6 อุปกรณ์ รุ่นละ 3,906 แถว | 23,436 |
| validation_model | Ennio; benign 39,100 / attack 316,400 | 355,500 |
| validation_threshold | Ecobee; benign 13,113 / attack 822,763 | 835,876 |
| test | Danmini | ไม่อ่าน features / ไม่ประเมิน |

จำนวนต่อโมเดลอาจมี row identities ทับกัน จึงไม่บวกเป็นจำนวนตัวอย่างอิสระทั้งหมด การเว้น AE gap 1,000 แถวต่ออุปกรณ์คงตามแผน RF ยังใช้แถว train ในช่วงนั้นได้ตาม manifest ของตน

validation_model ไม่มี Mirai ทั้ง 5 ชนิด จึงเลือกโมเดลจาก 5 ชนิด Gafgyt ที่มีข้อมูลเท่านั้น ส่วน validation_threshold มีครบ 11 คลาส ข้อจำกัดนี้ยังไม่ถูกแก้โดยใช้ test

## การเลือก candidate

cutoff ในตารางนี้เป็น provisional cutoff บน Ennio สำหรับเลือก candidate เท่านั้น ถูกแทนด้วย calibration cutoff ใหม่บน Ecobee

| Candidate | Macro attack recall | FPR | ขนาด (RF nodes / AE parameters) | เวลา fit วินาที |
| --- | ---: | ---: | ---: | ---: |
| rf_depth_20_leaf_1 | 99.997677% | 0.971867% | 37,370 | 160.8 |
| rf_depth_20_leaf_5 | 99.996330% | 0.757033% | 29,320 | 153.7 |
| rf_depth_None_leaf_1 | 99.997677% | 0.971867% | 37,410 | 156.0 |
| rf_depth_None_leaf_5 | 99.996330% | 0.757033% | 29,320 | 151.9 |
| ae_115_64_32_64_115 | 40.154185% | 1.000000% | 19,091 | 118.9 |
| ae_115_64_16_64_115 | 52.178431% | 1.000000% | 17,027 | 148.4 |

## ผลบนชุดเลือกเกณฑ์ Ecobee

FPR คิดจาก benign 13,113 แถว Recall ในตารางคือค่าเฉลี่ยเท่ากันของชนิดโจมตี 10 ชนิดที่มีข้อมูล ตัวเลขที่สูงไม่ใช่หลักฐานการใช้งานจริง เพราะชุดนี้ถูกใช้เลือก threshold และมี feature overlap

| วิธี (งบ FPR 1%) | TP | FN | FP | Macro attack recall | FPR |
| --- | ---: | ---: | ---: | ---: | ---: |
| RF เดี่ยว | 822,762 | 1 | 57 | 99.999905% | 0.434683% |
| AE เดี่ยว | 600,981 | 221,782 | 119 | 72.434985% | 0.907496% |
| OR เลือก threshold คู่ | 822,762 | 1 | 57 | 99.999905% | 0.434683% |
| AND จากคู่ OR | 545,858 | 276,905 | 1 | 59.653512% | 0.007626% |
| AND tune แยก | 822,762 | 1 | 57 | 99.999905% | 0.434683% |

thresholds หลัก: RF เดี่ยว=.03, AE เดี่ยว=.35338043117523193, คู่ OR=(RF .03, AE .6359512805938721) ใช้ >= ทุกขั้น
AE rescue ที่คู่ OR = 0 แถวโจมตี และ extra FP ใน AE_ONLY = 0 แถว ทั้ง 3 งบที่กำหนดไว้ OR ไม่เพิ่มการตรวจพบบนชุดเลือกเกณฑ์นี้ ส่วน AND ที่ tune แยกเลือก AE cutoff=0 ซึ่งทำให้ AE เตือนทุกแถวและคำตัดสินเท่ากับ RF เดี่ยว จึงไม่ควรตีความ E5 เป็นประโยชน์จากการรวมโมเดล

RF และ OR พลาด gafgyt_udp 1 แถว: Ecobee/gafgyt_attacks/udp.csv, row_index=39130 หรือ CSV line=39132, RF score=.013333333333333308 และ AE error=.06470179557800293 ใช้ threshold ตามแผนเดิมหลังเลือกแล้ว ไม่มีการแก้ค่าเพื่อให้ตรวจพบแถวนี้ย้อนหลัง

| งบ FPR บนชุดเลือกเกณฑ์ | RF macro recall | OR macro recall | RF / OR FPR จริง |
| ---: | ---: | ---: | ---: |
| 0.100000% | 99.997852% | 99.997852% | 0.091512% |
| 0.500000% | 99.999905% | 99.999905% | 0.434683% |
| 1.000000% | 99.999905% | 99.999905% | 0.434683% |

**การใช้ threshold ข้ามอุปกรณ์:** เมื่อใช้ cutoff ที่เลือกจาก Ecobee เดียวกันกับ Ennio ค่า RF/OR FPR เป็น 1.368286% (535 / 39,100 benign) ซึ่งสูงกว่างบ 1% แม้ FPR บน Ecobee เป็น .434683% แสดงว่างบ validation ไม่ใช่การรับรอง FPR ของอุปกรณ์อื่น ผล Ennio นี้เป็นข้อมูลพัฒนาเช่นกัน ไม่ใช่ test

## Overlap กับข้อมูลที่ใช้จริง

ค่าตัวเลขตรงกันไม่พิสูจน์ shared recording/leakage และการไม่ตรงแบบ exact equality ก็ยังไม่พิสูจน์ความเป็นอิสระของ recording
float64 เทียบค่าต้นฉบับ ส่วน float32 เทียบ input ก่อน AE signed-log/scaler ความละเอียดที่ลดลงทำให้ค่าที่เดิมต่างเล็กน้อยกลายเป็นค่าเดียวกันได้ จึงรายงานแยกสองระดับ ไม่เปลี่ยนการสุ่มหรือการเลือกโมเดลตามผลนี้

| ชุด | เทียบกับ | Precision | แถวตรง / ทั้งหมด | สัดส่วน |
| --- | --- | --- | ---: | ---: |
| validation_model | ae_fit | float32_before_AE_transform | 1 / 355,500 | 0.000281% |
| validation_model | rf_train | float32_before_AE_transform | 235,073 / 355,500 | 66.124613% |
| validation_model | ae_fit | float64 | 0 / 355,500 | 0.000000% |
| validation_model | rf_train | float64 | 54,840 / 355,500 | 15.426160% |
| validation_threshold | ae_fit | float32_before_AE_transform | 0 / 835,876 | 0.000000% |
| validation_threshold | all_prior_development_exposure | float32_before_AE_transform | 327,094 / 835,876 | 39.131881% |
| validation_threshold | rf_train | float32_before_AE_transform | 248,327 / 835,876 | 29.708593% |
| validation_threshold | ae_fit | float64 | 0 / 835,876 | 0.000000% |
| validation_threshold | all_prior_development_exposure | float64 | 322,795 / 835,876 | 38.617570% |
| validation_threshold | rf_train | float64 | 73,246 / 835,876 | 8.762783% |

AE benign-stop ไม่มีค่าตรงกับ validation ทั้งสองในสอง precision ที่ตรวจ ค่า union ของ RF train + AE fit/stop แสดงแยกครบใน overlap_summary.csv ส่วน validation_threshold ยังเทียบกับ validation_model ที่ถูกใช้เลือกโมเดลแล้วไว้ด้วย

ใช้ weights และ thresholds เดิมกับกลุ่มต่อไปนี้ ไม่ calibrate ใหม่เฉพาะกลุ่ม

| Ecobee เทียบ RF train แบบ float32 | แถว | TP | FN | FP | FPR |
| --- | ---: | ---: | ---: | ---: | ---: |
| matching | 248,327 | 248,327 | 0 | 0 | N/A (ไม่มี benign) |
| nonmatching | 587,549 | 574,435 | 1 | 57 | 0.434683% |

ส่วน matching ของ Ecobee ในตารางนี้มีเฉพาะ attack จึงให้ FPR เป็น N/A ไม่แทนด้วย 0 รายคลาสและ reference scopes อื่นดู validation_subgroup_metrics.csv และ per_attack_validation_alert_rates.csv

## Alert policy และ Precision

BOTH_ALERT ผ่านเกณฑ์ทดลองที่เสนอไว้บนชุดเลือกเกณฑ์ (FP=1, support=545,859) แต่ flag high_severity_validated ใน policy หมายถึงหลักฐานในชุด calibration นี้เท่านั้น deployment_ready=false ยังไม่ใช่การอนุมัติ severity สูงในงานจริง
Precision ขึ้นกับสัดส่วน attack ของ benchmark ตัวอย่างต่อไปนี้คำนวณสมมติจาก TPR/FPR บน calibration โดยสมมติว่าคงเดิมเมื่อ prevalence เปลี่ยน ไม่ใช่ผลวัดภาคสนามหรือผล test

| Prevalence โจมตีสมมติ | Precision RF สมมติ | Precision BOTH_ALERT สมมติ |
| ---: | ---: | ---: |
| 0.100000% | 18.717864% | 89.699708% |
| 1.000000% | 69.913602% | 98.874841% |
| 10.000000% | 96.235134% | 99.896656% |

## การตรวจซ้ำและทรัพยากร

- Automated tests ผ่าน 19 รายการ รวม threshold ties, >=, always/never boundaries, OR FPR จากผลร่วมจริง, ค่า precision ที่ทำให้แถวต่างกันกลายเป็นเหมือนกัน และ guard ห้าม test features
- โหลด artifacts ใน process ใหม่แล้วผ่าน RF score แบบ exact / AE rtol=1e-6, atol=1e-7 บน 1,000 แถว validation ที่เก็บ reference ไว้
- ตรวจ hash ของ artifacts และ source snapshot ตรวจยอด TP/FP/TN/FN กับคะแนนที่บันทึกครบ E1–E5 × 3 budgets และตรวจ overlap ซ้ำด้วยวิธี sorted search อิสระแล้วตรงกัน
- data_access_log มีเฉพาะ 61 CSV train, 6 CSV validation_model และ 11 CSV validation_threshold ไม่มี Danmini test features
- เวลารวม cache/fit/selection/calibration/diagnostics/inference measurements: 1252.0 วินาที (20.87 นาที)
- peak working set ของ process: 1.251 GiB; artifacts รวม 1,132,410 bytes

| Batch | p50 inference (ms) | p95 inference (ms) | throughput (rows/s) |
| ---: | ---: | ---: | ---: |
| 1 | 45.48 | 65.23 | 21.91 |
| 1,000 | 55.78 | 78.41 | 17,341.81 |

เวลา inference รวม RF + signed-log/scaler + AE แต่ไม่รวมอ่าน CSV หรือ feature extraction จาก packets ไม่ใช่ SLA ของเว็บ/เครือข่ายจริง เครื่อง/versions/threads อยู่ใน environment.json และ performance.json

## ไฟล์สำคัญ

- [RF model](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifacts/rf_binary.joblib), [AE weights](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifacts/ae_weights.pt), [AE architecture](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifacts/ae_architecture.json), [preprocessing](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifacts/ae_preprocessing.joblib)
- [Thresholds](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifacts/thresholds.json), [schema](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifacts/feature_schema.json), [policy ทดลอง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifacts/policy.json), [artifact hashes](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/artifact_manifest.json)
- [การเลือกโมเดล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/model_selection.csv), [threshold search](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/threshold_search.csv), [ตารางเปรียบเทียบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/policy_comparison.csv)
- [Overlap รายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/actual_sample_overlap.csv), [สรุป overlap](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/overlap_summary.csv), [ผลแยกกลุ่ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/validation_subgroup_metrics.csv)
- [ผลรายชนิดจริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/per_attack_validation_alert_rates.csv), [confusion matrices](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/confusion_matrices.csv), [แถวที่ RF/OR ผิด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/rf_or_validation_errors.csv)
- [ยืนยัน artifacts แยก process](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/independent_artifact_verification.json), [access log](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/data_access_log.json), [source inventory](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1/source_inventory.csv)

ไฟล์ predictions .npz เก็บ file_id และ row_index เชื่อมกับ source_inventory.csv เพื่อ trace กลับถึงไฟล์และ CSV line=row_index+2 ไม่มีการอ้างว่า RF binary ทำนายชนิดโจมตี 11 คลาส รายชนิดในรายงานนี้เป็นการแบ่งตาม ground truth ของ dataset

## ขอบเขตที่ยังไม่เสร็จ

ยังไม่เปิดผล test, ไม่รัน 9 folds × 3 seeds, ไม่ฝึก RF 11 คลาสหรือเชื่อมเว็บ และยังไม่ยืนยันประสิทธิภาพบน recording อิสระ ผล Pilot นี้จึงใช้ตรวจ pipeline และกำหนดงานต่อ ไม่ใช้สรุป production readiness หรือเลือกเปลี่ยนแผนจากผล test
