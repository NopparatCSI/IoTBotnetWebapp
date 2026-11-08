# รุ่น49 — เรียก source-only pilot ตามโปรแกรม48และสัญญาข้อมูล47

30 ตุลาคม 2026 · บันทึกขอบเขตก่อนอ่านผล MODEL_DEV

ใช้ [protocol48](./XGB_DEPTH_PROXY_V48_IMPLEMENTATION_TH.md), [metric contract47](../../results/xgb_group_stratified_v47/PILOT_METRIC_CONTRACT_TH.md) และ REAL_EXECUTION_LOCK ของ49 เป็นข้อกำหนดเดิมทั้งหมด ไม่มีการเปลี่ยนสูตรหลังเห็นผล

เป้าหมายคือทดสอบสมมติฐานว่าลด XGBoost depth6→3 จะลดการเตือนผิดบนข้อมูลปกติจากแหล่งฝึก โดยยังรักษาการตรวจโจมตีและแยกประเภทได้ คำตัดสินนี้เลือกได้เพียงสูตรเดียวสำหรับพิจารณาฝึกเต็มในอนาคต ไม่มีการเลื่อนเป็นโมเดลใช้งานจริง

1. ตรวจ implementation48 ที่ผ่าน75กรณีและ SHA ของ runtime/ข้อมูล47 แล้วสร้าง execution lock49 ใหม่ ห้ามรันทับ
2. ฝึกโมเดลใหม่3fold × depth3/6 รวม6โมเดล บน INNER_FIT47; 300rounds,3300ต้น/โมเดล, seed44, CPU1thread; weightsเป็นsubsetของ44เดิม ไม่คำนวณใหม่
3. ให้คะแนนเฉพาะ PROXY_CAL ที่เป็นข้อมูลปกติจาก global FIT แล้วตรึงโมเดล/คะแนน6ชุดก่อนตั้งจุดตัด nextafter ด้วยงบ floor(1%×จำนวนแถว) ตรึงครบ6จุดก่อนเปิด MODEL_DEV features
4. ให้คะแนน MODEL_DEV ด้วยโมเดลใหม่คู่เดียวกัน ตรึงคะแนนก่อนคำนวณผล ตรวจ scalar audit อิสระทั้ง calibration/metrics/global decision
5. เลือก depth3 ต่อเมื่อผ่านทุกข้อ: FPRข้อมูลปกติทุกsource-cell≤1.2%; lostalertsแต่ละคลาส/fold≤floor(1%×support); balanced macro attack recall ลด≤0.1percentage point; closed present macroF1 ลด≤1percentage point/fold; mean FPR12source-cellsลดจริง ไม่เลือกคนละdepthแต่ละfold
6. ถ้าไม่ผ่าน ให้หยุดcandidate depth3 และคงสูตรdepth6เป็นฐานเดิม ไม่มีลองdepth/seedอื่นหรือผ่อนเกณฑ์ในรอบนี้ ถ้าผ่าน ยังต้องแยกแผนfullFIT/officialCAL/developmentEVALและตรวจประวัติการใช้ข้อมูลก่อนขั้นต่อไป

ทุกแถวคง dataset/label/input115float32/mask30ช่องแรกเดิม ไม่scale/log/AE ไม่ใช้fullFIT44เป็นinnercontrol ไม่เปิด official CAL/EVAL หรือouter4 ไม่ใช้EVALเลือกcut ไม่เปลี่ยนreference10หรือWebApp36

กลุ่มinputแยกบทบาทภายในfold; กลุ่มที่มีหลายattack-labelคงlabelรายแถว ใช้pattern-binary1vote/group และpattern-subtype1vote/(group,class) แยกกัน ไม่หักirreducibletypeerrorออกจากผลจริง กลุ่มใหญ่53028/578924คงINNER_FIT ทำให้MODEL_DEVไม่ครอบคลุมมวลของกลุ่มใหญ่นี้ จึงเป็นsourceproxy ไม่ใช่หลักฐานกับเครื่องปลายทางใหม่

บันทึกผลและข้อจำกัดใน EXPERIMENT_REPORT_TH, Historychat, SummarySimple49 รวมทั้งเก็บฉบับเอกสารร่วมก่อนแก้และตรวจSHAหลักฐานเก่าตามscopeที่ประกาศ
