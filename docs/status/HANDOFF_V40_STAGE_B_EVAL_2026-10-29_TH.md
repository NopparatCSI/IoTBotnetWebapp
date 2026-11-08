# ส่งต่องานหลังประเมิน candidate40 EVAL


29ตุลาคม2026 · ประเมิน candidate40 ด้วยจุดตัด CAL ที่ตรึงแล้วครบ3fold และตรวจอิสระเสร็จ: ไม่ผ่าน primary/anchor/practical ทั้งสาม จึงไม่ผ่านเกณฑ์ไปตรวจหลาย seeds/folds และไม่ promote รุ่นฝึกล่าสุดยัง37 รุ่นอ้างอิง10เดิม

บน EVAL เดิม FP ลดจาก513เป็น479แถว (ลด34 หรือ6.63%) และ FN คง12แถว เทียบโมเดล37ที่ใช้ official cut เดิม ทั้ง34แถวที่เปลี่ยนเป็น benign เดิม ไม่มี TP สูญเสียเพิ่ม closed-head F1 คงเดิมทุกfold แต่ไม่ได้หมายความว่า Recall ผ่านทุก control

| Held device | cut CAL candidate | FP37→candidate | FN37→candidate | FPR candidate | worst block FPR |
|---|---:|---:|---:|---:|---:|
| Ecobee | 0.510000000 | 40→29 | 6→6 | 0.5456% | 1.1289% |
| Ennio | 0.426666667 | 268→268 | 3→3 | 1.7411% | 2.6632% |
| SimpleHome1003 | 0.436674960 | 205→182 | 3→3 | 2.2893% | 5.0943% |

Ennio FPR=1.7411% และ SimpleHome1003=2.2893% เกินเพดาน1.2%; normalblock ที่เกิน2% คือ Ennio blocks1/3/4 และ SimpleHome blocks2/3 (นับblockจาก0) Mean-device FPR=1.5253% ยังสูงกว่า primary36=1.0089% และ anchor=0.6680%; ต่ำกว่า practical30=3.7630% เพียงคู่เดียว

Recall guard ไม่ผ่าน primary ที่ Ecobee/gafgyt_udp:27→26จากsupport27 และไม่ผ่าน practical ที่ SimpleHome/gafgyt_tcp:23→22จาก23 กับ gafgyt_udp:25→24จาก25 งบ floor(1%×support)=0 ทุกกรณี เหล่านี้เป็นข้อด้อยเมื่อเทียบ control ไม่ใช่ TP ที่สูญเสียเพิ่มจากการยกcut37ในรอบนี้ Macro recall/closed-head F1/usefulness/targetsupport ผ่านทั้งสาม แต่ชดเชย guard ที่ตกไม่ได้

ใช้9 cached EVAL scorebundlesเดิมเท่านั้น ตรึง source/tests/runtime/inputSHA และสำเนา3CALcutsก่อนเปิด EVAL arrays; คืน12control/context routes ตรงผล37ทุกตัว แล้ว audit15routes/30row-pattern confusion pairs/75normalblockrates/3comparison decisions ผ่าน ไม่มี fit/predict/สุ่มใหม่/ปรับcutจากEVAL/เปลี่ยนdataset/selector/AE/reference/เปิดouter4

ผลเป็น development/posthoc เพราะเห็น EVAL หลายรอบแล้ว ไม่ใช่ independent confirmation การผ่าน CAL group-stress ไม่รับรอง held-device FPR และไม่แก้ support instability ที่พบใน39 รอบนี้รายงาน pointmetrics และ exact guards ไม่มี bootstrap/CI ใหม่

ขั้นต่อไป: หยุด candidate นี้ตามเกณฑ์เดิมและคง reference10 ไม่ขยายหลาย seeds/folds หรือเปิด outer4 ด้วย candidate ที่ไม่ผ่าน หากจะพัฒนาต่อ ให้จัดทำ protocol ใหม่สำหรับวิเคราะห์ช่องว่างการถ่ายโอน CAL→held โดยใช้หลักฐานที่มีแล้วกำหนดสมมติฐาน/ข้อมูลที่อนุญาต/เกณฑ์หยุดก่อนทดลองรอบใหม่ ไม่ไล่ปรับ cut/stress/control/guards ให้ผ่าน EVAL ที่เห็นแล้ว งานใหม่นี้ยังไม่เริ่มและไม่มีการฝึกหรือเปลี่ยน dataset ในรอบนี้

[รายงาน EVAL](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/revisions/stage_B_EVAL_001/EVAL_REPORT_TH.md) · [ผลตรวจอิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_EVAL_001/completion.json) · [CAL cut manifest เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json)

หลักฐานดิบ [ผล EVAL](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_EVAL_001); source [คู่มือโปรแกรม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_candidate_eval_v40/README.md); revisionปัจจุบัน [pointer](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/LATEST_DOCUMENT_REVISION.json)
