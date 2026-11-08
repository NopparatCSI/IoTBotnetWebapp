> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/INTERPRETATION_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# การตีความผลรุ่น10และงานที่ควรทำต่อ

**แนวทางนี้ให้ผลบวกชัดในRF11 แต่ยังไม่ผ่านเกณฑ์ครบ** จึงควรเก็บเป็นcandidateวิจัยต่อ โดยยังไม่ใช้แทนbaseline ผลจากfold04/seed44เท่านั้น

| ตัววัด | RF11เดิม | RF11maskMI_dir/H |
|---|---:|---:|
| FPRเฉลี่ยเท่ากัน5held | 8.52% | 1.29% |
| FPRแย่สุดรายdevice | 64.58% | 6.09% |
| FPRแย่สุดรายblock | 88.61% | 12.20% |
| RecallcommonTCPเฉลี่ยheld | 59.11% | 87.42% |
| RecallcommonUDPเฉลี่ยheld | 53.16% | 76.73% |
| RF11present-classargmaxmacroF1เฉลี่ยheld | 94.66% | 98.25% |

นี่เป็นผลของการปิดกลุ่มร่วมกันทั้ง30featuresแล้วฝึกRFใหม่ พร้อมcalibrateตามสูตรเดิม ไม่ใช่การพิสูจน์สาเหตุของคอลัมน์ตัวเดียวหรือการบอกว่าทุกtaskควรลบกลุ่มนี้

## ผลที่ยังไม่ผ่าน

- RF11: deviceFPRยังเกิน1.2%ใน7/20directions และblockFPRเกิน2%ใน7/20directions เช่นDanmini→Samsung FPR6.09%,worstblock12.20% และDanmini→SimpleHome1003 FPR5.61%
- ค่าเฉลี่ยRecallcommonดีขึ้นแต่บางคู่ลดมาก: RF11/SimpleHome1003→Danmini commonUDPตรวจพบ91/102→62/102 หาย28.43pp; SimpleHome1003→Ecobee86/103→66/103 หาย19.42pp จึงไม่ผ่านguardที่ยอมเสียไม่เกิน1ppรายroute/class
- FNรวมของRF11เพิ่ม2,209→4,947 และBinary1,708→5,249 แม้GafgytTCP/UDPรวมลดลง เพราะMiraiและบางคลาสอื่นพลาดเพิ่ม ดูFN_class_changes.csv ตัวเลขรวมเป็นrepeatedevaluationsไม่ใช่uniqueincidents
- Binaryได้FPRเฉลี่ยดีขึ้น8.59→4.29% แต่กรณีDanmini→SimpleHome1003กลับแย่จาก1.02→59.28% และcommonTCP/UDP AUCคู่เดียวกันลด0.9899/0.9964→0.9202/0.8582 จึงมีปัญหาการแยกคะแนนจริงในคู่นี้ด้วย ไม่ควรใช้ค่าเฉลี่ยเลือกใช้Binarycandidate

## inputไม่ซ้ำหลังmask

cohortหลักคงเดิมเพื่อเทียบอย่างยุติธรรม แต่หลังmaskบางแถวจะตรงreference: commonTCPเดิม432แถวเหลือeffective-common429 และUDP507เหลือ497 (ไม่บวกซ้ำ4calrotations) ส่วนUDPplain250,063เหลือ164,076

การเพิ่มRecallTCP/UDPบนcohortเดิมเกิดในกลุ่มที่ส่วนใหญ่ยังไม่ตรงinputหลังmask อย่างไรก็ตามไม่อ้างว่าcohortเดิมทั้งหมดเป็นunseeninputของcandidate และไม่ใช้UDPplaincohortเดิมอ้างnovelperformanceหลังmaskโดยไม่แยกผลeffective

## แนะนำขั้นถัดไป

**ตรวจการถ่ายโอนจุดตัดจากคะแนนRF11maskที่บันทึกใหม่ก่อนทดลองปรับเพิ่มหรือขยายfolds/seeds** เน้นสองลักษณะปัญหา:

1. SourceDanmini→Samsung/SimpleHome1003: จุดตัดsource0.08333/0.11667ยังปล่อยFPปลายทางมาก ต้องดูbenignscore shiftและช่วงblockที่มีปัญหา
2. SourceSimpleHome1003→Danmini/Ecobee: จุดตัดcandidateสูง0.57667/0.62000 เทียบbaseline0.08667/0.10667 และcommonUDPRecallลดมาก แม้AUCcandidateUDPยัง0.9854/0.9803 จึงควรแยกscore rankingจากoperatingpointและตรวจคะแนนต้นทาง/ปลายทางก่อนเลือกวิธีcalibrationรุ่นถัดไป

ขั้นตรวจนี้ใช้โมเดล/คะแนนเดิม ไม่ต้องฝึกใหม่ ไม่เปลี่ยนcutoffใช้งานตามheldผลลัพธ์ การลองtarget-benignoracleถ้าจะทำต้องระบุdiagnosticonlyและใช้cohortซ้ำ ไม่อ้างเป็นวิธีdeploy ปัญหาไม่ได้ยืนยันว่าแก้ด้วยthresholdอย่างเดียวได้ทั้งหมด เพราะบางคู่AUCก็ลดลงด้วย

เมื่อกำหนดวิธีปรับจากหลักฐานแล้ว ค่อยตรึงหนึ่งปัจจัยและguardsเดิมก่อนทดลอง หากpilotผ่านครบจึงยืนยันหลายfolds/seeds หัวข้อความเสถียรยังไม่เสร็จ รอบนี้ไม่ได้เปิดการตรวจถัดไปหรือการฝึกรอบอื่นอัตโนมัติ

Dataset/labels/featurecache115คอลัมน์/AE/โมเดลและcutoffใช้งานเดิมคงเดิม โมเดลmaskอยู่ในnamespaceรุ่น10แยกไว้ ไม่เปิดoutertest
