# รุ่น43 — ตรวจข้อผิดพลาดคู่36→42จากคะแนนเดิม

29 ตุลาคม 2026 · ตรึงก่อนเปิด score arrays ของงานนี้

เป้าหมาย: อธิบายผลสุทธิ FP+142/FN−5 โดยแยกข้อผิดพลาดคงอยู่ เกิดใหม่ และแก้ได้แล้ว ไม่สร้าง candidate ไม่ใช้ผลนี้เลือกแถว/feature/weights/cut ของการทดลองถัดไป

Baseline36 และ candidate42 ใช้คะแนน EVAL ที่เผยแพร่แล้วของ inner_00/Ecobee, inner_01/Ennio, inner_02/SimpleHome1003 และจุดตัดทางการของแต่ละรุ่นเท่านั้น ผูก SHA จาก parent manifests/seals ก่อนอ่าน npz ยืนยัน file_id,row_index,classes,devices,group_id,blocks ตรงกันทุกแถว ไม่จัดเรียงเพื่อกลบความต่าง ไม่อ่าน FIT/CAL/rawfeatures/model objects/outer4

กำหนด alert = score >= own cutoff; benign แบ่ง persistent_FP/new_FP/resolved_FP/both_correct; attack แบ่ง persistent_FN/new_FN/recovered_FN/both_detected ผลรวมทุกช่องต้องตรง cohort และสร้าง FP/FN เดิมกลับได้ พร้อมตรวจผลต่างสุทธิ

รายงานแยก fold/device/class ทั้งจำนวน rows และจำนวน distinct global-input-group ภายใน slice (group เดียวอาจอยู่หลาย slice จึงห้ามบวก group counts แล้วเรียก unique รวม) แยก own closed-head และ attack candidate class และระยะ score−own cutoff บรรยายด้วย min/median/max, near_cut_abs<=0.01 ที่ประกาศล่วงหน้า ระยะข้ามโมเดลไม่ใช่ความน่าจะเป็นที่ปรับเทียบแล้ว

เก็บ case IDs ทุก error union และ guard cases Ecobee gafgyt_udp/SimpleHome gafgyt_tcp เป็น regression fixtures ของผลเดิม ไม่ใช้คัดแถวฝึก ไม่ตั้ง device exception ไม่ sweep thresholds ไม่ทำ cut36-on42 ไม่คำนวณ CI เพิ่ม ไม่ทวนวินิจฉัย35/38–41เดิมเป็นการค้นพบใหม่

ทดสอบ synthetic ก่อนข้อมูลจริง: ทุก transition, equality/ties, row misalignment, SHA/role/path refusal, nonfinite/range/shape/head/class validation, repeated patterns และ scalar independent audit จากนั้นตรึง source/tests/runtime/input hashes ใน execution_lock และ output แบบ exclusive-create

ตัวตรวจอิสระใช้ scalar comparisons และ Counter สร้างตารางขึ้นใหม่ ตรวจทุก transition/class/group/head และ cases พร้อมเทียบ route metrics เดิม FP/FN/support/alerts ไม่ใช่เพียงตรวจผลต่างรวม

เกณฑ์จบ: tests ผ่าน, independent audit ผ่าน, original metrics กลับได้, หลักฐานเดิม SHA ไม่เปลี่ยน, เอกสารก่อนอัปเดตถูกเก็บครบ Historychat/SummarySimple มีทั้งรุ่น43และการเตรียมรุ่น44แยกกัน ไม่มี promotion รุ่นฝึกล่าสุดยัง42/reference10/WebApp36เดิม

ลำดับถัดไป: ตรวจ feasibility จาก metadata FIT36 โดยแยก stage/lock ใหม่ แล้วเตรียม RF11/XGBoost11 fixed configuration บนแถว36เดิม พร้อมระบุคำถาม weighting การเห็น EVAL แล้วทำให้เป็น development evaluation ไม่ใช่การยืนยันอิสระ
