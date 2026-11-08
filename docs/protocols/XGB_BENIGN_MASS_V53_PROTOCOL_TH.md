# รุ่น53 — ข้อ3 candidateเดียว benign loss mass ×10

30 ตุลาคม 2026 · ตรึงก่อนcandidateweights/features/score/training53 ผู้ใช้อนุญาตเดินตามแผนตามลำดับหลังreview50

51source-maxCALตกRecall จึงคงbaseline49depth6+pooledCALเดิม 52ยืนยันfullFITattackmass/benign≈10และINNERจริง≈14.24–14.35 ขณะที่geometrynear-zeroIQRจำกัดการเลือกselector จึงทดสอบสมมติฐานlossmassหนึ่งอย่าง ไม่อ้างสาเหตุFPหรือผลดีล่วงหน้า

Candidate: ใช้subsetweights44/47เดิม คูณเฉพาะbenignด้วย10 แล้วcanonicalfloat32→float64 attackweightsคงเดิมทุกค่า ไม่คำนวณclassweightsจากINNERใหม่ เป็นเป้าหมายfullFITbinaryweightmass1:1โดยโครงสร้าง10attackclasses มิใช่เลขที่ค้นจากDEV/EVAL INNERratioยัง≈1.424–1.435หลังคูณ ต้องบันทึกquantizedmassจริง ไม่เปลี่ยนdataset/rows/labels/groups/mask/features/selector

ฝึกcandidateใหม่3foldบนINNER_FIT47 depth6/300rounds/seed44/CPUhist1thread/runtime44/noearlystop พารามิเตอร์อื่นเหมือน49 ใช้control49depth6cachedscoresเดิมซึ่งฝึกINNER_FITเดียวกันแล้ว ไม่โหลดfullFIT44มาเป็นcontrol ไม่ฝึกcontrolซ้ำโดยไม่จำเป็น

ใช้purebenignPROXY_CAL47ตั้งpooledcut1%ตาม49 ตรึง3candidate models/CALscores/weights/CALcutsครบก่อนเปิดMODEL_DEVfeaturesของrunner53 BASELINEscores49และcandidateใช้metadataเดียวกัน ตรึงscoresก่อนคำนวณmetrics/decision เปรียบเทียบrow/pattern/closedmetricsโดยscalarอิสระ

เกณฑ์candidate: ทุกsourceFPR≤1.2%, mean12cellFPRลด, lostalertsรายclass/fold≤support//100, balancedmacroattackRecallลด≤.001, presentclosedF1ลด≤.01/fold, 11class≥20groupsทุกclass/normal≥100groups/source คงsupport/mixedlabels/irreduciblebounds ไม่ผ่อนrareclassguard ใช้guardเดียวกับ49เปลี่ยนเฉพาะแขนเทียบเป็นbaseline/benign10(ทั้งคู่depth6)

ทดสอบweightmapping/attackunchanged/float32roundtrip/positivefinite/immutability, readerroles/SHA/threecutproof/tamper, syntheticend-to-end3newmodels/nativepredict/save-load/CAL→DEV/pairedmetrics/decisionก่อนจริง ใช้learner48ที่ผ่าน75tests/300roundnativechecksแล้ว ไม่แก้sealedhelperเดิม

ถ้าตกปิดcandidate ไม่มีลองตัวคูณ/seed/depthอื่น หากผ่านเพียงeligibleสำหรับfullFITcandidateที่weightsเปลี่ยนจริง ต้องมีแผนofficialCAL/EVAL/confirmationแยก ไม่รันหรือpromoteอัตโนมัติ รอบนี้ไม่เปิดofficialCAL/EVAL/outer4หรือเปลี่ยนreference10/WebApp36 และDEVเดิมที่เห็น49–52แล้วเป็นdevelopment ไม่ใช่independentconfirmation

อัปเดตHistorychat/SummarySimple53/History/Statusพร้อมarchiveก่อนแก้ ผล51/52และbaseline49คงเดิมทั้งหมด
