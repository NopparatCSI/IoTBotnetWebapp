# ลำดับงานที่จะพัฒนา

- [x] ข้อ1 รุ่น14 ตรวจความครอบคลุมแถวฝึกจริงกับข้อมูลส่วนที่เหลือของอุปกรณ์ฝึก ก่อน/หลัง mask: ครบ45ไฟล์/10fitsets ตรวจซ้ำผ่าน มีรายคลาส/ความถี่/5rank blocks/ช่วงfeature/ตัวอย่าง264รายการ ไม่แก้datasetหรือฝึกใหม่ ดู [ผลและขั้นถัดไป](./results/coverage_diagnostics_v14/SUMMARY_SIMPLE_TH.md)

- [x] ข้อ2รุ่น7: single-factor min_samples_leaf=5/20 เทียบunweightedbaseline1 ฝึก40modelsบนfit3/rotationv6 fold04seed44ครบ ไม่ผ่านคุณภาพและFP/FNรวมเพิ่มทั้งสองระดับ ไม่ขยายseeds/เปลี่ยนguards ดู [ผล](./results/rf_leaf_v7/SUMMARY_SIMPLE_TH.md)
- [x] ตรวจscore/จับคู่แถวFPของDanmini→EnnioและEcobee→Ennio รุ่น8ครบ16กรณี/32ชุดคะแนน ไม่fit/inference/แก้dataset/โมเดล/cutoffเดิม ดู [ผล](./results/score_shift_v8/SUMMARY_SIMPLE_TH.md)
- [x] ตรวจfeaturesรุ่น9ครบ115features/16กรณี เทียบFP/TN/commonTCPUDP_FN/fit3benign รวมunique-pattern sensitivityและrawCSV/effect crosschecksผ่าน ไม่fit/inference ดู [ผล](./results/feature_diagnostics_v9/SUMMARY_SIMPLE_TH.md)
- [x] ทดลองgroupmaskMI_dir/Hรุ่น10ครบ20RF/40scorebundles/80routeevaluations ตรวจรับ6000trees/200calblocksผ่าน RF11ดีขึ้นแต่ยังไม่ผ่านคุณภาพครบ ไม่แทนbaselineหรือขยายseeds ดู [ผล](./results/rf_group_mask_v10/SUMMARY_SIMPLE_TH.md)
- [x] รุ่น11ตรวจRF11maskscore/cutoffครบ20mask+20baselineกรณี,source40cutoffs/200blocks/7040classcounts/AUC208/KS40/boundaries240ผ่าน พบ5targetintervalไม่มี+1sourceconflict ไม่เลือกoraclecutoff ดู [ผล](./results/rf11_transfer_v11/SUMMARY_SIMPLE_TH.md)
- [x] รุ่น12ทดลองRF11mask max_features0.30เทียบsqrtครบ10models/20scores/60evaluations ตรวจรับ3000trees/100calblocks/312AUCผ่าน ผลFNเพิ่มมากและpreservationไม่ผ่าน เลือกคงRF11mask/sqrtรุ่น10เป็นcandidateวิจัยหลัก ดู [ผล](./results/rf_max_features_v12/SUMMARY_SIMPLE_TH.md)
- [x] ยืนยันcurrentRF11mask/sqrtเป็นฐานวิจัย ตรวจSHA10model referencesครบ และเตรียมข้อเสนอsample weightingในmasked-inputspace ดู [รุ่นอ้างอิง](./CURRENT_RESEARCH_REFERENCE.json) และ [ข้อเสนอ](./NEXT_STEP_AFTER_V12_TH.md)
- [x] รุ่น13 ทดลองเพิ่มน้ำหนักตามรูปแบบข้อมูลหลัง mask เฉพาะชุดฝึก: ครบ10โมเดล/20ชุดคะแนน ตรวจ100 calibration blocks, 3,000 trees, น้ำหนักจริง30 trees และ312 AUC ผ่าน ผลคุณภาพไม่ผ่าน จึงคง RF11mask/sqrt รุ่น10 ไม่ขยาย folds/seeds หรือเปิด outer test ดู [สรุป](./results/rf_masked_weights_v13/INTERPRETATION_TH.md)
- [x] ขั้น1รุ่น6: โปรแกรมเลือกfit3/cal1/held1หมุนครบ20directions นำร่องfold04/seed44/40unique models (reuse20/new20)/80evaluations โครงสร้างตรวจผ่าน แต่ยังไม่มีeligiblecandidateทั้งBinary/RF11 อ่าน [ผล](./results/rf_rotation_v6/SUMMARY_SIMPLE_TH.md)
- [x] ขั้น2หลังรุ่น6: ทดลองregularizationแบบจำกัดผ่านmin_samples_leaf5/20ครบในรุ่น7 คงbaseline/actualrows/115featuresและguardsเดิม ผลยังไม่ผ่าน จึงไม่ขยายfolds/seeds
- [x] วิเคราะห์fit2/fit3จับคู่60คู่จาก120โมเดลเดิม บนheld/sourcecalibration/common-unmatchedชุดเดียวกัน แยกscoreAUCจากsource/oracleoperatingpoint ตรวจซ้ำผ่าน ไม่fit/inferenceหรือเปลี่ยนข้อมูล/โมเดล/thresholdเดิม อ่าน [ผล](./results/fit_device_comparison_v1/SUMMARY_SIMPLE_TH.md)
- [x] ออกแบบvalidation/calibrationที่รักษาfit3เป็นตัวเทียบ กันevaluationออกและไม่calibrateบนอุปกรณ์ที่โมเดลนั้นเคยfit — รุ่น6นำร่อง1foldเสร็จแล้ว หัวข้อความเสถียรยังไม่ปิด
- [x] รุ่น5: ทดลอง2-device calibrationและเลือกfamilyภายในtrainเสร็จ แยก2fit/2calibration/1evaluation เทียบone/twoบนโมเดลเดียวกัน 3folds/seed44/60RF ไม่มีcandidateผ่านทั้งสองแขน0/3 ตรวจซ้ำผ่าน ดู [ผล](./results/rf_multical_v5/SUMMARY_SIMPLE_TH.md)
- [ ] ปิดหัวข้อความเสถียร: ยังไม่ผ่านรุ่น5 จึงไม่เปิดขยายseeds42/43ตามเงื่อนไข ต้องแยกผลfit2ที่ลดความหลากหลายและออกแบบการปรับวิธีฝึก/คะแนนกลุ่มinputไม่ซ้ำก่อนทดลองต่อ ไม่เปลี่ยนเกณฑ์ให้ผ่านย้อนหลัง ดู [สถานะหัวข้อ1](./TOPIC1_STATUS_TH.md)
- [x] ตรวจการถ่ายโอนจุดตัดจากคะแนน inner รุ่น4 ครบ60กรณี: source budget ผ่าน300/300blocks, พบ benign score shift และ target-benign oracle ทำ unmatched TCP/UDP เสีย Recall มาก ไม่เลือก cutoff ใช้งาน ไม่ fit/inference ใหม่ ไม่แก้ dataset/โมเดล/เกณฑ์เดิม/outer test อ่าน [ผลตรวจ](./results/threshold_transfer_diagnostics_v1/SUMMARY_SIMPLE_TH.md)
- [x] ทดลองข้อ 1 threshold transfer v2 ครบ27งาน: nested calibration-only selection และ gate เดิม 10→18/27 แต่ unmatched Gafgyt TCP/UDP แย่ลง จึงยังไม่แทน baseline ไม่มี fit/refit/dataset/original-cutoff change/outer test ดู [ผลล่าสุด](./results/threshold_transfer_v2/SUMMARY_SIMPLE_TH.md)
- [x] ทดลองขั้นปรับวิธีฝึก/เลือกRF v3 บน9งาน/18โมเดล โดยตรึงnovel/typeguardsก่อนfit รักษาtrainrows/features/parametersเดิมและC4recipe ผ่านintegrity; binaryดีขึ้นบางด้านแต่RF11validation-selectedแย่ลง จึงยังไม่แทนbaseline ดู [ผล](./results/rf_pattern_v3/SUMMARY_SIMPLE_TH.md)
- [x] ทดลองเลือก baseline/weighted ข้ามอุปกรณ์ภายใน train รุ่น 4 นำร่อง 3 folds/seed44/60 RF ทั้งสองแขนกลับ baseline ทุกงาน RF11 FN ลดแต่ Binary FN เพิ่ม ผ่านเกณฑ์หลักทั้งคู่ 2/3 เท่าเดิม ไม่ใช่การค้นค่าตั้ง RF ใหม่ทั้งหมด อ่าน [ผล](./results/rf_inner_device_v4/SUMMARY_SIMPLE_TH.md)
- [ ] ตรวจ/แก้ binary novel TCP และการถ่ายโอน FPR/จุดตัดข้ามอุปกรณ์ที่ยังไม่ผ่าน โดยกำหนดวิธีรุ่นถัดไปก่อนทดลอง และตรวจ tradeoff แยก Binary/RF11 ก่อนพิจารณาขยาย 27 งาน
- [x] วัดเพิ่มเติม 4–6: ROC/PR/AP ครบ 27 งาน, full actual-training inference ใน 5 กรณีปัญหา และ grouped uncertainty พร้อม paired differences ไม่มี fit/refit/dataset/cutoff change/outer test ดู [ผล](./results/multidevice_measurements_4_6_v1/SUMMARY_SIMPLE_TH.md)
- [x] วัดเพิ่มเติม 1–3 ครบ 27 development jobs: AE ที่ RF cutoff คงเดิม, sensitivity รอบ cutoff และ overlap subgroup metrics สอง precision พร้อมตรวจเทียบผลเดิม ไม่มีการฝึกหรือเปิด outer test เพิ่ม ดู [ผล](./results/multidevice_measurements_v1/SUMMARY_SIMPLE_TH.md)

ล่าสุด: **ข้อ 1–2 เสร็จครบ 27/27 development jobs** และวิเคราะห์ FP/FN/คะแนน/AE/ตัวอย่างผิดแล้ว ไม่ประเมิน outer test ไม่ปรับโมเดล/เกณฑ์หลังเห็นผล อ่าน [สรุป](./results/multidevice_development_analysis_v1/SUMMARY_SIMPLE_TH.md)

ประวัติขั้นเตรียมก่อนเริ่มรัน: runner 27 งาน + พื้นที่พร้อม ผ่าน tests ใหม่ 20 และ regression 37; สถานะขณะเตรียมเป็น 0/27 อ่าน [ความพร้อมและคู่มือ](./results/multidevice_batch_checks_v1/BATCH_READINESS_REPORT_TH.md)

ผลก่อนหน้า 24 ตุลาคม: Pilot 5/1/2/1 จริงหนึ่งงานเสร็จ ตรวจซ้ำ 1,560 จุดและ 2,220 constraints ผ่าน C4 ผ่าน gate ทั้ง binary/RF11 แต่ Philips model-validation ยังมี FPR 3.94%/1.10% ตามลำดับ ไม่เปิด test/รันเต็ม อ่าน [สรุป Pilot](./results/pilot_multidevice_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/pilot_multidevice_v1/MULTIDEVICE_PILOT_REPORT_TH.md)

## พัฒนา runner หลายอุปกรณ์ — ขั้น 1–2 เสร็จแล้ว

- [x] แยก source/config/tests รุ่นใหม่จากโปรแกรมและ protocol ที่ล็อกเดิม
- [x] สร้าง/ตรวจ row manifests 9 folds × 3 seeds โดยไม่อ่าน features จริงเพื่อ sampling; RF สองแขนใช้ rf_train ชุดเดียวกัน AE สมดุลห้ารุ่น
- [x] รองรับ fit/select 8 RF + 2 AE candidates, freeze weights/scaler ก่อน primary และตรึง C1 ทั้งสองแขนก่อน secondary
- [x] รองรับ C1–C4/E1–E5 พร้อม integer FP/direct OR/AND constraints และ equal-device joint objective
- [x] กัน held/gap ออกจาก axes/objective และตรวจขั้นต่ำ support; รายงานทุก held block และ gated/argmax แยกจาก detection
- [x] Tests ใหม่ 24 + regression เดิม 37 ผ่าน; synthetic recount 1,560 detection points และ 2,220 group constraints พร้อม roundtrip และ test/role guards
- [x] ตรวจ source/runtime/row lock 130 ไฟล์ dataset 25/25 และโมเดลเดิมไม่เปลี่ยน พร้อมรายงานภาษาไทยสองฉบับ
- [x] รัน Pilot จริง fold_01/seed_42 บน train/validation และตรวจ gate ก่อนขยายเต็ม (ผ่าน engineering gate; ยังมีข้อจำกัด Philips/provenance)
- [x] เตรียม runner คิวเต็มและพื้นที่/นโยบายแคช ก่อนประเมินหลาย folds/seeds; serial/resume/archive/restore ผ่าน synthetic และ D ว่างประมาณ 17.24 GB
- [x] รันคิวจริง 27 งานแบบ development-only และวิเคราะห์รายอุปกรณ์/คลาสพร้อม FP/FN, AE และตัวอย่างแถวผิด โดยคงเกณฑ์หลักล่วงหน้า
- [ ] ทดลองปรับวิธีเลือกโมเดล/เกณฑ์ในรุ่นใหม่จากข้อค้นพบ และเตรียมการประเมินสุดท้ายแยก โดยยังไม่ประเมิน outer test ในรอบนี้

สถานะ 24 ตุลาคม 2026: Benchmark binary คิวหลักเสร็จครบ 27/27 งาน และ Pilot RF 11 คลาสเทียบ binary บน train/validation เสร็จแล้ว dataset ต้นฉบับไม่เปลี่ยน ยังไม่รันส่วนขยายครบ 27 งาน ไม่เลือก deployment model และไม่เชื่อมเว็บ ดู [สรุป Pilot เข้าใจง่าย](./results/pilot_multiclass_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานละเอียด](./results/pilot_multiclass_v1/MULTICLASS_PILOT_REPORT_TH.md)

## ตรวจขั้น 1–2 หลัง Pilot — เสร็จแล้ว

- [x] ตรวจ HH_jit จาก primary sources โดยแยก feature definition ออกจาก provenance/initialization ที่ยังยืนยันไม่ได้
- [x] ตรวจ raw float64, CSV SHA-256 และ row identities จาก train/validation 78 ไฟล์ ตรง Pilot input 2,151,721 แถว
- [x] ล็อก sensitivity ใหม่ก่อนรัน ฝึก RF11 แบบ scale64-before-cast และ mask HH_jit ด้วย train rows/hyperparameters เดิม ไม่แก้ AE
- [x] รายงานคะแนนชื่อ/detection/confusions และ conditional input-equality ceilings โดยไม่เลือกวิธีที่ทดลองไปแทน reference
- [x] ตรวจ cutoff grid/ties, transfer สองทิศทาง, benign feature shifts และ FP ตามลำดับแถว
- [x] ตรวจ 5 held-row blocks ด้วย pooled/max-device benign calibration; ทวนงบ/การกัน block 180 records
- [x] Tests เพิ่ม 8 รายการและทวน detection อิสระ 264 จุด ตรวจ dataset/โมเดลเดิมไม่เปลี่ยน ไม่มี test inference เพิ่ม
- [x] จัดทำ [รายงานละเอียด](./results/development_precision_threshold_v1/DEVELOPMENT_REPORT_TH.md) และ [สรุปเข้าใจง่าย](./results/development_precision_threshold_v1/SUMMARY_SIMPLE_TH.md)
- [x] สืบ provenance ต่อถึงเอกสาร UCI ตรงทุกไบต์และโค้ดผู้เขียนสี่รุ่น พร้อมแยกสิ่งที่ยืนยันได้/ยัง unresolved
- [x] เตรียม protocol/config/split coverage หลายอุปกรณ์และคิวที่ปิดการรัน พร้อม tests คะแนนจำลอง 14 รายการและ metadata checks
- [ ] ยืนยัน exact extractor/recording lineage เพิ่มเมื่อมีหลักฐานต้นทาง (ยังไม่พบในชุดที่ได้รับ)
- [x] พัฒนา runner ใหม่รองรับ 5 train/2 threshold devices และ C1–C4/E1–E5 พร้อม row manifest ใหม่และ synthetic end-to-end ก่อน Pilot หนึ่งงาน (รายละเอียดหัวข้อ runner ด้านบน)
- [x] ตรวจ gate ของ Pilot หลายอุปกรณ์ก่อนตัดสินใจขยายคิวเต็ม พร้อมรายงาน FP/FN/Philips และ AE/OR tradeoff

## Pilot RF 11 คลาส — เสร็จตามขอบเขตที่ผู้ใช้อนุญาต

- [x] แยก config/protocol/output และล็อก source/input ก่อนรัน โดยคงไฟล์ที่ล็อกของ binary benchmark เดิม
- [x] ทดสอบรวม 37 tests รวมการเรียง probabilities ตาม class IDs และ paired pipeline บนข้อมูลจำลอง
- [x] ฝึก RF binary/RF 11 คลาสบน 217,168 training rows เดียวกัน; ฝึก AE ใหม่ด้วยรูปแบบเดิมและใช้ AE เดียวกันทั้งสองแบบ
- [x] เลือกโมเดล/เกณฑ์ด้วย validation เท่านั้น ไม่มี test inference เพิ่มใน Pilot นี้; เปิดเผยว่าเคยเห็น binary test benchmark ก่อนหน้า
- [x] ตรวจอิสระครบ 60 จุดตรวจจับ และทวน metrics/confusion/behavior groups ทั้งแบบเลือกคะแนนสูงสุดและเลือกชื่อหลังแจ้งเตือน
- [x] ตรวจ fingerprint ข้าม label ทั้งก่อน/หลังแปลง float32 พร้อมตัวอย่าง CSV ที่ยืนยันการสูญเสียความละเอียด โดยไม่ลบแถวหรือเปลี่ยน labels
- [x] ตรวจ source/config lock, dataset 25/25 ไฟล์ และ artifacts ของ binary Pilot/27 benchmark jobs เดิมไม่เปลี่ยน
- [x] จัดทำรายงานภาษาไทยฉบับละเอียดพร้อมกราฟและฉบับเข้าใจง่าย
- [x] ตรวจความละเอียดตัวเลขและความเสถียรของเกณฑ์ข้ามอุปกรณ์ภายใต้ protocol พัฒนารอบใหม่ก่อนพิจารณารันเต็ม (ผล/ข้อจำกัดอยู่ในหัวข้อขั้น 1–2 ด้านบน)
- [ ] ส่วนขยายหลายอุปกรณ์/หลาย seeds ครบ 27 งาน และเกณฑ์ยอมรับ/ปฏิเสธการแสดงชื่อโจมตี
- [ ] ประเมินความพร้อม deployment และเชื่อมเว็บตามแผนภายหลัง

**ประวัติขอบเขต Pilot:** การพบค่าซ้ำยังไม่ยืนยัน shared recording/leakage ผู้ใช้อนุญาต exploratory pilot ตาม PILOT_OVERLAP_ADDENDUM_TH.md โดยใช้ train/validation และห้าม test ในรอบนั้น manifest วินิจฉัยเดิมคงไว้เป็นประวัติและไม่ยืนยัน recording independence

เพิ่มเติม 23 ตุลาคม: ผู้ใช้อนุญาตข้อ 1–2 (ล็อกแผน/พัฒนาโปรแกรม/ทดสอบด้วยข้อมูลจำลอง) ยังไม่สั่งรัน Benchmark จริง การเตรียมนี้ไม่แก้ dataset หรือ architecture เดิม

เพิ่มเติมหลังเตรียม: ผู้ใช้สั่ง “ทำขั้นตอนถัดไปได้เลย” จึงรัน Benchmark จริงตาม protocol เดิมครบแล้ว บันทึกคำอนุญาตใน results/benchmark_binary_v1/execution_authorization.json คิวสำรอง multiclass ยังไม่ถูกรัน

## M1 — ตรวจและล็อกข้อมูล

- [x] พัฒนา `src/data_inventory.py` อ่าน CSV แบบ chunks; row counts, finite checks, schema, checksum และ duplicate/provenance report
- [x] สร้าง `feature_schema.json` ระบุ 115 ชื่อ/ลำดับ/dtype และตัวแปลงค่า
- [x] สร้าง `data_manifest.csv` พร้อม counts แยก label/device/type; exclude demonstrate_structure.csv
- [x] สร้าง row manifest สำหรับ benign-fit/stop/gap และ sampling ของ RF/AE ตาม split_plan.csv (diagnostic เท่านั้นระหว่างตรวจ provenance)
- [x] ตรวจอัตโนมัติว่า train, validation_model, validation_threshold, test ไม่มี device overlap ในแต่ละ fold (ชื่ออุปกรณ์ไม่ทับกัน แต่พบเนื้อหาข้อมูลทับกัน)

ผ่านเมื่อ trace จาก prediction กลับถึงไฟล์และเลขแถวได้ และรายงาน invalid/missing coverage ชัดเจน

## M2 — Preprocessing และโมเดล

- [x] พัฒนา `src/preprocessing.py`, `src/train_rf.py`, `src/train_ae.py` (ผ่าน synthetic smoke; ยังไม่ใช่ candidate selection บนข้อมูลจริง)
- [x] RF ฝึกทั้งสอง label; AE/scaler fit เฉพาะ benign-fit และใช้ benign-stop หยุดฝึก (Pilot)
- [x] ตรวจว่าเปลี่ยนข้อมูล test แล้ว scaler/model/threshold ที่ fit ได้ไม่เปลี่ยน (ข้อมูลจำลอง 9 อุปกรณ์; ไม่แก้ dataset จริง)
- [x] ตรวจ signed-log รองรับค่าลบ/ศูนย์, zero variance และ validation ไม่มีการ refit; test ถูก guard ไม่ให้อ่าน (Pilot)
- [x] เก็บ seed, package versions, source snapshot/config, architecture, best epoch, history, training counts และ preprocessing hash (Pilot)
- [x] เลือก candidate บน validation_model โดยไม่อ่าน test แล้วบันทึกเหตุผลการเลือก (Pilot)

ผ่านเมื่อโมเดลทั้งสองให้ finite scores กับ schema ที่ถูกต้อง และ artifact โหลดกลับแล้วให้คะแนนตรงกันภายใน tolerance ที่ระบุ

## M3 — Threshold และ alert policy

- [x] พัฒนา `src/calibrate_thresholds.py` และ `src/decision_policy.py`
- [x] เลือก RF, AE, OR และ AND baseline ที่งบ FPR เดียวกันจาก validation_threshold (Pilot: 0.1%, 0.5%, 1%)
- [x] บันทึกคู่ threshold, comparator >=, objective, tie-break, FPR budget และ calibration support ใน artifacts/addendum ที่ล็อกไว้
- [x] ตรวจ truth table ทั้ง 4 กลุ่ม, คะแนนตรง threshold, threshold ขอบ และ invalid input (unit tests และ Pilot)
- [x] ตรวจ OR FPR จากผลรวมจริง ไม่บวกหรือเฉลี่ย FPR ของแต่ละโมเดลแทน (ตรวจซ้ำจาก predictions ครบ 15 จุด)
- [x] ประเมินหลักฐานระดับสูงบน calibration สำหรับ policy ทดลองเท่านั้น ยังไม่รับรอง production severity

ผ่านเมื่อ `thresholds.json` และ `policy.json` มี version และสร้างคำตัดสินซ้ำได้

## M4 — Benchmark ที่กันอุปกรณ์

- [x] พัฒนา `run_experiment.py` และตัวรายงาน; ล็อก protocol ก่อนอ่านผล test (prepare/verify และ synthetic end-to-end)
- [x] เตรียมคิวหลัก 27 งานและคิวสำรอง binary บน multiclass split อีก 27 งาน; ตรวจ roles/row identities/coverage จาก metadata
- [x] เพิ่ม pre-test artifact seal, ตรวจ source/runtime hashes และ resume ที่ตรวจ completion ก่อนข้ามงาน
- [x] ตรวจการส่งออก E1–E5 ทุกงบ, overlap สอง precision, subgroup N/A และสรุป seed/device ด้วยข้อมูลจำลอง
- [x] รัน 9 folds × 3 seeds โดย reset โมเดลทุกครั้ง ไม่เลือก seed ที่ดีที่สุด (27/27 งาน)
- [x] ประเมิน E1–E5 บนแถว test เดียวกันและแยกรายอุปกรณ์/ชนิดโจมตี (ตรวจ counts/row identities ซ้ำครบ)
- [x] รายงาน AND ของนโยบายเว็บแยกจาก AND baseline ที่เลือก threshold เอง (E4/E5; E5 กลายเป็น RF ทั้ง 81 จุด)
- [x] บันทึก rescue attack, extra benign FP, coverage และ worst-device metrics
- [x] วัดเวลา pipeline รวมและทรัพยากรบนเครื่องจริง (ยังไม่รวม packet feature extraction ที่ไม่ได้พัฒนา)

ไฟล์ผลที่ต้องได้ต่อ `results/<run_id>/<fold>/<seed>/`:

| ไฟล์ | เนื้อหา |
| --- | --- |
| run_config.json / environment.json | config ที่ใช้จริง, versions, hardware, seeds |
| split_manifest.json | train/validation/test และ sample identities |
| model_selection.csv | candidate และผล validation_model |
| threshold_search.csv / thresholds.json | search และจุดทำงานที่เลือก |
| metrics.json / confusion_matrices.csv | ตัวชี้วัดและยอด TP/FP/TN/FN |
| per_attack_metrics.csv / alert_groups.csv | ผลแยกชนิดและ 4 กลุ่มแจ้งเตือน |
| predictions.parquet | metadata, label, คะแนน, คำตัดสิน; แบ่งส่วนไฟล์ได้ |
| performance.json | เวลาทั้ง pipeline, throughput, RAM, model size |
| artifacts/ | RF, AE weights, architecture, scaler, schema และ policy |

ผลรวมทุก fold อยู่ใน `results/<run_id>/summary/` พร้อม metrics_by_device.csv, macro_micro_metrics.csv, seed_variation.csv และ report.md

ผ่านเมื่อมีผลครบและสามารถสรุปได้ทั้งกรณี Plan E ดีกว่า/แย่กว่า baseline โดยไม่ปรับจาก test

## M5 — เชื่อมเว็บหลังมี artifact ที่ประเมินแล้ว

- [ ] พัฒนา `src/predict.py` ให้รับ 115 features และคืนคะแนน/threshold/reason/version
- [ ] ทำ contract test ระหว่าง backend กับหน้าเว็บ ครบ 4 กลุ่มและสถานะประเมินไม่ได้
- [ ] แสดง RF score กับ AE error คนละหน่วยและไม่เรียกเป็นโอกาสยืนยัน Botnet
- [ ] ตรวจ inference offline และ endpoint ให้ผลตรงกัน
- [ ] หากรับ raw packets ให้พัฒนาและตรวจ feature extractor พร้อม state/warm-up แยกจาก model inference
- [ ] ประเมิน alert aggregation ด้วย replay ที่มี timestamp ก่อนใช้ตัวชี้วัดเหตุการณ์/เวลา

## ขอบเขตการนำงานเดิมกลับมาใช้

ตรวจ utility ใน `../PlanE/run_plan_e.py` เพื่อพิจารณานำส่วนอ่านไฟล์/โมเดล/รายงานมาใช้ได้ภายหลัง แต่ต้องตรวจ code จริงก่อนนำมาใช้ และแทนที่การ split ตามแถวของรุ่นเดิมด้วย split ระดับอุปกรณ์ ห้ามย้ายผลเดิมหรือโมเดลรายอุปกรณ์มาเป็นผลของแผนนี้

คำสั่ง Pilot จริง: `run_pilot.py --config configs/pilot_binary_v1.json` (output เดิมมีอยู่แล้ว โปรแกรมไม่เขียนทับ หากรันใหม่ต้องใช้ config/output เวอร์ชันใหม่) ตรวจ artifacts เดิมได้ด้วย `verify_pilot_artifacts.py --run results/pilot_binary_v1` M4–M5 และการยืนยัน recording independence ยังไม่เสร็จ
