# ส่งต่องานหลัง CAL group bootstrap รุ่น39 — 28 ตุลาคม 2026

## สถานะที่ต้องแยก

- รุ่นฝึกล่าสุดยังเป็น37; งานวินิจฉัยที่เสร็จล่าสุดคือ39; referenceยังเป็น10; coverage24ยังเป็นตัวทดลอง
- รุ่น39ไม่มีfit/predict/โมเดลใหม่หรือofficialcutใหม่ ไม่เปลี่ยนdataset/AE/selector/reference ไม่เปิดouter4validation/test และไม่ใช้EVALเลือกcut/policy
- ผู้ใช้กำหนดว่า **ทุกครั้งที่ทดลองต้องอัปเดตHistorychatและSummarySimpleของรุ่นนั้น** Historychatจริงของโปรเจกต์คือ [MODEL_DEVELOPMENT_HISTORY_TH.md](../history/MODEL_DEVELOPMENT_HISTORY_TH.md) ไม่มีไฟล์Historychatแยกชื่อเดิมที่พบ เก็บSummarySimpleและผลรุ่นเก่าครบ

## สิ่งที่ทำและผลจริง

อ่าน [สรุปรุ่น39](../../results/cal_group_bootstrap_v39/SUMMARY_SIMPLE_TH.md), [รายงานพร้อมกราฟ](../../results/cal_group_bootstrap_v39/DIAGNOSTIC_REPORT_TH.md) และ [protocol](../protocols/CAL_GROUP_BOOTSTRAP_V39_PROTOCOL_TH.md) ก่อนทำต่อ

Implementationผ่าน42synthetictests/9รุ่น38regressiontests; baselineคืน6cuts/120blocksและbindingsตรงทุกบิต จากนั้นรันตามseed/runtime/source/inputlocksเดิม โดยตรึง15,000pairedmultinomialdraws (5,000ต่อfold) ทั้งหมดก่อนderivedcut ใช้24cachedsourceCALscores รุ่น36/37และglobalinputgroups85featuresเดิม ไม่ทำนายใหม่ Auditทวน600,000blockrecords/RNGทุกdraw/weightedFPbudget/pairedmasks/quantiles/bindingdenominatorsผ่าน

| Foldกันเครื่อง | Valid/5,000 | Invalid | ช่วงq2.5–q97.5ของcut37 | Support unstable |
|---|---:|---:|---|---|
| Ecobee | 5,000 | 0 | 0.456667–0.583333 | ไม่มี |
| Ennio | 2,878 | 2,122 | 0.326667–0.606667 | มี |
| SimpleHome1003 | 2,849 | 2,151 | 0.380188–0.670000 | มี |

ช่วงเป็นvalid-only conditionalbootstrap ไม่ใช่FPR/95%coverageบนเครื่องใหม่ รอบinvalidของสองfoldหลังเกิดจากsourceCALของEcobeeที่supportหลังสุ่มต่ำกว่า1,000 ไม่ใช่การเอาheldEnnio/SimpleHomeมาสุ่มเป็นCAL เก็บinvalidทั้งหมด ไม่สุ่มทดแทน/normalize/ทิ้งblock/ผ่อนขั้นต่ำ

Pairedintervalของcut37−36คร่อมศูนย์ทั้งสามfold แม้ส่วนใหญ่37ต่ำกว่า36 ไม่มีการเลือกmedian/ปลายบนไปใช้กับheld ผลไม่ได้พิสูจน์ว่าลดFPหรือผ่านRecall/F1guards Source/blockstressรุ่น38เป็นหลักฐานเดิม sourceที่กันจากCALยังอยู่ในFIT ไม่ใช่unseen-model-devicevalidation

## เอกสารและหลักฐาน

ข้อมูลคำนวณตรึงใน `results/cal_group_bootstrap_v39/run_001/` ห้ามรันgenerate/analyze/auditทับ ห้ามแก้draws/score/cut/manifest/sourceที่ล็อกแล้ว

- [Run completion](../../results/cal_group_bootstrap_v39/run_001/completion.json) และ [run manifest](../../results/cal_group_bootstrap_v39/run_001/REPORT_MANIFEST.json)
- [Implementation lock](../../results/cal_group_bootstrap_v39/implementation_001/implementation_lock.json) และ [input inventory](../../results/cal_group_bootstrap_v39/preparation/input_inventory.json)
- [ฉบับเอกสารก่อนปรับ](../../results/cal_group_bootstrap_v39/documentation_revision_before.json), [รายการแก้ไข](../../results/cal_group_bootstrap_v39/documentation_updates.json), [current bindingsรุ่น39](../../results/cal_group_bootstrap_v39/current_document_bindings.json)

เอกสารสถานะ/History/ดัชนี10ไฟล์ถูกอัปเดตหลังrun auditเสร็จ โดยเก็บbytesฉบับก่อนหน้าใน `results/cal_group_bootstrap_v39/documentation_before/` และสร้างbindingsสายใหม่ ไม่แก้manifest/bindingsรุ่น38หรือผลเก่า Parenthashes1,347ไฟล์ตรวจตรงก่อนpublish; หลังpublishตรวจฉบับเดิมของ10documentsจากarchive ส่วนข้อมูล/โมเดล/คะแนน/source/oldmanifestsยังตรวจจากlivefiles

Historicalverifiersของรุ่น38และimplementation39ตรึงlive-documenteditionเก่า จึงไม่ใช้ความต่างของHistoryฉบับใหม่เป็นเหตุแก้manifestเก่า ใช้finalverifierรุ่น39ที่resolveฉบับเอกสารก่อนหน้าตามrevisionrecord:

```powershell
Set-Location -LiteralPath 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 results/cal_group_bootstrap_v39/final_verify.py
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-docs
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py --check-layout
```

รันทีละคำสั่ง ไม่เปิดproject.pyสองงานพร้อมกัน launcherมีtemporarylegacyaliases

## งานถัดไปที่ยังไม่เริ่ม

ดู [NEXT_STEP_TH.md](../../results/cal_group_bootstrap_v39/NEXT_STEP_TH.md) ก่อนออกแบบcalibrationcandidateจากsource-onlyหลักฐานเป็นprotocolแยก ไม่ยกcutตามbootstrapหรือcut36floorโดยอัตโนมัติ คงprimary36/anchorA-source2CAL4/practical30CAL2และFPR/Recall/F1/supportguardsเดิมทั้งหมด หากใช้target-benignCALต้องประกาศprotocolใหม่และเก็บข้อมูลอิสระ ไม่ใช้heldEVALปัจจุบันย้อนหลัง

ยังไม่รับรองproduction ไม่ขยายหลายtrainingseeds/foldsเพียงเพราะbootstrapทำเสร็จ และยังไม่ได้เริ่มทดลองcandidateใหม่หลังรุ่น39
