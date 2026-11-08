> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/SUMMARY_SIMPLE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลอง RF11mask max_features0.30 — รุ่น12

**คำแนะนำ: คง RF11mask/sqrt เดิม ไม่เลือก0.30** เพราะลดFPRเฉลี่ยเพียง1.295→1.281% แต่FNรวมการประเมินซ้ำ4,947→56,728และF1ลด98.250→97.694% อ่าน [การตีความและรุ่นที่เลือกเก็บ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_max_features_v12/INTERPRETATION_TH.md)


**ทดลองเสร็จแล้ว** fold04/seed44 ฝึก10newRF11/20ชุดคะแนนครบ20directionsเทียบcurrentmaskและbaseline115เดิม คงRF11maskเดิมที่max_featuressqrtเป็นcandidateวิจัยหลัก รุ่น0.30ยังไม่ดีกว่าตามเงื่อนไขadvancementที่ตรึงไว้ ยังไม่มีfamilyผ่านเกณฑ์ครบ จึงไม่เลือกโมเดลใช้งานและไม่ขยายfolds/seedsในรอบนี้

เปลี่ยนRFmax_featuresจากsqrtเป็น0.30เพียงตัวเดียว คงmaskMI_dir/H30columns/actualtrainingrows/labels/115schema/RFparamsอื่นและseedเดิม

| รุ่น | FPRเฉลี่ยเท่ากันheld | FPRแย่สุดdevice | แย่สุดblock | FPรวม* | FNรวม* | present-classmacroF1 |
|---|---:|---:|---:|---:|---:|---:|
| baseline115 | 8.518% | 64.58% | 88.61% | 66,224 | 2,209 | 94.656% |
| mask / sqrt | 1.295% | 6.09% | 12.20% | 9,091 | 4,947 | 98.250% |
| mask / 0.30 | 1.281% | 5.49% | 11.51% | 8,833 | 56,728 | 97.694% |

*FP/FNรวมเป็นrepeatedevaluationsข้ามcalrotations ไม่ใช่uniqueincidents MacroF1เป็นการจำแนกชื่อclassที่มีข้อมูล ไม่ใช่detectionF1 และไม่ใช้แทนRecall/FPR

เทียบcurrentmask: FPRเฉลี่ยเปลี่ยน-0.014pp, FP-258, FN+51,781, typeF1-0.556pp

## กลุ่ม input ไม่ซ้ำ

common_unmatched=115float32cohortเดิม ส่วนeffective_common_unmatched=กลุ่มที่ยังไม่ตรงinputหลังmaskจริง ใช้กลุ่มeffectiveเดียวกันทั้งสามรุ่นเพื่อเทียบแถวตรงกัน baseline115ไม่ได้รับmaskในinference

| รุ่น | cohort | class | Recallเฉลี่ยheld | แย่สุดroute | AUCเฉลี่ยheld |
|---|---|---|---:|---:|---:|
| baseline115 | common_unmatched | gafgyt_tcp | 59.11% | 0.00% | 0.9248 |
| baseline115 | common_unmatched | gafgyt_udp | 53.16% | 2.91% | 0.9091 |
| baseline115 | common_unmatched | mirai_udpplain | 100.00% | 99.98% | 1.0000 |
| baseline115 | effective_common_unmatched | gafgyt_tcp | 59.07% | 0.00% | 0.9242 |
| baseline115 | effective_common_unmatched | gafgyt_udp | 53.22% | 2.97% | 0.9084 |
| baseline115 | effective_common_unmatched | mirai_udpplain | 100.00% | 99.98% | 1.0000 |
| mask / sqrt | common_unmatched | gafgyt_tcp | 87.42% | 75.58% | 0.9811 |
| mask / sqrt | common_unmatched | gafgyt_udp | 76.73% | 60.61% | 0.9808 |
| mask / sqrt | common_unmatched | mirai_udpplain | 99.95% | 99.68% | 1.0000 |
| mask / sqrt | effective_common_unmatched | gafgyt_tcp | 87.33% | 75.29% | 0.9809 |
| mask / sqrt | effective_common_unmatched | gafgyt_udp | 76.26% | 59.79% | 0.9804 |
| mask / sqrt | effective_common_unmatched | mirai_udpplain | 99.92% | 99.55% | 1.0000 |
| mask / 0.30 | common_unmatched | gafgyt_tcp | 87.12% | 67.44% | 0.9878 |
| mask / 0.30 | common_unmatched | gafgyt_udp | 74.86% | 51.52% | 0.9866 |
| mask / 0.30 | common_unmatched | mirai_udpplain | 99.95% | 99.71% | 1.0000 |
| mask / 0.30 | effective_common_unmatched | gafgyt_tcp | 87.03% | 67.06% | 0.9877 |
| mask / 0.30 | effective_common_unmatched | gafgyt_udp | 74.35% | 50.52% | 0.9864 |
| mask / 0.30 | effective_common_unmatched | mirai_udpplain | 99.93% | 99.58% | 1.0000 |

## เหตุผลการเลือก

Originalqualityguardsเทียบbaseline115เดิม:

| รุ่น | originaleligible | guardsที่ยังไม่ผ่าน |
|---|---|---|
| baseline115 | ไม่ผ่าน | device_FPR, block_FPR |
| mask / sqrt | ไม่ผ่าน | device_FPR, block_FPR, actual_unmatched_recall, common_unmatched_recall |
| mask / 0.30 | ไม่ผ่าน | device_FPR, block_FPR, macro_recall, class_recall, actual_unmatched_recall, common_unmatched_recall |

Preservationเทียบcurrentmask: macro_recall, class_recall, actual_unmatched_recall, common_unmatched_recall, type_F1; worstdevice/blockFPRไม่แย่ลงทั้งสองข้อ=ผ่าน; strictobjectiveimprovement=ไม่มี

คงRF11maskเดิมที่max_featuressqrtเป็นcandidateวิจัยหลัก รุ่น0.30ยังไม่ดีกว่าตามเงื่อนไขadvancementที่ตรึงไว้ การเลือกนี้เป็นresearchpreferenceแยกจากqualified/deployedmodel ไม่ได้แปลว่าดีกว่าทุกmetricหรือทุกคู่ รายละเอียดเทียบรายคู่และข้อแลกเปลี่ยนในpaired_changes.csv

**pilotรอบนี้เสร็จแล้ว แต่หัวข้อความเสถียรยังไม่ปิด** ผลจาก1fold/seedไม่ใช่independentconfirmation Dataset/labels/featurecache/AE/โมเดลและcutoffใช้งานเดิมไม่เปลี่ยน โมเดลทดลองเก็บแยก ไม่เปิดoutertest ไม่เริ่มตัวเลือกอื่นหรือขยายseedsอัตโนมัติ

อ่าน [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_max_features_v12/EXPERIMENT_REPORT_TH.md), [การตัดสินใจเต็ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/decisions.json), [ผลรายคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/route_summary.csv), [เทียบการเปลี่ยนแปลง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/paired_changes.csv) และ [ตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/integrity.json)
