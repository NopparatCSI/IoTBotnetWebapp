# ส่งต่องานรุ่น40 หลังข้อ1–2 — 28 ตุลาคม 2026

## สถานะ

รุ่นฝึกล่าสุดยัง37 งานวินิจฉัยล่าสุด40ขั้นAเสร็จแล้ว reference10เดิม ขั้นBมีcandidateprotocolและdecisionlockแล้ว **ยังไม่สร้างrunnerขั้นB/หาcandidatecut/ประเมินEVAL** ไม่ฝึกหรือpredictใหม่ ไม่สุ่มเพิ่ม ไม่เปลี่ยนdataset/AE/selector/โมเดล/officialcuts ไม่เปิดouter4

ผู้ใช้กำหนดให้ทุกครั้งที่ทดลองต้องอัปเดตHistorychatที่ [บันทึกประวัติหลัก](../history/MODEL_DEVELOPMENT_HISTORY_TH.md) และSummarySimpleของรุ่นนั้น พร้อมเก็บpreviouseditionsและผลเก่าทั้งหมด

## อ่านก่อนทำต่อ

1. [SummarySimple40](../../results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md) และ [รายงานละเอียด](../../results/cal_tail_protocol_v40/DIAGNOSTIC_REPORT_TH.md)
2. [กติกาวินิจฉัยขั้นA](../protocols/CAL_TAIL_INFLUENCE_V40_DIAGNOSTIC_TH.md)
3. [Protocolcandidateขั้นB](../protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) และ [decisionlock](../../results/cal_tail_protocol_v40/candidate_protocol_lock.json)
4. [งานถัดไป](../../results/cal_tail_protocol_v40/NEXT_STEP_TH.md)

## หลักฐานขั้นA

ใช้24sourceCALscores36/37และ15,000draws/600,000blockrecords39เดิม ไม่มีRNGหรือcutใหม่ ตรวจ13deterministictests, 600,000marginidentities, 589,592cut-raiseidentitiesเฉพาะvalidblocks และ720independentrawrowchecksผ่าน ตรึง354inputSHAก่อน–หลัง

supportinvalidเดิม0/2122/2151ในfoldกันEcobee/Ennio/SimpleHome เกิดจากsourceEcobeeCALในสองfoldหลัง ไม่ใช่heldEVAL ไม่dropblock/ลดsupport/normalizeหรือสุ่มเพิ่ม

Variancepartitioncut37ระหว่างexactbinding-sets/ภายในsetsเท่ากับ59.23%/40.77%, 8.48%/91.52%, 60.82%/39.18%ตามสามfold เป็นarithmeticassociationไม่ใช่causalattribution โดยwithin-setหมายถึงภายในแต่ละชุดที่เหมือนกัน ไม่ใช่เฉพาะofficialbindingsetเดิม

ที่officialcut37เดิมมี1/2/10กลุ่มซึ่งเพิ่มหนึ่งcopyแล้วเกินbudget1แถว: SimpleHomeblock3ในสองfoldแรก(N1541,FP14,budget15; กลุ่ม2แถว) และEcobeeblock2ในfoldสุดท้าย(N1040,FP10,budget10; กลุ่ม1แถว) เป็นlocalfragilityของจุดตัดที่nominalผ่านกฎอยู่แล้ว ไม่ใช่budgetbug

## Candidateที่เตรียมไว้

Candidateเดียวคือone-extra-global-input-groupfeasibilityguard ใช้โมเดล37เดิม กำหนดcutให้ผ่านnominalและstressm_g=2ของกลุ่มเดียว โดยกลุ่มอื่นm=1 ร่วมกันข้ามsource/blocks คง1%budget/1000originalrows/max20blocks/nextafter/>= เลือกminimumfeasiblecutจากobservedscorelevels ไม่ใช้bootstrapmedian/upperendpointหรือcut36floor

Severityคงหนึ่งextra-copy/หนึ่งกลุ่ม ไม่มีgrid การเพิ่มcopyเป็นstressไม่ใช่CALอิสระเพิ่ม และไม่แก้supportinstabilityของ39 ไม่รับรองheldFPR/Recallหรือconfidencecoverage Candidateอาจเพิ่มcutและFN จึงต้องคงprimary36/anchorA-source2CAL4/practical30CAL2และguardsเดิมทั้งหมด Classheadคงเดิมจึงไม่แก้closedtypeF1จากthresholdอย่างเดียว

## การรักษาผลและตรวจรับ

ผล39และsource/manifestเก่าไม่แก้ เอกสารสถานะ/History/ดัชนี10ไฟล์มีฉบับก่อนหน้าใน `results/cal_tail_protocol_v40/documentation_before/` และbindingsสายใหม่ อ่าน [รายการแก้เอกสาร](../../results/cal_tail_protocol_v40/documentation_updates.json) และ [currentbindings](../../results/cal_tail_protocol_v40/current_document_bindings.json)

Historicalverifiersรุ่นเก่าผูกlive-documenteditionก่อนหน้า ใช้finalverifier40ที่resolvehistoricaldocumenthashจากarchives39/40ตามSHA ไม่แก้manifestเก่าให้ยอมรับเอกสารใหม่ ข้อมูล/โมเดล/คะแนน/sourceทุกอย่างยังตรวจจากlivefiles

```powershell
Set-Location -LiteralPath 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 results/cal_tail_protocol_v40/final_verify.py
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-docs
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-layout
```

รันทีละคำสั่ง ไม่รันproject.pyพร้อมกัน ไม่รันprepare/run40ทับผลที่เสร็จ และไม่เริ่มขั้นBโดยเข้าใจว่าคำสั่งข้อ1–2อนุญาตประเมินcandidateแล้ว
