# แผน Benchmark ที่ล็อกก่อนเปิดผลทดสอบ

เวอร์ชัน ML1-PlanE-benchmark-v1 — 23 ตุลาคม 2026 (Asia/Bangkok)

## ขอบเขตรอบนี้

ผู้ใช้อนุญาตให้ทำข้อ 1–2: ล็อกแผนและพัฒนา/ตรวจโปรแกรมเท่านั้น ยังไม่รัน Benchmark หรืออ่าน dataset features เพื่อประเมิน test ในรอบนี้ คำสั่ง prepare/verify อ่าน audit, manifest และ row identities ที่มีอยู่ ไม่โหลด features ของ dataset ไม่เปลี่ยนข้อมูลต้นฉบับ ไม่ลบแถวซ้ำ ไม่ฝึกโมเดลจริงใหม่ และไม่เปลี่ยนสถาปัตยกรรมจาก experiment_plan.json

คำสั่ง run ต้องมี --execute อย่างชัดเจนและใช้หลังผู้ใช้สั่งเริ่มขั้น Benchmark เท่านั้น การมีโปรแกรมพร้อมรันไม่ถือว่าได้ประเมิน test แล้ว

## การทดลองหลัก

- Binary RF + pooled AE ตาม PLAN_TH.md; หมุน test ครบ 9 อุปกรณ์ × seeds 42,43,44 = 27 งาน ฝึกใหม่ทุกงาน ไม่เลือก seed ที่ดีที่สุด ไม่ใช้โมเดลที่ชนะ Pilot เป็นโมเดลตายตัวของทุก fold
- คง split_plan.csv เดิม: train 6, validation_model 1, validation_threshold 1, test 1 อุปกรณ์ ล็อก row_manifest ของแต่ละ fold/seed จาก splits_v2 พร้อม SHA-256
- คง caps และการสุ่มเดิม: RF benign ไม่เกิน 20,000/อุปกรณ์, attack 2,000/ไฟล์ โดยปรับให้สมดุลตาม manifest; AE fit ไม่เกิน 20,000 และ stop ไม่เกิน 5,000/อุปกรณ์ มี gap 1,000 แถวและจำนวนเท่ากันระหว่างอุปกรณ์ validation/test ใช้ทุก valid row ไม่สุ่มลด ไม่ทำให้สัดส่วนคลาสเท่ากัน
- รายงานว่าเป็น sampled-training/full-evaluation ไม่เรียก full-data training
- คง RF 4 candidates และ AE 2 architectures ใน experiment_plan.json; RF raw float32, AE signed-log + StandardScaler fit เฉพาะ train benign-fit; AE early stop เฉพาะ benign-stop และเฉลี่ย loss เท่ากันรายอุปกรณ์
- เลือก RF/AE แยกบน validation_model: macro recall ของชนิดโจมตีที่มีข้อมูลสูงสุดภายใต้งบ FPR 1%; เสมอเลือกขนาดเล็กกว่า (RF nodes / AE parameters) แล้ว candidate order เดิม กำหนด provisional cutoff ใหม่สำหรับแต่ละ candidate เท่านั้น
- การหา provisional cutoff: recall สูงสุด, FPR ต่ำสุด, threshold สูงสุด ตามลำดับ ไม่ใช้ผล test กำหนด objective หรือเปลี่ยน candidate
- validation_model บาง fold ไม่มี Mirai ให้รายงาน support=0/N/A ไม่ใช้ test อุดข้อมูล ไม่เปลี่ยน split หลักย้อนหลัง

## Threshold และการเปิด test

หลังเลือก candidate ให้ตรึง weights/scaler/schema ก่อนอ่าน validation_threshold แล้วเลือก E1 RF, E2 AE, E3 OR joint, E4 AND ที่คู่ OR และ E5 AND tune แยก ภายใต้งบ 0.1%,0.5%,1% (หลัก 1%) ตาม calibrate_thresholds.py เดิม

RF grid 0..1 step .01; AE ใช้ quantiles ของ benign error .900..1.000 step .001 รวม 0 และ inf ใช้ >= และเก็บ inf เป็น string เลือก single ด้วย recall สูงสุด/FPR ต่ำสุด/threshold สูงสุด ส่วน OR/AND ใช้ recall สูงสุด/FPR ต่ำสุด/recall ของอีก policy สูงสุด/RF threshold สูงสุด/AE threshold สูงสุด ตามลำดับ วัด FPR จากคำตัดสินร่วมจริง ไม่บวก FPR สองโมเดล

ก่อนอ่าน test ต้องบันทึก seal ที่ผูก hash ของ models, scaler, schema, thresholds, policy และ run context ที่ระบุ fold/seed/row manifest/protocol ตรวจ hash ก่อนเปิดทุกไฟล์ test และหลังทำนาย ห้าม refit/recalibrate/adapt จาก test การ retry ใช้แผนเดิมและ directory ใหม่ ไม่เลือกผลที่ดีที่สุด

รันทีละงานใน process แยกเพื่อ reset โมเดลและคืน RAM งานสำเร็จมี completion marker พร้อม hashes ของผลลัพธ์; resume ข้ามเฉพาะงานที่ครบและตรวจ hash ผ่าน งานล้มเหลวไม่ถูกนับเป็นผลสำเร็จ ไม่เขียนทับ attempt เก่า

## Overlap และข้อจำกัดแหล่งข้อมูล

รายงาน exact feature fingerprints ทั้ง 115 คอลัมน์แยก float64 และ float32 ก่อน AE transform; ไม่ใช้ label เป็นส่วน fingerprint ค่าตรงกันไม่ยืนยันว่าเป็น recording เดียวกัน และค่าที่ไม่ตรงก็ไม่ยืนยัน recording independence

แต่ละ validation/test เปรียบเทียบกับแถวที่ใช้จริง: RF train, AE fit, AE stop และ union_train_uses; validation_threshold เทียบ validation_model เพิ่ม; test เทียบ validation_model, validation_threshold และ all_prior_development_exposure เพิ่ม

ผลหลักใช้ test ทุก valid row ผล matching/nonmatching เป็น diagnostic ใช้ weights/threshold เดียวกัน ไม่กรองออก ไม่หา cutoff ใหม่เฉพาะกลุ่ม รายงาน support และ N/A เมื่อไม่มี benign/attack รวม per-class subgroup metrics ทั้งสอง precision

ยังไม่ทราบ physical recording provenance จึงสรุปได้เฉพาะการกันชื่ออุปกรณ์บน dataset นี้ ไม่รับรอง independent-recording generalization หากภายหลังมีหลักฐานยืนยัน recording เดียวกัน ต้องวาง grouping/protocol เวอร์ชันใหม่ตาม PLAN_TH.md ก่อนอ้างผลหลักที่เป็นอิสระ

## ผลที่บันทึกและสรุป

แต่ละ fold/seed เก็บ config/environment/source snapshot, split/row identities, candidate selection, threshold search, artifacts, scores, confusion matrices, per-attack metrics, alert groups, AE rescue/extra FP, overlap, subgroup metrics, coverage, latency p50/p95 batch 1 และ 1,000, throughput, RAM และเวลาแยกช่วง

เก็บ predictions เป็น partitioned NPZ แบบ lossless แทน Parquet เพื่อใช้ dependency เดิม โดยยังมี file_id, row_index, true class, RF score, AE error, E1–E5 ทุกงบ, 4 alert groups และ overlap masks พร้อม source_inventory.csv สำหรับ trace CSV line=row_index+2 การเปลี่ยน serialization นี้ไม่มีผลต่อข้อมูลหรือการประเมิน

สรุปเมื่อครบ 27 งานเท่านั้น: mean/std (population std, ddof=0) 3 seeds ภายในอุปกรณ์ก่อน macro เท่ากันทั้ง 9 อุปกรณ์; micro รวม confusion counts ต่อ seed ครบอุปกรณ์แล้วรายงาน mean/std ข้าม seeds; per-attack support/recall, worst-device recall/FPR, FPR budget exceedances บน test, rescue/extra FP และเวลาทรัพยากร ไม่ bootstrap แถวเป็นตัวอย่างอิสระ ไม่เรียกแถวเตือนว่า incidents หรือ false alarms/hour

Precision ขึ้นกับ prevalence ของ benchmark; policy BOTH_ALERT เป็นการทดลองตาม calibration เท่านั้น deployment_ready=false ไม่ตีความคะแนน RF เป็นโอกาสยืนยัน botnet หรือ AE error เป็นความน่าจะเป็น ไม่อ้าง OR ดีกว่า RF หากผลไม่สนับสนุน

## ส่วนขยาย 11 คลาสที่เตรียมไว้ล่วงหน้า

ล็อก multiclass split อีก 9 folds × 3 seeds ตาม MULTICLASS_PLAN_TH.md ข้อ 5: validation ทั้งสองมีครบ 11 คลาส test หมุนครบ 9 อุปกรณ์เหมือนเดิม ชุดนี้เป็นคิวสำรอง 27 งานสำหรับ binary baseline ที่จะเทียบ RF 11-class บน split/row identities เดียวกัน ไม่ปนกับ 27 งานหลัก ไม่รวมเป็นผลเปลี่ยน architecture อย่างเดียวเมื่อ split ต่างกัน

เก็บ class schema และ coverage ล่วงหน้า ส่วน RF 11-class, objective/tie-break ร่วม macro-F1 และเกณฑ์ระบุชนิด/ไม่ระบุชนิดยังต้องมี config/implementation แยกก่อนเริ่มการเปรียบเทียบ ไม่อ้างว่างาน binary runner นี้ฝึก 11-class แล้ว และไม่ใช้ผล test จาก benchmark เลือกสิ่งเหล่านั้น การศึกษาที่ออกแบบภายหลังเห็น test ต้องระบุ exploratory จนมี test ใหม่

## หลักฐานการล็อก

run_experiment.py prepare สร้าง protocol_lock.json ที่ผูกเอกสาร/config/source/audit/schema/recheck/แผน split และ manifest ทั้งสองชุดพร้อม checksum; verify ตรวจการเปลี่ยนแปลง หากแก้สิ่งที่ล็อกไว้ต้องเตรียม protocol/output เวอร์ชันใหม่ ห้ามแก้ lock เดิมเพื่อให้ผ่าน
