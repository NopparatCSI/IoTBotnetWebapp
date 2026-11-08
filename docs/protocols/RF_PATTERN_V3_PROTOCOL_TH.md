# ขั้น 2: ทดลองปรับการฝึก/เลือก RF โดยคุ้มครองรูปแบบไม่ซ้ำ — 25 ตุลาคม 2026

## ขอบเขตที่ตรึงก่อนรัน

ทดลองควบคุม 9 งาน: folds 01,04,05 × seeds42,43,44 ใช้ split/train row identities เดิม 5train/1model-validation/2threshold/1test เลือกสาม folds นี้เพราะครอบคลุมกรณีปัญหา Philips, UDPplain/rare Gafgyt และ SimpleHome1002 ที่พบใน development แล้ว จึงเป็น diagnostic experiment ไม่ใช่ตัวแทน unbiased ของทั้ง9folds ไม่เปลี่ยน dataset/labels/115features ไม่ลบแถว ไม่ปรับ AE และไม่อ่าน test ของแต่ละงาน

V0 คือ selected RF binary/RF11 เดิมแต่ละงาน V1 คือ clone configuration ของ selected RF เดิม (300 trees, raw float32, depth/leaf/features/class_weight/random_state เหมือนเดิม) แล้ว fit ใหม่ด้วย sample weights เท่านั้น รักษาทุก actual rf_train row และ feature value เดิม ไม่ขยาย grid/เปลี่ยนหลายปัจจัยพร้อมกัน อีกผลหลักคือ validation_guard_selected ซึ่งเลือก V0 หรือ V1 จาก validation-model เท่านั้น

## น้ำหนักจาก actual train เท่านั้น

สร้าง fingerprint float32 ของ 115features แบบเดียวกับ baseline นับ multiplicity เฉพาะ actual rf_train ภายใน source file (device/class) ของงานนั้น ไม่ใช้ validation/test หรือ global dataset frequency ถ่วงพื้นฐานเป็น m^(-0.5) แล้วหา multiplier ด้วย bisection ให้ clip(lambda*m^(-0.5),0.25,4.0) มีค่าเฉลี่ย1ภายในแต่ละ source file ทุกแถวมีน้ำหนักบวก น้ำหนักรวมต่อ source/class/device เท่าเดิม ใช้ array น้ำหนักเดียวกันทั้ง RF binary และ RF11

weights คูณกับ class_weight=balanced_subsample ตาม sklearn1.8.0 ไม่ใช่แทน class weights ตรวจ implementation ใน environment ว่า bootstrap ยังสุ่ม row indices แบบเดิมและนำ sample weights คูณใน tree fit ภายหลัง ไม่อ้างว่าได้สุ่ม uniform unique patterns และไม่อ้างว่าจะแก้ novel attacks ได้แน่นอน

อ้าง API รุ่นที่ใช้: https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.RandomForestClassifier.html เก็บ runtime/source SHA ของ implementation ที่ตรวจด้วย

## เลือกโมเดลบน validation-model เท่านั้น

สำหรับ V0/V1 ใช้ provisional RF cutoff จาก select_single(...,budget=.01) สูตรเดิมบน validation-model แยกแต่ละโมเดล ค่านี้ใช้เปรียบเทียบ model selection เท่านั้น ไม่ใช้เป็น final threshold

matched/unmatched อ้าง actual RF train inputs เดียวกันในสอง variants ไม่มีการกรอง evaluation rows ทิ้ง คำนวณ Recall ทุก attack class และเฉพาะ unmatched ที่มี support>=20; ขนาดต่ำกว่านี้รายงานแต่ไม่ให้ค่าเป็น0หรือใช้ตัดสิน guard

V1 ต้องมี overall Macro Recall loss เทียบ V0 <=0.1จุดเปอร์เซ็นต์, maximum class loss<=1จุดเปอร์เซ็นต์, maximum supported unmatched class loss<=1จุดเปอร์เซ็นต์, useful=true และ RF11 closed-set Macro F1 loss<=1จุดเปอร์เซ็นต์ เปรียบเทียบตามลำดับ worst supported unmatched Recall ของ TCP/UDP/UDPplain สูงกว่า แล้ว supported unmatched Macro Recall สูงกว่า ต้องมี gain จริงในหนึ่งในสองตัวนี้ (tol1e-12) จึงเลือก V1 มิฉะนั้น fallback V0 ไม่มีการรับรองผลบนกลุ่ม supportน้อยกว่า20

ฝึก/เลือก/ทำ roundtrip/seal ครบ9งานก่อนเข้าถึง threshold devices ในฐานะ calibration ของงานนั้น สร้าง staged feature caches train+VM ก่อน; threshold stage หลัง all_models_frozen.json เท่านั้น แคชร่วมอาจมี source เดียวกันในบทบาท train/VM ของงานอื่น แต่ guard ทุก request ตาม job/role และไม่ส่ง calibration arrays เข้า fit/selection

## ประเมินผลด้วย C4 เดิมเพื่อแยกผลการฝึก

ใช้แต่ละโมเดลกับ C4/E1 งบ1% แบบ benign-only exact integer group budgets เดิม ไม่ใช้ threshold-transfer-v2 ที่ยังไม่แนะนำ เลือก final full-calibration cutoff และ held-specific cutoff จากสอง threshold devices ด้วย blocks/gap1000/minimum1000 เดิม ไม่มี held/model-validation feedback กลับไปแก้น้ำหนัก/เลือกโมเดล

รายงาน V0,V1 และ validation_guard_selected ทั้ง2RFแขน: original engineering gate เดิม (block FPR<=2%, device aggregate<=1.2%, Macro Recall lossเทียบC1<=0.1pp,class loss<=1pp,useful), FP/FN, per-device/per-class, matched/unmatched, score-group sensitivity และ RF11 argmax/gated confusion/F1 แยก detection จากการทายชื่อชนิด

เพิ่ม subgroup guard สำหรับการทดลองรุ่นนี้โดยประกาศก่อนรัน: บน held rows รวม5blocksต่อjob/device supported unmatched class>=20 ต้อง Recall ไม่ลดจาก V0/C4 เกิน1pp ทุกคลาส แสดงทั้ง original gate และ additional subgroup guard แยกกัน ห้ามย้อนเปลี่ยน pass/fail ของรุ่นเก่า ความสำเร็จเชิงสำรวจต้องมี targeted unmatched Macro Recall gain พร้อมไม่เสีย subgroup guard และ engineering gate; หากไม่ผ่านให้รายงานไม่ใช่ปรับเกณฑ์เพื่อให้ผ่าน

คำนวณ paired differences และ exploratory grouped intervals ตาม device/fold/seed (10,000replicates,seed20261025) ไม่สุ่ม individual rows บริบทและsupportจาก9งานนี้ไม่ใช่ทั้ง27งาน

## การเก็บผลและตรวจรับ

ผลใหม่ results/rf_pattern_v3 แยกจากรุ่นเดิมทุกไฟล์ ล็อก source/tests/protocol/runtime/prior manifests ก่อน execute ตรวจ source-byte SHA/schema/rawrowids และ float32 fingerprints ขณะสร้างแคช ตรวจ actual train identity ตรง model เดิม guard ปิดtestก่อนอ่านทุก feature file/array ตรวจ sample weights train-only positive/bounded/source-normalized, class probability order, serialization roundtrip, calibration budgets/heldgap, baseline metrics/gatesตรงเดิม และ independent recount ทุกผลหลัก

ก่อนส่งตรวจ dataset25ต้นฉบับ+89CSV/prior model/result manifests ไม่เปลี่ยน และตรวจภาพ ผลยัง exploratory เพราะเห็น development/testbinaryเดิมและ HH_jit provenance ยัง unresolved ไม่ deploy/ไม่แทน baseline ไม่ขยาย27งานหรือปรับAEโดยอัตโนมัติ
