> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/SUMMARY_SIMPLE_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลอง RF11mask/sqrt + masked-pattern weights — รุ่น13

**ผลขั้น1: ไม่เลือกweighted คงRF11mask/sqrtเดิม** FPRเฉลี่ย1.295→1.939%, worstdevice6.088→15.710%, commonTCP/UDPRecallลดและFN4,947→5,737 ดู [ผลเข้าใจง่ายและเหตุผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_masked_weights_v13/INTERPRETATION_TH.md)


**ขั้น1ทดลองเสร็จแล้ว** fold04/seed44 ฝึก10newRF11/20scoresครบ20directions เทียบcurrentmask/sqrtและbaseline115เดิม รวม60routeevaluations คงRF11mask/sqrtรุ่น10แบบunweightedเป็นcandidateวิจัยหลัก เพราะweightedยังไม่ดีกว่าตามเกณฑ์advancementที่ตรึงก่อนfit ยังไม่มีfamilyผ่านเกณฑ์ครบ จึงไม่มีqualified/deployedmodelใหม่และไม่ขยายfolds/seedsในรอบนี้

คงRFparamsทั้งหมด/seed/actualrows/labels/115schema/MaskMIH30เดิม เปลี่ยนเฉพาะsample_weightจากfrequencyของeffectiveinputหลังmaskภายในsourcefileแต่ละfit3 ใช้1/sqrt(freq),clip0.25–4,mean1ต่อfile weightsทั้ง10vectorsตรึงก่อนmodelfitแรก class_weightbalanced_subsampleเดิมยังคูณร่วมตามแต่ละbootstrap

| รุ่น | FPRเฉลี่ยheld | FPRแย่สุดdevice | แย่สุดblock | FPรวม* | FNรวม* | present-classmacroF1 |
|---|---:|---:|---:|---:|---:|---:|
| baseline115 | 8.518% | 64.58% | 88.61% | 66,224 | 2,209 | 94.656% |
| mask / sqrt | 1.295% | 6.09% | 12.20% | 9,091 | 4,947 | 98.250% |
| mask / weighted | 1.939% | 15.71% | 16.97% | 11,100 | 5,737 | 98.241% |

*FP/FNรวมเป็นrepeatedevaluationsข้ามcalrotations ไม่ใช่uniqueincidents MacroF1เป็นการตั้งชื่อclassที่มีข้อมูล ไม่ใช่detectionF1และไม่แทนFPR/Recall

เทียบcurrentmask: FPRเฉลี่ยเปลี่ยน+0.644pp, FP+2,009, FN+790, typeF1-0.009pp

## กลุ่ม input ไม่ซ้ำ

common_unmatched=cohort115float32เดิม; effective_common_unmatched=กลุ่มที่ยังไม่ตรงreferenceหลังmaskจริง ใช้effectivecohortเดียวกันเทียบทั้งสามfamily baseline115ไม่ได้รับmaskในinference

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
| mask / weighted | common_unmatched | gafgyt_tcp | 86.19% | 69.77% | 0.9823 |
| mask / weighted | common_unmatched | gafgyt_udp | 74.76% | 59.60% | 0.9795 |
| mask / weighted | common_unmatched | mirai_udpplain | 99.94% | 99.69% | 1.0000 |
| mask / weighted | effective_common_unmatched | gafgyt_tcp | 86.09% | 69.41% | 0.9821 |
| mask / weighted | effective_common_unmatched | gafgyt_udp | 74.25% | 58.76% | 0.9791 |
| mask / weighted | effective_common_unmatched | mirai_udpplain | 99.91% | 99.55% | 1.0000 |

## การเลือก

Originalqualityguardsเทียบbaseline115เดิม:

| รุ่น | originaleligible | guardsที่ยังไม่ผ่าน |
|---|---|---|
| baseline115 | ไม่ผ่าน | device_FPR, block_FPR |
| mask / sqrt | ไม่ผ่าน | device_FPR, block_FPR, actual_unmatched_recall, common_unmatched_recall |
| mask / weighted | ไม่ผ่าน | device_FPR, block_FPR, actual_unmatched_recall, common_unmatched_recall |

Preservationเทียบcurrentmask: actual_unmatched_recall, common_unmatched_recall; worstdevice/blockFPRไม่แย่ลงทั้งสองข้อ=ไม่ผ่าน; strictobjectiveimprovement=ไม่มี

คงRF11mask/sqrtรุ่น10แบบunweightedเป็นcandidateวิจัยหลัก เพราะweightedยังไม่ดีกว่าตามเกณฑ์advancementที่ตรึงก่อนfit researchpreferenceแยกจากqualified/deployedmodel ไม่ได้หมายถึงดีกว่าทุกmetricหรือทุกคู่ ดูpaired_changes.csvและclass_metrics.csv รวมMiraiUDPทุกrouteก่อนเลือก

**รอบทดลองนี้เสร็จแล้ว แต่หัวข้อความเสถียรยังไม่ปิด** ไม่ลบ/แก้datasetหรือlabels ไม่เปลี่ยนfeaturecache/AE/โมเดลหรือcutoffใช้งานเดิม โมเดลทดลองแยกoutput ไม่เปิดoutertest ไม่เริ่มcandidateอื่นหรือขยายseedsอัตโนมัติ

อ่าน [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_masked_weights_v13/EXPERIMENT_REPORT_TH.md), [การตัดสินใจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_masked_weights_v13/DECISION_TH.md), [weights](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/weight_vector_summary.csv), [ผลรายคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/route_summary.csv), [ตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/integrity.json)
