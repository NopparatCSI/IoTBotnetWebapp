# ข้อกำหนด Pilot และการรายงานข้อมูลทับซ้อน

เวอร์ชัน ML1-PlanE-overlap-pilot-v2 — 22 ตุลาคม 2026 กำหนดก่อนฝึกข้อมูลจริงหรือเปิดผล test ผู้ใช้อนุญาตให้ดำเนินการตามขั้นตอนนี้แล้ว

## การตีความและขอบเขต

ค่าตัวเลขตรงกันไม่ใช่หลักฐานยืนยันว่าเป็นการบันทึกเดียวกัน และตัวเลข 90.74% ของทั้ง dataset ไม่ใช่สัดส่วน leakage ที่พิสูจน์แล้ว ไม่ลบหรือปรับค่าต้นฉบับ ไม่เปลี่ยนการสุ่มตามข้อมูล test

อนุญาต **exploratory pilot** ของ RF binary + pooled AE บน fold_01, seed=42 ตาม split_plan.csv เดิม: train 6 อุปกรณ์, validation_model=Ennio, validation_threshold=Ecobee, test=Danmini ห้ามโหลด features หรือทำนาย test ในรอบนี้ การไม่มี Mirai ใน validation_model ต้องแสดงเป็น coverage limitation ไม่ใช้ test เติมข้อมูล

ยังไม่อนุญาต benchmark เต็ม 9×3 หรือข้อสรุปว่า recording เป็นอิสระกัน โมเดล Pilot ไม่ใช่ deployment model หลักฐานที่พบยืนยันการบันทึกเดียวกันจริงภายหลังยังต้องแก้ grouping ตาม PLAN_TH.md ข้อ 4 ก่อนประเมินหลัก

## ข้อมูลและการสุ่ม

ใช้สำเนาที่คลายจาก dataset ใหม่ใน results/new_dataset_recheck_v1/extracted_dataset เท่านั้น มีหลักฐาน SHA-256 ทั้ง 89 CSV ตรงกับ audit เดิม คัดลอก row identities ของ binary/fold_01/seed_42 จาก splits_v2 มาเป็น run-specific manifest และผูกกับ SHA-256 ของไฟล์ที่ใช้จริง ตรวจ checksum ตอนสร้าง cache ทุกไฟล์ที่อ่าน ไม่รวมสำเนาเพิ่มเป็นข้อมูลฝึก

คง caps, gap 1,000 แถว, สัดส่วน AE fit/stop และการสมดุลระหว่างอุปกรณ์ตามแผนเดิม RF ใช้ raw float32; AE fit scaler จาก benign-fit เท่านั้น ไม่ clip ไม่ refit รวม validation ใช้ validation ทั้งสองทุกแถวที่ผ่านการตรวจ

## การวัด overlap ที่ใช้จริง

- ตรวจค่าทั้ง 115 features แบบ canonical float64 และแบบ float32 ก่อน signed-log/AE transform แยกรายงาน ไม่ใช้ชื่อไฟล์ อุปกรณ์ หรือ label เป็นส่วนของ fingerprint
- เปรียบเทียบ validation กับตัวอย่างที่ถูกสุ่มใช้จริง แยก RF train, AE benign-fit, AE benign-stop และ union ของทั้งสาม ไม่รวม AE gap ใน union (RF อาจใช้แถวในช่วง gap ได้ตาม manifest ของตน)
- สำหรับ validation_threshold เพิ่มการเทียบกับ validation_model ทั้งชุด ซึ่งใช้เลือก candidate แล้ว รายงานเป็น development exposure แยกจาก model fit
- บันทึกจำนวนตรง/ไม่ตรง รายคลาสและ precision ของ fingerprint แยกกัน ไม่เรียกจำนวนตรงว่าเป็น leakage ที่ยืนยันแล้ว ไม่มีการตัดแถวหรือเลือก candidate จากค่า overlap
- รูปแบบ float32 เป็นการเทียบ input ก่อน AE preprocessing ไม่ครอบคลุมความเหมือนที่อาจเกิดเพิ่มหลัง signed-log/standardization และไม่ตรวจ near-duplicates หรือยืนยัน session independence

## การฝึกและเลือกโมเดล

RF 4 candidates ตามแผน: 300 trees, max_depth=20/None × min_samples_leaf=1/5, sqrt, balanced_subsample, seed=42, n_jobs=2 ไม่มี inverse-class sample weights ซ้ำ

AE 2 candidates: 115→64→32→64→115 และ 115→64→16→64→115, ReLU/linear, Adam lr=.001, batch=512, สูงสุด 100 epochs, patience=10, restore best weights ใช้ early-stop loss เฉลี่ยเท่ากันทุกอุปกรณ์ train

เลือก candidate ด้วย macro recall ของชนิดโจมตีที่มีใน validation_model ภายใต้งบ provisional FPR ≤1% เลือก threshold ชั่วคราวด้วยกฎ single-model ในแผน ถ้า recall เท่ากัน เลือกโมเดลเล็กกว่า (RF=จำนวน nodes รวม, AE=จำนวน parameters) แล้วลำดับ candidate ที่กำหนดตายตัว ห้ามใช้ validation_threshold เลือก weights/architecture

## Calibration และ policy

หลังตรึงโมเดล เลือก thresholds ใหม่บน validation_threshold ทุกแถว ที่งบ 0.1%, 0.5%, 1% บันทึก search table ทั้งหมด ใช้ comparator >=; RF grid 0..1 ทีละ .01; AE benign quantiles .90..1.00 ทีละ .001 รวม always (0) และ never (+inf) เสมอ ค่า +inf ใน JSON บันทึกเป็นข้อความ "inf"

เลือก singles ด้วย recall รายชนิดสูงสุด ตามด้วย FPR ต่ำกว่าและ threshold สูงกว่า เลือก OR ด้วย macro recall สูงสุดภายใต้ OR FPR จริง แล้ว FPR ต่ำกว่า, AND macro recall สูงกว่า, RF threshold สูงกว่า, AE threshold สูงกว่า สำหรับ AND ที่ tune แยก ใช้ AND macro recall สูงสุดภายใต้งบ AND FPR แล้ว FPR ต่ำกว่า, OR macro recall สูงกว่า และ thresholds สูงกว่าตามลำดับ

รายงาน E1 RF, E2 AE, E3 joint OR, E4 AND จากคู่เดียวกับ OR, E5 AND tune แยก ระดับสูงของ BOTH_ALERT ใช้ได้ใน policy สำหรับทดลองก็ต่อเมื่อ validation FPR≤.001, precision≥.95 และ group support≥100 คะแนนจากข้อมูลเลือกเกณฑ์ไม่ใช่หลักฐาน production ประเมินจุดที่ recall=0 ว่าไม่มีประโยชน์ ไม่ถือเป็นความสำเร็จเพียงเพราะ FPR=0

## การรายงานที่กำหนดก่อนเปิด test

ผลรวมทุกแถวเป็นผลหลัก ไม่ลบ test ย้อนหลัง เพิ่มผลแยกตามการตรงกับ train จริง พร้อม support รายคลาส N/A เมื่อไม่มีข้อมูล ใช้ weights และ thresholds ชุดเดิมทุกกลุ่ม ห้าม calibrate ใหม่เฉพาะส่วนที่ไม่ตรง

Pilot แสดงการแยกนี้เฉพาะ validation ทั้งสอง เมื่อพัฒนา benchmark ภายหลัง จึงคำนวณผล test รวมและแยก overlap หลังล็อกทุก fold แล้วเท่านั้น แยก exposure ต่อ RF fit, AE fit/stop และ validation ทั้งสอง ไม่ใช้ผล test เลือกวิธีที่ให้คะแนนดีที่สุด ผลกลุ่มไม่ตรงแบบ exact equality ยังไม่รับรองความเป็นอิสระของ recording

## เกณฑ์จบ Pilot

มีโมเดลจริงที่เลือกจาก validation_model, calibration บน validation_threshold, รายงาน overlap/coverage, environment/source/config hashes, artifacts และ round-trip ผ่าน RF exact / AE rtol=1e-6 atol=1e-7 พร้อม access log ที่ไม่มี test features ไม่มีการสรุปความพร้อมใช้งานจริงจากรอบนี้
