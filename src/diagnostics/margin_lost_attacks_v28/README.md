# ตรวจ6โจมตีที่คะแนนส่วนต่างทำหลุด — รุ่น28

DiagnosticจากV27 cachedscores / coverageRF11V24 / globalrolesV23 ไม่มีfit/newthreshold/datamodification ใช้modelเดิมpredict12rowsเพื่อเปิดfull11probabilities ไม่ใช่12แถวฝึกใหม่

```powershell
python project.py -m unittest tests.experiments.margin_lost_attacks_v28.test_methods -v
python project.py -m src.diagnostics.margin_lost_attacks_v28.run prepare
python project.py -m src.diagnostics.margin_lost_attacks_v28.run run
python project.py -m src.diagnostics.margin_lost_attacks_v28.audit
python results/margin_lost_attacks_v28/final_verify.py
```

prepare/runปฏิเสธการเขียนทับผลเสร็จแล้ว ใช้final_verifyอ่านอย่างเดียวเพื่อเช็คdelivery runกำหนด6lostจากoldS/marginและเลือก6controls sameclass/device/block-first nearestoldscore deterministic ตรวจinput85hashesและglobalrolesก่อนpredict/refcompares auditตรวจค่าเฉลี่ย300treesและnearest60คู่float64bruteforceรวมrawCSVstrings6แถว

ระยะจากselectedFITallclassesempiricalmidrank85 ไม่ใช้CAL/EVALfitพิกัด มีrefsselectedFITbenign/anyattack/sameclass,fullFITsameclass,4sourceCALbenign ครบ ข้อสรุปความใกล้ไม่ใช่causalหรือduplicateproof

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/MARGIN_LOST_ATTACKS_V28_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/SUMMARY_SIMPLE_TH.md) · [แผนยังไม่ทดลอง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/NEXT_EXPERIMENT_PLAN_TH.md)
