# ตรวจคะแนนหลังทดลอง leaf รุ่น7 — รุ่น8

วันที่ 26 ตุลาคม 2026: การวินิจฉัย development แบบ post hoc หลังเห็นผลรุ่น7 ไม่ใช่การทดสอบยืนยันอิสระ

- ขอบเขต fold04/seed44: fit_08 Danmini→Ennio และ fit_05 Ecobee→Ennio เท่านั้น; Binary/RF11 × baseline/weighted/leaf5/leaf20 รวม16กรณี ใช้32ชุดคะแนนที่บันทึกไว้ ไม่มี fit/inference ใหม่
- ตรวจคะแนน benign ต้นทาง/ปลายทาง, common-unmatched Gafgyt TCP/UDP บนแถวเดิม, quantiles/ECDF, KS effect size (ไม่ใช้ p-value), AUC พร้อม half credit สำหรับ ties
- ทำซ้ำจุดตัดต้นทางเดิม: max ของ5บล็อก benign, งบ floor(1%×n), n>=1000 ต่อบล็อก, nextafter เหนือ boundary, ตัดสินด้วย >=; บล็อกเป็นลำดับแถว valid ไม่ใช่เวลา
- คำนวณจุดตัดจาก benign ปลายทางด้วยสูตรเดียวกันเป็น oracle เพื่อวินิจฉัยเท่านั้น คะแนนปลายทางชุดเดียวกันถูกใช้ซ้ำจึงไม่ใช่ผล generalization และห้ามเลือกใช้งานจริง ไม่ใช้ attack labels เลือก oracle
- จับคู่แถวปกติ baseline กับแต่ละ family แยก persisted/new/rescued FP/both correct และคะแนนเปลี่ยน รวมตัวอย่าง source file_id/row_index; ประเมิน candidate ที่จุดตัด baseline เพื่อแยกการเปลี่ยนคะแนนจากการเปลี่ยนจุดตัดเชิงพรรณนา ไม่ตีความเป็น causal experiment
- ห้ามรวมคะแนนข้ามโมเดล/อ้าง16กรณีเป็นข้อมูลอิสระ เพราะใช้ Ennio เดียวกันซ้ำ; ไม่ปรับ quality gates หลังเห็นผล ไม่เลือก family/cutoff ใหม่
- ไม่แก้ dataset/labels/115features/AE/โมเดล/ผลเดิม ไม่เปิด outer test; ตรวจ SHA ของ parent manifests/คะแนนและ25 supplied+89 extracted dataset ก่อน/หลัง
- สร้างรายงาน/ตาราง/กราฟใน results/score_shift_v8 และตรวจตัวเลขซ้ำกับ counts, sklearn AUC และ scipy KS; ไม่มีการฝึกครั้งถัดไปจนกว่าจะกำหนดปัจจัยทดลองใหม่
