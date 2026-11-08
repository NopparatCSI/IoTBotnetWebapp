> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลทดลอง RF11mask max_features0.30 — รุ่น12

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

## วิธีทดลองและตรวจรับ

ทุกfitsetฝึก3device/cal1/held1ไม่ทับกัน ทั้งหมดoriginaloutertrain บันทึกPipelineเดิมพร้อมmask จากcontrolรุ่น10 เปลี่ยนเฉพาะrf.max_features=.30; fit2threadsแล้วscore1 ค่าtree.max_features_คาด34บน115columns เทียบเดิมsqrt10 แม้30columnsเป็นconstant การเปลี่ยนRFnode/splitเป็นผลของfactorนี้ ไม่อ้างว่าต้นไม้เดิมคงรูป

ฝึกและตรึงmodel/scoresทั้งหมดก่อนcalibration เลือกsourcebenigncutoffของแต่ละโมเดลเอง max5blocks/n>=1000/floor1%/>=/nextafter ไม่รวมscoreหรือยืมcutoffข้ามmodel ไม่ใช้heldlabelsหรือoracleรุ่น11เลือกcutoff/rows/weights บล็อกเป็นvalid-row-rankไม่ใช่timewindows

OriginalguarddeviceFPR1.2%/block2%/macroRecallloss0.1pp/perclass&novelRecallloss1pp/typeF1loss1ppและcoverage/usefulคงเดิม novelguardใช้n>=20/integerlossfloor ไม่ถือว่าพบ1แถว=1%เมื่อn<100

meanFPR/Recall/AUC/typeF1เฉลี่ยcalrotationsภายในheldแล้วให้heldเท่ากัน; macroRecallใช้class/held/rotationhierarchyเดิม commonอ้างactualRFtrain115float32เดิมไม่ยืนยันrecordingหรือbehaviorใหม่ effectivecohortคงmaskspaceเดิมและเทียบแถวตรงกันทุกfamily AUCdescriptiveไม่ใช้เลือกfamily

ตรวจรับดูintegrity.json:10models/20fullscorebundlesทำซ้ำตรง,3000treesmax_features34และไม่มีmaskedfeature split,raw/rowidentity/schema/paramsอื่น/serialization/maskinvarianceตรงcontrol,sourcecal100blocks,perclasscounts/F1/AUCและselector/preservationdecisionทำซ้ำได้ SHAparentV4/V6/V10/V11/25supplied+89extracteddatasetก่อนหลังตรงเดิม

## กราฟ

![FPR](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/01_FPR.png)

![Common recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/02_common_recall.png)

![Paired route changes](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/03_paired_changes.png)

![Quality and preservation gates](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/04_guards.png)


# ผลประเมินและรุ่นที่แนะนำหลังทดลอง max_features

**เลือกคง RF11mask รุ่น10ที่ใช้ max_features=sqrt เป็นcandidateวิจัยหลัก ไม่เลือก0.30** ตามเงื่อนไขที่ตรึงก่อนfit ทั้งoriginalqualityguardsและการรักษาผลดีของcurrentmask

| ตัววัด | RF11mask sqrt เดิม | RF11mask0.30 |
|---|---:|---:|
| FPRเฉลี่ยเท่ากันheld | 1.295% | 1.281% |
| FPRแย่สุดรายdevice | 6.088% | 5.494% |
| FPRแย่สุดรายblock | 12.196% | 11.505% |
| commonTCPRecallเฉลี่ย | 87.42% | 87.12% |
| commonUDPRecallเฉลี่ย | 76.73% | 74.86% |
| present-classmacroF1เฉลี่ยheld | 98.250% | 97.694% |
| FNรวมการประเมินซ้ำ | 4,947 | 56,728 |

FPRดีขึ้นเล็กน้อยและworstFPRลดลง แต่ยังเกินเกณฑ์device1.2%/block2% ส่วนRecall/F1แย่ลงและไม่ผ่านpreservationที่ประกาศก่อนfit จึงไม่คุ้มเลือก0.30เป็นตัวแทนcurrentmask ผลยังจำกัดfold04/seed44 ไม่ใช่ข้อพิสูจน์ว่า0.30จะด้อยกว่าเสมอในทุกข้อมูล

## จุดที่ทำให้FNเพิ่มมาก

คู่Samsung→Danmini fit_07: FNทุกattack134→52,004 โดยMiraiUDPจาก20→51,879แถวในsupport237,665แถว ตรวจrawrowidentity/ค่าฟีเจอร์/labelsตรงcontrolและreproduceคะแนนจากserializedmodelแล้ว ไม่ใช่การเปลี่ยนdataset

cutoffที่เลือกจากbenignSamsungเพิ่ม0.38667→0.54333ตามสูตรเดิม ขณะเดียวกันF1การจำแนกชื่อคลาสของDanminiลด97.93→93.73% และMiraiUDPจำนวนมากถูกargmaxเป็นbenignในcandidate (รายละเอียดcritical_case.json) จึงมีการเสียคุณภาพการจำแนกด้วย ไม่สรุปว่าเกิดจากcutoffสูงเพียงอย่างเดียว และไม่ใช่เหตุผลให้นำcutoffcontrolไปยืมใช้กับcandidateที่scaleคะแนนต่างกัน

MiraiUDPเป็นคนละclassกับGafgytUDPในตารางcommonUDP การดูเฉพาะTCP/UDPcommonหรือAUCเฉลี่ยจะไม่เห็นความเสียหายก้อนใหญ่นี้ AUCของcommonTCP/UDPดีขึ้นใน0.30แต่Recallที่sourcecutoffและคลาสMiraiUDPแย่ลง แสดงว่าต้องดูทุกclass/routeร่วมกัน

FNรวม56,728เป็นrepeatedevaluationsข้าม20directions ไม่ใช่56,728เหตุการณ์อิสระ ก้อนMiraiUDPที่ระบุเป็นจำนวนแถวของกรณีเดียว ไม่ยืนยันจำนวนการโจมตีจริงหรือrecordingsอิสระ

## รุ่นที่เก็บและสถานะ

- เก็บcurrentRF11maskรุ่น10 sqrtเป็นcandidateวิจัยหลัก มีreference10fitsetsในresearch_recommendation.json ไม่ได้copyทับหรือdeployโมเดล
- เก็บผล0.30เป็นผลทดลองลบเพื่ออ้างอิง ไม่เพิ่มค่าอื่นหรือฝึกseeds/foldsต่ออัตโนมัติ
- ยังไม่มีfamilyผ่านqualityครบในpilotนี้ จึงไม่มีqualified/deployedmodelใหม่ หัวข้อความเสถียรยังไม่เสร็จ
- หากปรับต่อ ควรใช้currentmaskเป็นcontrolและตั้งสมมติฐานใหม่จากกลุ่มที่เสีย/ไม่ผ่าน ไม่เพิ่มmax_featuresต่อจากค่าเฉลี่ยFPRที่ดีขึ้นเพียงเล็กน้อย

ฝึกครบ10โมเดล/20scorebundles เปรียบเทียบ60routeevaluations ตรวจรับ3000trees/100calblocks/counts/F1/AUC/selectorผ่าน Dataset/labels/cache/AE/โมเดลและcutoffใช้งานเดิมคงเดิม ไม่เปิดoutertest
