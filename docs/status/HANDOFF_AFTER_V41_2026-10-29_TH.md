# ส่งต่องานหลังรุ่น41ข้อ2เสร็จ


29ตุลาคม2026 · ข้อ2เสร็จแล้ว: พัฒนาโปรแกรม ผ่าน28synthetic testsก่อนfreeze และรัน CAL-only พร้อมauditอิสระครบ รุ่นวินิจฉัยล่าสุด41 รุ่นฝึกล่าสุด37 และ reference10เดิม ไม่มีcandidateใหม่

ทวน120originalblockcutsและ24leave-CAL-sourceกรณีตรงรุ่น38ทุกค่า ผลส่วนนี้เป็นการตรวจรับหลักฐานเก่า ไม่ใช่การค้นพบใหม่ รุ่น36ยัง0/12กรณีเกินเพดาน1.2%/2%; รุ่น37ยัง1/12กรณีเดิม คือ inner_00/กันSimpleHome1003ออกจากCAL

ส่วนเพิ่มพบกลุ่มinputซ้ำกับCALอีก3sourcesใน5จาก12source-fold settings (10จาก24กรณีเมื่อแยกสองโมเดล) มีเพียง4–8แถว/1–3กลุ่มในกรณีที่ไม่ว่าง อีก7settingsไม่มี sharedgroup ทุกsharedstratumมีsupportต่ำกว่า1000 เก็บemptyเป็นnull ไม่แทนด้วยอัตราศูนย์

| ส่วนของSimpleHomeกรณีเดิม | จำนวนแถว | กลุ่มinput | FPแถว | FPR | FPpatterns | pattern FPR |
|---|---:|---:|---:|---:|---:|---:|
| all | 7703 | 7100 | 217 | 2.8171% | 185 | 2.6056% |
| shared | 4 | 2 | 2 | 50.0000% | 1 | 50.0000% |
| source_specific | 7699 | 7098 | 215 | 2.7926% | 184 | 2.5923% |

กรณีเดิมที่ไม่ผ่าน (V37/inner_00/กันSimpleHomeออกจากCAL) ที่diagnostic cut=0.3666710635120975: FP217/7703แถว, FPR2.8171%, worstblock3.3095% แยกเป็น source-specific FP215/7699แถว (2.7926%; 184/7098patterns) และ shared FP2/4แถว (1/2patterns; low support)

FP215จาก217แถวหรือ99.08%อยู่ในsource-specific แต่แถวส่วนนี้ก็มี99.948%ของข้อมูลกรณีนั้นอยู่แล้ว จึงเป็นคำอธิบายองค์ประกอบ ไม่พิสูจน์ว่ากลุ่มเฉพาะsourceมีความเสี่ยงสูงกว่า/เป็นสาเหตุของFP หรือการลบกลุ่มซ้ำจะช่วยได้ sharedมีข้อมูลน้อยเกินไปสำหรับข้อสรุปเปรียบเทียบความเสี่ยง

อ่าน24cachedsourceCALscoresของ36/37และmetadataเดิมเท่านั้น ตรวจ432partition rows/216paired deltas พร้อมJSON–CSV/empty/low-support/row-patternidentities ใช้cut38เดิมทุกstratum ไม่มี EVAL/FIT/outer4/model/rawfeature loader ไม่fit/predict/สุ่ม/เปลี่ยนdataset/selector/AE/officialcuts/reference ไม่ลบsharedgroupsออกจากCAL

Sourceที่กันออกจากCALยังอยู่ในFIT จึงไม่ใช่unseen-model-devicevalidation และ source-specificหมายถึงไม่อยู่ในCAL3sourcesที่เหลือเท่านั้น ไม่วัดattackRecall/F1หรือยืนยันheldFPRใหม่ กรณีต่างๆซ้ำ/สัมพันธ์กัน ห้ามรวมFPของ24casesเป็นbenchmarkอิสระหรือทำCI/p-valueจากจำนวนcase ผล paired36→37รวมทั้งความต่างคะแนนและdiagnosticcutของแต่ละโมเดล ไม่ใช่ผลselectorล้วน

ขั้นต่อไป: ปิดงาน41ตามขอบเขตและคงreference10 ข้อมูลที่เพิ่มช่วยอธิบายpartition แต่ยังไม่รองรับcalibrationcandidateใหม่ ไม่ยกcut/ลบกลุ่ม/ผ่อนguardsหรือขยายseeds/folds/เปิดouter4อัตโนมัติ หากพัฒนาต่อ ต้องกำหนดสมมติฐานและprotocolใหม่ให้ตรงเป้าหมายใช้งาน รวมถึงจะมีCALปกติอิสระของเครื่องใหม่ได้หรือไม่ ห้ามย้ายheldEVALเดิมมาเป็นCAL งานใหม่ดังกล่าวยังไม่เริ่ม

[รายงานรุ่น41](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/revisions/analysis_001/DIAGNOSTIC_REPORT_TH.md) · [ผลตรวจอิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/analysis_001/independent_audit.json) · [protocolเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [ผล38ที่นำมาใช้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/CAL_leave_source_sensitivity.json)

[โปรแกรมที่ตรึงแล้ว](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_source_transfer_v41/README.md)
