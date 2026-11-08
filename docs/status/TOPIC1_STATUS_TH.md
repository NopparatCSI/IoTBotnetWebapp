# สถานะหัวข้อ1 — ปรับวิธีเลือกโมเดลและจุดตัดข้ามอุปกรณ์

อัปเดต 26 ตุลาคม 2026

**หัวข้อความเสถียรยังไม่เสร็จ:** รุ่น14ตรวจความครอบคลุมเสร็จ พบ sample TCP/UDP ขาดรูปแบบที่พบน้อย เสนอปรับวิธีเลือกแถวภายใต้งบเดิม แต่ยังไม่ฝึกทดลอง คง RF11mask/sqrt รุ่น10เป็นฐาน ไม่แก้ dataset/จุดตัด/AE และไม่เปิด outer validation/test features

| งาน | สถานะล่าสุด |
|---|---|
| ล่าสุด: ขั้น1กรอบเลือกfit3/cal1/held1หมุนcalครบรุ่น6 | เสร็จfold04/seed44/20directions/80evaluations ใช้40โมเดล (reuse20/new20) โครงสร้างผ่าน แต่ไม่มีcandidateผ่านคุณภาพครบ |
| ขั้น2ปรับการฝึก/คะแนนภายใต้กรอบรุ่น6 | รุ่น7เสร็จแล้ว: เปลี่ยนเฉพาะmin_samples_leaf=5/20 ฝึก40models ผลFP/FNรวมเพิ่มทั้งสองระดับ ไม่เลือกแทนbaselineและไม่ขยายseeds |
| วินิจฉัยคะแนนหลังleafไม่ช่วย | รุ่น8เสร็จ16กรณี/32ชุดคะแนน พบbenign score shiftและcommonTCP/UDPคะแนนทับซ้อน ยกcutoffอย่างเดียวเสียRecall ไม่เลือกcutoffใหม่ |
| ตรวจfeaturesของFP/กลุ่มโจมตีที่พลาด | รุ่น9เสร็จ115features/16กรณี พบMI_dir/Hสัมพันธ์กับFPและHH_jitmeanต่างเด่นในFN ตรวจrawCSV56แถวและeffectซ้ำผ่าน ยังไม่พิสูจน์causality |
| ทดลองgroupablationMI_dir/H | รุ่น10เสร็จและตรวจรับผ่าน20RF/40scorebundles/80evaluations RF11ดีขึ้นแต่ยังไม่ผ่านguardsทุกข้อ ไม่แทนbaselineหรือขยายseeds |
| ตรวจscore/cutoffของRF11maskรุ่น10 | รุ่น11เสร็จ40กรณี/40scorebundles sourcecutoffs40ตรงเดิม พบmaskjointcountinterval14/20,5targetintervalไม่มี,1sourceconflict ไม่เลือกoraclecutoffใช้งาน |
| ทดลองปรับRF11mask max_features | รุ่น12เสร็จ10RF11/20scores/60evaluations ตรวจรับผ่าน ผล0.30ทำFNเพิ่มมาก จึงคงRF11mask/sqrtรุ่น10เป็นcandidateวิจัยหลัก ไม่เลือกqualified/deployedmodelใหม่ |
| ทดลองเพิ่มน้ำหนักตามรูปแบบข้อมูลหลัง mask | รุ่น13เสร็จ: ฝึก10โมเดลและประเมิน20ทิศทาง ตรวจรับผ่าน แต่ FPR และ FN เพิ่ม จึงคงรุ่น10/sqrt ดู [ผล](./results/rf_masked_weights_v13/INTERPRETATION_TH.md) |
| ตรวจความครอบคลุมของแถวฝึกจริง | รุ่น14เสร็จ: 45ไฟล์/3,435,722แถว/10fitsets ตรวจซ้ำ90file-space และ220fit-class records ผ่าน พบช่องว่างรูปแบบ TCP/UDP ที่มีความถี่1–2ครั้ง ไม่มี fit/inference ใหม่ ดู [สรุป](./results/coverage_diagnostics_v14/SUMMARY_SIMPLE_TH.md) |
| เลือก baseline/weighted ด้วยอุปกรณ์ที่กันออกภายใน train | พัฒนาและนำร่องรุ่น4เสร็จ พบข้อจำกัด |
| ตรวจการถ่ายโอนจุดตัดและผลต่อกลุ่ม input ไม่ซ้ำ | ตรวจครบ60กรณีเสร็จ |
| วิเคราะห์จับคู่fit2/fit3เพื่อแยกคะแนนจากจุดตัด | เสร็จ60คู่/120โมเดลเดิม commonTCP/UDP AUCเฉลี่ยดีขึ้นเมื่อเพิ่มdevice แต่transferยังมีปัญหาและยังแยกจำนวนแถว/ความหลากหลายไม่ได้ |
| ข้อ1 เพิ่มจุดตัดจาก2อุปกรณ์โดยแยกจากfit/evaluation | พัฒนาและทดลองจริงรุ่น5เสร็จ |
| ข้อ2 ทดลองร่วมกับวิธีเลือกfamilyและguardรายกลุ่ม | เสร็จ60RF/3folds/seed44 ไม่มีcandidateผ่าน0/3ทั้งBinary/RF11 |
| ข้อ3 ตรวจหลายseedsเมื่อผ่านนำร่อง | ไม่เปิดเพราะไม่ผ่านเงื่อนไขครบ3/3folds ไม่ถือว่าเสร็จด้านเสถียรภาพ |
| ย้ายการเลือกค่าตั้งRFทั้งหมดเข้าinner train | ยังไม่ได้ทำ รอบนี้คงค่าตั้งเดิมที่เคยเลือกจากVM |
| รับรองโมเดลเต็มและการใช้งานจริง | ยังไม่เสร็จ ไม่ได้ประเมินoutertestเพิ่ม |

รุ่น5แบ่ง2อุปกรณ์fit/2calibration/1evaluationภายในtrain5 และเทียบone/twoบนโมเดลเดียวกัน Datasetยังครบ9อุปกรณ์ การกันcalibrationเพิ่มทำให้fitลดจาก3ในรุ่น4เป็น2ในรุ่น5 จึงต้องแยกผลความหลากหลายชุดฝึก ไม่ใช้ผลนี้ตัดสินโมเดลเต็มfit5โดยตรง

หลักฐานสำคัญ: เพิ่มcalibrationลดเตือนผิดได้มากบางคู่แต่ทำให้กลุ่มinputไม่ซ้ำสูญเสียRecall เช่น Binary weightedบนDanmini TCP82/89→0/89 และRF11baseline UDP87/107→0/107 บางอุปกรณ์ยังเตือนผิดสูง ไม่มีเหตุผลรองรับการแทนโมเดลเดิมหรือขยายคิวเพื่อหาผลที่ดูดี

สิ่งที่ต้องทำก่อนปิดหัวข้อ: ใช้กรอบfit3หมุนcalibrationที่พัฒนาแล้วทดลองวิธีฝึก/คะแนนที่แยกbenignข้ามอุปกรณ์และโจมตีinputไม่ซ้ำได้ดีขึ้น โดยตรึงการเปลี่ยนและรักษาguardsเดิมก่อนfit จากนั้นเมื่อผ่านpilotจึงขยายfolds/seeds ต้องระบุชัดด้วยว่าจะคงค่าตั้งRFเดิมแบบconditionalหรือค้นค่าตั้งใหม่ภายในtrainทั้งหมด ไม่อ้างผลยืนยันอิสระจากdevelopmentที่เห็นแล้ว

ผลจับคู่ล่าสุดสนับสนุนให้รักษาfit3เป็นbenchmarkก่อนออกแบบรอบถัดไป ไม่ลดfitเหลือ2เพื่อเพิ่มcalibrationอย่างเดียว เพราะcommonTCP/UDP AUCบนแถวเดียวกันดีขึ้น10–12/15คู่ต่อclassในแต่ละแขน/family แต่ไม่ทุกคู่ ไม่พิสูจน์ว่า3เป็นจำนวนที่ดีที่สุด และแม้ใช้diagnostic target-benign budgetเดียวกัน Recallกลุ่มนี้ยังจำกัด อ่าน [สรุปจับคู่](./results/fit_device_comparison_v1/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/fit_device_comparison_v1/EXPERIMENT_REPORT_TH.md)

Dataset/labels/features115ค่า โมเดล/ผลเดิม AE และthresholdเดิมไม่เปลี่ยน โมเดลใหม่60ตัวของรุ่น5เป็นinnerdiagnosticsเท่านั้น

รุ่น6เพิ่มโมเดลย่อยอีก20ตัวและใช้v4เดิม20ตัว ไม่แทนโมเดลเต็มfit5 ผล1foldstresspilotยังไม่รับรองความเสถียร9อุปกรณ์ อ่าน [สรุปขั้น1รุ่น6](./results/rf_rotation_v6/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/rf_rotation_v6/EXPERIMENT_REPORT_TH.md)

รุ่น7เพิ่มโมเดลย่อย40ตัวสำหรับleaf5/20 คงข้อมูล/parametersอื่นและการหมุนเดิม ผลเฉลี่ยFPRและFNแย่ลงทั้งสองระดับ แม้RF11AUCบางกลุ่มดีขึ้นเล็กน้อย ยังไม่มีcandidateผ่าน จึงควรวินิจฉัยscoretransfer/FPfeaturesก่อนfitเพิ่มเติม อ่าน [สรุปข้อ2รุ่น7](./results/rf_leaf_v7/SUMMARY_SIMPLE_TH.md) และ [รายงาน](./results/rf_leaf_v7/EXPERIMENT_REPORT_TH.md)

[สรุปเข้าใจง่าย](./results/rf_multical_v5/SUMMARY_SIMPLE_TH.md) · [รายงานพร้อมกราฟ](./results/rf_multical_v5/EXPERIMENT_REPORT_TH.md) · [protocolก่อนรัน](./RF_MULTICAL_V5_PROTOCOL_TH.md)

**ล่าสุด — ตรวจคะแนนหลัง leaf รุ่น8เสร็จแล้ว:** 16กรณีจาก32score bundles เฉพาะDanmini/Ecobee→Ennio fold04/seed44 พบbenign score shiftและcommon TCP/UDPทับซ้อนกับbenignEnnio การเพิ่มจุดตัดลดFPแต่RF11oracleTCPเหลือ0/89ครบ8กรณี จึงยังไม่แก้ด้วยcutoff/leafอย่างเดียว ขั้นถัดไปตรวจfeaturesของกลุ่มFPและTCP/UDPที่พลาดก่อนกำหนดการทดลองปัจจัยเดียว ไม่fit/inferenceใหม่ ไม่แก้dataset/AE/โมเดล/cutoffเดิม ไม่เปิดoutertest หัวข้อความเสถียรยังไม่ปิด อ่าน [สรุป](./results/score_shift_v8/SUMMARY_SIMPLE_TH.md) และ [รายงานพร้อมกราฟ](./results/score_shift_v8/EXPERIMENT_REPORT_TH.md)

**ล่าสุด — ตรวจfeaturesรุ่น9เสร็จแล้ว:** ครบ115features/16กรณีเดิม fold04/seed44 พบFPต่างเด่นในMI_dir/H และcommonTCP/UDPที่พลาดมีHH_jitmeanสูงกว่าค่ากลางbenignมาก ความต่างยังอยู่เมื่อให้patternเท่ากัน เป็นassociationไม่ใช่causality เสนอgroupablationmaskMI_dir/Hชั่วคราวเป็นปัจจัยเดียว ยังไม่เริ่มฝึก ไม่แก้dataset/AE/โมเดล/cutoffเดิมและไม่เปิดoutertest หัวข้อความเสถียรยังไม่ปิด อ่าน [สรุป](./results/feature_diagnostics_v9/SUMMARY_SIMPLE_TH.md), [รายงานพร้อมกราฟ](./results/feature_diagnostics_v9/FEATURE_REPORT_TH.md) และ [ข้อเสนอทดลอง](./results/feature_diagnostics_v9/NEXT_EXPERIMENT_PROPOSAL_TH.md)

**ล่าสุด — ทดลองmaskMI_dir/Hรุ่น10เสร็จและตรวจรับผ่านแล้ว:** fold04/seed44,20newRF/40scorebundles/80routeevaluations RF11 FPRเฉลี่ย8.52→1.29%, commonTCPRecall59.11→87.42%, UDP53.16→76.73%, typeF1 94.66→98.25% แต่worstFPR6.09%,block12.20%และRecallบางคู่ลด จึงยังไม่eligible BinaryFPRเฉลี่ย8.59→4.29%แต่worst59.28% ไม่แทนbaseline/ขยายseeds ขั้นถัดไปตรวจscore/cutofftransferของRF11maskในคู่ที่ยังมีปัญหา ไม่แก้dataset/AE/โมเดลหรือcutoffใช้งานเดิม ไม่เปิดoutertest อ่าน [สรุป](./results/rf_group_mask_v10/SUMMARY_SIMPLE_TH.md), [การตีความ/งานต่อ](./results/rf_group_mask_v10/INTERPRETATION_TH.md) และ [รายงานพร้อมกราฟ](./results/rf_group_mask_v10/EXPERIMENT_REPORT_TH.md)

**ล่าสุด — ตรวจRF11maskscore/cutoffรุ่น11เสร็จและตรวจรับผ่านแล้ว:** fold04/seed44 mask20คู่+baseline20คู่ ใช้40scorebundlesเดิม พบmaskมีช่วงผ่านsource/target/Recallcomponentcounts14/20 อีก5คู่ไม่มีtargetFP+Recallintervalและ1คู่ติดsourcebudget จึงไม่สามารถแก้ให้ผ่านครบด้วยcutoffอย่างเดียว เสนอทดลองmax_features0.30ของRF11maskหนึ่งปัจจัย (ยังไม่เริ่มฝึก) คงdataset/โมเดล/AE/cutoffใช้งานเดิม ไม่เปิดoutertest หัวข้อความเสถียรยังไม่ปิด อ่าน [สรุป](./results/rf11_transfer_v11/SUMMARY_SIMPLE_TH.md), [การตีความ/งานต่อ](./results/rf11_transfer_v11/INTERPRETATION_TH.md) และ [รายงานพร้อมกราฟ](./results/rf11_transfer_v11/DIAGNOSTIC_REPORT_TH.md)

**ล่าสุด — ทดลองRF11mask max_featuresรุ่น12เสร็จและตรวจรับผ่านแล้ว:** fold04/seed44,10newRF11/20scorebundles/60routeevaluations เปลี่ยนsqrt→0.30 ลดFPRเฉลี่ยเพียง1.295→1.281% แต่FNรวมการประเมินซ้ำ4,947→56,728, commonUDPRecall76.73→74.86%, typeF198.250→97.694% จึงเลือกคงcurrentRF11mask/sqrtรุ่น10เป็นcandidateวิจัยหลัก ไม่เลือก0.30 ไม่มีqualifiedmodelใหม่ ไม่แทนโมเดลเดิม/ขยายseeds/เปิดoutertest dataset/AEเดิมคงเดิม อ่าน [สรุป](./results/rf_max_features_v12/SUMMARY_SIMPLE_TH.md), [การเลือกและเหตุผล](./results/rf_max_features_v12/INTERPRETATION_TH.md) และ [รายงานพร้อมกราฟ](./results/rf_max_features_v12/EXPERIMENT_REPORT_TH.md)

**ยืนยันรุ่นอ้างอิงปัจจุบัน:** ใช้ RF11mask/sqrt รุ่น10 โดยไม่เพิ่มน้ำหนักตามรูปแบบข้อมูลเป็นฐานวิจัยต่อ ตรวจโมเดลและไฟล์อ้างอิงครบ10ชุดตรง SHA แล้ว ดู [รายการอ้างอิง](./CURRENT_RESEARCH_REFERENCE.json) รุ่น max_features=0.30 และรุ่น weighted ไม่ถูกเลือก ดู [ผลทดลองล่าสุด](./results/rf_masked_weights_v13/INTERPRETATION_TH.md) ยังไม่มีการนำไปใช้งานจริง
