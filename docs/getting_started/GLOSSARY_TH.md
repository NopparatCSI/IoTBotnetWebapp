# อภิธานศัพท์ ML1 by Plan E — สำหรับมือใหม่และทีมพัฒนา

อัปเดต 26 ตุลาคม 2026 · ใช้คู่กับ [คู่มือทีม][guide]

คอลัมน์ “เข้าใจง่าย” ช่วยอ่านแชทและรายงาน ส่วนคอลัมน์สุดท้ายอธิบายความหมายเฉพาะโครงการและข้อที่มักสับสน ตัวอย่างที่ระบุว่าสมมติไม่ใช่ผลโมเดลจริง

## 1. ข้อมูลและการโจมตี

| คำศัพท์ | เข้าใจง่าย | ความหมายในโครงการ/ข้อควรแยก |
|---|---|---|
| IoT | อุปกรณ์เชื่อมเครือข่าย เช่นกล้องหรือกริ่ง | Datasetมี9รุ่น ไม่ใช่ทดสอบIoTทุกชนิดแล้ว |
| Botnet | กลุ่มอุปกรณ์ที่ถูกควบคุมให้ทำกิจกรรมร่วมกัน | ทายlabelคล้ายbotnetยังไม่ยืนยันการติดเชื้อ |
| N-BaIoT | ชื่อdatasetที่เราใช้ | มีbenignและattackจาก9อุปกรณ์ในโครงการนี้ |
| Dataset | ชุดข้อมูล | แยกต้นฉบับ สำเนาcache และแถวที่เลือกฝึก |
| CSV | ตารางในไฟล์ข้อความ | ต้องตรง115featuresตามschema ไม่ใช่CSVใดก็ป้อนได้ |
| Row / sample | ข้อมูลหนึ่งตัวอย่าง | หนึ่งแถวไม่ใช่หนึ่งincidentอิสระเสมอ |
| Feature / feature vector | ตัวเลขที่ให้โมเดลอ่าน / ชุดตัวเลขหนึ่งแถว | ใช้115ค่าสถิติของทราฟฟิก ไม่รวมชื่ออุปกรณ์ |
| Label / ground truth | คำตอบจริงตามdataset | แยกจากคำตอบที่โมเดลทาย |
| Class | หมวดคำตอบ | RF11มีbenignและattack10ชื่อ รวม11คลาส |
| Benign | ข้อมูลปกติ | ใช้คำนวณFPRและใช้ฝึกAE |
| Attack | ข้อมูลที่labelระบุว่าโจมตี | ไม่ได้แปลว่าโมเดลตรวจพบทุกแถว |
| Gafgyt / Mirai | ชื่อกลุ่มmalware/labelsต้นทาง | ชื่อที่ทายไม่ใช่หลักฐานforensicsยืนยันfamily |
| TCP / UDP | วิธีสื่อสารบนเครือข่ายคนละแบบ | TCP/UDPปกติไม่เท่ากับโจมตี ชื่อgafgyt_tcp/udpเป็นlabelโจมตีเฉพาะ |
| Scan / flood | ค้นหาเป้าหมาย / ส่งทราฟฟิกจำนวนมาก | ไม่รวมทุกคลาสเป็นDDoS และข้อมูลตัวเดียวไม่พิสูจน์หลายแหล่งโจมตี |
| Schema | แบบแปลนของตาราง | ต้องตรงชื่อ ลำดับ ชนิดและจำนวนfeatures |
| Metadata | ข้อมูลบอกที่มา | device_id,file_id,source_file,row_indexใช้ตรวจสอบ ไม่เป็นmodel features |
| Support | จำนวนแถวของกลุ่มที่ใช้วัด | ไม่มีsupportรายงานN/A ไม่คิดคะแนน0เอง |
| Prevalence / prior | สัดส่วนปกติและโจมตี | Precision/APขึ้นกับสัดส่วนนี้ ซึ่งอาจต่างจากเครือข่ายจริง |

## 2. โมเดลและการเตรียมตัวเลข

| คำศัพท์ | เข้าใจง่าย | ความหมายในโครงการ/ข้อควรแยก |
|---|---|---|
| Machine Learning / ML | ระบบเรียนจากตัวอย่าง | ดีบนข้อมูลที่เคยเห็นไม่รับรองข้อมูลใหม่ |
| Supervised learning | เรียนจากตัวอย่างพร้อมคำตอบ | RFใช้featuresคู่labels |
| Random Forest / RF | ต้นไม้หลายต้นช่วยกันลงคะแนน | ผลรวมจากหลายtreesยังไม่ใช่ความเสี่ยงติดเชื้อที่calibrateแล้ว |
| Binary | คำตอบ2กลุ่ม | ปกติหรือโจมตี |
| Multiclass / RF11 | คำตอบหลายหมวด | ที่นี่11ชื่อรวมbenign ไม่ใช่โจมตี11แบบบวกปกติ |
| Autoencoder / AE | ฝึกสร้างข้อมูลกลับให้เหมือนเดิม | ฝึกbenign สร้างกลับยากคือanomaly score ไม่ใช่ชื่อโจมตี |
| Pooled AE | AEตัวเดียวเรียนbenignหลายอุปกรณ์ | ต่างจากAEหนึ่งตัวต่ออุปกรณ์ |
| Reconstruction error | ความคลาดเคลื่อนที่AEสร้างกลับ | สูงยังอาจเป็นพฤติกรรมปกติใหม่ได้ |
| Anomaly | สิ่งที่ต่างจากสิ่งที่โมเดลคุ้นเคย | ไม่ใช่คำยืนยันว่าโจมตี |
| Latent vector / bottleneck | ตัวแทนข้อมูลย่อกลางAE | แผนหลักไม่ต่อlatentนี้เข้าRF |
| Fit / training | โมเดลเรียนจากข้อมูล | อ่านรายงานหรือคำนวณคะแนนเดิมไม่เท่ากับฝึกใหม่ |
| Inference / prediction | ใช้โมเดลที่ฝึกแล้วให้คะแนน | ทำได้โดยไม่เปลี่ยนน้ำหนักโมเดล |
| Epoch / batch | ฝึกวนข้อมูลหนึ่งรอบ / กลุ่มแถวที่ประมวลผลครั้งหนึ่ง | คนละอย่างกับfoldและจำนวนtrees |
| Early stopping / patience | หยุดเมื่อผลstopไม่ดีขึ้นตามกฎ | AEใช้benign-stop ไม่ใช้attack/testเลือกจังหวะหยุด |
| Scaler / StandardScaler | แปลงสเกลคอลัมน์ | Fitเฉพาะข้อมูลที่อนุญาต AEมีscalerของตน การไม่เลือกscalerRFไม่ได้ลบscalerAE |
| Signed-log | ย่อขนาดค่าโดยรักษาเครื่องหมาย | ใช้ตามpipelineที่ตรึง ไม่ใช้log1pกับทุกค่าลบเอง |
| float64 / float32 | รูปแบบเก็บตัวเลขละเอียดต่างกัน | Castเป็นfloat32อาจทำให้ค่าต่างเดิมกลายเป็นค่าเดียว จึงระบุprecisionของoverlap |
| Finite | ตัวเลขที่ไม่ใช่NaNหรืออนันต์ | ตรวจร่วมกับschemaก่อนเข้าpipeline |
| NaN / Inf | ค่าที่ไม่เป็นตัวเลขใช้ได้ / ค่าอนันต์ | ไม่ใช่0 ต้องตรวจตามกฎข้อมูล ไม่แทนค่าหรือส่งเข้าโมเดลเอง |
| Mask | ตั้งบางfeatureเป็น0ในpipeline | รุ่น10ปิดMI_dir/H30คอลัมน์ แต่รับ115คอลัมน์เดิม ไม่ลบCSV |
| Ablation / group ablation | ทดลองปิดบางส่วนแล้วดูผล | ช่วยทดสอบการเปลี่ยนนั้น ไม่พิสูจน์causalityของเหตุการณ์จริงโดยลำพัง |
| MI_dir / H / HH_jit | ชื่อกลุ่มfeaturesในschema | รุ่น10ปิดMI_dir/H คงHH_jitไว้ ตัวสกัดและหน่วยตรงรุ่นของHH_jitยังต้องยืนยัน |
| Pipeline | ขั้นตอนแปลงข้อมูลและโมเดลที่ต่อกัน | Mask/preprocessingต้องตรงกันตอนfit/inference |
| Hyperparameter | ค่าตั้งก่อนฝึก เช่นdepthหรือleaf | ต่างจากparametersที่เรียนจากข้อมูล |
| Tree / depth / leaf | ต้นไม้ / ความลึก / ปลายทางตัดสิน | Referenceมี300trees,depth20,min_samples_leaf1 |
| max_features=sqrt | กฎจำนวนfeaturesที่พิจารณาตอนหาsplit | รุ่นนี้รับ115features จึงบันทึกmax_features10 ไม่เปลี่ยนเป็นsqrt85เอง |
| Bootstrap | สุ่มแถวพร้อมคืนเพื่อฝึกแต่ละtree | เป็นส่วนของRF ต่างจากการสุ่มrow manifestก่อนฝึก |
| Class weight | น้ำหนักตามคลาส | balanced_subsampleยังใช้ในreference |
| balanced_subsample | ชื่อกฎถ่วงสมดุลคลาสของRF | คิดน้ำหนักตามสัดส่วนคลาสในbootstrapของแต่ละtree ไม่ใช่น้ำหนักความถี่pattern |
| Sample / pattern weight | น้ำหนักรายแถว/ความถี่รูปแบบ | รุ่น13ทดลองเพิ่มแล้วไม่เลือกใช้ แยกจากclass weight |

## 3. การแบ่งข้อมูลและการทดลอง

| คำศัพท์ | เข้าใจง่าย | ความหมายในโครงการ/ข้อควรแยก |
|---|---|---|
| Train / fit set | ข้อมูลที่ใช้สอน | Inner fit3ไม่รวมอีกสองตัวที่กันเป็นcal/held |
| Validation-model / VM | ข้อมูลช่วยเลือกรุ่น/ค่าตั้ง | ใช้เลือกแล้วไม่ใช่ผลอิสระของการเลือกนั้น |
| Calibration / threshold set | ข้อมูลช่วยตั้งจุดแจ้งเตือน | Innerล่าสุดใช้benignของsourceคุมFP ไม่ใช่probability calibration |
| Probability calibration | ปรับความหมายscoreให้สอดคล้องความถี่ที่เกิดจริง | เป็นอีกขั้นจากการเลือกcutoff ไม่อ้างว่าทำแล้วเพียงเพราะมีcalibration set |
| Held / holdout | ข้อมูลที่กันออกจากบางขั้น | บอกด้วยว่ากันจากfit,calหรือouter development ไม่ได้แปลว่าไม่เคยเห็นทั้งโครงการ |
| Outer test | ชุดทดสอบชั้นนอกสำหรับรุ่นตรึงแล้ว | เคยเห็นbinary testเก่าแล้ว รุ่นmaskล่าสุดไม่ได้เปิดoutertestเพิ่ม |
| Outer / inner | การแบ่งชั้นนอก / ย่อยภายในtrain | Outer train5แบ่งinner fit3/cal1/held1ได้ โดยdatasetยังมี9ตัว |
| Cross-device / unseen device | ตรวจอุปกรณ์คนละตัวจากที่สอนโมเดลนั้น | ต้องระบุรอบ/บทบาท ไม่เหมารวมว่าไม่เคยใช้พัฒนา |
| Fold | ชุดแบ่งบทบาทหนึ่งแบบ | fold04เป็นชื่อชุดแบ่ง ไม่ใช่จำนวน4folds |
| Seed | ค่าควบคุมการสุ่มให้ทำซ้ำได้ | seed44ไม่ใช่จำนวน44โมเดล |
| Job | งานตามfold/seedหนึ่งชุด | 9folds×3seeds=27jobsของแผนหนึ่ง ไม่รับรองcandidateที่เพิ่มทีหลัง |
| Fitset | อุปกรณ์/แถวที่ใช้ฝึกหนึ่งชุด | รุ่น10มี10fitsets ไม่ใช่production10รุ่นที่ผ่านแล้ว |
| Route / direction | คู่calibrationต้นทาง→ตรวจปลายทาง | 20ทิศทางอาจใช้แถว/อุปกรณ์เดิมซ้ำ ไม่อิสระ20ชุด |
| Block / rank block | ช่วงแถวตามลำดับvalid rows | 5blocksไม่ใช่5folds และยังไม่ใช่ช่วงเวลาคงที่ |
| Sampling / cap | เลือกตัวอย่าง / เพดานแถว | Attack2,000ต่อไฟล์เป็นเพดานPilot ไม่ใช่ขนาดที่พิสูจน์ว่าเพียงพอ |
| Sampled-training / full-evaluation | ฝึกตัวอย่าง แต่ประเมินทุกvalid rowตามขอบเขตนั้น | ไม่เรียกfull-data training |
| Row manifest | บัญชีแถวที่ถูกเลือกและบทบาท | ใช้ตรวจactual training rowsและทำซ้ำ |
| Baseline / control / reference | วิธีใช้เป็นตัวเทียบ | ระบุรุ่นเสมอ เช่นoriginal115หรือmask/sqrt ไม่ใช่baselineตัวเดียวตลอด |
| Candidate | วิธีทดลองที่อาจเลือกใช้ | ยังไม่ผ่านเกณฑ์ก็ยังไม่ใช่รุ่นอนุมัติ |
| Pilot / benchmark | ทดลองจำกัดขอบเขต / เปรียบเทียบตามกรอบ | Pilotผ่านไม่รับรองทุกอุปกรณ์หรือlive |
| Single-factor experiment | เปลี่ยนหนึ่งปัจจัยเพื่อดูผล | เพิ่มจำนวนแถวโดยคงsampling แยกจากเปลี่ยนวิธีsamplingพร้อมกัน |
| Leakage | ข้อมูลที่ควรกันไว้หลุดมาช่วยเรียนหรือเลือก | Featureเท่ากันเพียงอย่างเดียวไม่พิสูจน์leakage |
| Exploratory / confirmatory | สำรวจตั้งสมมติฐาน / ตรวจข้อกำหนดที่ตรึงไว้ | ออกแบบหลังเห็นผลต้องเปิดเผยและหาหลักฐานอิสระเพิ่ม |
| Generalization / overfitting | ใช้ได้กับข้อมูลใหม่ / เกาะรายละเอียดที่เรียนมากไป | Train-validationห่างกันมีได้หลายสาเหตุ ไม่ยืนยันoverfitอย่างเดียว |
| Domain / score shift | ข้อมูลหรือคะแนนเปลี่ยนเมื่อย้ายบริบท | Benignอีกอุปกรณ์อาจได้scoreสูง แม้sourceคุมFPRได้ |
| Protocol / lock | กฎทดลอง / หลักฐานตรึงไว้ | ระบุสิ่งที่จะเปลี่ยน วิธีเลือกและเกณฑ์ก่อนfit |

## 4. คะแนน จุดตัด และตัววัดคุณภาพ

| คำศัพท์ | เข้าใจง่าย | สูตร/ข้อควรแยก |
|---|---|---|
| Score | ตัวเลขที่ใช้จัดอันดับ/ตัดสิน | ดูนิยามแต่ละโมเดล ไม่ใช่โอกาสติดเชื้ออัตโนมัติ |
| RF11 attack score | คะแนนรวมคลาสโจมตี | 1-p(benign) อ่านตำแหน่งจากclasses_จริง |
| Argmax / closed-set class | ชื่อที่ได้คะแนนสูงสุด | ต่างจากกฎแจ้งเตือนattack score>=cutoff |
| Cutoff / threshold | เส้นแบ่งเตือนหรือไม่ | ตัวอย่างสมมติscore0.08>=0.05จึงเตือน ไม่ใช่cutoffที่เลือกใช้จริง |
| Comparator / tie | เครื่องหมายเปรียบเทียบ / คะแนนเสมอกัน | ใช้>=และคุมFPแบบinteger ไม่สุ่มแยกแถวscoreเสมอกัน |
| FPR budget | เพดานเตือนผิดบนbenign | Budget1%ของกลุ่มไม่รับรองทุกอุปกรณ์ใหม่ได้1% |
| TP / true positive | โจมตีและเตือนถูก | นับจากlabelและกฎแจ้งเตือนที่กำหนด |
| FP / false positive | ปกติแต่เตือนว่าโจมตี | เพิ่มภาระตรวจคำเตือน |
| TN / true negative | ปกติและไม่เตือน | อยู่ในตัวหารFPRร่วมกับFP |
| FN / false negative | โจมตีแต่ไม่เตือน | โจมตีที่พลาดตามกฎนั้น |
| FPR | จากปกติทั้งหมด เตือนผิดเท่าไร | FP/(FP+TN) น้อยดีกว่า |
| Recall / TPR | จากโจมตีจริงทั้งหมด พบเท่าไร | TP/(TP+FN) สูงดีกว่า |
| Precision | จากคำเตือนทั้งหมด โจมตีจริงเท่าไร | TP/(TP+FP) ขึ้นกับprevalence |
| Accuracy | จากทุกแถว ทายถูกเท่าไร | (TP+TN)/ทั้งหมด อาจสูงแม้พลาดกลุ่มเล็กมาก |
| Detection F1 | สมดุลPrecisionกับRecallของการเตือน | 2TP/(2TP+FP+FN) ไม่ใช่typeF1 |
| Type F1 / present-class macroF1 | คุณภาพตั้งชื่อเฉลี่ยคลาสที่มีsupport | 98.25%ของรุ่นปัจจุบันเป็นตัวนี้ ไม่ใช่พร้อมproduction98.25% |
| Macro / micro | เฉลี่ยกลุ่มเท่ากัน / รวมจำนวนก่อนคำนวณ | ระบุว่าmacroตามclass,deviceหรือfold เพราะผลต่างกัน |
| Mean / worst | ค่าเฉลี่ย / กรณีแย่สุด | FPRเฉลี่ยต่ำยังมีdevice/blockแย่ได้ |
| ROC AUC | ความสามารถจัดอันดับโจมตีเหนือปกติข้ามจุดตัด | ไม่ใช่Recallที่จุดใช้งาน และไม่ใช่โอกาสจับโจมตีร้อยละนั้น |
| PR / AP | Precision-Recall / สรุปตามนิยามAP | ไวต่อprevalence จึงระบุpriorและsupport |
| pp / percentage point | ส่วนต่างเปอร์เซ็นต์ตรง ๆ | 1%→2%เพิ่ม1pp แต่เพิ่มสัมพัทธ์100% |
| Guard / gate / eligible | ข้อกำหนดผ่านก่อนยอมรับcandidate | ผ่านFPRตัวเดียวไม่เท่ากับผ่านทุกguard |
| Coverage / useful | ครอบคลุมพอ / กฎยังมีประโยชน์ | กฎไม่เตือนเลยมีFPR0แต่ต้องดูRecallและusefulด้วย |
| Uncertainty / interval | ความแปรปรวนและช่วงที่ประมาณ | คำนึงdevice/fold/seedและแถวสัมพันธ์กัน ไม่สมมติทุกแถวเป็นอิสระ |

ตัวอย่างสมมติ: ปกติ1,000แถวเตือนผิด20คือFPR2% โจมตี100แถวพบ90คือRecall90% แม้Accuracyรวม97.27% ยังพลาดโจมตี10% ตารางคำนวณอยู่ในคู่มือทีมส่วน6

เกณฑ์หลักคุมdeviceFPR<=1.2%และทุกrank block<=2% พร้อมguardRecall/F1/coverageของprotocolที่เกี่ยวข้อง ไม่ใช้ค่าเฉลี่ยหรือF1ตัวเดียวตัดสิน

## 5. ความซ้ำ ความครอบคลุม และการตรวจสอบ

| คำศัพท์ | เข้าใจง่าย | ความหมายในงานนี้ |
|---|---|---|
| Pattern / exact match | ชุดค่าที่ตรงทุกfeatureที่เทียบ | ระบุ115ก่อนmaskหรือ85activeหลังmask และfloat32/64 |
| Fingerprint | รหัสย่อของเวกเตอร์เพื่อเทียบจำนวนมาก | ใช้BLAKE2b128และnormalize signed zeroตามโค้ด มีตรวจprojection/ตัวอย่าง ไม่ใช่IDเหตุการณ์ |
| Matched / unmatched | ตรง / ไม่ตรงtraining reference | ไม่ตรงไม่แปลว่าโจมตีใหม่ ตรงไม่รับรองทายถูก |
| Actual training reference | Inputของแถวที่โมเดลนั้นได้fitจริง | ไม่ใช้ทุกแถวdatasetแทนreference |
| Common-unmatched | กลุ่มไม่ตรงreferenceร่วมที่ตรึงเพื่อเทียบหลายrotation/model | อ่านนิยามprecisionของรอบนั้น ต่างจากactual-unmatchedได้ |
| Effective / masked space | Inputหลังแปลงที่โมเดลเห็นจริง | Maskทำให้เวกเตอร์ต่างเดิมตรงกันได้ |
| Label collision | Inputเหมือนแต่หลายlabel | อาจเป็นTCP/UDPต่างclass ไม่ใช่benign/attackเสมอ และไม่พิสูจน์labelผิด |
| Pattern coverage | มีตัวแทนกี่แบบจากทุกแบบ | นับแบบเท่ากัน เช่น22/477=4.61% |
| Remaining-row coverage | แถวส่วนที่เหลือตรงแบบที่มีในsampleเท่าไร | ถ่วงตามจำนวนแถว จึงสูง99.9%ได้แม้pattern coverageต่ำ |
| Marginal / joint support | ครอบคลุมแต่ละfeature / ความสัมพันธ์ร่วม | อยู่ในmin/maxทุกคอลัมน์ไม่รับรองjoint support |
| Oracle | คำตอบช่วยวินิจฉัยจากข้อมูลที่ไม่ใช้เลือกจริง | Target-benign oracleไม่เป็นcutoffdeploymentหรือผลอิสระ |
| Evaluation instance | ครั้งที่แถวถูกประเมิน | ข้ามseed/fold/rotationนับแถวซ้ำได้ ไม่ใช่uniqueincident |
| Artifact | สิ่งที่เก็บจากงานทดลอง | โมเดล/scaler/scores/config/metrics/รายงาน |
| Source snapshot | สำเนาโค้ดและแผนของรอบนั้น | ให้รู้ว่าใช้รุ่นไหน ไม่ใช้โค้ดปัจจุบันแทนย้อนหลังเอง |
| Checksum / SHA-256 | รหัสตรวจไฟล์ยังตรงเดิมหรือไม่ | ตรวจbytesของdataset/model/manifest |
| Manifest / integrity audit | บัญชีไฟล์ / ตรวจความตรงกัน | ผ่านauditหมายถึงหลักฐาน/โปรแกรมตรวจผ่าน ไม่ใช่ผ่านคุณภาพใช้งาน |
| Cache / archive | สำเนาอ่านเร็ว / สำเนาบีบอัด | จัดเก็บcacheไม่ใช่ลบdatasetหรือเพิ่มข้อมูลใหม่ |
| Resume / reproducibility | ทำงานต่อ / ทำซ้ำได้ตามเงื่อนไข | ตรงข้อมูล แถว schema preprocessing code environmentและseed |

ตัวอย่างจริง: TCPมีsample10,000แถว แต่แทน22/477แบบหลังmaskเมื่อรวมแบบแยกsourcefileทั้ง5ตัว อีก455แบบอยู่ใน460แถวที่ไม่ถูกเลือก แปลว่าครอบคลุมแบบที่พบบ่อยดีแต่ยังขาดแบบหายาก ไม่สรุปว่าทายผิดทุกแถวที่ไม่ตรง

## 6. ระบบจริงและการนำไปใช้

| คำศัพท์ | เข้าใจง่าย | สิ่งที่ต้องตรวจ |
|---|---|---|
| Feature extractor | แปลงแพ็กเก็ตเป็นค่าสถิติ | ตรงschemaและความหมายเดิม ไม่ใช่แปลงCSVใดก็ได้ |
| Stateful features | สถิติที่ต้องจำประวัติแพ็กเก็ต | ลำดับเวลา เจ้าของstate การresetและการแบ่งworkerมีผล |
| Warm-up / reset | สะสมประวัติเริ่มต้น / เริ่มstateใหม่ | กำหนดก่อนอ่านscoreของlive/replay |
| PCAP / replay | ไฟล์แพ็กเก็ต / นำมาวิ่งซ้ำ | ใช้packet timestampในการสกัด ไม่ใช้ความเร็วอ่านไฟล์แทน |
| Golden capture / compatibility | ชุดอ้างอิง / featuresตรงความหมาย | ต้องมีหลักฐานก่อนอ้างคุณภาพจากCSVไปlive |
| Inference worker / API | ตัวประมวลผล / ช่องทางเรียกบริการ | มีโมเดลไฟล์แล้วไม่แปลว่าบริการพร้อม |
| OR / AND | อย่างน้อยหนึ่งตัวเตือน / ทั้งสองตัวเตือน | วัดFPของกฎร่วมจริง แต่ละตัวคุม1%ไม่รับรองOR1% |
| Alert / incident | คำเตือน / เหตุการณ์ที่จัดกลุ่ม | หลายแถวอาจเป็นเหตุการณ์เดียว ต้องประเมินกติกาที่มีเวลา |
| Shadow mode | ตรวจและเก็บผลก่อนให้ระบบสั่งการจริง | ใช้วัดคุณภาพ/ภาระคำเตือนด้วยหลักฐานlabels |
| Latency / throughput | เวลารอ / จำนวนที่ประมวลผลได้ต่อเวลา | วัดcapture/extraction/inferenceตามขอบเขต ไม่ดูRFอย่างเดียว |
| p50 / p95 | ค่ากึ่งกลาง / ระดับที่95%ของค่าที่วัดไม่เกิน | p95latencyไม่ใช่accuracy95% |
| Deployment / production | เปิดระบบให้บริการจริง | ต้องผ่านคุณภาพโมเดล features ความเร็วและความต่อเนื่อง |
| Rollback / recovery | ย้อนรุ่น / กู้ระบบ | ต้องทดสอบ ไม่เกิดขึ้นเองเพราะfitผ่าน |

## 7. ประโยคสำหรับสื่อสารสถานะให้ตรงกัน

| ต้องการบอก | ประโยคที่ชัดเจน |
|---|---|
| รุ่นอ้างอิง | “คงRF11mask/sqrtรุ่น10เป็นฐานวิจัย ไม่เพิ่มpattern sample weights” |
| งานรุ่น14 | “ตรวจcoverageเสร็จ ยังไม่เลือกแถวหรือฝึกcandidateใหม่” |
| คะแนน98.25% | “Present-class macroF1ของชื่อในdevelopment ไม่ใช่พร้อมproduction” |
| ผ่าน65% | “ผ่านFPR13จาก20ทิศทางที่สัมพันธ์กัน ไม่ใช่พร้อมใช้งาน65%” |
| จำนวน9/5/3 | “Dataset9ตัว outer train5 และinner fit3แต่ละรอบ” |
| ข้อมูลซ้ำ | “เวกเตอร์ตรงตามprecision/referenceที่ระบุ ยังไม่ยืนยันrecordingเดียวกัน” |
| ลองแล้วไม่เลือก | “เก็บผลแยกและคงcontrol ไม่ได้ลบหลักฐานผลลบ” |

ดูนิยามเชิงทดลองเพิ่มใน [แผนหลัก][plan], [protocolรุ่น10][v10], [protocolcoverageรุ่น14][v14] และ [แผนเว็บ][web]

[guide]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/getting_started/TEAM_GUIDE_TH.md
[plan]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/PLAN_TH.md
[v10]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_GROUP_MASK_V10_PROTOCOL_TH.md
[v14]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/COVERAGE_DIAGNOSTICS_V14_PROTOCOL_TH.md
[web]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/WEBAPP_PLAN_TH.md
