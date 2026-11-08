# คู่มือโครงการสำหรับสมาชิกทีม — ML1 by Plan E

> โครงสร้างล่าสุด: โค้ดรวมใต้src,สคริปต์อยู่scripts,testsรวมที่tests,metadataอยู่data/metadata และตัวชี้โมเดลอยู่models/research_reference ใช้project.pyเพื่อรันโค้ดเก่าจากโครงสร้างใหม่ ดู [แผนผังปัจจุบัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/development/DIRECTORY_STRUCTURE_TH.md)


> อัปเดตโครงสร้าง: เอกสารจากrootย้ายจริงเข้าdocsแล้ว เหลือREADMEที่root ใช้ `python project.py <script.py> ...` หรือ `python project.py -m <module> ...` แทนการเรียกrunnerเก่าโดยตรง ตัวเรียกจะเปิดสำเนาเอกสารตำแหน่งเก่าชั่วคราวขณะรันและเก็บออกเมื่อจบ โดยไม่แก้โค้ดการทดลองหรือโมเดลเดิม


อัปเดต 26 ตุลาคม 2026 · สำหรับสมาชิกใหม่ ผู้พัฒนาต่อ และผู้จัดทำรายงาน

โครงการอยู่ที่ `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE` อ่านคู่กับ [คำศัพท์พร้อมตัวอย่าง][glossary] และ [ประวัติการพัฒนา][history]

## 1. โครงการนี้ทำอะไร — อธิบายสำหรับมือใหม่

เราต้องการให้คอมพิวเตอร์ช่วยดูทราฟฟิกของอุปกรณ์ IoT เช่น กล้องและกริ่งประตู แล้วตอบว่า **ข้อมูลนี้คล้ายการโจมตีหรือไม่ และถ้าคล้าย คล้ายชนิดใด**

มีผู้ตรวจสองแบบ: RF เรียนจากตัวอย่างที่รู้คำตอบว่าปกติหรือโจมตี ส่วน AE ฝึกเลียนแบบลักษณะข้อมูลปกติ ถ้าสร้างข้อมูลใหม่กลับได้ยากก็ให้คะแนนว่าแปลก ความแปลกยังอาจเป็นพฤติกรรมปกติที่ไม่เคยเห็น จึงต้องตรวจการเตือนผิดด้วย

เป้าหมายวิจัยคือดูว่าโมเดลใช้กับ **อุปกรณ์ที่กันออกจากการฝึก** ได้ดีเพียงใด ไม่ได้ดูเฉพาะคะแนนบนข้อมูลที่เคยฝึกเอง เว็บตรวจไฟล์และทราฟฟิกจริงเป็นปลายทางที่ยังต้องพัฒนาและตรวจรับเพิ่มเติม

**สถานะปัจจุบัน:** รุ่น32ทดลองRF11/binaryด้วยweightsเดียวกันเสร็จ FP/FNรวม RF11fixed1107/17 binaryfixed5191/13 เทียบRF11เดิม1142/17; Binaryน้ำหนักแถวเดียวกันยังไม่ผ่านเงื่อนไขทั้งprimaryและpractical จึงคงRF11รุ่นอ้างอิงเดิมและไม่ขยายconfirmation อ่าน [ผลรุ่น32](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/SUMMARY_SIMPLE_TH.md)

## 2. คนเพิ่งเข้าทีมควรอ่านอะไรตามลำดับ

| ลำดับ | อ่าน | จะได้รู้อะไร |
|---|---|---|
| 1 | คู่มือนี้ ส่วน1–6 | เป้าหมาย ข้อมูล โมเดล และวิธีประเมิน |
| 2 | [GLOSSARY_TH.md][glossary] | ความหมายศัพท์และข้อที่มักเข้าใจสลับกัน |
| 3 | [MODEL_DEVELOPMENT_HISTORY_TH.md][history] | ทดลองอะไรแล้ว เก็บอะไร และอะไรไม่เลือกใช้ |
| 4 | [CURRENT_RESEARCH_REFERENCE.json][reference] | รายการโมเดลที่เป็นฐานอ้างอิงจริง |
| 5 | [สถานะความเสถียร][status] และ [ผลล่าสุดรุ่น32](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/SUMMARY_SIMPLE_TH.md) | ปัญหาที่ยังเหลือและงานล่าสุด |
| 6 | [แผนหลัก][plan] และ protocol ของงานที่จะทำ | กฎการทดลองและการป้องกันข้อมูลรั่วไหล |
| 7 | [แผนเว็บ][web] | สิ่งที่ต้องเพิ่มก่อนรับไฟล์และทราฟฟิกจริง |

เอกสารเก่าบางไฟล์มีคำว่า “ยังไม่เริ่ม” ตามวันที่จัดทำ ให้ดูรุ่นและขอบเขตของรายงานประกอบ ดูรุ่นอ้างอิงจากรายการข้อ4 และประวัติจากข้อ3 ไม่เลือกโมเดลจากชื่อโฟลเดอร์ที่เลขสูงสุดเพียงอย่างเดียว

## 3. ข้อมูลที่ใช้และความหมายของหนึ่งแถว

### สำหรับมือใหม่

ใช้ dataset N-BaIoT ที่มีข้อมูลปกติและการโจมตีจากอุปกรณ์9รุ่น รวม89CSV,7,062,606แถวที่ใช้ได้ และ115features แต่ละแถวเป็นค่าสถิติของทราฟฟิกที่สกัดมาแล้ว ไม่ใช่ข้อความแพ็กเก็ตดิบ และแถวใกล้กันอาจมีประวัติสะสมร่วมกัน

**Feature** คือค่าที่โมเดลอ่าน ส่วน **label** คือคำตอบที่ใช้สอนและตรวจผล เช่น benign หรือ gafgyt_udp ชื่ออุปกรณ์และชื่อไฟล์มีไว้บอกที่มา ไม่ถูกป้อนให้โมเดลจำเป็นfeatures

### รายละเอียดสำหรับผู้พัฒนา

| รายการ | ข้อกำหนด |
|---|---|
| Model input | ตัวเลข115คอลัมน์ ชื่อและลำดับตรงschema |
| RF representation ในงานล่าสุด | float32 และทุกค่าต้องfinite |
| RF11 labels | benign, gafgyt_combo, gafgyt_junk, gafgyt_scan, gafgyt_tcp, gafgyt_udp, mirai_ack, mirai_scan, mirai_syn, mirai_udp, mirai_udpplain |
| Metadata | device_id,source_file,file_id,row_index,class_id ใช้ตรวจที่มา ไม่รวมใน115features |
| คลาสที่ไม่มีข้อมูล | Ennio/Samsungไม่มีMiraiในdatasetนี้ รายงานว่าไม่มีsupport ไม่คิดเป็นคะแนน0 |
| ช่วงของค่า | มีค่าบวก ลบ และศูนย์ ไม่สมมติว่าใช้log1pกับทุกคอลัมน์ได้ |
| ตำแหน่งแถว | raw row indexเริ่ม0 และข้อมูลแถวแรกอยู่CSV line2เพราะมีheader |

ข้อมูลที่ผู้ใช้ให้เก็บใน `DatasetsIoTBotnet` ส่วน data root ที่ preparation อ้างอยู่คือ [สำเนาCSVที่คลายและตรวจแล้ว][data] ให้ตรวจตัวชี้จริงใน [implementation lock][implementation] ไม่รวมสำเนาจากหลายตำแหน่งเป็นข้อมูลใหม่เพิ่ม

การพบfeaturesตรงกันทุกค่าจึงมีการวัดoverlapโดยไม่ลบแถวอัตโนมัติ ค่าตรงกันไม่พิสูจน์ว่าเป็นrecordingเดียวกัน และไม่ตรงก็ไม่พิสูจน์ว่าเป็นพฤติกรรมใหม่ ต้องระบุprecisionและtraining referenceด้วย

## 4. โมเดลทำงานอย่างไร

```mermaid
flowchart TD
    A[CSV ที่มี 115 features] --> B[ตรวจ schema และตัวเลข]
    B --> C[RF binary หรือ RF11]
    B --> D[AE ที่เรียนจากข้อมูลปกติ]
    C --> E[คะแนนและชื่อคลาส]
    D --> F[คะแนน reconstruction error]
    E --> G[เทียบจุดตัดของแต่ละวิธี]
    F --> G
    G --> H[เปรียบเทียบ RF-only / AE-only / OR / AND]
    H --> I[รายงานการเตือนผิดและโจมตีที่พลาด]
```

แผนภาพเป็นกรอบเปรียบเทียบ ไม่ได้หมายถึงเลือกORเป็นรุ่นหลักแล้ว RFและAEดูแถวเดียวกันแบบขนาน ไม่ส่งlatent vectorของAEต่อเข้าRFในการทดลองหลัก

### RF binary และRF11

RF binaryตอบปกติ/โจมตี2คลาส ส่วนRF11ตอบชื่อ11คลาส **กฎแจ้งเตือนกับการตั้งชื่อเป็นคนละการตัดสินใจ**:

- RF11ใช้ `attack_score = 1 - p(benign)` โดยอ่านตำแหน่งbenignจาก `classes_` จริง
- เปรียบเทียบscoreกับcutoffด้วย `>=` ตามprotocol
- benignอาจเป็นชื่ออันดับ1 แต่คะแนนโจมตีรวมยังเกินcutoff จึงแจ้งเตือนได้
- RF scoreยังไม่ได้รับรองเป็นความน่าจะเป็นติดbotnetที่calibrateแล้ว จึงไม่แปลscore0.8ว่า “ติดเชื้อ80%”

### Autoencoder

AEเรียนให้สร้างinputกลับจากbenign-fitเท่านั้น ใช้reconstruction errorเป็นคะแนน ส่วนbenign-stopใช้เลือกจังหวะหยุดและbest weights ไม่ใช่แถวอัปเดตน้ำหนักโดยตรง

Pilotตั้งต้นเลือก115→64→16→64→115 ใช้signed-logและStandardScalerที่fitจากbenign-fitตามmanifest ไม่fit scalerใหม่จากvalidation/test การปรับRFล่าสุดไม่ได้เปลี่ยนAE และยังไม่ยืนยันAE+RF11maskเป็นระบบproductionร่วมกัน

### RF11mask/sqrt รุ่น10ที่ใช้อ้างอิงปัจจุบัน

| ส่วน | ค่าปัจจุบัน |
|---|---|
| Input contract | 115featuresเดิม |
| Mask | MI_dir/H30คอลัมน์เป็น0ในpipeline เหลือ85คอลัมน์ที่ให้ข้อมูล |
| RF parametersหลัก | 300trees,depth20,leaf1,max_features=sqrt,bootstrap=True |
| Class weights | balanced_subsample |
| Pattern sample weightsเพิ่ม | ไม่มี |
| ขอบเขตนำร่อง | fold04/seed44,10fitsets,20ทิศทาง |

Maskใช้เหมือนกันตอนfit/inference ไม่ลบคอลัมน์จากCSVและยังคงHH_jitไว้ sqrtยังอิงinput115ของRFตามเดิม รอบนี้ได้max_features10 ไม่เปลี่ยนเป็นsqrt85เอง

ดู [โค้ดmask][maskcode] และ [การฝึก/ทำนายรุ่น10][runcode] อ้างโมเดลจากCURRENT_RESEARCH_REFERENCE.json เพราะ10fitsetsนี้เป็นinner-development references ยังไม่ใช่production modelตัวเดียวที่รับรองแล้ว

## 5. แบ่งข้อมูลอย่างไร และทำไมไม่ฝึกทั้งหมด

### คำอธิบายสำหรับมือใหม่

ให้นึกถึงการสอบกับอุปกรณ์คนละตัว: อุปกรณ์ฝึกใช้สอน อุปกรณ์เลือกโมเดลใช้เปรียบเทียบวิธี calibrationใช้ตั้งจุดแจ้งเตือน และtestใช้ตรวจรุ่นที่ตรึงแล้ว หากเอาข้อมูลสอบกลับมาช่วยเลือก ผลจะดูดีเกินความสามารถกับอุปกรณ์ใหม่

### Outerและinnerเป็นคนละชั้น

| ชั้น | การแบ่ง | ใช้ทำอะไร |
|---|---|---|
| Outerแรก | train6/model-validation1/threshold1/test1 | Pilotและbinary benchmarkตั้งต้น |
| Outerหลายcalibration | train5/model-validation1/threshold2/test1 | เพิ่มอุปกรณ์เลือกจุดตัดให้แยกบทบาทชัด |
| InnerของRFล่าสุด | ภายในtrain5แบ่งfit3/cal1/held1 | ตรวจการถ่ายโอนภายในtrainโดยไม่เปิดouter testเพิ่ม |

Datasetยังครบ9ตัว จำนวน5หรือ3เป็นบทบาทที่ใช้ในรอบนั้น ไม่ใช่ข้อมูลที่เหลือหลังลบ กรอบfit3หมุนครบ10fitsets/20ทิศทางในfold04/seed44 ส่วน9folds×3seedsคือ27jobsของแผนbaselineก่อนหน้า ไม่ใช่การยืนยันmaskล่าสุดครบ27งานแล้ว

### จำนวนแถวและsampling

เพดานPilotคือattack2,000แถวต่อไฟล์ RF benignไม่เกิน20,000ต่ออุปกรณ์ และปรับให้สมดุลตามmanifest ในfold04/seed44 benignจริงคือ13,113ต่ออุปกรณ์ตามตัวที่มีน้อยสุด

5อุปกรณ์trainมีvalid rows3,435,722แถว แต่RF trainที่เตรียมมี145,565แถวหรือ4.24% แต่ละinner modelใช้3อุปกรณ์จึงมี79,339–99,339แถว นี่คือsampled-training ส่วนevaluationใช้ทุกvalid rowตามขอบเขตของงานนั้น ไม่เรียกfull-data training

2,000แถวเป็นค่าตั้งต้นพัฒนา ไม่ใช่ขนาดที่พิสูจน์ว่าเพียงพอ ผลรุ่น14พบsample TCP/UDPได้แบบที่พบบ่อยซ้ำมากและพลาดแบบความถี่1–2ครั้ง จึงเสนอปรับวิธีเลือกแถวก่อน แล้วแยกการทดลองเพิ่มจำนวนเป็นอีกปัจจัย

## 6. อ่านผลให้ถูก: ต้องดูมากกว่าความแม่นยำรวม

### ตัวอย่างสมมติให้คำนวณตาม

มีปกติ1,000แถวและโจมตี100แถว โมเดลเตือนปกติผิด20แถวและพบโจมตี90แถว จะได้TP90,FN10,FP20,TN980:

| ตัววัด | คำนวณ | ผล |
|---|---|---:|
| FPR | FP/(FP+TN) =20/1,000 | 2% |
| Recall | TP/(TP+FN) =90/100 | 90% |
| Precision | TP/(TP+FP) =90/110 | 81.82% |
| Accuracy | (TP+TN)/ทั้งหมด =1,070/1,100 | 97.27% |
| Detection F1 | 2TP/(2TP+FP+FN) =180/210 | 85.71% |

แม้Accuracy97.27%ก็ยังพลาดโจมตี10% จึงอ่านหลายตัววัดคู่กัน จำนวนFPระดับแถวไม่ใช่incident และCSVที่ไม่มีเวลายืนยันไม่ใช้คำนวณfalse alarmsต่อชั่วโมง

### ผลจริงของRF11mask/sqrt ณวันที่อัปเดต

| ตัววัด | ผล | วิธีอ่าน |
|---|---:|---|
| FPRเฉลี่ยheld-device | 1.295% | ให้น้ำหนักอุปกรณ์ตามวิธีในรายงาน |
| FPRอุปกรณ์แย่สุด | 6.088% | บางคู่ยังถ่ายโอนจุดตัดไม่ดี |
| FPRrank blockแย่สุด | 12.196% | ค่าเฉลี่ยกลบช่วงปัญหาได้ |
| Present-class macroF1ของชื่อ | 98.250% | ตั้งชื่อเฉพาะคลาสที่มีsupport ไม่ใช่F1แจ้งเตือน |
| Common TCP Recallหลังmask | 87.329% | กลุ่มที่ไม่ตรงtraining referenceหลังmask |
| Common UDP Recallหลังmask | 76.264% | ยังมีโจมตีที่พลาดในกลุ่มนี้ |
| ผ่านFPRทั้งdevice/block | 13/20คู่ =65% | ไม่ใช่พร้อมproduction65% |

รายงานเก่าใช้common cohortจาก115featuresเดิมจึงมีTCP87.420%/UDP76.732% ต่างกันเพราะกลุ่มแถวอ้างอิง ไม่ใช่ฝึกใหม่ FP/FNที่รวมข้ามrotations/seedsอาจนับแถวเดิมซ้ำ ต้องดูsupportและหน่วยนับก่อนเทียบ

เกณฑ์ปัจจุบันคุมdeviceFPR<=1.2%และทุกblock<=2% พร้อมguardรักษาRecall/F1/coverageตามprotocol **ยังไม่มีcandidateผ่านทุกข้อ** ดู [aggregate metrics][aggregate] และ [cohort metrics][common]

### จำนวนรูปแบบกับจำนวนแถวเป็นคนละความครอบคลุม

หลังmask เมื่อรวมแบบนับแยกsourcefileของ5อุปกรณ์ TCPมีตัวแทน22/477แบบ(4.61%) UDP15/536แบบ(2.80%) แต่ครอบคลุมแถวที่เหลือ99.903%/99.898% เพราะรูปแบบที่พบบ่อยกินแถวส่วนใหญ่ จำนวนแบบนี้ไม่ใช่uniqueทั่วdataset และไม่ใช่Recall

แต่ละไฟล์TCP/UDPมี93–110แบบหลังmask จึงทดลองเพิ่มตัวแทนได้ในงบ2,000แถวเดิม แต่ยังไม่พิสูจน์ว่าจะลดFPหรือเพิ่มRecall ดู [ผลcoverageพร้อมตัวอย่าง][coverage]

## 7. อะไรใช้ต่อ อะไรทดลองแล้วไม่เลือก

| ส่วน | สถานะ |
|---|---|
| RF11mask/sqrt รุ่น10,leaf1,class_weightเดิม | ฐานวิจัยปัจจุบัน |
| Binary/AE/OR/AND | เก็บเป็นแขนเปรียบเทียบ ไม่ได้ลบออก |
| ปิดHH_jit15คอลัมน์ | ไม่เลือก ผลทายชื่อแย่ลงในpilotที่ตรวจ |
| Scale float64ก่อนcastของRF | ไม่เลือกแทนreference แยกจากscalerAE |
| leaf5/20 | ไม่เลือก FP/FNรวมไม่ดีขึ้น |
| max_features0.30 รุ่น12 | ไม่เลือก FNเพิ่มมาก |
| Masked-pattern weights รุ่น13 | ไม่เลือก FPR/FNเพิ่ม |
| เลือกแถวTCP/UDPให้ครอบคลุมแบบหายาก | ข้อเสนอ ยังไม่ได้ฝึก |
| เพิ่มเพดาน5,000/10,000แถว | ข้อเสนอ ยังไม่ได้ทดลอง |

ผลลบและโมเดลเก่ายังเก็บไว้ “ไม่เลือก”ไม่ได้หมายถึงลบartifact รายละเอียดก่อน/หลังอยู่ใน [บันทึกประวัติ][history]

## 8. แผนผังไฟล์สำหรับผู้จะพัฒนาต่อ

โครงสร้างที่จัดหมวดแล้ว: [สารบัญdocs](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/README.md) · [โค้ดและการทดลอง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/development/CODE_MAP_TH.md) · [tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/README.md) · [results](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/INDEX_TH.md) แผนและprotocolย้ายเข้าdocsแล้ว โค้ดเก่ายังตำแหน่งเดิมและเรียกผ่านproject.py

| ไฟล์/โฟลเดอร์ | ใช้ทำอะไร |
|---|---|
| [README][readme] | จุดเริ่มอ่านและลิงก์สำคัญ |
| [PLAN_TH.md][plan], [MULTICLASS_PLAN_TH.md][multiclass] | เป้าหมายและวิธีทดลองตั้งต้น |
| [IMPLEMENTATION_CHECKLIST.md][checklist], [BUILD_STATUS_TH.md][build] | รายการงานและสถานะ มีบันทึกหลายช่วง |
| [MODEL_DEVELOPMENT_HISTORY_TH.md][history] | ลำดับการเปลี่ยนและเหตุผลที่เก็บ/ไม่เลือก |
| [CURRENT_RESEARCH_REFERENCE.json][reference] | family,scope,model pathsและhashesของcontrol |
| [configs][configs] | configurationของแต่ละแผน |
| [src][src] | ฟังก์ชันพื้นฐานอ่าน/แบ่งข้อมูลและตัวช่วย |
| [multidevice_v1][multi], [multidevice_batch_v1][batch] | pipelineและคิวmulti-deviceตามแผนนั้น |
| [rf_group_mask_v10][maskfolder] | โค้ดcontrolปัจจุบัน |
| [coverage_diagnostics_v14][coveragecode] | งานวินิจฉัยcoverage ไม่มีfitโมเดล |
| [results][results] | models,scores,metrics,locks,snapshots,รายงานและcache |
| [tests][tests] และtestsของแต่ละรุ่น | ตรวจโปรแกรม ไม่ใช่ผลความแม่นยำบนข้อมูลจริง |

ในผลทดลอง เริ่มSUMMARY_SIMPLE_TH.md แล้วอ่านINTERPRETATION/REPORTและCSV/JSON หากมีexperiment_lock/REPORT_MANIFESTให้ใช้ตรวจความตรงกับโค้ดและข้อมูลรอบนั้น ไม่แก้ไฟล์ที่ถูกbindเพื่อเปลี่ยนความหมายผลเก่า

### เริ่มตรวจเครื่องโดยไม่ฝึก

เครื่องทำงานนี้มีConda environment `nongpla` รุ่นที่บันทึกในlockล่าสุดคือPython3.11.15,NumPy1.26.4,scikit-learn1.8.0,PyTorch2.11.0และjoblib1.5.3 เป็นสภาพแวดล้อมของผลที่เก็บ ไม่ใช่คำสั่งให้ติดตั้งทับทุกเครื่อง

[requirements.txt][requirements] ระบุช่วงเวอร์ชันกว้าง การทำซ้ำต้องอ่านenvironment/lockของรอบนั้นด้วย การอัปเดตlibraryอาจทำให้ตรวจlockเดิมไม่ผ่าน

ตัวอย่างPowerShellสำหรับดูคู่มือคำสั่งในenvironmentที่มีอยู่:

```powershell
Set-Location 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
conda activate nongpla
python project.py run_multidevice.py --help
python project.py run_multidevice_batch.py --help
```

`--help`แสดงตัวเลือกเท่านั้น ไม่ฝึก ทั้งสองentry pointsเป็นrunnerตามแผนของตน ไม่ใช่คำสั่งฝึกRF11maskล่าสุดโดยอัตโนมัติ ก่อนทำงานใหม่ให้อ่านprotocolและกำหนดoutputรุ่นใหม่ไม่ทับของเดิม

## 9. กติกาทำงานร่วมกันและหลักฐานส่งต่อ

ก่อนทดลอง ระบุคำถามและปัจจัยที่จะเปลี่ยน ระบุfit/cal/held/outer roles,seed,sampling,preprocessingและเกณฑ์ตัดสิน แล้วตรึงแผน/แถวก่อนfit หลังทดลองรายงานทั้งผลดีและเสีย: mean/worst FPR,FP/FN,Recallทุกclass,matched/unmatched,typeF1และsupport พร้อมระบุชุดที่วัดและเคยเห็นมาก่อนหรือไม่

- คงdatasetและlabels ไม่ลบแถวซ้ำเพื่อไล่คะแนน การเปลี่ยนsampleต้องมีmanifestและผลรุ่นใหม่
- ไม่ใช้outer testเลือกmodel,scaler,cutoffหรือsampling ข้อมูลที่เห็นแล้วไม่กลับเป็นอิสระเพียงเปลี่ยนชื่อsplit
- แยกfit/cal/heldในแต่ละรอบ ไม่เอาอุปกรณ์ที่กันออกมาเสริมtraining reference
- Target oracleใช้วินิจฉัย ไม่รับเป็นcutoffใช้งานจริง
- ไม่แก้ไฟล์ที่ตรึงในผลเก่าเพื่อทดลองต่อ ให้เก็บcontrolและสร้างรุ่นใหม่
- สถานะเปลี่ยนให้อัปเดตREADME/เอกสารสถานะและประวัติ พร้อมลิงก์ผล ระบุสิ่งที่ยังไม่เริ่มด้วย

## 10. ก่อนใช้งานจริงยังต้องทำอะไร

1. ทดลองเลือกแถวTCP/UDPในงบเดิม แล้วแยกทดลองปริมาณข้อมูลเพื่อรู้ว่าอะไรช่วย
2. Candidateผ่านนำร่องแล้วจึงยืนยันหลายfolds/seedsของcandidateนั้น ผล27jobsเก่าไม่รับรองmaskใหม่อัตโนมัติ
3. ตรึงรุ่นก่อนประเมินชุดกันไว้ และหาrecording/datasetอิสระเพิ่ม เพราะเคยเห็นbinary testเก่าแล้ว
4. ยืนยันตัวสกัด115featuresรวมHH_jit ตรวจstate,warm-up/reset ก่อนรับPCAP/replay/live
5. ทดสอบshadow modeด้วยข้อมูลที่มีหลักฐานlabels วัดภาระคำเตือน latency throughput และการกู้ระบบ

การสาธิตCSVตามschemaทำได้ในฐานะต้นแบบ แต่คุณภาพโมเดลและความพร้อมบริการเป็นคนละเรื่อง ไม่แปลF1หรือสัดส่วนคู่ที่ผ่านFPRเป็นเปอร์เซ็นต์พร้อมproduction และไม่ใช้ชื่อคลาสยืนยันการติดmalwareเพียงอย่างเดียว

ดู [ข้อเสนอหลังcoverage][next] และ [แผนระบบเว็บ][web]

[glossary]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/getting_started/GLOSSARY_TH.md
[history]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/history/MODEL_DEVELOPMENT_HISTORY_TH.md
[reference]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/models/research_reference/CURRENT_RESEARCH_REFERENCE.json
[status]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/status/TOPIC1_STATUS_TH.md
[coverage]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/coverage_diagnostics_v14/SUMMARY_SIMPLE_TH.md
[plan]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/PLAN_TH.md
[web]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/WEBAPP_PLAN_TH.md
[data]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1/extracted_dataset
[implementation]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_preparation_v1/implementation_lock.json
[maskcode]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_group_mask_v10/pipeline.py
[runcode]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_group_mask_v10/run.py
[aggregate]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/aggregate_summary.json
[common]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/common_summary.csv
[readme]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/README.md
[multiclass]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/MULTICLASS_PLAN_TH.md
[checklist]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/status/IMPLEMENTATION_CHECKLIST.md
[build]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/status/BUILD_STATUS_TH.md
[configs]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/configs
[src]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/core
[multi]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/pipelines/multidevice_v1
[batch]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/pipelines/multidevice_batch_v1
[maskfolder]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_group_mask_v10
[coveragecode]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/coverage_diagnostics_v14
[results]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results
[tests]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/README.md
[requirements]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/requirements.txt
[next]: D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/coverage_diagnostics_v14/NEXT_STEP_PROPOSAL_TH.md


## เพิ่มเติมรุ่น23 — กันรูปแบบทั้งกลุ่ม

Pattern/group holdout คือการนำแถวที่ค่า input เหมือนกันมารวมกลุ่มก่อนแบ่งข้อมูล ถ้ารูปแบบหนึ่งอยู่ส่วนประเมิน ต้องกันแถวรูปแบบเดียวกันจากทุกอุปกรณ์ออกจากส่วนฝึกด้วย CAL คือข้อมูลตั้งเกณฑ์เตือน และ EVAL คือข้อมูลวัดผล ต้องแยกกันทั้งกลุ่มเช่นกัน ส่วน FIT คือ pool ที่อนุญาตให้เลือกฝึก ยังไม่ได้ใช้ทุกแถวจริง

รอบนี้กันด้วย85featuresที่RFเห็นจริง ได้988,308กลุ่มและตรวจซ้ำข้ามroles=0 ไม่แก้CSV และยังไม่ฝึกใหม่ ตัวอย่างพร้อมตำแหน่งแถวอยู่ [ตัวอย่างจริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/PARTITION_EXAMPLES_TH.md) การผ่านเกณฑ์จำนวนขั้นต่ำยังไม่เท่ากับโมเดลดีขึ้น เพราะTCP/UDPมีเพียง24/27กลุ่มและงบbenignฝึกลดลง ต้องทดลองสองโมเดลใหม่ภายใต้split/งบเดียวกัน ดู [รายงานละเอียด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/DESIGN_REPORT_TH.md)


## เพิ่มเติมรุ่น24 — ทดลอง RF11 สองแบบบนกลุ่มที่กันไว้

Uniform คือสุ่มแถวจากส่วนฝึก Coverage คือเลือกแถวให้มีตัวแทนรูปแบบที่ขาด โดยจำนวนแถวรวมเท่ากัน รอบนี้ฝึกใหม่2โมเดลและใช้ชุดประเมินรูปแบบใหม่ชุดเดียวกัน พบcoverageลดFPรวม1,087→764และFN22→16 แต่SamsungยังFPR3.457%เกินเกณฑ์1.2% จึงยังไม่เปลี่ยนreference2k ไม่ได้แปลว่าuniformผ่านหรือมีค่าดีกว่า ผู้พัฒนาควรเก็บcoverageเป็นcandidateและแก้การถ่ายโอนจุดตัดก่อนขยาย ดู [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/EXPERIMENT_REPORT_TH.md)

F1การจำแนกชนิดในรายงานแยกclosed-set(argmax11คลาสก่อนใช้threshold)กับgated(ตัดสินbenignด้วยthresholdก่อนเลือกattackclass) คะแนนสองอย่างนี้ตอบคนละคำถามกับการเตือนโจมตีสำเร็จ จึงต้องอ่านper-classRecall/FP/FNร่วมกัน


## เพิ่มเติมรุ่น25 — CAL หลายอุปกรณ์

CAL คือข้อมูลปกติที่กันออกจากการฝึกไว้ตั้งเกณฑ์เตือน รอบนี้ใช้4อุปกรณ์ต้นทางโดยไม่รวมอุปกรณ์ประเมิน วิธีหลักใช้จุดตัดสูงสุดที่คุม1%ทุกช่วงย่อยของทุกsource ไม่ใช่เพียงเอาข้อมูลมารวมกัน วิธีนี้ลดFP764→442และคงFN16 แต่SamsungยังFPR1.909%เกิน1.2% จึงเก็บเป็นcandidateต่อไป ไม่มีการฝึกใหม่

ข้อสำคัญ: คุมCALต้นทางผ่านไม่ได้รับประกันว่าอุปกรณ์ที่กันออกจะผ่านด้วย ส่วนการปรับthresholdไม่เปลี่ยนclosed-settypeargmaxของRF11 แต่เปลี่ยนการตัดสินเตือนและgatedtypeclassification ดู [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/EXPERIMENT_REPORT_TH.md)


## เพิ่มเติม28ตุลาคม2026 — วินิจฉัย397FPรุ่น26

คลาสเดี่ยวสูงสุดกับP(anyattack)เป็นคนละคำถาม: 322ใน397FPยังให้benignสูงกว่าคลาสโจมตีทีละชนิด แต่รวมattack10คลาสเกินthresholdจึงเตือน สูตรรวมคำนวณถูกต้อง ไม่ใช่บั๊ก และยังสรุปไม่ได้ว่าเปลี่ยนargmaxจะรักษาRecallได้

FP273แถวมีfeaturesนอกCALrange เทียบTN3.11% HH_jit_L0.01_meanต่างเด่นแต่เป็นassociation ไม่ใช่เหตุให้ปิดfeature การซ้ำ170คู่ทำให้397แถวมี227patterns ต้องรายงานrow/patternแยกและคงเกณฑ์rowFPRเดิม อ่าน [หลักฐานและ397แถวจริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/DIAGNOSTIC_REPORT_TH.md) รอบนี้ไม่มีfit/predict/thresholdใหม่


## เพิ่มเติม28ตุลาคม2026 — ทดลองscore/classconfidenceรุ่น27

ทดลองคะแนนรวมเดิม,attackclassสูงสุด(primary),ส่วนต่างattackกับbenign,และattackprob×ช่องว่างสองattackclasses ใช้coveragemodelเดิมและตั้งcutจาก4sourceCAL ทุกวิธีใหม่ลดFPรวม แต่FNเพิ่ม16→59/22/123 จึงไม่มีวิธีผ่านRecallguards แม้marginลดFP442→102และSamsungFPRเหลือ0.375% แต่TCP21/23→20/23 ยังไม่ผ่าน

ความมั่นใจว่าเป็นattackกับความมั่นใจของชื่อattackclassควรประเมินแยกกัน คะแนนที่กระจายระหว่างattackclassesอาจยังเป็นหลักฐานattackรวมที่มีประโยชน์ ดู [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/EXPERIMENT_REPORT_TH.md) และ [แถวคำเตือนเปลี่ยน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/alert_change_rows.csv) ไม่มีfit/modelpredict/dataset/referenceใหม่


## เพิ่มเติม28ตุลาคม2026 — ตรวจ6โจมตีที่marginทำหลุด รุ่น28

รุ่น28ตรวจโจมตี6แถวที่marginทำหลุดครบแล้ว ทั้ง6มีคะแนนปกติสูงสุดรายคลาส แต่คะแนนโจมตีรวม61–72%ผ่านเกณฑ์เดิม;5/6มีnearest same-class patternอยู่ในชุดฝึกแล้ว คงโมเดล/score/จุดตัดเดิม เตรียมทดลองsigned marginโดยยังไม่รัน

คำศัพท์: signed marginคือคะแนนคลาสโจมตีสูงสุดลบคะแนนปกติ โดยยังเก็บค่าติดลบไว้;clipped marginตัดค่าติดลบเป็น0ซึ่งทำให้เสียลำดับคะแนน ข้อนี้ยังไม่พิสูจน์ว่าsignedดีกว่า ต้องตั้งcutจากsourceCALและผ่านFPR/Recallเดิมก่อน ดู [แผนที่ยังไม่รัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/NEXT_EXPERIMENT_PLAN_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/DIAGNOSTIC_REPORT_TH.md) · [ตัวอย่าง6แถวต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/lost6_original_CSV_values.csv)


## เพิ่มเติม28ตุลาคม2026 — signed margin รุ่น29

รุ่น29ทดลองsigned marginเสร็จ FP/FNรวม697/21 เทียบเดิม442/16 ช่วย6lostเดิมได้1/6แถว; Signed marginยังไม่ผ่านเกณฑ์pilotที่ตรึงไว้ จึงคงคะแนนโจมตีรวมและจุดตัดเดิมเป็นฐานวิจัย

Signed marginเก็บค่าติดลบไว้ ใช้sourceCALตั้งcut ช่วยTCP Samsungได้แต่FPรวม697/FN21แย่กว่าเดิม442/16 SamsungFPR3.217%/worstblock6.756%ไม่ผ่าน แม้Recalllossยังอยู่ในallowanceเดิม จึงคงคะแนนรวมและcutเดิม คำว่าเกณฑ์Recallผ่านไม่ได้แปลว่าไม่เสียโจมตีเลย ดู [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/EXPERIMENT_REPORT_TH.md) และ [ข้อเสนอbinaryแยกจากชื่อคลาสที่ยังไม่รัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/NEXT_STEP_TH.md)


## เพิ่มเติม28ตุลาคม2026 — ทดลองbinary source-heldout รุ่น30

รุ่น30ทดลองbinaryเทียบRF11แบบsource-device holdout3foldsเสร็จ innerFP/FNรวม RF111142/17 binary1493/15; Binaryยังไม่ผ่านเกณฑ์เลือกข้ามอุปกรณ์ภายในtrain จึงไม่ขยายไปฝึกหรือทำนายDanmini/Samsung และคงRF11coverageกับคะแนนรวมเดิม

Binary=เรียนปกติ/โจมตี2คลาสโดยตรง RF11ยังตั้งชื่อโจมตี ทดลอง3innerfoldsฝึกRF11และbinaryจาก2sourceเหมือนกัน155198/205198แถวและCAL2source ผลคนละcohortกับDanmini/Samsung442/16 จึงห้ามเทียบFP/FNรวมตรง ๆ balanced_subsampleเปลี่ยนน้ำหนักตาม2เทียบ11คลาสด้วย ไม่อ้างว่าผลเกิดจากlossอย่างเดียว ดู [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/EXPERIMENT_REPORT_TH.md) และ [เกณฑ์ตัดสิน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/inner_decision.json)


## เพิ่มเติม28ตุลาคม2026 — ตรวจ413binary newFPรุ่น31

รุ่น31ตรวจ413binary newFPครบแล้ว เป็น348patterns: Ennio234อยู่ในช่วงCALทั้งหมด,SimpleHome128สัมพันธ์HH_jitระยะยาว,Ecobee49/51เกินช่วงCAL;fullFITbenignใกล้ขึ้น63/413เทียบcontrols108/413 ยังไม่เปลี่ยนmodel/cut/data

เทียบmatchedTN413แถวตามblockและFIT/CAL2sourceแต่ละfold พบเกินCALrange69/413เทียบcontrols9/413 แต่Ennio0/234จึงใช้min/maxอธิบายทั้งหมดไม่ได้ SimpleHomeHH_jitระยะยาวสัมพันธ์แรงแต่ไม่ใช่causalproofหรือเหตุให้maskซ้ำ fullbenignใกล้ขึ้น63/413เทียบcontrols108/413ยังไม่ชี้ว่าขยายpoolเดิมจะช่วยเป็นพิเศษ

Controlled ablation=ทดลองเปลี่ยนปัจจัยที่สนใจโดยคุมอย่างอื่นเหมือนกัน ข้อเสนอถัดไปให้RF11กับbinaryใช้sampleweightsจากcanonical11labelsเหมือนกัน เพื่อแยกtaskจากclassweight ไม่เพิ่มน้ำหนักตามแถวEVALที่ผิด ดู [แผนยังไม่รัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/NEXT_EXPERIMENT_PLAN_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/DIAGNOSTIC_REPORT_TH.md) · [413CSVต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/new_FP413_original_CSV_values.csv)


## เพิ่มเติม28ตุลาคม2026 — RF11/binary identical row weightsรุ่น32

รุ่น32ทดลองRF11/binaryด้วยweightsเดียวกันเสร็จ FP/FNรวม RF11fixed1107/17 binaryfixed5191/13 เทียบRF11เดิม1142/17; Binaryน้ำหนักแถวเดียวกันยังไม่ผ่านเงื่อนไขทั้งprimaryและpractical จึงคงRF11รุ่นอ้างอิงเดิมและไม่ขยายconfirmation

แถวเดียวกันมีน้ำหนักเท่ากันระหว่างRF11/binary แต่ไม่ใช่ทุกแถวมีweight1 น้ำหนักN/(11*Ncanonicalclass)คำนวณจากFITก่อนbinarize ส่งsampleweightเดียวกันและclass_weight=None ทั้งคู่ มีbenignglobalmass1/11ไม่ใช่binarybalanced_subsample1/2แบบรุ่น30 ตรวจ300treeseeds/bootstrapindicesตรงกันต่อfoldและweightedrootsตามdrawจริง

Primaryเทียบสองtaskภายใต้fixedweights Practicalต้องเทียบRF11รุ่น30เดิมด้วย ไม่เลือกเพราะcontrolใหม่อ่อนลง ทั้งหมดบนinnerEVAL3sourceเดียวกัน ยังไม่ใช่Danmini/Samsungconfirmation ดู [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/EXPERIMENT_REPORT_TH.md) · [น้ำหนักรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/class_weight_table.csv)
