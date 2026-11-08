# ประเมินสถานะ ML1 จากผลทดลองสะสม

วันที่ประเมิน 25 ตุลาคม 2026 — รวบรวมผลที่มีอยู่เท่านั้น รอบประเมินนี้ไม่ฝึก ไม่เลือกโมเดลหรือ cutoff ใหม่ และไม่เปลี่ยน dataset

## 1. ตอนนี้อยู่ขั้นไหน

**อยู่ในขั้นพัฒนาและทดสอบความเสถียรข้ามอุปกรณ์ หลังสร้าง baseline และทดลองปรับรุ่นแล้ว ยังไม่ใช่โมเดลสุดท้ายที่ยืนยันกับทราฟฟิกใหม่** ไม่จำเป็นต้องเริ่มใหม่ เพราะมีข้อมูลที่ตรวจแล้ว, row manifests, baseline, โมเดลที่โหลดกลับได้, โปรแกรมประเมิน, failure cases และผลหลาย folds/seeds ครบสำหรับทำการทดลองต่อแบบควบคุม

| ส่วนงาน | สถานะตามหลักฐาน |
|---|---|
| ตรวจ dataset / schema / fingerprints / แบ่งข้อมูลตามอุปกรณ์ | ทำแล้ว ข้อมูล 9 อุปกรณ์ 89CSV / 115features ต้นฉบับไม่เปลี่ยน |
| RF binary / RF11 / AE baseline บนแผนหลายอุปกรณ์ | เสร็จ 27 development jobs =9folds×3seeds; validationครอบคลุม7อุปกรณ์ |
| วิเคราะห์ AE, score ties, overlap, ROC/PR/AP, full-train cases, uncertainty | ทำแล้ว |
| ทดลองเลือก cutoffใหม่โดยใช้โมเดลเดิม | ครบ27งาน แต่แลกกับ rare unmatched Recall ที่เสียมาก จึงยังไม่แทน baseline |
| ทดลอง RF pattern weighting / validation subgroup guards | นำร่อง9งาน /18โมเดลใหม่; binaryมีแนวโน้มดี แต่RF11selectedยังไม่ผ่านภาพรวม |
| ยืนยันรุ่นปรับปรุงครบ27งานและข้อมูลอิสระใหม่ | ยังไม่เสร็จ |
| ตัวสกัด115featuresที่ตรวจเทียบ replay/live, HH_jit provenance, ประเมินระบบจริง | ยังไม่ยืนยันความพร้อมจากผลชุดนี้ |

ผลใหม่ทั้งหมดเป็น development/exploratory มีผล binary test จากแผนเก่าที่เคยเห็นแล้ว จึงไม่อ้างว่า test เดิมกลับมาเป็นข้อมูลใหม่ที่ไม่เคยเห็น การยืนยันจริงควรมี recording/สภาพเครือข่ายใหม่ที่แยกจากการพัฒนา

## 2. Baseline ที่มีหลักฐานครบ27งาน

ตารางนี้ใช้ C4/RF-only/งบ1% บน conditional held blocks รวม5blocksภายในjob/deviceก่อนคำนวณอัตรา แล้วเฉลี่ยcontextภายในdeviceและเฉลี่ยdeviceน้ำหนักเท่ากัน Precision/Recall/F1ในตารางเป็น **ปกติ vs โจมตี** ทั้งสองแขน รวมโจมตี10คลาสของRF11เป็นผลบวก ไม่ใช่ F1 ของการทายชื่อ11คลาส

| ค่าวัด | RF binary | RF11 เมื่อวัดปกติ/โจมตี |
|---|---:|---:|
| Precision เฉลี่ยอุปกรณ์ | 99.9680% | 99.9688% |
| Recall การโจมตีรวม เฉลี่ยอุปกรณ์ | 99.8912% | 99.7136% |
| F1 ปกติ/โจมตี เฉลี่ยอุปกรณ์ | 99.9287% | 99.8377% |
| Macro Recall ของ10ชนิดโจมตี เฉลี่ยอุปกรณ์ | 99.8587% | 99.6365% |
| FPR เฉลี่ยอุปกรณ์ | 0.4040% | 0.3566% |
| FPR ของ held block ที่แย่ที่สุด | 7.1447% | 4.6394% |
| ช่วงสำรวจ95%ของ FPR เฉลี่ย | 0.1994–0.6872% | 0.1766–0.5442% |

ผ่าน original engineering gate ทั้งสองแขนพร้อมกัน **10/27 งาน** เกณฑ์เดิมต้อง block FPR<=2%, aggregate device FPR<=1.2%, Macro Recall lossเทียบC1<=0.1pp, maximum device/class loss<=1pp และ useful=true

คะแนนเฉลี่ยสูงยังไม่รับรองความเสถียร: binary model-validation Philipsมีworst context FPR44.7974%; RF11 SimpleHome1002มีworst context6.3840% ตัวเลขเหล่านี้เป็นอีกscopeหนึ่งจากheldblocksและVMเคยใช้เลือกโมเดลแล้ว ไม่ใช้แทนค่าเฉลี่ยheldในตาราง

### การจัดอันดับคะแนน

บนthreshold-device score contextsทั้งอุปกรณ์ซึ่งเคยใช้พัฒนาแล้ว:

| คะแนน | ROC AUC เฉลี่ยอุปกรณ์ | AP ตามสัดส่วนข้อมูลเดิม | AP เมื่อถ่วง prior50/50 |
|---|---:|---:|---:|
| RF binary | 0.999990 | 0.999999 | 0.999992 |
| RF11 attack score | 0.999988 | 0.999998 | 0.999991 |
| AE reconstruction error | 0.797099 | 0.981777 | 0.868039 |

APได้อิทธิพลจากสัดส่วนโจมตีที่มาก AUCเป็นความสามารถจัดอันดับในแต่ละscore context ไม่รับรองว่าจุดตัดเดียวจะถ่ายโอนไปอีกอุปกรณ์ได้ดี ไม่ตีความคะแนนRFเป็นโอกาสติดbotnetที่calibrateแล้ว

### จุดอ่อนกลุ่มไม่ซ้ำกับ train

RF11 baseline27งาน มี unmatched Gafgyt TCP/UDP Recallเฉลี่ยอุปกรณ์เพียง38.70/31.36% เทียบmatchedที่ใกล้100% แต่supportกลุ่มไม่ซ้ำเพียง4,556/5,298 evaluation instances เทียบกลุ่มซ้ำหลายล้านครั้ง จึงต้องแสดงsupportและไม่ใช้ผลรวมกลบกลุ่มนี้

matchedคือ115featuresตรงกับactual RF train referenceตามfloat32 ไม่ยืนยันrecordingเดียวกันหรือleakage ข้อมูลซ้ำอาจเป็นรูปแบบการทำงาน/โจมตีและการcastได้ จึงยังไม่มีหลักฐานให้ลบdatasetเพียงเพราะซ้ำ

## 3. รุ่นทดลอง cutoff: ผลดีและผลเสียต้องอ่านคู่กัน

Threshold transfer v2 ใช้โมเดลเดิมครบ27งาน เลือกrecipeจากnested calibrationและตรึงก่อนeval ผล:

| ค่าวัด | Binary เดิม→ใหม่ | RF11 เดิม→ใหม่ |
|---|---:|---:|
| FPR เฉลี่ยheld | 0.4040→0.1593% | 0.3566→0.1416% |
| Worst held-block FPR | 7.1447→4.1885% | 4.6394→3.7235% |
| FP เปลี่ยน | −6,682 | −6,856 |
| FN เปลี่ยน | +1,145 | +3,958 |

ผ่านgateทั้งคู่10→18/27 แต่RF11 unmatched TCP/UDP Recall38.70/31.36→17.17/12.62% และworst score-tie sensitivityไม่ดีขึ้น จึงเก็บเป็นผลทดลอง ไม่ใช่รุ่นที่ควรแทนbaselineทั้งระบบ

## 4. รุ่นฝึก RF ล่าสุด: เปรียบเทียบเฉพาะ9งานเดียวกัน

RF pattern v3 ครอบคลุมfolds01/04/05×seeds42–44 เลือกจากปัญหาที่เห็นแล้ว ฝึกใหม่18โมเดลโดยคงactual train rows/features/forest parametersของbaselineแต่ละjob เปลี่ยนsample weightsภายในsource fileให้rare train patternsมีอิทธิพลเพิ่ม แล้วเลือกV0/V1บนVMด้วยnovel/typeguardsก่อนcalibration ใช้C4สูตรเดิมแยกคะแนนแต่ละโมเดล

ผลหลักคือ validation_guard_selected ไม่ใช่การเลือกตัวที่ดูดีที่สุดบนheldย้อนหลัง:

| ค่าวัด | Binaryเดิม→selected | RF11เดิม→selected |
|---|---:|---:|
| Precision detection เฉลี่ยอุปกรณ์ | 99.9769→99.9788% | 99.9765→99.9758% |
| Recall detection เฉลี่ยอุปกรณ์ | 99.8530→99.9814% | 99.6106→99.4538% |
| F1 detection เฉลี่ยอุปกรณ์ | 99.9137→99.9801% | 99.7887→99.7073% |
| Macro attack Recall | 99.8063→99.9795% | 99.5030→99.2961% |
| FPR เฉลี่ยอุปกรณ์ | 0.4102→0.3719% | 0.3819→0.3824% |
| Worst held-block FPR | 3.1242→3.1242% | 1.2739→1.2586% |
| FN รวม | 32,327→2,921 | 88,325→124,416 |
| FP รวม | 2,964→2,712 | 2,873→2,973 |

ผ่านoriginal gateร่วมกัน4/9→4/9 ไม่เทียบสัดส่วนนี้ตรงๆกับ10/27หรือ18/27เพราะเป็นsubsetต่างกัน

| Unmatched class Recall เฉลี่ยอุปกรณ์ | Binaryเดิม→selected | RF11เดิม→selected |
|---|---:|---:|
| Gafgyt TCP | 57.80→56.80% | 58.99→62.93% |
| Gafgyt UDP | 49.38→50.88% | 54.29→57.85% |
| Mirai UDPplain | 98.29→99.99% | 97.11→95.53% |

supportของ9งานคือTCP1,532,UDP1,763,UDPplain1,217,826 evaluation instances ทั้งสองโมเดลใช้กลุ่มเดียวกัน แถวอาจซ้ำข้ามfold/seed ค่าbaselineของsubsetนี้ต่างจากbaseline27งานจึงต้องเทียบคู่ภายในตารางเท่านั้น

BinaryลดFNได้ประมาณ90.96%ใน9งานนี้ แต่กลุ่มย่อยยังไม่ผ่านguard3/9งาน และworstFPRเกิน2% ผลต่างFPRเฉลี่ยแบบจับคู่มีช่วงสำรวจ−0.1200ถึง+0.0165ppซึ่งคร่อม0 จึงยังไม่รับรองว่าลดFPRสม่ำเสมอทุกอุปกรณ์ แม้ค่าเฉลี่ยที่วัดลดลง

RF11ที่เลือกจากVMยังไม่ควรแทนbaseline กรณีfold04/seed44 Provision737มีUDPplainunmatched support56,681ครั้ง Recall93.47→46.86% แม้ผ่านguardsบนVM อีกด้านfixedweightedทุกงานได้FN55,752ซึ่งดีกว่าbaselineโดยรวม แต่บางงานเสียtypeF1/novelclassบนVM จึงไม่เปลี่ยนprimaryselectionย้อนหลังจากheldที่เห็น

### เมื่อ RF11 ต้องทายชื่อ11คลาสจริง

บนheldของ9งานนี้ เป็นMacro F1เฉลี่ยอุปกรณ์/context:

| วิธีอ่านชื่อคลาส | Baseline | Weightedทุกงาน | เลือกบนVM |
|---|---:|---:|---:|
| Argmax11คลาส | 95.2278% | 94.8168% | 95.2261% |
| GatedตามC4ก่อนรายงานชนิด | 94.9169% | 94.6789% | 94.7626% |

F1ชื่อคลาสประมาณ95%นี้คนละตัวกับF1normal/attackประมาณ99.9% ไม่ใช้สลับกัน

## 5. AE ตอนนี้ช่วยอะไรได้

ในbaseline27งาน เมื่อคงRF cutoffของกฎORไว้แล้วค่อยเพิ่มAE: binaryเพิ่มTP24/FP795; RF11เพิ่มTP18,729/FP605 เป็นrepeated evaluation instances RF11ได้TPเพิ่มใน5/27งาน ประโยชน์ส่วนใหญ่SYN16,237และACK2,434 ส่วนUDPplainเพิ่ม26ครั้ง ไม่มีการทดสอบว่าAEตรวจunknownattackจริงได้แล้ว

จึงเหมาะเก็บAEเป็นตัวเสริมที่ต้องพิสูจน์ผลเพิ่มและต้นทุนFPแยกรายอุปกรณ์ ไม่ใช้เพิ่มความซับซ้อนเพื่อกลบปัญหาRF11selection และไม่สรุปว่าเพิ่มepochsแล้วdetectionจะดีขึ้นเพียงเพราะlossยังลด

## 6. ลำดับปรับปรุงที่แนะนำ

### อันดับ1 — ปรับวิธีเลือกโมเดลให้ตรวจข้ามอุปกรณ์ภายใน train

ใช้train5อุปกรณ์สร้างinner leave-one-device-out: fitอีก4 ตรวจอุปกรณ์ที่เว้น หมุนครบ; scaler/weights/referenceใดต้องคำนวณเฉพาะinner fit การสร้างunmatched masksต้องเทียบกับinner fitจริง ไม่ใช้referenceจากทั้ง5ซึ่งมีอุปกรณ์innerheldรวมอยู่แล้ว ห้ามใช้outer threshold/testมาฝึกหรือเลือกcandidate

ตรวจclass coverageแต่ละinner split อุปกรณ์บางรุ่นไม่มีMirai จึงรายงานN/A/supportตามจริงและไม่ถือN/Aเป็น0/ผ่านโดยอัตโนมัติ เลือกด้วยworst-device FPR, overall/type/novel Recall และsupport guards ไม่ใช่ค่าเฉลี่ยVMอุปกรณ์เดียว คงouterVM/threshold/test rolesและเกณฑ์เดิมไว้เพื่อเปรียบเทียบ

เหตุผลจากผลเรา: RF11ผ่านVMแต่heldเสียUDPplain46.61ppในกรณีใหญ่ แสดงว่าการเลือกจากVMเดียวไม่เพียงพอ แนวคิดgrouped splitและแยกmodel selectionออกจากevaluationอ้าง [sklearn grouped CV](https://scikit-learn.org/1.8/modules/cross_validation.html#cross-validation-iterators-for-grouped-data), [LeaveOneGroupOut](https://scikit-learn.org/1.8/modules/generated/sklearn.model_selection.LeaveOneGroupOut.html), [nested CV](https://scikit-learn.org/1.8/auto_examples/model_selection/plot_nested_cross_validation_iris.html) ไม่รับรองว่าจะชนะก่อนทดลอง

### อันดับ2 — พัฒนาbinary candidateและแก้failure casesก่อนขยาย27

เก็บweighted binaryเป็นcandidate วิเคราะห์3งานที่novelTCP/UDPเสียguardและnormalFPRสูงรวมถึงmassของscore ties ทดลองความแรงweightsหรือregularizationทีละปัจจัยในรุ่นแยก กำหนดตัวเลือก/guardsก่อนรัน ไม่เลือกจากheldเก่าแล้วอ้างunbiased เมื่อผ่านpilotจึงขยาย27งานและดูpaired improvementsทุกอุปกรณ์/seed ไม่บังคับว่านโยบายต้องชนะ

เกณฑ์เสถียรเดิมไม่เปลี่ยน เพิ่มการติดตามunmatched subgroupที่ประกาศในรุ่น3ควบคู่ และติดตาม11classMacroF1เมื่อใช้RF11 การทดสอบซ้ำบนdevelopmentไม่สร้างindependentconfirmationขึ้นมาเอง

### อันดับ3 — เสริมหน้าที่เป็นระบบสองขั้นเมื่อฐานตรวจจับเสถียร

ข้อเสนอที่ยังไม่ได้ทดลอง: ใช้binaryตรวจnormal/attack และให้RF11/attack-type classifierอธิบายชนิดของแถวที่ผ่านขั้นแรก ประเมินend-to-endรวมโจมตีที่binaryพลาดด้วย ไม่รับรองว่าเพิ่มclassifierแล้วdetectionจะดีขึ้น ความไม่แน่ใจของชนิดควรมีผลลัพธ์ยังระบุชนิดไม่ได้หลังcalibratepolicyและทดสอบ ไม่บังคับเรียกชื่อคลาสที่มั่นใจต่ำ

AEให้ทดลองเป็นช่องเสริมหลังRFbaseเสถียร ตรวจRF-only/AE-only/bothรายคลาสที่RF cutoffคงเดิมและคุมOR FPจริง ประโยชน์ที่วัดได้ตอนนี้SYN/ACK ไม่ใช่หลักฐานunknownattack ถ้าทดลองepochsเพิ่มให้แยกจากการปรับRF เพื่อระบุสาเหตุของผลได้

### อันดับ4 — ยืนยันข้อมูลใหม่และfeature pipelineก่อนใช้จริง

ตรวจตัวสกัด115features/HH_jit/warm-up/stateให้ตรงschemaและความหมายของtrainingfeatures ใช้golden capture/replay เปรียบเทียบกับreference และเก็บrecordingใหม่ที่มีlabelsเชื่อถือได้ แยกอุปกรณ์/เวลา/recordingจากdevelopmentให้ชัด จึงทดสอบรุ่นที่freezeแล้ว

วัดfalse alertsต่อชั่วโมง/อุปกรณ์, missed events, detection delay, throughput/p95latency และdriftเมื่อมีข้อมูลเวลา ไม่แปลงrowFPRจากCSVเป็นalertsต่อชั่วโมง เพราะN-BaIoT CSVในชุดนี้ไม่มีtimestamps/packet identityพอ ส่วนการทำเว็บสาธิตCSVต้องแยกคำกล่าวอ้างจากการตรวจlive traffic ตาม [WEBAPP_PLAN_TH.md](./WEBAPP_PLAN_TH.md)

## 7. สิ่งที่ยังไม่ควรสรุปจากผลปัจจุบัน

- คะแนน99.9%ไม่ได้หมายความว่าแม่นยำกับทุกอุปกรณ์หรือชื่อโจมตีถูก99.9%
- ค่าเฉลี่ยFPRต่ำไม่ได้หมายความว่าworstblockผ่านเกณฑ์
- matchedไม่ได้พิสูจน์leakage และunmatchedไม่ได้ยืนยันrecordingใหม่
- train/validation gapไม่ได้แยกoverfittingกับdomain shiftอย่างเด็ดขาด
- ผล9งานไม่แทน27งาน และผลdevelopmentไม่แทนindependentfinalevaluation
- ยังไม่มีหลักฐานให้เปลี่ยนdataset, ลบduplicates, ทิ้งHH_jit หรือเลือกโมเดลซับซ้อนขึ้นโดยอัตโนมัติ

## แหล่งผลภายในโครงการ

- [Baseline27และfailure analysis](./results/multidevice_development_analysis_v1/SUMMARY_SIMPLE_TH.md)
- [การวัด1–3](./results/multidevice_measurements_v1/SUMMARY_SIMPLE_TH.md)
- [การวัด4–6](./results/multidevice_measurements_4_6_v1/SUMMARY_SIMPLE_TH.md)
- [Threshold transfer v2](./results/threshold_transfer_v2/SUMMARY_SIMPLE_TH.md)
- [RF pattern weighting v3](./results/rf_pattern_v3/SUMMARY_SIMPLE_TH.md)

ตัวเลขที่คำนวณเพิ่มเพื่อรายงานนี้และSHAของแหล่งผลบันทึกใน results/model_assessment_20261025_v1/assessment_metrics.json ไม่เขียนทับรายงาน/โมเดลเก่า
