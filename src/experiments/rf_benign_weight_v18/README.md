# RF11 benign weight2 — รุ่น18

เปลี่ยนsample_weightเป็นbenign2/attack1บนrows10kของรุ่น16ตรงทุกค่า ไม่ทำสำเนาแถว ไม่เพิ่มจำนวนbenign ไม่ทำpattern rarity weighting และคงclass_weightbalanced_subsampleเดิม ฝึก10โมเดลใหม่/20full scores เทียบ10kcontrolและฐาน2kบน20ทิศทางภายในoriginal-train5

```powershell
python project.py -m unittest tests.experiments.rf_benign_weight_v18.test_weights -v
python project.py -m src.experiments.rf_benign_weight_v18.preflight
python project.py -m src.experiments.rf_benign_weight_v18.run prepare
python project.py -m src.experiments.rf_benign_weight_v18.run run
python project.py -m results.rf_benign_weight_v18.report_v18_2
python project.py -m src.experiments.rf_benign_weight_v18.render
python project.py -m src.experiments.rf_benign_weight_v18.audit audit
```

เรียกจากrootML1byPlanEด้วยenvironment nongplaผ่านproject.py ตัวรันเปิดlegacy namespacesชั่วคราวสำหรับโมเดลเดิม Workerย่อยแยกกระบวนการfit/scoreเพื่อเก็บtime/peakRSS ตรึงweights10ชุดก่อนfitแรกและmodels/scoresก่อนเลือกcutoffcandidate

เมื่อauditและการตรวจภาพจริงผ่าน บันทึกvisual_review.jsonแล้วเรียก `python project.py -m src.experiments.rf_benign_weight_v18.audit finalize` โปรแกรมเก็บผลเดิมและไม่เขียนทับunitsที่ค้าง ไม่รันprepare/runใหม่เมื่อมีREPORT_MANIFEST.json

น้ำหนัก2เป็นความสำคัญสัมพัทธ์ในการฝึก ไม่ใช่จำนวนแถวเพิ่ม2เท่าหรือเปอร์เซ็นต์พร้อมใช้งานจริง เมื่อร่วมbalanced_subsampleครบ11classes คาดnormalizedbenignrootmass16.67%แทน9.09% ต้องพิสูจน์กับbootstrapที่ใช้จริง การประเมินไม่มีการถ่วงน้ำหนักข้อมูลcalibration/held

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_WEIGHT_V18_PROTOCOL_TH.md) · [ผลรุ่น18](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18)

ผลตรวจรับ 27 ตุลาคม 2026: ไม่รับ benign×2 เป็นรุ่นใหม่ เพราะ FPR เฉลี่ยเพิ่มจาก 1.401% เป็น 3.968% และ FN เพิ่มจาก 2,720 เป็น 3,132 เมื่อเทียบ 10k เดิม คง current reference 2k รุ่น10 อ่าน [การตีความ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/INTERPRETATION_TH.md)

ตัวสร้างรายงานเดิมมีข้อผิดพลาดใน optional CSV fields และ import FIELDS จึงใช้สำเนาแก้เฉพาะรายงาน `report_v18_2.py` ตามคำสั่งข้างต้น เก็บ source เดิมและ diff/SHA ใน [repair1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/report_repair.json) และ [repair2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/report_repair_2.json) ไม่แก้โปรแกรมฝึก/คะแนน/จุดตัด/การเลือก ห้ามรัน prepare/run ทับผลที่ปิดงานแล้ว
