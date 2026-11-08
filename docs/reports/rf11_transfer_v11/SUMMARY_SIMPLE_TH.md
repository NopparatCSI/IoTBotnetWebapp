> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/SUMMARY_SIMPLE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ตรวจคะแนนและการถ่ายโอนจุดตัด RF11mask — รุ่น11

**ข้อสรุป:** RF11maskมีช่วงผ่านcomponentcountconstraintsร่วมsource/target/Recallได้14/20คู่ อีก5คู่ติดการทับซ้อนของคะแนนและ1คู่ติดsourcebudget จึงยังแก้ให้ผ่านครบด้วยcutoffอย่างเดียวไม่ได้ อ่าน [การตีความและข้อเสนอถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf11_transfer_v11/INTERPRETATION_TH.md)


**ตรวจเสร็จแล้ว** RF11mask20คู่เทียบbaseline20คู่ ใช้40ชุดคะแนนเดิมในfold04/seed44 ไม่มีfit/inferenceใหม่ ไม่เปลี่ยนcutoffใช้งาน

**ผลเรื่องจุดตัด:** มีบางคู่ที่ไม่มีจุดตัดใดบนคะแนนชุดนี้ที่ผ่านทั้งtargetFPcountsและRecallcountguardsพร้อมกัน จึงไม่ควรคาดว่าเปลี่ยนจุดตัดอย่างเดียวจะทำให้ครบทุกเกณฑ์ และบางคู่มีความขัดแย้งเพิ่มเมื่อบังคับsourcebudgetเดิมร่วมด้วย ข้อพิสูจน์จำกัดเฉพาะคะแนน/แถว/เงื่อนไขที่วัดนี้ ไม่ได้บอกว่าโมเดลอื่นทำไม่ได้

## สี่คู่ที่มีปัญหาเด่น

เปรียบเทียบsourcecutoffเดิมกับtarget-gateoracle: จุดตัดต่ำสุดจากbenigntargetที่คุมFPRรายdevice<=1.2%/ทุกblock<=2% เพื่อดูขีดจำกัดเชิงวินิจฉัย **oracleใช้ข้อมูลปลายทางชุดเดียวกับที่วัดผล ห้ามนำไปอ้างเป็นวิธีdeployหรือผลทดสอบอิสระ**

| คู่/โมเดล | cutoffเดิม→targetoracle | target FPRเดิม→oracle | commonTCPพบก่อน→หลัง | commonUDPพบก่อน→หลัง | sourceblocksที่เกิน1%เมื่อใช้oracle |
|---|---:|---:|---:|---:|---:|
| Danmini→Samsung / baseline | 0.050000→0.260000 | 6.18%→0.96% | 87/87→70/87 | 99/103→73/103 | 0/5 |
| Danmini→Samsung / mask_mih | 0.083333→0.366667 | 6.09%→0.81% | 84/87→78/87 | 100/103→81/103 | 0/5 |
| Danmini→SimpleHome1003 / baseline | 0.046667→0.073333 | 2.28%→1.16% | 82/85→78/85 | 95/99→91/99 | 0/5 |
| Danmini→SimpleHome1003 / mask_mih | 0.116667→0.510000 | 5.61%→0.64% | 80/85→70/85 | 95/99→60/99 | 0/5 |
| SimpleHome1003→Danmini / baseline | 0.086667→0.033333 | 0.32%→0.95% | 78/85→82/85 | 91/102→98/102 | 5/5 |
| SimpleHome1003→Danmini / mask_mih | 0.576667→0.096667 | 0.00%→0.72% | 71/85→80/85 | 62/102→98/102 | 5/5 |
| SimpleHome1003→Ecobee / baseline | 0.106667→0.146667 | 2.62%→1.18% | 79/86→73/86 | 86/103→79/103 | 0/5 |
| SimpleHome1003→Ecobee / mask_mih | 0.620000→0.223333 | 0.00%→1.11% | 71/86→75/86 | 66/103→83/103 | 5/5 |

commonใช้cohort115featuresเดิม ส่วนกลุ่มที่ยังไม่ซ้ำหลังmaskจริงรายงานแยกในpolicy_summary.csvที่prefixeffective_ ตัวเลขเป็นแถวซ้ำข้ามโมเดล ไม่ใช่เหตุการณ์อิสระ

## มีช่วงจุดตัดที่ทำได้หรือไม่

| family | ผ่านtargetcounts+Recallcountsได้ | เพิ่มsourcebudgetแล้วยังทำได้ | target+Recallไม่มีช่วง | มีช่วงtargetแต่ติดsource |
|---|---:|---:|---:|---:|
| baseline | 10/20 | 10/20 | 10/20 | 0/20 |
| mask_mih | 15/20 | 14/20 | 5/20 | 1/20 |

Recallcountguardsอ้างbaselineเดิมและยอมเสียfloor(1%×n)ต่อattackclass/overall/actual-unmatched/common-unmatched (noveln>=20) ถ้ามีช่วงยังไม่รับรองglobalmacroRecallgateหรือเลือกโมเดลผ่านทุกข้อ; ถ้าไม่มีช่วงแปลว่าจุดตัดตัวเดียวบนscoresนี้แก้componentconstraintsพร้อมกันไม่ได้

อ่าน [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf11_transfer_v11/DIAGNOSTIC_REPORT_TH.md), [ผลทุกpolicy](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/policy_summary.csv), [ขอบเขตทุกคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/threshold_bounds.csv), [ข้อจำกัดรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/recall_constraints.csv) และ [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/integrity.json)

ยังไม่ปิดหัวข้อความเสถียร ไม่แก้dataset/labels/115features/AE/โมเดล/cutoffเดิม ไม่เปิดoutertest และไม่เริ่มฝึกหรือทดลองเลือกcutoffจริงต่ออัตโนมัติ
