# รุ่น41 — ตรวจรับผล source CAL เดิมและอธิบายกลุ่ม input

ใช้ protocol41 ที่ตรึงใน `docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md` ไม่แก้กฎหรือเลือก cut ใหม่ ตรวจรับ120blockcuts/24leave-sourcecasesของ38ก่อนสร้างตารางส่วนเพิ่ม

อ่านเฉพาะ24cachedsourceCALscores/roles/cohortmetadataเดิมของ36/37 ไม่มี EVAL/FIT/model/feature loader ไม่ fit/predict/RNG แยก all/shared/source_specific ที่cut38เดิม รวม432partition rowsและ216paired V37−V36 rows ตรวจempty/low-supportและrow/patternidentities โดยไม่ลบกลุ่มซ้ำจากCAL

```powershell
python -B -X utf8 project.py -m unittest tests.experiments.cal_source_transfer_v41.test_methods -v
python -B -X utf8 project.py -m src.diagnostics.cal_source_transfer_v41.run prepare
python -B -X utf8 project.py -m src.diagnostics.cal_source_transfer_v41.run run
python -B -X utf8 project.py -m src.diagnostics.cal_source_transfer_v41.run audit
python -B -X utf8 project.py -m src.diagnostics.cal_source_transfer_v41.run verify
```

prepare รันsynthetic testsอีกครั้งก่อนsource/tests/runtime/input freeze และก่อนโหลดCALจริง Output `results/cal_source_transfer_v41/analysis_001` สร้างแบบexclusive รันซ้ำทับไม่ได้ runปฏิเสธผลที่มีอยู่ auditใช้Counter-rankและrow-loopcountsแยกจากวิธีสร้างตาราง ทุกขั้นตรวจSHAก่อน/หลัง ห้ามแก้ไฟล์ที่freezeแล้วเงียบๆ

ผลนี้เป็นdescriptive CAL diagnostic sourceที่กันออกยังอยู่ในFIT ไม่รับรองเครื่องใหม่ ไม่วัดattackRecall/F1 ไม่สร้างcandidate/deployablecutหรือเปลี่ยนreference10 ต้องอัปเดตHistorychat/SummarySimpleพร้อมเก็บฉบับเดิมหลังการทดลอง
