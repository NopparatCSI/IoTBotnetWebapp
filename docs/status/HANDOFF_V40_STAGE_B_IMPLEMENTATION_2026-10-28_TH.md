# ส่งต่องานหลังตรวจรับโปรแกรมรุ่น40ขั้นBข้อ1

วันที่28ตุลาคม2026 · **ข้อ1เสร็จ พร้อมข้อ2เฉพาะCAL แต่ยังไม่เริ่มคำนวณcandidatecut**

## สถานะ

โมเดลฝึกล่าสุด37, reference10, งานวินิจฉัย40ขั้นAเสร็จแล้ว ขั้นBมีprotocolและimplementationตรวจรับผ่าน33tests แต่ยังไม่มีcandidatecut/ผลEVALใหม่ จำนวนrealCALcutsearchcalls=0 และไม่มี `results/cal_tail_protocol_v40/stage_B_candidate_001/`

ผู้ใช้รอบนี้อนุญาตเฉพาะพัฒนา/ตรวจโปรแกรมข้อ1 แล้วแจ้งความพร้อมข้อ2 ไม่ได้สั่งคำนวณcutจริงหรือประเมินEVAL ไม่สุ่ม/fit/predictใหม่ ไม่แก้dataset/selector/AE/โมเดล/officialcuts/outer4

## หลักฐานและวิธีตรวจ

- [SummarySimple40ปัจจุบัน](../../results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md)
- [รายงานตรวจรับ](../../results/cal_tail_protocol_v40/stage_B_implementation_001/READINESS_REPORT_TH.md), [tests](../../results/cal_tail_protocol_v40/stage_B_implementation_001/unit_tests.txt), [lock](../../results/cal_tail_protocol_v40/stage_B_implementation_001/implementation_lock.json)
- [Protocolเดิมที่ล็อก](../protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) และ [คู่มือโค้ด](../../src/diagnostics/cal_group_stress_v40/README.md)

Binaryminimum-feasibilitysolverทวนกับexpandedrowsและindependentdescendingrank ตรวจone-extra-whole-groupร่วมข้ามsource/blocks, nominal+ทุกg, exactties/nextafter/>=, งบตามNใหม่, support999/1000, degeneratecandidate, allowlist/EVAL/traversal/outputpreservation

อ่านCAL37จริง12scorebundlesเพื่อตรวจmetadata/roles/sourceexclusion/groupuniverse/60nominalFPbudgetsที่cut37เดิมเท่านั้น ไม่หาcandidatecutบนข้อมูลจริง Real-dataexecutiongateปิดทั้งsolverและauditระหว่างcheck และเปิดเฉพาะfuturecommand `calibrate`

## การรักษาเอกสารและผลเดิม

rootSummarySimple40และNEXT_STEPถูกปรับเป็นฉบับปัจจุบัน โดยเก็บbytesฉบับขั้นAและเอกสารรวม12ไฟล์ไว้ใน `results/cal_tail_protocol_v40/revisions/stage_B_implementation_001/documentation_before/` ไม่แก้manifest/source/ผลขั้นAหรือ39เก่า ใช้ [latestrevisionpointer](../../results/cal_tail_protocol_v40/LATEST_DOCUMENT_REVISION.json) และ [currentbindingsใหม่](../../results/cal_tail_protocol_v40/revisions/stage_B_implementation_001/current_document_bindings.json)

Historicalverifiersผูกlive-documenteditionก่อนหน้า จึงใช้finalverifierของrevisionนี้ที่resolvearchivesตามSHA ไม่แก้oldmanifestให้ยอมรับฉบับใหม่ ข้อมูล/คะแนน/โมเดล/sourceยังตรวจจากlivefiles ส่วนHistorychat/SummarySimpleเดิมตรวจจากฉบับที่เก็บไว้

```powershell
Set-Location -LiteralPath 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 results/cal_tail_protocol_v40/revisions/stage_B_implementation_001/final_verify.py
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py -m src.diagnostics.cal_group_stress_v40.run verify
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-docs
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-layout
```

รันทีละคำสั่ง ห้ามรันproject.pyพร้อมกัน

## ข้อ2ในอนาคต

ตรวจacceptededitionSHAก่อน แล้วจึงคำนวณ3candidatefoldcuts/60robustblockcutsจาก12CAL37bundlesเดิม ตรึงCAL_CUTOFF_MANIFESTหลังauditทุกnominal/globalgroupstressก่อนEVAL ไม่ใช้median/upperbootstrapendpointหรือcut36floor

หากcutเหมือนเดิมทั้ง3foldให้รายงานdegenerate ไม่เปิดEVALใหม่เพื่อค้นผลต่าง ขั้นประเมินEVALเป็นงานแยก คงprimary36/anchorA-source2CAL4/practical30CAL2และFPR/Recall/F1/supportguardsเดิมครบ ไม่มีauto-promote Classhead37คงเดิมจึงไม่แก้closedtypeF1ด้วยthresholdอย่างเดียว

ทุกครั้งที่ทดลองต้องอัปเดตHistorychatและSummarySimpleของรุ่นนั้นพร้อมเก็บpreviouseditions/oldresultsครบ
