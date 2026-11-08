> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7/SUMMARY_SIMPLE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# สรุปข้อ2: ทดลองปรับRFให้ใบต้นไม้ใหญ่ขึ้น

**ทดลองข้อ2เสร็จแล้วในขอบเขตนำร่อง1fold** ยังไม่มีcandidate/referenceผ่านเกณฑ์ครบในทั้งสองแขน จึงยังไม่แทนโมเดลเดิมและไม่ขยายหลายseeds ยังไม่ถือว่าหัวข้อความเสถียรเสร็จ

ทั้งค่า5และ20ทำให้FPและFNรวมสูงกว่าbaselineในpilotนี้ แม้worstFPRบางกรณีลดลงเล็กน้อย จึงยังไม่มีหลักฐานให้เพิ่มleafต่อหรือใช้แทนรุ่นเดิม

ปรับเพียงจำนวนตัวอย่างขั้นต่ำในใบต้นไม้จากเดิม1เป็น5และ20 คงแถวฝึก3อุปกรณ์/115features/300trees/พารามิเตอร์อื่นและวิธีเลือกจุดตัดเดิม ประเมินครบ20คู่ทิศทางในfold04/seed44 ใช้โมเดลใหม่40ตัวและคะแนนใหม่80ชุด พร้อมผลตัวเทียบเดิม

| โมเดล / รุ่น | FPRเฉลี่ยheld | FPRdeviceแย่ที่สุด | คู่ที่FPRเกิน1.2% | โจมตีที่พลาดซ้ำตามการหมุน |
|---|---:|---:|---:|---:|
| Binary / เดิม leaf1 | 8.59% | 64.92% | 7/20 | 1,708 |
| Binary / weighted เดิม | 7.99% | 64.94% | 8/20 | 1,649 |
| Binary / leaf5 | 9.59% | 64.58% | 9/20 | 2,011 |
| Binary / leaf20 | 9.22% | 64.74% | 8/20 | 2,470 |
| RF11 / เดิม leaf1 | 8.52% | 64.58% | 9/20 | 2,209 |
| RF11 / weighted เดิม | 8.07% | 64.03% | 10/20 | 2,101 |
| RF11 / leaf5 | 9.07% | 64.13% | 9/20 | 2,331 |
| RF11 / leaf20 | 9.12% | 61.93% | 9/20 | 2,476 |

ค่าด้านบนเป็นโมเดลย่อยfit3 ไม่ใช่โมเดลเต็มfit5 แต่ละแถวใช้ข้อมูลheldเดิมซ้ำ4calrotations จำนวนตรวจพลาดจึงไม่ใช่จำนวนเหตุการณ์อิสระ Weightedเดิมเป็นข้อมูลประกอบ การเทียบผลของการเพิ่มleafโดยตรงใช้baselineเดิมที่ไม่เพิ่มweights

## เปลี่ยนจากbaselineอย่างไร

- Binary / leaf5: FPRเฉลี่ยเปลี่ยน+1.01pp, FP+8,012, FN+303; worst-device FPRเปลี่ยน-0.34pp
- Binary / leaf20: FPRเฉลี่ยเปลี่ยน+0.63pp, FP+5,009, FN+762; worst-device FPRเปลี่ยน-0.18pp
- RF11 / leaf5: FPRเฉลี่ยเปลี่ยน+0.56pp, FP+3,452, FN+122; worst-device FPRเปลี่ยน-0.45pp
- RF11 / leaf20: FPRเฉลี่ยเปลี่ยน+0.61pp, FP+3,546, FN+267; worst-device FPRเปลี่ยน-2.64pp

## ผ่านเกณฑ์ครบหรือไม่

| โมเดล / รุ่น | ผ่านครบ | เงื่อนไขที่ยังไม่ผ่าน |
|---|---|---|
| Binary / เดิม leaf1 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง |
| Binary / weighted เดิม | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| Binary / leaf5 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| Binary / leaf20 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| RF11 / เดิม leaf1 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง |
| RF11 / weighted เดิม | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| RF11 / leaf5 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| RF11 / leaf20 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |

การที่ค่าเฉลี่ยดีขึ้นไม่ได้ชดเชยการเตือนผิดบางอุปกรณ์หรือRecallกลุ่มinputไม่ซ้ำที่ลดลง โมเดลต้องผ่านทุกเงื่อนไขเดิมก่อนจึงเลือกได้

## ขั้นต่อไป

แนะนำวิเคราะห์คู่ **Danmini→Ennio** ที่เพิ่มเตือนผิดมากที่สุด และ **Ecobee→Ennio** ที่ยังเตือนผิดสูง จากคะแนนและfeaturesที่มีอยู่ก่อน เปรียบเทียบข้อมูลปกติต้นทาง/ปลายทางกับcommonTCPUDP และตรวจแถวที่เตือนผิด เพื่อเลือกปัจจัยปรับคะแนนหรือวิธีฝึกจากหลักฐาน ไม่เพิ่มleafหรือขยายหลายseedsต่อโดยยังไม่แก้สาเหตุ

Datasetครบ9อุปกรณ์และไม่เปลี่ยน โมเดล/ผลเดิม AE และthresholdเดิมคงเดิม ไม่ประเมินoutertestเพิ่ม การทดลองนี้มีโมเดลย่อยใหม่40ตัวแยกโฟลเดอร์

[รายงานละเอียดพร้อมกราฟและTCP/UDP AUC](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_leaf_v7/EXPERIMENT_REPORT_TH.md) · [protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_LEAF_V7_PROTOCOL_TH.md) · ผลตรวจซ้ำในintegrity.json
