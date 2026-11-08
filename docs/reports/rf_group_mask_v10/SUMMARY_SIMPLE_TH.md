> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/SUMMARY_SIMPLE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลองปิดกลุ่ม MI_dir/H — รุ่น10

**จุดที่ดีขึ้นชัดเจน:** RF11 FPRเฉลี่ย8.52→1.29%, commonTCPRecall59.11→87.42%, commonUDP53.16→76.73%, typeF1 94.66→98.25% แต่ยังมีworstcase/Recallรายคู่ไม่ผ่าน อ่าน [การตีความและงานถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_group_mask_v10/INTERPRETATION_TH.md) ก่อนตัดสินจากค่าเฉลี่ย


**ทดลองนำร่องเสร็จแล้ว** fold04/seed44 ฝึกใหม่20RF/40ชุดคะแนน ตรวจ20directionsต่อBinary/RF11 เทียบbaselineเดิมบนแถวเดียวกัน candidateยังไม่ผ่านเกณฑ์คุณภาพครบทั้งBinaryและRF11 จึงไม่เลือกแทนbaselineและไม่ขยายfolds/seedsในรอบนี้ หัวข้อความเสถียรยังไม่ปิด

ปิด30คอลัมน์MI_dir/Hด้วย0ในPipelineทดลองทั้งfitและscore ยังคง115คอลัมน์และค่าต้นฉบับในdataset อีก85คอลัมน์/actualtrainingrows/RFparamsคงเดิม

| โมเดล | FPRเฉลี่ยเท่ากัน5held | FPRแย่สุด | directionsเกิน1.2% | FPรวม* | FNรวม* |
|---|---:|---:|---:|---:|---:|
| Binary / baseline | 8.59% | 64.92% | 7/20 | 67,962 | 1,708 |
| Binary / mask_mih | 4.29% | 59.28% | 6/20 | 22,266 | 5,249 |
| RF11 / baseline | 8.52% | 64.58% | 9/20 | 66,224 | 2,209 |
| RF11 / mask_mih | 1.29% | 6.09% | 7/20 | 9,091 | 4,947 |

*FP/FNรวมเป็นผลประเมินซ้ำข้ามcalibrationrotations ไม่ใช่จำนวนเหตุการณ์หรือแถวอิสระใหม่

- Binary: FPเปลี่ยน-45,696, FNเปลี่ยน+3,541, FPRเฉลี่ยเปลี่ยน-4.30pp; candidateไม่ผ่านguardsครบ
- RF11: FPเปลี่ยน-57,133, FNเปลี่ยน+2,738, FPRเฉลี่ยเปลี่ยน-7.22pp; candidateไม่ผ่านguardsครบ

## ตรวจกลุ่ม input ไม่ซ้ำเดิม

ใช้กลุ่ม115featuresเดิมเพื่อเทียบbaselineตรงกัน ไม่เรียกว่าเป็นinputไม่ซ้ำหลังmask ผลหลังmaskจริงรายงานแยกในeffective_overlap.csv

| โมเดล | กลุ่ม | Recallเฉลี่ยเท่ากันheld | Recallแย่สุด | AUCเฉลี่ยheld |
|---|---|---:|---:|---:|
| Binary / baseline | gafgyt_tcp | 65.03% | 4.65% | 0.9421 |
| Binary / baseline | gafgyt_udp | 60.09% | 8.74% | 0.9347 |
| Binary / baseline | mirai_udpplain | 100.00% | 99.99% | 1.0000 |
| Binary / mask_mih | gafgyt_tcp | 87.01% | 72.94% | 0.9742 |
| Binary / mask_mih | gafgyt_udp | 76.71% | 46.46% | 0.9750 |
| Binary / mask_mih | mirai_udpplain | 99.94% | 99.66% | 1.0000 |
| RF11 / baseline | gafgyt_tcp | 59.11% | 0.00% | 0.9248 |
| RF11 / baseline | gafgyt_udp | 53.16% | 2.91% | 0.9091 |
| RF11 / baseline | mirai_udpplain | 100.00% | 99.98% | 1.0000 |
| RF11 / mask_mih | gafgyt_tcp | 87.42% | 75.58% | 0.9811 |
| RF11 / mask_mih | gafgyt_udp | 76.73% | 60.61% | 0.9808 |
| RF11 / mask_mih | mirai_udpplain | 99.95% | 99.68% | 1.0000 |

## ผ่านเกณฑ์หรือไม่

| โมเดล | eligible | guardsที่ยังไม่ผ่าน |
|---|---|---|
| Binary / baseline | ไม่ผ่าน | device_FPR, block_FPR |
| Binary / mask_mih | ไม่ผ่าน | device_FPR, block_FPR, actual_unmatched_recall, common_unmatched_recall |
| RF11 / baseline | ไม่ผ่าน | device_FPR, block_FPR |
| RF11 / mask_mih | ไม่ผ่าน | device_FPR, block_FPR, actual_unmatched_recall, common_unmatched_recall |

ขั้นถัดไปควรอ่านtradeoffและroutesที่เสียจากตารางpaired/classmetrics ร่วมกับeffectiveoverlap เพื่อแยกว่าการปิดกลุ่มนี้สูญเสียข้อมูลแยกคลาสมากเพียงใด แล้วกำหนดหนึ่งปัจจัยที่ปรับอิทธิพลอย่างจำกัดก่อนทดลองต่อ ไม่ถอดMI_dir/Hถาวรหรือแก้guardsย้อนหลัง

การทดลองนี้ทดสอบผลร่วมของการปิดMI_dir/Hกับการฝึกต้นไม้/เลือกจุดตัดใหม่ตามสูตรเดิม จึงไม่ใช่หลักฐานว่าfeatureใดตัวเดียวเป็นสาเหตุ และไม่ได้ยืนยันความเสถียรจากหนึ่งfold/seed

ไม่ได้แก้dataset/labels/featurecache/AE/โมเดลหรือcutoffใช้งานเดิม โมเดลทดลองแยกoutput และไม่เปิดoutertest

อ่าน [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_group_mask_v10/EXPERIMENT_REPORT_TH.md), [ผลรายdirection](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/route_summary.csv), [ผลรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/class_metrics.csv), [inputหลังmask](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/effective_overlap.csv) และ [ตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/integrity.json)
