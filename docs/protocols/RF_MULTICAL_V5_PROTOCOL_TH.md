# เลือกจุดตัดหลายอุปกรณ์และตรวจวิธีเลือกโมเดลภายใน train — รุ่น 5

26 ตุลาคม 2026 ผู้ใช้อนุญาตให้ดำเนินหัวข้อปรับวิธีเลือกโมเดลต่อ ตามลำดับข้อ1–3 งานนี้เริ่มหลังทราบผล v4 และ diagnostic แล้ว จึงเป็นการพัฒนาจากหลักฐานเดิม ไม่ใช่การยืนยันอิสระใหม่

## ข้อ 1: จัดสองอุปกรณ์ calibration โดยไม่รั่วไป fit/evaluation

คง outer roles 5 train / 1 model-validation / 2 threshold / 1 test ตามเดิม ทำ inner ภายใน 5 train เท่านั้น แบ่ง **2 fit / 2 calibration / 1 evaluation** หมุน evaluation ครบ 5 อุปกรณ์ ทุกคู่ fit รวมต้องมีครบ 11 คลาส calibration ใช้ benign เท่านั้น ไม่จำเป็นต้องมี Mirai

การเลือกคู่ใช้ metadata เท่านั้น: ตัว calibration ตัวแรกตรงกฎ v4; ตัวที่สองเป็นตัวแรกถัดจากตัวแรกแบบวงกลมใน train ที่เรียงชื่อและไม่ใช่ evaluation โดยเหลือ fit2 ครบ 11 คลาส หากจัดไม่ได้ให้หยุด ห้ามเลือกคู่จากคะแนนหรือยืม outer validation/test

การเพิ่ม calibration ลด fit จาก3เป็น2 จึงฝึกใหม่และเปรียบเทียบ **one-device กับ two-device บนโมเดลเดียวกัน fit2 แถวเดียวกัน** ห้ามตีความความต่างจาก v4 fit3 ว่าเกิดจาก calibration อย่างเดียว

ใช้ actual rf_train subset เดิมของสอง fit devices, 115 raw float32 features, configuration/seed RF เดิมต่อ job/arm, 300 trees ตาม pool, fit2 threads/score1 thread baseline ไม่เพิ่ม sample weights และ weighted คำนวณ pattern weights ใหม่จาก fit2 เท่านั้นตามกฎ v3 Hash reference ของ unmatched มาจาก actual fit2 แถวเดียวกัน ไม่รวม calibration/evaluation ไม่มีการเปลี่ยน CSV หรือ labels

## วิธีเลือกจุดตัดสองแบบ

ทั้งสอง calibration devices ใช้ทุก valid benign row แบ่ง5 blocks ตาม valid rank กลุ่มละอย่างน้อย1000 งบ FP=floor(.01*n+1e-12) ใช้ >= และ exact nextafter boundary ตาม v4

- one: max exact cutoff จาก5 blocks ของ calibration ตัวแรก
- two: max exact cutoff จาก10 blocks ของทั้งสอง calibration devices

two>=one โดยนิยาม การเตือนบน evaluation จึงไม่เพิ่ม และ FN ไม่ลดสำหรับโมเดลเดียวกัน ต้องวัดผลเสีย Recall ทุกครั้ง ไม่ใช้ attack labels เลือก cutoff ไม่ใช้ evaluation benign เลือก cutoff

เก็บคะแนน benign ของแต่ละ calibration device, คะแนนทุก valid row ของ evaluation, support และผล one/two ทั้งคู่ อุปกรณ์ Ennio/Samsung ไม่มี Mirai ให้รายงาน N/A ใช้ present-true-class MacroF1 สำหรับ type guard เหมือน v4

## ข้อ 2: ทดลองร่วมกับการเลือก baseline/weighted

นำร่อง **fold01/04/05 seed44 รวม60forests** (15splits×2arms×2families) คงค่าตั้ง RF ที่เคยเลือกจาก VM ร่วมกัน ไม่ใช่ train-only hyperparameter search ใหม่ทั้งหมด

ประเมิน family baseline/weighted ภายใต้ two-device policy ด้วยเงื่อนไขทั้งหมดต่อ job/arm:

- ทุก evaluation device FPR<=1.2% และทุก benign block FPR<=2%
- Macro Recall ของ supported classes เสียไม่เกิน0.1pp เทียบ baseline-one ของ fit2 เดียวกัน สูตรเฉลี่ยอุปกรณ์ที่มีข้อมูลภายในแต่ละคลาสก่อน แล้วเฉลี่ย10attackclasses
- ทุก supported device/class Recall เสียไม่เกิน1pp เทียบ baseline-one; unmatched ที่ support>=20 ใช้ข้อกำหนดเดียวกัน
- เพิ่ม guard ไม่ให้ Recall รายคลาส/all และ unmatched เสียเกิน1pp เทียบ **own-family one-device** ของรอบเดียวกันด้วย เพื่อไม่ให้การเพิ่ม calibration กลบความเสียหาย
- unmatched TCP/UDP/UDPplain มี support>=20 อย่างน้อย2evaluationdevicesต่อคลาส; useful=trueทุกdevice
- RF11 present-class MacroF1 เสียไม่เกิน1pp เทียบ baseline-one (ชื่อแบบ argmax ไม่ขึ้นกับ cutoff)
- ใช้ integer alert loss<=floor(.01*n+1e-12) ไม่ใช้ floating subtraction สำหรับ class guards

ต้องมีประโยชน์เพิ่มเมื่อเทียบ baseline-one: FP รวมแบบ paired ลดลง หรือ worst-target unmatched Recall ดีขึ้น หรือ worst target เท่าเดิมและ supported novel MacroRecall ดีขึ้น ภายใต้ guards ทั้งหมด จึงเลือก candidate

กรณีทั้งสอง family ผ่านและมีประโยชน์ เลือก worst-target unmatched Recall มากที่สุด ตามด้วย novel MacroRecall, overall supported MacroRecall, worst-device FPR ต่ำที่สุด และ baseline เป็นตัวตัดสินเมื่อเท่ากัน **ถ้าไม่มี candidate ผ่าน ให้รายงาน no_eligible_improving_candidate ไม่ fallback baseline ราวกับผ่านคุณภาพ** เก็บโมเดลเดิมไว้โดยไม่แทนที่

## ข้อ 3: ตรวจเสถียรภาพแบบมีเงื่อนไข

ตรึง splits/config/กฎทั้งหมดของ9jobs: folds01/04/05 × seeds44/42/43 ไว้ก่อนรัน เริ่ม3pilotjobs seed44 หาก **แขนใดมี candidate ผ่านพร้อมประโยชน์ครบ3/3folds** จึงรัน seeds42/43 อีก6jobsเฉพาะแขนนั้น หากทั้งสองแขนไม่ผ่าน หยุดการขยายเพื่อไม่ใช้การฝึกซ้ำแทนการแก้ปัญหา และรายงานขั้น3ว่าไม่ได้เปิดเพราะไม่ผ่านเงื่อนไข ไม่ใช่เสร็จด้านความเสถียร

pilot60models; ขยายได้สูงสุด180models ไม่มีเหตุผลให้รัน9outerfolds/27jobsหรือเพิ่มสถาปัตยกรรมในรอบนี้ ไม่ปรับ guards หลังเห็นผล ไม่เลือกกรณีที่ดูดีเป็นตัวแทนทั้งหมด seed/foldที่ซ้ำไม่ใช่ตัวอย่างอิสระทางประชากร

## การอ่านผลและการปิดหัวข้อ

ตรึงการตัดสินใจทั้งหมดก่อนรายงาน ไม่ประเมิน outer test ไม่เปลี่ยน AE/outer thresholds/full models เดิม โมเดลใหม่เป็น inner diagnostics เท่านั้น ถ้าผ่าน pilot แต่ขยายแล้วไม่ผ่าน ต้องรายงานความไม่เสถียร ไม่อ้างว่าสำเร็จ

งานพัฒนาและการทดลองข้อ1–2จบได้แม้ผลลบ แต่ **หัวข้อแก้ความเสถียรยังไม่จบ** หากไม่มี candidate ผ่านและทำซ้ำได้ ต้องแจ้งผู้ใช้ตรงไปตรงมา ไม่ใช้สถานะ experiment_complete อ้างว่าปัญหาแก้สำเร็จแล้ว

ตรวจ unit tests ก่อนล็อก source/runtime/protocol/splits ตรวจ row identities, แยกอุปกรณ์ทั้ง5, fit class coverage, fit-only weights/references, serialization roundtrip, direct score recount/งบ10calibrationgroups, paired FP/FN monotonicity, selection reproduction, expansion trigger, ผลเก่า/dataset25/89unchanged และตรวจภาพก่อนส่ง
