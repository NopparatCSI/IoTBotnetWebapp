# แผนทดลอง ML1: Random Forest + Autoencoder ร่วมหลายอุปกรณ์

วันที่ 13 ตุลาคม 2026 — เอกสารออกแบบ ยังไม่มีผลทดลองใหม่

ส่วนเพิ่มเติมก่อน Benchmark วันที่ 23 ตุลาคม 2026: ใช้ [แผนที่ล็อกและวิธีตรวจโปรแกรม](./BENCHMARK_PROTOCOL_TH.md) ประกอบ พัฒนา preparation/runner แล้วตามขอบเขตข้อ 1–2 ยังไม่เปิดผล test จริง ไม่แก้ dataset หรือ architecture เดิม

ส่วนเพิ่มเติมก่อนเริ่ม Pilot วันที่ 22 ตุลาคม 2026: ใช้ [ข้อกำหนด overlap และ exploratory pilot](./PILOT_OVERLAP_ADDENDUM_TH.md) ประกอบ คงข้อมูลและ split เดิม ไม่ลบแถวซ้ำอัตโนมัติ อนุญาต Pilot เฉพาะ train/validation โดยยังไม่เปิดผล test ไม่ถือว่าการพบ feature equality เป็นหลักฐานยืนยัน shared recording หรือ leakage

## 1. เป้าหมายและสมมติฐาน

RF ตอบว่า “คุณลักษณะนี้คล้ายตัวอย่างโจมตีในชุดฝึกเพียงใด” ส่วน AE ตอบว่า “สร้างคุณลักษณะนี้กลับได้ยากเพียงใด เมื่อเรียนรู้จากทราฟฟิกปกติ” ทั้งสองตรวจแถวเดียวกันแบบขนาน ไม่มีการส่ง latent vector ของ AE เข้า RF ในการทดลองหลัก

คำถามหลัก:

1. RF และ AE ร่วมหลายอุปกรณ์ทำงานกับอุปกรณ์ที่กันออกทั้งหมดได้ดีเพียงใด?
2. AE ช่วยพบการโจมตีที่ RF พลาดเพิ่มเท่าไร เมื่อควบคุมงบการเตือนผิดบน validation เท่ากัน?
3. การเตือนจาก AE บนอุปกรณ์ใหม่เกิดกับทราฟฟิกปกติมากเพียงใด และรุ่นใดมีปัญหามากที่สุด?
4. กลุ่มทั้งคู่เตือนมี Precision/FPR เหมาะกับระดับสูงจริงหรือไม่?

ไม่ตั้งสมมติฐานว่า Plan E ต้องดีกว่า RF และไม่ถือว่าคำว่า anomaly เป็นหลักฐานยืนยัน Botnet

## 2. ข้อมูลและสิ่งที่ตรวจพบจริง

พาธทำงาน: `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE`

ข้อมูลต้นทางในงานนี้: `DatasetsIoTBotnet/` ห้ามนำสำเนาชุดเดียวกันจากโฟลเดอร์อื่นมารวมเป็นข้อมูลเพิ่ม

| อุปกรณ์ | จำนวน CSV ข้อมูล | ชุด Mirai |
| --- | ---: | --- |
| Danmini_Doorbell | 11 | มี |
| Ecobee_Thermostat | 11 | มี |
| Ennio_Doorbell | 6 | ไม่มี |
| Philips_B120N10_Baby_Monitor | 11 | มี |
| Provision_PT_737E_Security_Camera | 11 | มี |
| Provision_PT_838_Security_Camera | 11 | มี |
| Samsung_SNH_1011_N_Webcam | 6 | ไม่มี |
| SimpleHome_XCS7_1002_WHT_Security_Camera | 11 | มี |
| SimpleHome_XCS7_1003_WHT_Security_Camera | 11 | มี |

ตรวจหัวตารางครบ 89 CSV แล้ว พบ 115 คอลัมน์และลำดับตรงกันทั้งหมด ขนาดไฟล์รวม 8,140,823,834 bytes ไม่รวม `demonstrate_structure.csv` ซึ่งอยู่นอกโฟลเดอร์อุปกรณ์และไม่ใช้ฝึก/ประเมิน การตรวจนี้ยังไม่ยืนยันจำนวนแถว NaN/Inf ค่าผิดปกติ หรือแถวซ้ำ

กำหนด `label=0` จาก `benign_traffic.csv`; `label=1` จาก `gafgyt_attacks/*.csv` และ `mirai_attacks/*.csv` เก็บ `device_id`, `attack_family`, `attack_type`, `source_file`, `row_index` เป็น metadata เท่านั้น ห้ามใช้เป็น input ของโมเดล

หัวตารางมี covariance และ correlation จึงไม่สมมติว่าค่าทุกคอลัมน์เป็นบวก ห้ามใช้ `log1p(x)` กับทุกคอลัมน์โดยไม่ตรวจขอบเขต

ข้อมูลมีสถิติทราฟฟิกหลายช่วงย้อนหลัง แต่ไม่มี timestamp ดิบในหัวตาราง 115 คอลัมน์ ลำดับแถวไม่เพียงพอที่จะอ้าง latency หน่วยวินาทีหรือจำนวนเหตุการณ์จริง [คำอธิบายคุณลักษณะ UCI](https://archive.ics.uci.edu/dataset/442/detection+of+iot+botnet+attacks+n+baiot)

## 3. การแบ่งข้อมูลแบบกันทั้งอุปกรณ์

### 3.1 Protocol หลัก: 9 outer folds

เรียงชื่ออุปกรณ์ตาม `split_plan.csv` ให้รอบ i ใช้:

- `test`: อุปกรณ์ลำดับ i
- `validation_threshold`: อุปกรณ์ลำดับ (i+1) mod 9
- `validation_model`: อุปกรณ์ลำดับ (i+2) mod 9
- `train`: อีก 6 อุปกรณ์

ตัวอย่างรอบแรก: ทดสอบ Danmini, เลือกเกณฑ์บน Ecobee, เลือกโมเดลบน Ennio, ฝึกจากอีก 6 อุปกรณ์ ชุดเลือกโมเดลที่ไม่มี Mirai เป็นข้อจำกัดของรอบนี้ ต้องแสดง coverage ในรายงาน

แยกบทบาทเป็น 6/1/1/1 เพื่อไม่ใช้ข้อมูลชุดเดียวกันเลือกทั้งสถาปัตยกรรมและเกณฑ์ แต่มีอุปกรณ์ validation เพียงบทบาทละหนึ่งรุ่น จึงมีความแปรปรวนสูง บันทึกข้อจำกัดนี้ และกำหนดการทดลองสลับบทบาท validation เพิ่มล่วงหน้าหากทรัพยากรพอ ห้ามเลือกการแบ่งที่ให้ผล test ดีที่สุด

ในแต่ละรอบ ตัวแปลงค่าและโมเดลต้องสร้างใหม่จากศูนย์ อุปกรณ์ที่เป็น test ในรอบหนึ่งอาจเป็น train ในอีกรอบได้ตาม cross-validation แต่ห้ามนำโมเดล/threshold/ข้อมูล fitted ข้ามรอบ แนวคิดแยกกลุ่มมีรายละเอียดใน [scikit-learn: group cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html)

### 3.2 Early stopping ภายในกลุ่มฝึก

แบ่ง benign ของแต่ละอุปกรณ์ train ตามลำดับแถวเป็นช่วงแรก 80% สำหรับ AE fit และช่วงท้าย 20% สำหรับหยุดฝึก เว้น gap 1,000 แถวก่อนขอบ 80% โดยไม่นำแถว gap ไปใช้กับ AE ถ้า fit ที่เหลือน้อยกว่า 1,000 แถวหรือ stop น้อยกว่า 500 แถว ให้ตรวจ protocol ก่อนรัน ไม่ลด gap โดยอัตโนมัติ

สัดส่วนและ gap เป็นค่าตั้งต้นเชิงวิศวกรรม ไม่รับรองความเป็นอิสระเชิงเวลา เพราะคุณลักษณะมีประวัติสะสมและไม่มี timestamp/session ให้ยืนยัน ใช้ early-stop loss แบบเฉลี่ยเท่ากันทุกอุปกรณ์ ห้ามใช้ attack หรือ test หยุดฝึก AE

RF ใช้ benign และ attack ของกลุ่ม train ได้ทั้งหมดตามแผน sampling; benign stop ของ AE ยังอยู่ในกลุ่ม train เดิม จึงใช้กับ RF ได้ แต่ต้องบันทึก row manifest แยกโมเดล

### 3.3 สิ่งที่ห้ามใช้จาก test

ห้ามใช้ test เพื่อ fit scaler, imputer, feature selection, เลือก architecture, early stopping, threshold, probability calibration, sampling policy หรือกติกาแจ้งเตือน แม้จะใช้เฉพาะ benign ของ test ก็ทำให้ไม่ใช่การทดสอบแบบ zero adaptation

เมื่อเลือกโมเดลและเกณฑ์แล้ว **ไม่ refit รวม validation** ก่อนทดสอบ เพราะอาจเปลี่ยนการกระจายคะแนนและทำให้ threshold เดิมไม่สอดคล้อง

ล็อก protocol ทุก fold ก่อนเปิดผล test การแก้แผนหลังเห็นผลต้องประกาศเป็น exploratory version ใหม่ ผลเดิมไม่ใช่ชุดทดสอบที่ยังไม่เคยใช้แล้ว

## 4. การตรวจข้อมูลและ preprocessing

1. อ่านเป็น chunks เช่น 50,000 แถว ตรวจชื่อ/ลำดับคอลัมน์ จำนวนคอลัมน์ ชนิดตัวเลข NaN/Inf และค่าที่แปลงไม่ได้
2. บันทึกจำนวนแถวและ checksum ต่อไฟล์ก่อน sampling เพื่อระบุข้อมูลที่ใช้ซ้ำได้
3. รุ่นแรกให้แยกแถว input ไม่ถูกต้องเป็น `invalid_input` พร้อมนับจำนวน ไม่แทนด้วยศูนย์เงียบ ๆ หากต้องใช้ imputation ในรุ่นถัดไป RF fit จาก train และ AE fit จาก benign-fit เท่านั้น
4. ตรวจแถวซ้ำภายในและข้ามบทบาทเพื่อรายงาน ห้ามลบ test เพียงเพราะเหมือน train โดยไม่ประกาศ เพราะค่าซ้ำอาจเป็นพฤติกรรมจริง หากพบไฟล์/การบันทึกเดียวกันซ้ำข้ามกลุ่ม ต้องแก้การจัดกลุ่มจาก provenance ก่อนประเมิน
5. RF ใช้ 115 ค่าดิบที่ผ่านการตรวจ ไม่ต้องมี scaler
6. AE ใช้ `sign(x) * log1p(abs(x))` เพื่อลดช่วงค่าที่กว้างและรองรับค่าลบ แล้วใช้ StandardScaler ที่ fit จาก benign-fit ของ 6 อุปกรณ์เท่านั้น
7. fit scaler ด้วยตัวอย่าง benign ที่สมดุลระหว่างอุปกรณ์ตาม manifest ใช้ค่าที่บันทึกเดิมกับ stop/validation/test/inference เสมอ คอลัมน์ variance=0 ใช้ scale=1
8. ไม่ clip ค่าของอุปกรณ์ใหม่เข้าขอบเขต train โดยอัตโนมัติ เพราะอาจซ่อนสัญญาณผิดปกติ ใช้ decoder output แบบ linear

นี่เป็น preprocessing ที่เสนอสำหรับแผนนี้ ไม่ใช่การอ้างว่างานต้นฉบับใช้วิธีเดียวกัน การ fit preprocessing เฉพาะ train สอดคล้องกับ [แนวทางป้องกัน data leakage](https://scikit-learn.org/stable/common_pitfalls.html)

## 5. โมเดลและค่าตั้งต้น

ค่าต่อไปนี้ยังไม่ใช่ค่าที่ดีที่สุด ต้องเลือกบน validation_model และบันทึกทุก candidate

| ส่วน | ข้อเสนอเริ่มต้น |
| --- | --- |
| RF | RandomForestClassifier, 300 trees, max_features=sqrt, class_weight=balanced_subsample |
| RF candidates | max_depth: 20 หรือ None; min_samples_leaf: 1 หรือ 5 รวม 4 แบบ |
| AE candidates | 115→64→32→64→115 หรือ 115→64→16→64→115 |
| AE activation | ReLU ใน hidden layers, linear ที่ output |
| AE optimizer | Adam, learning rate 0.001, batch size 512 |
| AE training | MSE loss, ไม่เกิน 100 epochs, patience 10, restore best weights |
| Random seeds | 42 สำหรับ pilot; 42, 43, 44 สำหรับประเมินความแปรปรวน |

RF เรียนรู้ label 0/1 ส่วน AE ใช้ target เป็น input หลังแปลงค่าและเรียนรู้เฉพาะ benign-fit; reconstruction error ของตัวอย่าง x คือ `mean((z - AE(z))^2)` บน 115 คุณลักษณะ

เลือก hyperparameter บน validation_model โดยดู Recall ที่ FPR ไม่เกินงบชั่วคราวเดียวกัน จาก threshold ชั่วคราวบนชุดนี้ ถ้าเสมอให้เลือกโมเดลเล็กกว่า คะแนนนี้ใช้เพื่อ selection เท่านั้น ไม่รายงานเป็นประสิทธิภาพสุดท้าย จากนั้นตรึง weights แล้วหา threshold จริงใหม่บน validation_threshold

การใช้ label โจมตีเลือก architecture/threshold ทำให้ pipeline โดยรวมใช้ supervision แม้ weights ของ AE จะฝึกจาก benign เท่านั้น ต้องเขียนวิธีวิจัยตามจริง

## 6. เลือก threshold และนโยบายแจ้งเตือน

ให้ `r = RF attack score >= t_rf` และ `a = AE error >= t_ae` ใช้เครื่องหมาย >= เหมือนกันทุกขั้น รวมกรณีคะแนนตรงขอบ

### 6.1 เป้าหมายและการค้นหา

ข้อเสนอเริ่มต้น: งบ benign FPR ของคำเตือนทุกระดับรวมกันไม่เกิน **1%** บน validation_threshold พร้อมรายงาน sensitivity ที่ **0.1%, 0.5%, 1%** ตัวเลขนี้เป็นสมมติฐานทดลอง ไม่ใช่ข้อกำหนดธุรกิจหรือการรับรอง FPR บนอุปกรณ์ใหม่

สำหรับ RF/AE เดี่ยว เลือก threshold ที่ให้ค่าเฉลี่ย Recall ของชนิดโจมตีที่มีข้อมูลสูงสุด ภายใต้งบ FPR ถ้าเสมอ เลือก FPR ต่ำกว่า แล้วใช้ threshold สูงกว่าเป็นตัวตัดสินที่แน่นอน

สำหรับ Plan E ค้นหา threshold เป็นคู่ โดยประเมิน **FPR ของ OR โดยตรง** ไม่ตั้ง RF และ AE ให้ FPR 1% แยกกันแล้วสรุปว่า OR ยังเป็น 1% Candidate RF ใช้ 0..1 ทีละ 0.01; AE ใช้ quantiles ของ benign validation error ตั้งแต่ 0.90 ถึง 1.00 ทีละ 0.001 รวมค่าที่ทำให้เตือนทุกแถว/ไม่เตือนเลยเพื่อครอบคลุมขอบ

เลือกคู่ที่ให้ค่าเฉลี่ย Recall รายชนิดโจมตีของ OR สูงสุดภายใต้งบ ถ้าเสมอเลือก OR FPR ต่ำกว่า ตามด้วย Recall ของ AND สูงกว่า และลำดับ threshold ที่กำหนดตายตัว บันทึก search table ทั้งหมด

การเลือก cutoff ต้องแยกจากการ fit โมเดล และไม่ใช้ test ปรับ cutoff ตาม [scikit-learn: threshold tuning](https://scikit-learn.org/stable/modules/classification_threshold.html)

### 6.2 การแสดงผล 4 กลุ่ม

| r | a | รหัส | ข้อความ | นโยบายตั้งต้น |
| --- | --- | --- | --- | --- |
| 1 | 1 | BOTH_ALERT | พบสัญญาณเสี่ยงจากทั้งสองโมเดล | เสนอระดับสูง ต้องตรวจ Precision/FPR ก่อนเปิดใช้งาน |
| 1 | 0 | RF_ONLY | คล้ายการโจมตีที่เคยเรียนรู้ | ให้ตรวจสอบ |
| 0 | 1 | AE_ONLY | พฤติกรรมผิดปกติ | ให้ตรวจสอบ ไม่ยืนยัน Botnet |
| 0 | 0 | NO_ALERT | ไม่พบสัญญาณเสี่ยงจากโมเดล | ติดตามต่อ |

กติกาทั้งคู่เตือนเป็นข้อเสนอ ไม่ใช่ข้อพิสูจน์ว่าถูกเสมอ โมเดลอาจผิดร่วมกันได้ ให้รายงาน Precision/FPR/support ของ BOTH_ALERT และทั้งสองกลุ่มเดี่ยว ถ้ากลุ่มทั้งคู่ไม่ให้หลักฐานที่เหมาะสม ให้ใช้ข้อความ “สองโมเดลแจ้งเตือน” โดยยังไม่ยกระดับสูง

ข้อเสนอสำหรับทดลองนโยบายระดับสูง: FPR ของ BOTH_ALERT <=0.1%, Precision >=95% และมีอย่างน้อย 100 ตัวอย่างในกลุ่มนี้บน validation_threshold; ถ้าข้อมูลไม่พอให้ระบุหลักฐานไม่พอ เกณฑ์เหล่านี้ยังต้องพิจารณาตามภาระงานจริงและสัดส่วนโจมตี ไม่ใช่เกณฑ์ยืนยันความปลอดภัย

ถ้าไม่มีจุดทำงานที่ให้ Recall มีประโยชน์ภายใต้งบ ให้รายงานว่าไม่ผ่าน ไม่เพิ่มงบหลังดู test และไม่เลือกตัวเลือกไม่เตือนเลยเป็นความสำเร็จเพราะ FPR=0

## 7. ตารางการทดลองและการเปรียบเทียบที่ยุติธรรม

| รหัส | วิธี | จุดประสงค์ |
| --- | --- | --- |
| E1 | RF เดี่ยว เลือก cutoff ภายใต้งบ FPR | supervised baseline |
| E2 | AE เดี่ยวแบบ pooled benign | anomaly baseline |
| E3 | Plan E OR เลือก threshold คู่ | ตรวจพบเพิ่มเมื่อเตือนอย่างน้อยหนึ่งตัว |
| E4 | AND จาก threshold คู่เดียวกับ E3 | ประเมินกลุ่มทั้งคู่เตือนที่เว็บจะใช้ |
| E5 | AND เลือกคู่ threshold ของตนภายใต้งบเดียวกัน | เปรียบเทียบ classifier อย่างยุติธรรม แยกจากนโยบายเว็บ E4 |

E4 ไม่จำเป็นต้องใช้งบ FPR เต็มเท่า E1–E3 และไม่ใช่ baseline ที่ปรับให้ดีที่สุด แยก label ของผลให้ชัด เปรียบเทียบที่งบ validation เดียวกัน ไม่บังคับปรับ threshold ให้ test FPR เท่ากันย้อนหลัง

รายงานเพิ่ม `AE rescue = จำนวน attack ที่ RF ไม่เตือนแต่ AE เตือน`, `extra FP = จำนวน benign ใน AE_ONLY` ทั้งที่คู่ threshold ของ Plan E และเทียบผลรวมกับ RF เดี่ยวที่ปรับภายใต้งบเดียวกัน ไม่กล่าวว่า rescue ทั้งหมดเป็นสิ่งที่ RF ไม่มีทางตรวจพบ

การกันอุปกรณ์ใหม่ไม่เท่ากับกันชนิดโจมตีใหม่ หากจะอ้าง unseen attack ให้เพิ่มการทดลองแยกซึ่งตัดชนิดหรือ family เป้าหมายออกจาก train, validation_model และ validation_threshold ทั้งหมด ก่อนใช้เฉพาะใน test พร้อมแยกจากผลหลัก

## 8. ตัวชี้วัดและวิธีสรุป

- TP, FP, TN, FN; Recall=TP/(TP+FN); FPR=FP/(FP+TN); Precision=TP/(TP+FP); F1; balanced accuracy; MCC
- ROC-AUC และ Average Precision จากคะแนน RF/AE ต่อเนื่อง แยกจากผล cutoff ไม่สร้างความน่าจะเป็นร่วมโดยเฉลี่ยคะแนนสองโมเดลที่คนละหน่วย
- ผลรายอุปกรณ์ ราย family และชนิดโจมตี รวม support ทุกช่อง; ไม่มีข้อมูลให้แสดง N/A ไม่แทนด้วยศูนย์
- รายงาน macro เฉลี่ยเท่ากันทั้ง 9 อุปกรณ์ และ micro จากยอดรวม พร้อมรุ่นที่ Recall ต่ำสุดและ FPR สูงสุด
- รายงาน confusion matrix และสัดส่วน 4 กลุ่มแจ้งเตือน พร้อมจำนวน invalid rows/coverage แยกจากแถวที่ประเมินได้
- Seeds หลายค่าให้รายงาน mean/std ภายในรุ่นก่อนสรุปข้ามรุ่น ห้ามเลือก seed ที่ดีที่สุด ตัวอย่างที่ติดกันไม่ใช่หน่วยอิสระสำหรับ confidence interval
- ถ้าทำ uncertainty ให้ bootstrap ระดับอุปกรณ์หรือ block ตาม provenance พร้อมข้อจำกัดว่ามีเพียง 9 อุปกรณ์ ไม่ bootstrap แถวแบบอิสระแล้วอ้างความมั่นใจสูง
- Precision/F1 ขึ้นกับสัดส่วนโจมตีของ benchmark; เสริมตาราง Precision คาดหมายภายใต้ prevalence สมมติ เช่น 0.1%, 1%, 10% ด้วย `TPR*pi/(TPR*pi + FPR*(1-pi))` พร้อมระบุว่าเป็นการคำนวณสมมติ ไม่ใช่ผลใช้งานจริง
- วัดเวลาสกัด/แปลง/ทำนายรวม, latency p50/p95 ที่ batch=1 และ batch=1,000, throughput, peak RAM และขนาด artifact บันทึกเครื่องและจำนวน threads แยกเวลาอ่าน CSV จาก inference

ผลหลักเป็นระดับแถว ไม่เรียกจำนวนแถวเตือนว่าจำนวน incident และไม่คำนวณ false alarms/hour จากข้อมูลที่ไม่มี timestamp การรวมคำเตือนเป็นเหตุการณ์ต้องออกแบบและประเมินอีกชั้นในข้อมูล replay ที่มีเวลา

## 9. ทรัพยากรและขั้นการรัน

1. **Audit:** ตรวจครบทุกไฟล์แบบ chunked, สร้าง provenance/row count/schema report ก่อนฝึก
2. **Smoke test:** ใช้ข้อมูลจำลองหรือเฉพาะกลุ่ม train/validation ตรวจ pipeline และ artifact round-trip โดยยังไม่เปิดผล test
3. **Pilot:** cap benign-fit 20,000 แถวต่ออุปกรณ์, benign-stop 5,000, attack 2,000 ต่อไฟล์ของ train; สุ่มเฉพาะภายในส่วนที่กำหนดตาม seed บันทึกจำนวนจริงเมื่อข้อมูลน้อยกว่า cap
4. **Validation:** ใช้ทุกแถวที่ผ่านการตรวจของอุปกรณ์ validation ทั้งสองแบบ chunked เพื่อไม่สร้าง prevalence เทียมจาก cap; ถ้าเครื่องไม่พอให้ประกาศ sampling protocol ใหม่ก่อน test
5. **Benchmark:** ล็อกแผน แล้วรันครบ 9 folds × 3 seeds ประเมินทุกแถวที่ใช้ได้ของ test; ผลนี้คือ sampled-training/full-evaluation ต้องไม่เรียกว่า full-data training
6. **Scale-up:** หากเหมาะสมเพิ่มข้อมูลฝึกโดยตั้ง version ใหม่และกำหนดแผนล่วงหน้า งานที่ออกแบบหลังดู test เป็น exploratory จนมีข้อมูลทดสอบใหม่

ฝึก RF ด้วยตัวอย่างสมดุลตาม device/type และ class weights ตาม config; ระวังอย่าเพิ่ม inverse-class sample weights ซ้ำโดยไม่ตั้งใจ AE ใช้จำนวน/น้ำหนัก benign เท่ากันระหว่างอุปกรณ์เพื่อไม่ให้รุ่นใหญ่ครอบงำ

อ่าน CSV 8.14 GB อาจใช้ RAM มากกว่าขนาดไฟล์ ไม่ concat ทุกชุดพร้อมกัน ใช้ float32, chunked validation/inference และ cache ที่ผูกกับ split/seed/preprocessing hash จำนวนงานและเวลาจริงต้องวัดจาก pilot ไม่รับประกันชั่วโมงล่วงหน้า

## 10. การเชื่อมเว็บและการใช้งานกับรุ่นใหม่

แยก backend inference ออกจากหน้าจอ เว็บรับผลพร้อม `rf_score`, `ae_error`, thresholds, `decision_code`, `severity`, `reason`, `model_version`, `preprocessing_version`, `schema_version` และ `input_status` ใช้ตัวอย่างเดียวกันกับทั้งสองโมเดลและเก็บ correlation ID

ระดับสูง/ให้ตรวจสอบเป็นเรื่อง policy ที่เก็บ version แยกจาก model คะแนน RF แสดงเป็น “คะแนนโมเดล” ไม่เขียนว่า “มั่นใจว่าเป็น Botnet 95%” หากยังไม่ได้สอบเทียบ AE แสดง error เทียบเกณฑ์และ optional error/threshold เมื่อ threshold>0 พร้อมอธิบายว่าเป็นอัตราส่วน ไม่ใช่เปอร์เซ็นต์ความเสี่ยง

ถ้าคอลัมน์หาย/ลำดับผิด ให้ปฏิเสธหรือจัดเรียงตาม schema ที่ตรวจแล้ว ห้ามเดา input; timeout/model failure ให้แสดง “ประเมินไม่ได้” โดยเก็บผลส่วนที่สำเร็จได้ ไม่เปลี่ยนเป็น NO_ALERT

การใช้จริงกับ raw packets ต้องมี feature extractor ที่สร้าง 115 ค่าตรงทั้งความหมาย ลำดับ หน่วย และประวัติ state การรับ CSV benchmark เข้าเว็บยังไม่ใช่ระบบตรวจทราฟฟิกสด ต้องมี warm-up ของตัวสกัด แม้จะไม่ต้องฝึกโมเดลใหม่ให้แต่ละอุปกรณ์

แผนหลักไม่ใช้ benign ของรุ่นใหม่ปรับโมเดลหรือ threshold เมื่อทดสอบ หากต่อมาปรับจากข้อมูลใหม่ให้เรียก adapted experiment แยกต่างหาก ติดตาม distribution drift และอัตราการเตือน แต่ไม่ retrain จากข้อมูลที่ระบบเดาว่าปกติอัตโนมัติ

โมเดล deployment หลังจบวิจัยอาจฝึกจากทั้ง 9 อุปกรณ์ได้ แต่ต้องมี calibration ที่กันไว้เหมาะสมและข้อมูลภายนอกเพื่อทดสอบใหม่ ไม่ยกคะแนน cross-validation หรือ thresholds ของ fold ใดมาอ้างว่าเป็นผลยืนยันโมเดลที่ refit ทั้ง 9 รุ่น

## 11. เกณฑ์สรุปงาน

ถือว่าการทดลองเสร็จเมื่อ split ไม่ทับกัน, preprocessing ไม่ใช้ test, AE fit เฉพาะ benign, ผลครบทุก fold/seed, โหลด artifact แล้วให้คำตอบตรงเดิม และมีตารางแสดงประโยชน์ของ AE เทียบกับต้นทุน false positives

จะเสนอ Plan E แทน RF เมื่อมีหลักฐานว่าช่วย Recall ที่งบ validation เท่ากันโดยไม่สร้าง FPR บนรุ่นใหม่ที่ยอมรับไม่ได้ หาก RF เดี่ยวเหมาะกว่าให้สรุปตามจริง ยังไม่มีเป้า Recall ขั้นต่ำหรือภาระคำเตือนต่อวันจากผู้ใช้งาน จึงยังตัดสินความพร้อม production ด้วยตัวเลขที่สมมติเองไม่ได้

## 12. แหล่งอ้างอิงและความต่างจากงานเดิม

- [UCI N-BaIoT](https://archive.ics.uci.edu/dataset/442/detection+of+iot+botnet+attacks+n+baiot): ที่มาข้อมูลและคุณลักษณะ
- [Meidan et al., 2018](https://arxiv.org/abs/1805.03409): งาน AE สำหรับ IoT botnet; งานต้นฉบับฝึกแยกอุปกรณ์ ขณะที่แผนนี้ใช้ pooled AE และกันทั้งอุปกรณ์เพื่อศึกษา transfer
- [Group cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html): หลักการแยกกลุ่ม
- [Data leakage pitfalls](https://scikit-learn.org/stable/common_pitfalls.html): หลักการ fit preprocessing เฉพาะ train
- [Threshold tuning](https://scikit-learn.org/stable/modules/classification_threshold.html): แยกการเรียนรู้คะแนนจากการเลือกจุดตัดสินใจ

อ่านประกอบ `../PlanE/README.md` ได้ แต่ผลในนั้นใช้การแบ่งแถวภายในอุปกรณ์เดิม จึงไม่ใช่ผลการทดลอง unseen-device ของ ML1 เอกสารนี้เสนอ architecture, sampling, split และงบ FPR ขึ้นใหม่ ไม่อ้างว่าเป็นข้อกำหนดหรือผลยืนยันจากงานวิจัยต้นฉบับ
