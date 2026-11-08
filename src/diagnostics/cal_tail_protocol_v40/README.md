# CAL tail influence และ protocol candidate รุ่น40

ขั้นAอ่านคะแนนCAL36/37และdraws/attempts39เดิมเท่านั้น ไม่มีRNG/fit/predictหรือการหาcutใหม่ ขั้นBเป็นเอกสารcandidateที่ยังไม่รัน

[กติกาขั้นA](../../../docs/protocols/CAL_TAIL_INFLUENCE_V40_DIAGNOSTIC_TH.md)

```powershell
python project.py -m unittest tests.experiments.cal_tail_protocol_v40.test_methods -v
python project.py -m src.diagnostics.cal_tail_protocol_v40.run prepare
python project.py -m src.diagnostics.cal_tail_protocol_v40.run run
python project.py -m src.diagnostics.cal_tail_protocol_v40.run verify
```

รันทีละคำสั่งด้วยenvironmentnongpla ใช้CAL-onlyloaderรุ่น39ที่ตรวจallowlist24bundles ไม่ใช้parentEVALloader source/tests/protocolและinputfilesมีSHAก่อนวินิจฉัย sourceASTปฏิเสธRNG/model/threshold-selectioncalls Outputใหม่ `results/cal_tail_protocol_v40/` ไม่เขียนทับเดิม

ผลแยกsupportgate, originaltailgroups/oneextracopyfeasibilityที่cutเดิม, marginidentity, exactbinding-setvariancepartition และdistributionของblockcutsเดิมตามsupportsubsets การแยกvariance/marginเป็นdescriptivearithmetic ไม่ใช่causalproof

featuresNPZเก็บcutที่คัดลอกจาก39เท่านั้น ค่า0ในช่องinvalidเป็นstoragesentinel ต้องอ่านblock_validเสมอ ไม่ใช่derivedcutของรอบinvalid JSON summariesให้nullเมื่อข้อมูลไม่พอ ไม่สร้างfullfoldcutจากblocksที่เหลือ

ทุกครั้งที่ทดลองต้องอัปเดตHistorychatและSummarySimpleของversionนั้น พร้อมเก็บpreviousdocumenteditionsและoldresultsครบ
