# ส่งต่องานหลังคำนวณ candidate CAL รุ่น40ขั้นBข้อ2

วันที่28ตุลาคม2026 · **ข้อ2คำนวณ/ตรวจรับ/ตรึงCALcutsเสร็จแล้ว ยังไม่ประเมินEVAL**

## สถานะและผล

โมเดลฝึกล่าสุด37 reference10เดิม ไม่มีfit/predict/drawใหม่ ไม่แก้dataset/AE/selector/โมเดล/officialcutsหรือเปิดouter4 Candidateเป็นpolicyจุดตัดแยก ไม่ใช่โมเดลฝึก40หรือdeploymentreferenceใหม่

| Foldกันเครื่อง | cut37เดิม | candidate CAL cut |
|---|---:|---:|
| Ecobee | 0.496667 | 0.510000 |
| Ennio | 0.420000 | 0.426667 |
| SimpleHome1003 | 0.420000 | 0.436675 |

ค่าที่ปัดในตารางใช้เพื่ออ่านเท่านั้น ขั้นประเมินในอนาคตต้องอ่านfloat64จาก [candidate_CAL_cutoffs.json](../../results/cal_tail_protocol_v40/stage_B_candidate_001/candidate_CAL_cutoffs.json) ทุกบิต

ผ่านnominal60blocksและ3,219,820global-groupstress/blockconstraints โดยใช้12cachedsourceCALscores37เดิมและprotocolone-extra-global-groupguardเดิม Binaryminimumfeasibilityทวนindependentdescendingrankทุก60blocks ตรวจcandidate≥nominalbaselineและminimalityที่scorelevelก่อนหน้า เก็บexactbindingties/ทุกgroup ตัวกำหนดcutรวมยังSimpleHomeblock3ในสองfoldแรกและEcobeeblock2ในfoldสุดท้าย

Candidatecutsทั้ง3foldเปลี่ยน ไม่ใช่degenerate แต่ยังไม่มีcandidateEVALmetrics ไม่สรุปว่าลดheldFP/รักษาRecallหรือผ่านprimary/anchor/practical การผ่านCALไม่รับรองproduction/95%coverageหรือแก้device shift

## อ่านก่อนทำต่อ

- [SummarySimple40ปัจจุบัน](../../results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md) และ [รายงานCAL](../../results/cal_tail_protocol_v40/revisions/stage_B_CAL_001/CAL_REPORT_TH.md)
- [CALcutmanifestที่ตรึง](../../results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json), [independentaudit](../../results/cal_tail_protocol_v40/stage_B_candidate_001/independent_CAL_constraint_audit.json), [completionCAL-only](../../results/cal_tail_protocol_v40/stage_B_candidate_001/completion.json)
- [Protocolเดิม](../protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) และ [acceptedimplementation](../../results/cal_tail_protocol_v40/stage_B_implementation_001/implementation_lock.json)

120realCALsearchfunctioncallsคือ60primarysolves+60independentrankaudits ไม่ใช่120models การเพิ่มcopyหนึ่งชุดเป็นlocalstressร่วมข้ามsource/blocks ไม่ใช่CALอิสระเพิ่ม ต้องคงminsupport1000เดิม ไม่ใช้median/upperbootstrapendpoint/cut36floorหรือEVALเลือกcut

## ขอบเขตที่ยังไม่ทำ

ผู้ใช้รอบนี้อนุญาตข้อ2และให้แจ้งเมื่อเสร็จ จึงยังไม่พัฒนา/รันขั้นประเมินEVALใหม่ ไม่เปิดEVALscore/labelsเพื่อคำนวณFPR/Recall/F1ของcandidate และไม่ปรับcutย้อนหลังให้ผ่าน ขั้นถัดไปเป็นงานประเมินแยกตามprotocol โดยคงprimary36/anchorA-source2CAL4/practical30CAL2และguardsครบ Classhead37คงเดิมจึงไม่แก้closedtypeF1ด้วยthresholdอย่างเดียว

ห้ามรันcalibrateทับโฟลเดอร์ที่ตรึงแล้วหรือเปลี่ยนsource/protocol/decisionlockเพื่อปรับผล เก็บoldcandidate_protocol_lock.jsonที่เป็นdeclarationก่อนรันตามเดิม สถานะที่คำนวณจริงให้อ้างCALcompletionและcurrentdocumentrevisionนี้

## เอกสารและการตรวจรับ

อัปเดตHistorychat/SummarySimple40/สถานะ/ดัชนีรวม12documents และlatestrevisionpointer โดยเก็บฉบับก่อนหน้า13ไฟล์ไว้ใน `results/cal_tail_protocol_v40/revisions/stage_B_CAL_001/documentation_before/` ไม่แก้oldmanifests/oldsource/resultsขั้นAหรือimplementation

ใช้ [latestrevisionpointer](../../results/cal_tail_protocol_v40/LATEST_DOCUMENT_REVISION.json) และ [currentbindings](../../results/cal_tail_protocol_v40/revisions/stage_B_CAL_001/current_document_bindings.json) Historicalverifiersตรึงสถานะก่อนคำนวณและdoceditionเดิม ใช้finalverifierrevisionนี้ที่resolvearchivesตามSHA ไม่แก้oldrecordsให้รับฉบับใหม่ ข้อมูล/คะแนน/โมเดล/sourceยังตรวจlivefiles

```powershell
Set-Location -LiteralPath 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 results/cal_tail_protocol_v40/revisions/stage_B_CAL_001/final_verify.py
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py -m src.diagnostics.cal_group_stress_v40.run verify-cuts
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-docs
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-layout
```

รันทีละคำสั่ง ไม่รันproject.pyพร้อมกัน ทุกการทดลองต้องอัปเดตHistorychatและSummarySimpleพร้อมเก็บpreviouseditions/oldresultsครบ
