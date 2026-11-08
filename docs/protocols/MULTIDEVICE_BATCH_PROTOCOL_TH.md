# โปรแกรมรันหลาย folds รุ่น 1

การเตรียมรุ่นนี้ไม่อนุญาตให้เริ่มฝึกจริงหรือเปิด test โดยอัตโนมัติ คำสั่ง prepare / verify / status / storage-plan อ่านเฉพาะ metadata และหลักฐานที่มีอยู่ การทดสอบโปรแกรมใช้ fixture สังเคราะห์เท่านั้น

## การทดลองที่คงเดิม

ใช้ row manifests เดิม 27 งาน (9 folds × seeds 42, 43, 44) จาก multidevice_preparation_v1 ไม่สุ่มใหม่ ไม่แก้ dataset ไม่แก้ src หรือ multidevice_v1 ที่ล็อกไว้ แยก train/model validation/threshold/test แบบ 5/1/2/1 เดิม RF binary และ RF 11 คลาสใช้แถวเดียวกัน AE ใช้ร่วมกัน นโยบาย C1–C4 งบ 0.1%, 0.5%, 1% และ E1–E5 คงเดิม C4/E1/1% เป็นเกณฑ์หลักที่ประกาศไว้ก่อนทดสอบ

ใช้ตัวช่วยฝึกและเลือกโมเดลที่ถูกล็อกเดิม โมเดลและ scaler ถูกแช่แข็งก่อน threshold primary; C1 ทั้งสองแขนถูกแช่แข็งก่อน threshold secondary ไม่มี refit หลัง validation การตรวจ held blocks 5 ช่วงพร้อม gap 1,000 แถวมีไว้ประเมินความเสถียรแบบมีเงื่อนไข ไม่อ้างว่าเป็น recording ใหม่อิสระ

## ขอบเขตคำสั่ง

run/resume ต้องมี --execute และจะรันเฉพาะ development หากไม่มี --with-outer-test การใช้ --execute --with-outer-test เปิด outer test หลังแช่แข็งโมเดล/threshold/schema/row identities/config และผ่านการตรวจ development แล้วเท่านั้น เลือกขอบเขตครั้งเดียวต่อ queue เปลี่ยนขอบเขตระหว่าง resume ไม่ได้ ต้องสร้าง config/output/preparation รุ่นใหม่

Outer reader รับเฉพาะอุปกรณ์ test ที่กำหนด ไม่ฝึก ไม่ปรับ threshold ไม่ลบแถวซ้ำ บันทึกแถว valid ทั้งหมดและ overlap float64/float32 เทียบ rf_train/ae_fit/ae_stop คลาสไม่มี support รายงาน N/A และรายงานทั้ง fixed-11 และ supported-class Macro-F1 แยกกัน ตรวจจำนวน TP/FP/TN/FN และ confusion matrix ซ้ำก่อน completion

ผลทุกขอบเขตยังเป็น exploratory: เคยเห็น test ของ binary เดิมแล้ว แหล่งสร้าง HH_jit ตรงรุ่นยังไม่ยืนยัน และความเป็นอิสระระดับ recording ยังไม่ยืนยัน ห้ามนำผล test มาเลือก C1–C4/threshold/สถาปัตยกรรมหรืออ้างพร้อมใช้งานจริง

## การรันและรันต่อ

รันทีละหนึ่งงานผ่าน Python process แยกเพื่อคืนหน่วยความจำและปิดไฟล์ก่อนแพ็ก ใช้ exclusive queue lease และ worker lease ป้องกันการรันซ้อน หากเจ้าของ lease ยังมีชีวิตต้องรอ; stale lease ของ process ที่ตายแล้วเก็บหลักฐานและรับช่วงได้

แต่ละ attempt มีโฟลเดอร์ใหม่ ห้ามทับงานเดิม หากหยุดก่อน completion ให้เก็บ attempt เดิมไว้แล้วเริ่ม attempt ถัดไป (สูงสุด 3) การ resume เป็นระดับงาน ไม่ใช่ระดับ epoch หาก completion หรือ archive ผ่านการตรวจแล้ว ให้แพ็ก/กู้สถานะต่อและข้ามการฝึก งาน complete ทุกชิ้นต้องตรวจ archive และ identity/scope ใหม่ก่อนข้าม หากตรวจไม่ผ่านหยุดและเก็บหลักฐาน

## พื้นที่และการเก็บผล

เก็บผลถาวรที่ results/benchmark_multidevice_v1; ทำงานที่ results/multidevice_batch_work_v1; การเตรียมอยู่ results/multidevice_batch_preparation_v1 ทุกงานเก็บโมเดลที่เลือกและ candidates, scores/probabilities, metrics, manifests, source snapshot และหลักฐานตรวจครบใน tar.gz ยกเว้น cache ที่สร้างซ้ำได้

คำนวณ SHA256 ของ archive และทุกไฟล์ภายใน ตรวจ roundtrip ครบก่อนลบ expanded attempt ตรวจ absolute path ให้อยู่ใน work root เฉพาะ attempt ที่ระบุ ห้ามลบ symlink/junction ห้ามลบ dataset หรือผลเก่า สามารถ restore archive ไปโฟลเดอร์ใหม่ได้ แต่ restore ไม่สร้าง cache กลับโดยอัตโนมัติ

ก่อนแต่ละงานตรวจพื้นที่สำหรับ scratch สูงสุด × margin, archives ของงานที่ยังเหลือ และ reserve 2 GiB การประมาณใช้ metadata + ทดลองแพ็ก Pilot แบบสำเนา ไม่ใช่การรับประกันขนาดจริง หากพื้นที่ไม่พอต้องหยุดก่อน fit ไม่ลดแถว/คลาส/จำนวนโมเดลเพื่อให้พอดีพื้นที่

แคชเก่าที่จัดพื้นที่ครั้งนี้จำกัดเฉพาะ x.npy ที่สร้างซ้ำได้ของ benchmark_binary_v1 ใน train/model-validation/threshold roles ตรวจบีบอัดคืนได้ตรง SHA ก่อนลบสำเนาแคชเดิม เก็บ content-addressed gzip และ registry ที่ results/cache_archives_v2 ไม่แตะ test cache, dataset, โมเดล, scores, predictions หรือ metrics เดิม

## สรุปผล

อ่านจาก archive ที่ผ่านการตรวจเท่านั้น รวม held blocks ด้วย counts รายอุปกรณ์ก่อนเฉลี่ย ให้แต่ละอุปกรณ์ calibration และ seed น้ำหนักเท่ากันภายใน fold แล้วเฉลี่ยแต่ละ fold เท่ากัน สำหรับ outer test มีอุปกรณ์ test หนึ่งตัวต่อ fold รายงาน mean/std/min/max ข้าม folds พร้อมจำนวนงานที่เสร็จ ผลไม่ครบ 27 ต้องระบุ partial ไม่มีการเลือกนโยบายจาก test
