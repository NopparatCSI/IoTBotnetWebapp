> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1/DEVELOPMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานหลาย folds และวิเคราะห์ข้อผิดพลาด

## ขอบเขตและวิธีวัด

รัน 9 folds × 3 seeds ด้วย batch lock เดิม ทุกงาน development-only ใช้ 5 train / 1 model-validation / 2 threshold / 1 test ที่กันไว้ ไม่อ่าน test features เพื่อประเมิน ไม่ refit ไม่ปรับ threshold/สถาปัตยกรรมและไม่ลบแถวซ้ำ คง C4/E1/1% เป็นเกณฑ์หลักล่วงหน้า

validation ครอบคลุม 7/9 อุปกรณ์ตามข้อกำหนด full-11-class coverage; อุปกรณ์ที่ไม่มี validation evidence: Ennio_Doorbell, Samsung_SNH_1011_N_Webcam ไม่มีการใช้ผล outer test ทดแทนช่องว่างนี้

กรณี model-validation ใช้ cutoff final จาก threshold devices แต่เคยใช้เลือกโมเดลแล้ว จึงมี selection reuse กรณี threshold devices ใช้ cutoff ที่เลือกจากช่วงอื่นสำหรับ held block ของแถวนั้น พร้อม gap ตามแผน การกระจายคะแนนและแถวผิดใช้ scope สอดคล้องกัน ไม่ใช้ calibration-reuse เป็นหลักฐานการถ่ายโอน

## ความสม่ำเสมอรายอุปกรณ์

![False-positive rates](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1/figures/01_device_FPR.png)

ค่าเฉลี่ยหลักในสรุป: เฉลี่ยแต่ละบริบท fold/seed ภายในอุปกรณ์ แล้วให้อุปกรณ์น้ำหนักเท่ากัน ตัวเลข official batch aggregate เฉลี่ย threshold devices/seed ภายใน fold ก่อนเฉลี่ย folds เท่ากันอยู่ใน benchmark_multidevice_v1/summary วิธีถ่วงน้ำหนักต่างกันจึงไม่ควรปนกัน รายละเอียดบริบทและยอดรวมใน detection_by_device.csv และ policy_comparison_held.csv

## โจมตีที่พลาดและความสับสนชื่อ

![Class Recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1/figures/02_class_recall.png)

detection_by_class.csv แยก FN/Recall สำหรับ detection; argmax_type_metrics.csv และ class_confusion_pairs.csv เป็นการตั้งชื่อแบบเลือกคะแนนสูงสุด ซึ่งแยกจากการผ่าน cutoff การเตือน ภาพนี้ไม่ใช่ผล outer test

## AE และการกระจายคะแนน

![AE learning curves](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1/figures/03_AE_training.png)

![Score distributions](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1/figures/04_score_distributions.png)

AE ที่เลือกฝึกถึงเพดาน 100 epochs จำนวน 27/27 งาน; median จำนวน epochs 100 best/last loss อยู่ใน ae_training_summary.csv กราฟ fit loss เป็นค่าเฉลี่ยระหว่าง updates ใน epoch ส่วน stop loss ใช้โมเดลปลาย epoch จึงตีความช่องว่างอย่างระมัดระวัง

AE incremental contribution นับ rescued/lost attacks และ added/removed benign FP จาก row identities ตรงกัน ไม่สรุปว่า OR ต้องครอบคลุม RF-only เพราะเลือกคนละคู่ cutoff ดู ae_incremental_contribution.csv

## ตัวอย่างผิดและ sampled train

สุ่ม FP/FN/TN/TP แบบกำหนดซ้ำได้และแยก strata ตาม ANALYSIS_SPEC_TH.md เก็บทุกตัวอย่างที่เลือกพร้อม source_file, row_index, csv_line (= row+2), คะแนน และ cutoff เฉพาะแถว train/validation ที่ตรวจ role ก่อนอ่าน ตรวจ schema, SHA256 และ raw row count ทุกไฟล์ที่อ่าน ไม่มีการแก้ต้นฉบับ

sampled_train_metrics.json ประเมิน RF ที่ frozen บนแถวที่ใช้ฝึกจริงไม่เกิน 100 ต่อ source/class โดยถ่วง inverse sampling probabilities ไม่ใช่ผล full train และไม่เหมาะใช้ยืนยันข้อผิดพลาดที่พบได้น้อยมาก ae_training_sample_scores.json ใช้แถว fit/stop จริงไม่เกิน 100 ต่อ device/use การคำนวณนี้เป็น inference เท่านั้น ไม่มี fit เพิ่ม

feature_differences.json เปรียบเทียบ median ตัวอย่าง FP กับ TN ผ่านตัวแปลง AE ที่ frozen; ใช้อธิบายความสัมพันธ์เชิงพรรณนา ไม่ใช่หลักฐาน causal และไม่ใช้เลือก features จาก test ค่า importance ของ RF ก็ไม่ใช่หลักฐาน causal เช่นกัน

## การตรวจและข้อจำกัด

ทวน FP/FN จาก scores ทุกบริบท C4/E1 ตรง persisted metrics ตรวจทุก archive และ development logs ไม่มี test role ก่อนสรุป เก็บ completion และหลักฐาน integrity แยก ไม่แก้ผล/โมเดลเก่า จำนวนรวมเป็น evaluation instances แถวเดิมอาจปรากฏหลาย seed/fold ข้อมูลบันทึกเดิมจึงไม่ให้ independent recording evidence

ผลทั้งหมดเป็น exploratory เพราะ binary test เดิมเคยถูกเห็น และ HH_jit generator ตรงรุ่นยังยืนยันไม่ได้ ต้องแยกรุ่นพัฒนาปรับปรุงกับการประเมินสุดท้าย และใช้ recording ใหม่เมื่อต้องการยืนยันการใช้งานจริง

## การตีความหลังตรวจรายงาน

### สาเหตุที่ gate ไม่ผ่านและจุดที่ควรเริ่มแก้

จาก 27 งาน binary มี worst held-block FPR เกิน 2% จำนวน 13 งาน, device aggregate เกิน 1.2% จำนวน 3 งาน และ Recall drop เกินงบ 1 งาน RF11 มี block FPR เกิน 2% จำนวน 11 งาน และ Recall drop เกินงบ 3 งาน เหตุผลอาจซ้ำกันภายในงานเดียว ไม่ควรนำจำนวนเหล่านี้บวกเป็นจำนวนงานที่ไม่ผ่าน

sampled train benign FPR เฉลี่ย 0.0222% ทั้งสองแขน แต่ค่าเฉลี่ย model-validation แบบอุปกรณ์น้ำหนักเท่ากันเป็น binary 3.2588% / RF11 1.2389% ภาพสนับสนุนช่องว่างระหว่าง train และอุปกรณ์ validation แต่ training เป็น sample และเกณฑ์/อุปกรณ์ใน held scope แตกต่างกัน จึงไม่ใช่หลักฐานแยก overfitting ออกจาก domain shift โดยลำพัง

![Sampled train and validation](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1/figures/05_train_validation.png)

### ตัวอย่างคะแนนทับกันที่ขอบเกณฑ์

fold_04/seed_44 binary เลือก cutoff 0.9433333333333335 เพื่อไม่รวมกลุ่มคะแนน 0.9433333333333334 ถ้ารวมกลุ่มเสมอนี้ FP ของ SimpleHome 1002 ในสอง calibration blocks จะเพิ่ม 77 → 119 ครั้ง เกินงบ 93 ครั้งต่อ block ขณะที่ mirai_udpplain ใน calibration สองอุปกรณ์มี 20,484 แถวอยู่ในกลุ่มคะแนนเดียวกัน แสดงข้อแลกเปลี่ยนของ score tie ภายใต้ข้อจำกัด FP ไม่ใช่หลักฐานว่าเกิด bug จากการปัดเลข และไม่ได้เปลี่ยน cutoff จริง ดู boundary_tie_audit.json

RF11 บริบทที่พลาดสูงสุดคือ mirai_udpplain บน Provision 737 ใน fold_04/seed_43: Recall 47.63% (held-block aggregate) บน Provision 838 model-validation ของงานเดียวกัน Recall 48.43% จึงควรตรวจการแยกคะแนนคลาสนี้ก่อนขยายความซับซ้อนทั้งระบบโดยรวม

### AE: ประโยชน์กระจุกตัว

RF11+AE OR มี TP เพิ่มสุทธิ 15,406 และ FP ลดสุทธิ 516 evaluation instances เมื่อรวม held contexts แต่ TP เพิ่มเฉพาะ 3/27 งาน (เท่าเดิม 12, ลดลง 12) สองงาน fold_04/seed_42 และ seed_43 เพิ่มสุทธิ 9,856 / 5,585 โดยมี FP เพิ่ม 153 / 40 ตามลำดับ ผลรวมที่ดีจึงไม่เท่ากับความสม่ำเสมอทุกอุปกรณ์ และคู่ cutoff ของ OR ต่างจาก RF-only

AE ทุกงานฝึกครบเพดาน 100 epochs; best epoch อยู่ช่วง 96–100 โดย 12 งานดีที่สุดที่ epoch สุดท้าย กราฟไม่แสดง stop loss เพิ่มกลับอย่างชัดเจนในภาพรวม จึงมีเหตุผลให้ทดลองเพิ่มเวลาฝึกเป็นการทดลองแยกรุ่น แต่ต้องตัดสินจาก Recall/FPR มิใช่ loss อย่างเดียว และยังไม่ได้ทำในการดำเนินงานครั้งนี้

### ลักษณะแถวปกติที่เตือนผิด

ความต่าง median ของ FP เทียบ TN ผ่านตัวแปลง frozen มักพบกลุ่ม HH_jit และ HpHp/HH weight (ดู feature_differences.json และ findings.json) เป็นความสัมพันธ์เชิงพรรณนาจากตัวอย่างที่สุ่มไว้ ไม่ใช่หลักฐานว่า features เหล่านี้เป็นสาเหตุหรือควรถูกลบ โดยเฉพาะ HH_jit ยังยืนยัน generator ตรงรุ่นไม่ได้ ต้องใช้การทดลองเปรียบเทียบที่ควบคุมแยกต่างหาก

### ลำดับทดลองถัดไปที่เสนอ

คงผล 27 งานนี้เป็น baseline แล้วสร้างรุ่นใหม่เพื่อเปรียบเทียบวิธีเลือก RF/เกณฑ์บนหลายอุปกรณ์ โดยให้ worst-device FPR และ Recall รายคลาสมีข้อกำหนดร่วมกัน เน้น mirai_udpplain, mirai_syn, mirai_ack จากข้อผิดพลาดจริง จากนั้นจึงประเมินประโยชน์ AE แบบรายงานและทดลอง epochs เพิ่มในรุ่นแยก ใช้เฉพาะข้อมูลพัฒนา ไม่ใช้ outer test เลือกวิธีและไม่สรุป deployment readiness จากผลรอบนี้

## การตรวจทานไฟล์ส่งมอบ

ตรวจภาพทั้ง 5 รูปแล้วและแก้เฉพาะตำแหน่ง colorbar ของรูปที่ 2 ด้วย render_reviewed.py โดยคง renderer เดิมและ inputs ไว้ ตัวเลข โมเดล และ threshold ไม่เปลี่ยน ดู visual_review_changes.json

## ไฟล์ผลหลัก

- findings.json: สรุปตัวเลขสำคัญและ candidates ที่ถูกเลือก
- detection_by_device.csv / detection_by_class.csv: ปัญหารายอุปกรณ์และคลาส
- worst_blocks.csv / development_gates.json: ช่วงแย่สุดและผลเกณฑ์รายงาน
- diagnostics/error_examples_features.csv: ตัวอย่าง FP/FN พร้อมข้อมูลเดิมและตำแหน่ง
- diagnostics/score_statistics.json / ae_histories.json: การกระจายคะแนนและกราฟฝึกที่ตรวจย้อนกลับได้
