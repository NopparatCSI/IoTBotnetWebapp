# P2: ตัวอ่าน FIT และการเลือกแถวจริง

`loader.py` บังคับallowlist/SHAและตรวจrawrow→assignment/globalrole0/class/deviceก่อนfeaturemapping ใช้read-onlymemmapของแคชเดิมและคืนเฉพาะFITrows ค่าCAL/EVALในแคชไม่ถูกนำมาคำนวณselector

`audit.py` ตรวจผลselectionด้วยCounter/Fractionและตารางระยะgroups×anchorsที่ตรวจgreedystepใหม่ ไม่เรียกproductionselector ใช้scipycdistทวนdiagnosticด้วยkernelต่างกัน

`run.py prepare` ผูกmetadata282ไฟล์และexecutionlockหลัง12synthetictestsผ่าน โดยไม่เปิดnumericalarrays `run.py select` ตรวจSHAก่อนอ่านFIT เลือก/ตรวจ5sources6quotas ประกอบ3samples และsealstageแบบexclusive ไม่ฝึกหรือทำนาย ไม่มีresumeของpartialstageในimplementationนี้ หากpartialให้เก็บเหตุผิดพลาดและทำrevisionใหม่แทนเขียนทับ

คำสั่งที่รันจริงผ่านproject.py:

```powershell
python -B -X utf8 project.py -m src.experiments.rf_benign_density_coverage_v42_p2.run prepare
python -B -X utf8 project.py -m src.experiments.rf_benign_density_coverage_v42_p2.run select
```

ผลP2มีอยู่และsealedแล้ว ห้ามรันสองคำสั่งซ้ำเพื่อเขียนทับ ใช้verifierของrevisionP2เพื่อตรวจผลเดิม การฝึกต้องมีstageใหม่และตรวจfeatureSHAของ3samplesอีกครั้ง

อ่าน [รายงานP2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/revisions/P2_selection_001/READINESS_REPORT_TH.md)
