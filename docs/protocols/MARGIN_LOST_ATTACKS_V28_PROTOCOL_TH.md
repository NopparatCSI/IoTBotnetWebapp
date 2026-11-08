# ตรวจโจมตีที่คะแนนส่วนต่างทำหลุดเพิ่ม — รุ่น28

วันที่ 28 ตุลาคม 2026 งานวินิจฉัยต่อจากผลรุ่น27 ซึ่งทราบผล EVAL แล้ว ไม่ใช่ final test และไม่ใช้ผลนี้เลือกจุดตัดย้อนหลัง

1. ยืนยันหลักฐานรุ่น27และโมเดล coverage รุ่น24เดิม ระบุ attack_lost_TP ของ benign_margin ให้ตรงกับทั้งสองอุปกรณ์ คาด6แถว ทั้งหมดเป็น EVAL global groups รุ่น23
2. เลือก retained-TP control หนึ่งแถวต่อกรณี จากอุปกรณ์และคลาสจริงเดียวกัน ให้ block เดียวกันก่อน เลือกคะแนนรวมเดิมใกล้ที่สุด แล้วเรียง file/raw row หากเสมอ ใช้แถวไม่ซ้ำระหว่าง controls บันทึกหากต้องข้าม block Controls มีไว้ประกอบคำอธิบาย ไม่ใช่ตัวอย่างสุ่มแทนประชากร
3. ดึง feature115เดิม ตรวจ hash ของ active85 และ roles ให้ตรงต้นฉบับ แสดง full11 probabilities จากโมเดลเดิมบน12 query rowsเท่านั้น เทียบคะแนนรวม/top attack/margin/argmaxกับ cached outputs เก็บ CSV line และ original strings ของ6แถวโจมตี
4. เปรียบเทียบ6กรณีกับ selected FIT benign, selected FIT any attack, selected/full FIT same true class และ source benign CAL4devicesที่ไม่รวมอุปกรณ์ EVAL แต่ละกรณี อ้างอิง FIT เฉพาะ3อุปกรณ์ที่ฝึกโมเดลนี้
5. ระยะทางใช้ empirical-midrank ของ selected FIT ทุกคลาสเท่านั้น คอลัมน์ active85 ระยะ Euclidean/sqrt85 อ้างอิงหนึ่งตัวแทนต่อ group ห้าม fit ระยะจาก EVAL/CAL รายงาน selected/full same-class distance และ whether nearest full pattern was selected ตรวจ subset monotonicity ระยะนี้เป็นความคล้ายในระบบพิกัดที่กำหนด ไม่ใช่หลักฐานสาเหตุหรือความมั่นใจที่สอบเทียบแล้ว
6. รายงาน per-feature percentile และ min/max envelope ของ same-class FIT/benign/CAL โดยไม่จัดอันดับเชิงสถิติจาก6แถว ตรวจ existing FN16และ retained TP จำนวนจริงจาก cached scores พร้อม supportรายคลาสเดิม ไม่ถือ6แถวเป็น6เหตุการณ์อิสระ
7. ไม่แก้ dataset/mask/weights/model/threshold/current reference ไม่สร้างคะแนนใหม่เพื่อช่วย6แถว หากเสนอการทดลองใหม่ ต้องออกแบบและเลือกจาก inner-train/FIT/CAL ก่อนเปิดผล EVALรอบใหม่ คงเกณฑ์FPRและRecallเดิม
8. ตรวจรับ row identity, all11 probabilities, score reproduction, global role exclusion, references, nearest distances independently และ parent/dataset/model hashes ก่อนสรุปผล บันทึกแผนรอบถัดไปแยกจากผลที่วัดแล้ว
