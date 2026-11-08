# ตรวจความพร้อม RF11 source2 เทียบ source4 — รุ่น33

วันที่28ตุลาคม2026 งานนี้เป็น **ข้อ1: ตรวจและเตรียมข้อมูลก่อนฝึกเท่านั้น** ไม่มี fit/predict/การตั้งจุดตัดหรือคำนวณผลโมเดลใหม่ ข้อเสนอเดิมอยู่ที่ `results/rf_equal_weights_v32/NEXT_EXPERIMENT_PLAN_TH.md` ไม่แก้ผลทดลองเดิม

## ขอบเขตและเหตุผล

กัน Ecobee/Ennio/SimpleHome1003 ประเมินทีละเครื่อง ใช้เฉพาะ original outer train5 ของ fold04 seed44 ตามเดิม Source2 ใช้ selected slots รุ่น30เดิม Source4 คือทุกเครื่องใน train5 ยกเว้นเครื่องที่กันออก Danmini/Samsung เปลี่ยนจาก pilot confirmation มาเป็น source ภายใน development อย่างเปิดเผย จึงไม่ถือเป็น confirmation อิสระของการทดลองใหม่ ไม่เปิด4เครื่อง outer validation/test

คำถามคือการเพิ่มความหลากหลายต้นทางช่วยลด normal shift หรือไม่ ไม่ใช่การเพิ่มจำนวนแถว คงจำนวนรวมและจำนวนแต่ละ canonical class เท่ากับ source2 ทุก fold รวม benign5198แถว ไม่เปลี่ยน label ไม่เติม Mirai ให้ Ennio/Samsung ที่ไม่มีคลาสนั้น

## กติกาที่ตรึงก่อนเลือกแถว

1. ทุกแถว source4 มาจาก V23 FIT เท่านั้น กลุ่ม input masked85 คงบทบาทเดิมทั่วทั้ง5เครื่อง ไม่สุ่ม split ใหม่
2. แบ่งงบแต่ละคลาสเท่า ๆ กันเฉพาะ source ที่มี FIT ของคลาสนั้น ใช้ largest remainder โดยชื่อ device เรียงอักษรเป็นตัวตัดสินเสมอ เช่น benign5198/4 = 1300,1300,1299,1299 หากเครื่องใด FIT ไม่พอ **หยุดและรายงาน** ไม่ย้ายงบเงียบ ๆ
3. เลือกไม่คืนแถวด้วย seed รุ่น24 `[44,file_id,24,0]` ภายในแต่ละ FIT file เมื่อจำนวน unique groups ไม่เกินโควตา ให้ใช้ minimal replacement รุ่น24 seed `[44,file_id,24,1]` เพื่อเก็บทุก pattern หาก unique groups เกินโควตาให้คง uniform sample และรายงานข้อจำกัด ไม่เปลี่ยนวิธีตามผล EVAL นโยบายนี้ใช้กับทุกคลาสรวม benign
4. วางแถว source4 ลงใน slot canonical class เดียวกับ source2 โดย source/file เรียงอักษรและคงลำดับที่ selector คืนค่า จึงได้ target vector เท่าเดิมทุกตำแหน่ง สามารถใช้ seed/tree bootstrap เดียวกันในรอบฝึกถัดไป
5. ทั้งคู่จะใช้ CAL benign ของ4sourceชุดเดียวกัน 5blocks/source รวม20blocks ต้องมีอย่างน้อย1000แถวต่อblock ไม่มีข้อมูล held device ใน FIT/CAL
6. EVAL ใช้ row identities รุ่น30เดิม ตรวจ support/การแยกกลุ่มเท่านั้น ไม่อ่านคะแนน EVAL หรือใช้เลือกแถว CAL/EVAL ไม่ถูกแก้หรือสุ่มใหม่
7. ตรวจ source CSV ของ45ไฟล์ train5 กับ SHA เดิม รวม cache features ของ45ไฟล์ และตรวจ selected features กับ V23 group fingerprints ไม่สร้าง cache ใหม่ ไม่แก้ dataset

## สิ่งที่ต้องผ่านก่อนสรุปพร้อม

ทุก fold ต้องมี FIT ครบ11คลาส/จำนวนตรง/source4ครบ4เครื่อง/ไม่มีแถวซ้ำภายใน sample/slot labelsตรง/source FIT roleถูก/feature fingerprintตรง ไม่มี FIT–CAL–EVAL group overlap และทุก CAL blockผ่านขั้นต่ำ ตรวจจำนวน unique groups ราย source/class และขนาด EVAL รายคลาส โดยเฉพาะ TCP/UDP ที่มี support น้อย หากไม่มี Mirai ใน held Ennio ให้รายงาน absent ไม่ใส่เป็น zero recall

ความพร้อมของข้อมูล **ไม่ได้ยืนยันว่าผลโมเดลดีขึ้นหรือผ่าน production** หลายแถวอาจเป็น input pattern เดียวกันและไม่ได้แปลว่ามีเหตุการณ์อิสระมากเท่าจำนวนแถว

## ข้อกำหนดรอบฝึกถัดไป — ยังไม่ดำเนินการในงานนี้

คง RF11 RF300/depth20/sqrt/leaf1/seed44/balanced_subsample/Mask MI_dir/H30 รับ115และใช้85features Source2 reuse RF11รุ่น30ที่ตรวจ model identity ส่วน source4วางแผนฝึก3โมเดลใหม่ ก่อน fit ต้องผูก source/test/runtime/input identities ใน experiment lock ของการทดลองจริง ไม่ใช้ readiness lock ที่มี fit_authorized=false ไปฝึก

ต้องเก็บ scores ใหม่ของ source2 บน CAL ที่เพิ่มมา2เครื่องต่อfold โดยไม่เขียนทับรุ่น30 ทั้งสองแบบใช้ CAL4เหมือนกัน ตรึง scores ก่อน cuts และ cuts ก่อน EVAL metrics Primary เทียบ source4 กับ source2/CAL4; practical เทียบกับ RF11รุ่น30/CAL2เดิม ต้องผ่านทั้งคู่

เกณฑ์คงเดิม: FPRต่อdevice≤1.2%, ทุกblock≤2%, per-class recall allowanceแบบinteger1pp, macro attack recall loss≤0.1pp, present-type macro F1 loss≤1pp, mean FPRลด และ target supportเพียงพอ พร้อม paired group bootstrap2000 ไม่เลือกจาก FP/FNรวมอย่างเดียว ถ้าผ่านจึงตรวจหลายseeds/foldsต่อ ไม่มี auto-promote
