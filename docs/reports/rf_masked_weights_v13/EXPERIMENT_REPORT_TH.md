> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลอง RF11mask/sqrt + masked-pattern weights — รุ่น13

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

## วิธีและตรวจรับ

actualRFtrainfit3เดิม,sourcecal1/held1ไม่ทับกันต่อroute ทั้งหมดoriginaloutertrain ไม่ใช้metadataเป็นmodelinput การgroupweightsด้วยfile_idอ้างเฉพาะdevice/classที่อยู่ในfit3 Weightsspaceเป็น115float32หลังmaskจริง ไม่ใช่hashก่อนmaskของการทดลองรุ่น3/6 สูตรน้ำหนักเดิมแต่representation/controlต่างกัน จึงไม่อ้างผลweightingก่อนmaskว่าทดสอบcandidateนี้แล้ว

คงmax_features=sqrt/tree.max_features_=10/300trees/depth20/leaf1/seed44/classweightbalanced_subsample/RFparamsอื่น คงทุกtrainingrow Sampleweightsไฟล์mean1จึงคงมวลsampleweightต่อfileก่อนbootstrap/classweight ไม่ได้หมายถึงeffectiveclassmassในแต่ละbootstrapจะเท่ากันพอดี ต้องตรวจproductsampleweight×bootstrapcounts×balanced_subsampleจริง

weights/rowidentity/effectivehashes/summaryทั้ง10fitsetsตรึงในall_weights_frozen.jsonก่อนfitแรก ก่อนนั้นไม่สร้างmodelหรือใช้held/calibrationrowsคำนวณweights ตรวจclip/normalization/monotonefrequency/fileisolationเป็นอีกชั้น

ตรึงmodels/scoresทั้งหมดก่อนเลือกsourcebenigncutoffของแต่ละmodelเอง max5blocks/n>=1000/floor1%/>=/nextafter ไม่ยืมcutoffcontrol ไม่ใช้oracleจากรุ่น11หรือheldเลือกcutoff/weights/rows Blocksเป็นvalid-row-rankไม่ใช่timewindows

เกณฑ์deviceFPR1.2%/block2%/macroRecallloss0.1pp/classและnovelRecallloss1pp/typeF1loss1pp/coverage/usefulเหมือนเดิม Novelguardsใช้n>=20และintegerfloor meanFPR/Recall/AUC/F1เฉลี่ยcalrotationsภายในheldแล้วให้น้ำหนักheldเท่ากัน macroRecallhierarchyเดิม AUCdescriptiveไม่ใช้เลือกfamily

ตรวจรับจริงในintegrity.json: weightsfit3-only10vectors/filegroupsตรง,10pipelinesRFparams/mask/rawrows/labelsเหมือนcontrol,3000treesmaxfeatures10ไม่มีmaskedfeature split,30bootstraprootmassesตรงeffectiveweightproduct,full20scoresreproduced,100sourcecalblocks/counts/typeF1/AUC/selectorตรง ตรวจSHAparentV4/V6/V10/V11/V12และ25supplied+89extractedก่อนหลัง ไม่มีการdeployหรือoutertest

## กราฟ

![FPR](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/01_FPR.png)

![Common recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/02_common_recall.png)

![Paired changes](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/03_paired_changes.png)

![Guards](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/04_guards.png)


# ผลขั้น1: masked-pattern sample weighting รุ่น13

**ทดลองขั้น1เสร็จแล้ว ผลยังไม่ดีขึ้น จึงคง RF11mask/sqrt รุ่น10แบบไม่เพิ่มsample weightsเป็นฐานวิจัยต่อ** class_weightbalanced_subsampleเดิมยังใช้อยู่ คำว่าไม่เพิ่มsample weightsไม่ได้แปลว่าไม่มีclass weights

| ตัววัด | RF11mask/sqrtเดิม | เพิ่มmasked-pattern weights |
|---|---:|---:|
| FPRเฉลี่ยเท่ากันheld | 1.295% | 1.939% |
| FPRแย่สุดdevice | 6.088% | 15.710% |
| FPRแย่สุดblock | 12.196% | 16.965% |
| commonTCPRecallเฉลี่ย | 87.42% | 86.19% |
| commonUDPRecallเฉลี่ย | 76.73% | 74.76% |
| present-classmacroF1เฉลี่ย | 98.250% | 98.241% |
| FPรวมการประเมินซ้ำ | 9,091 | 11,100 |
| FNรวมการประเมินซ้ำ | 4,947 | 5,737 |

currentmaskดีกว่าweightedในตัววัดสรุปเหล่านี้ แม้AUCของcommonTCPบางส่วนดีขึ้น การดูAUCหรือF1ที่ใกล้เคียงกันอย่างเดียวจะพลาดปัญหาการเตือนผิด/Recall จึงไม่เลือกweightedตามoriginalguardsและpreservationที่ตรึงก่อนfit ผลจำกัดfold04/seed44 ไม่พิสูจน์ว่าweightingทุกรูปแบบจะด้อยกว่าเสมอ

## คู่ที่เตือนผิดเพิ่มเด่น

fit_09 Danmini→Ecobee: FP286→2,060จากbenignEcobee13,113แถว หรือFPR2.18→15.71% ขณะFN59→34ในคู่นี้ แต่ภาพรวมFNของทุกclassบวกข้ามroutesเพิ่ม790แถว ดูFN_by_class_changes.csv จำนวนรวมข้ามrotationsไม่ใช่uniqueincidents

sourcecutoffจากbenignDanminiลด0.076667→0.053333 ค่าq99scoreปกติDanminiลด0.053333→0.036667 แต่q99ของbenignEcobeeเพิ่ม0.106667→0.120000 แสดงว่าคะแนนต้นทาง/ปลายทางยังถ่ายโอนไม่สม่ำเสมอหลังweighting แม้sourcebudget1%ยังผ่านทุกblock ไม่ควรยืมcutoffcontrolหรือใช้targetlabelsย้อนเลือกจุดตัดจริง

นี่เป็นความต่างของคะแนนบนข้อมูลเดิมจากการเปลี่ยนการเรียนรู้ ไม่ใช่การแก้dataset ไม่สรุปfeatureใดเป็นสาเหตุเชิงกลไกจากกรณีเดียว

## สิ่งที่ตรวจยืนยัน

- weights10fitsetsตรึงก่อนfitแรก นับfrequencyของmaskedfloat32inputภายในsourcefileของfit3เท่านั้น ไม่ใช้held/calibration/test
- clip0.25–4,mean1ต่อfileครบ270source-file groups น้ำหนักเป็นsampleweightsเพิ่ม ส่วนclass_weightbalanced_subsampleยังคูณตามbootstrapเดิม ไม่ลบ/resampletrainingrows
- ตรวจeffectiveweightedrootmass30treesจาก10forestsตรงสูตรsampleweight×bootstrapcounts×classweight จึงยืนยันว่าweightsถูกใช้จริง
- 3000treesยังmax_features10(sqrt)และไม่splitบน30maskedcolumns;RFparams/actualrows/labels/115schema/maskอื่นเหมือนcontrol
- full20scorebundlesทำซ้ำตรง/sourcecal100blocks/counts/F1/AUC312/selectorผ่าน SHAparentและdataset25supplied+89extractedไม่เปลี่ยน

## รุ่นที่เก็บต่อ

คงRF11mask/sqrtรุ่น10เป็นcandidateวิจัยหลักตามCURRENT_RESEARCH_REFERENCE.json และresearch_recommendation.json ของรอบนี้ รุ่นweightedเก็บแยกเป็นผลทดลองลบ ไม่มีqualified/deployedmodelใหม่ ไม่เพิ่มclip/exponent/candidateอื่นหรือขยายseeds/foldsอัตโนมัติ

หัวข้อความเสถียรยังไม่เสร็จ: controlเดิมยังมีworstFPR/novelRecallบางคู่ไม่ผ่านตามรุ่น11 การทดลองขั้น1ครั้งนี้เสร็จแล้วโดยยังไม่แก้ปัญหานั้น ไม่เปลี่ยนdataset/labels/cache/AE/โมเดลหรือcutoffใช้งานเดิม และไม่เปิดoutertest
