# Candidateรุ่น40ขั้นB — โปรแกรม CAL single-global-group stress

โปรแกรมตาม [protocolที่ตรึง](../../../docs/protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) ใช้โมเดล37/cachedscoresเดิม ไม่มีRNG/fit/predict/โหลดโมเดลหรือEVALcommand

## ตรวจรับข้อ1ก่อนคำนวณจริง

```powershell
python project.py -m unittest tests.experiments.cal_group_stress_v40.test_methods tests.experiments.cal_group_stress_v40.test_pipeline -v
python project.py -m src.diagnostics.cal_group_stress_v40.run check
python project.py -m src.diagnostics.cal_group_stress_v40.run verify
```

ใช้environmentnongpla รันทีละคำสั่ง `check` อ่านเฉพาะ12sourceCALscores37และmetadataที่allowlist/SHA ตรวจroles/groups/sourceexclusion/supportและ60FPbudgetsที่officialcut37เดิม ไม่หาค่าcandidatecutจริง

Solverจริงใช้binarysearchของnextafter(observedscore,+inf) Auditใช้descendingweightedrankอิสระและexpandedrowsในtestsด้วยข้อมูลจำลอง Globalgroupเดียวกันเพิ่มcopyร่วมทุกsource/block หลายแถวเพิ่มทั้งกลุ่ม ไม่เพิ่มหนึ่งแถวหรือทุกกลุ่มพร้อมกัน Exactbindingtiesเก็บทุกกลุ่ม; groupsที่ไม่มีแถวในblockเก็บแบบcompressednominal-equivalentพร้อมuniverse/countเพื่อสร้างทุกIDกลับได้

Real-dataexecutiongateปิดอยู่โดยdefault ทั้งsolverและindependentauditปฏิเสธการหาcutบน`frozen_CAL`นอกคำสั่ง`calibrate` Testsใช้ข้อมูลจำลองเท่านั้น ตรวจrealCALcutsearchcounterต้องเป็น0ในการacceptance

ผลตรวจรับข้อ1แยกใน `results/cal_tail_protocol_v40/stage_B_implementation_001/` พร้อมsource/tests/protocol/input/runtimeSHAและsource_snapshot ไม่สร้าง `stage_B_candidate_001` ในขั้นตรวจรับ

## ข้อ2ในอนาคต — ยังไม่ใช่คำสั่งตรวจรับ

```powershell
python project.py -m src.diagnostics.cal_group_stress_v40.run calibrate
python project.py -m src.diagnostics.cal_group_stress_v40.run verify-cuts
```

`calibrate`ต้องมีacceptanceeditionที่SHAตรงก่อนเริ่ม จากนั้นจึงเปิดreal-dataexecutiongate หาค่า3foldcuts/60blockcutsจากCAL37เท่านั้น ทวนnominalและทุกglobalgroupstress ตรึงCAL_CUTOFF_MANIFESTก่อนEVAL ไม่มีการเลือกจากbootstrapendpoint/oldcut36floorหรือEVAL หากoutputเดิม/ค้างมีอยู่จะปฏิเสธเขียนทับ ไม่ซ่อมหรือเลือกวิธีสำรองอัตโนมัติ

กรณีcutไม่เปลี่ยนทั้ง3foldให้บันทึกdegenerateและไม่เปิดEVALใหม่เพื่อค้นผลต่าง การผ่านCALconstraintsไม่ได้แปลว่าผ่านFPR/Recall/F1หรือproduction ต้องคงprimary36/anchorA-source2CAL4/practical30CAL2และguardsเดิมครบ ไม่มีauto-promote

ขั้นประเมินEVALเป็นงานแยกในอนาคต โปรแกรมนี้ไม่มีคำสั่งเปิดEVAL ข้อมูล/โมเดล/selector/dataset/reference10คงเดิม หลังแต่ละรอบอัปเดตHistorychat/SummarySimpleเป็นrevisionใหม่โดยเก็บฉบับที่ล็อกแล้ว
