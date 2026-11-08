> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/DEVELOPMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลตรวจความละเอียดตัวเลขและเกณฑ์แจ้งเตือน — ขั้น 1–2

วันที่ 24 ตุลาคม 2026 | สถานะ: ตรวจครบตามขอบเขต development และทวนผลผ่าน

## ข้อสรุปที่ใช้ตัดสินใจ

ยังไม่เปลี่ยนวิธีเตรียม input หรือเกณฑ์แจ้งเตือนเดิม การ scale แบบที่ทดลองทำให้ข้อมูลชนกันน้อยลงจริง แต่ทำให้จำแนก TCP แย่ลงมาก ส่วนการปิด HH_jit ทำคะแนนลดลงชัดเจน การเพิ่มความละเอียด/ลบกลุ่ม features จึงยังไม่ใช่คำตอบที่ควรนำมาใช้ทันที

อัตราเตือนผิดที่ต่างกันเป็นปัญหาการถ่ายโอนการกระจายคะแนนและความไม่สม่ำเสมอตามลำดับแถว ไม่ได้เกิดจากตาราง cutoff หยาบเพียงอย่างเดียว การใช้ข้อมูลทั้งสอง validation เลือกเกณฑ์ให้ FPR รวมต่ำกว่า 1% ทำได้ย้อนหลัง แต่ไม่รับรองกับช่วงแถวที่กันออกหรืออุปกรณ์ใหม่

## ขอบเขตที่ทำจริง

- คง multiclass/fold_01/seed_42 และ RF training rows เดิม 217,168 แถว; Philips 1,098,677 และ Ecobee 835,876 แถว
- อ่านตัวเลข float64 จาก 78 CSV ที่อยู่ใน train/validation โดยตรวจ SHA-256 และ row identities เทียบ Pilot; input เมื่อ cast float32 ตรงเดิมครบ 2,151,721 แถว
- ฝึก sensitivity RF11 ใหม่สองตัวเท่านั้น ใช้ 300 trees/depth 20/leaf 1/sqrt/balanced_subsample/seed 42 ตาม RF11 ที่เลือกใน Pilot ไม่ค้น candidates เพิ่ม ไม่ฝึก AE ใหม่
- ไม่เปิด test features/predictions รอบนี้ ไม่แก้ dataset/labels ไม่ลบแถว ไม่เขียนทับโมเดลเดิม ไม่รัน multiclass 27 งาน และไม่เชื่อมเว็บ
- ทั้งสอง validation เคยใช้พัฒนาแล้ว และเคยเห็น binary benchmark test ก่อนหน้า ผลทั้งหมดเป็น exploratory development; ไม่อ้างเป็น independent test

## 1. HH_jit หมายถึงอะไร และยืนยันที่มาได้แค่ไหน

UCI อธิบาย HH_jit เป็นสถิติ jitter ของทราฟฟิกระหว่าง source/destination hosts และ L5/L3/L1/L0.1/L0.01 เป็น decay factors ของประวัติทราฟฟิก [คำอธิบาย features จาก UCI](https://archive.ics.uci.edu/dataset/442/detection+of+iot+botnet+attacks+n+baiot)

บทความต้นฉบับนิยาม packet jitter เป็นช่วงเวลาระหว่างแพ็กเก็ต และคำนวณสถิติหลายหน้าต่าง รวม 115 features [บทความ N-BaIoT ตาราง II](https://arxiv.org/html/1805.03409v1)

ตรวจโค้ดสาธารณะของผู้เขียนพบการส่ง HH jitter เข้า incremental statistics ที่คำนวณ time differences แต่โค้ด Kitsune รุ่นที่เปิดดูไม่ใช่หลักฐานว่าเป็น extractor รุ่นเดียวกับ CSV ที่ได้รับ โดยเฉพาะรูปแบบ feature vector ต่างกัน และ update ใน AfterImage รุ่นที่ตรวจลงทะเบียนด้วยเวลาปัจจุบัน จึงใช้โค้ดนี้ยืนยันบั๊กเริ่มต้นเวลาเป็นศูนย์ของ dataset ไม่ได้ [netStat.py](https://github.com/ymirsky/Kitsune-py/blob/master/netStat.py), [AfterImage.py](https://github.com/ymirsky/Kitsune-py/blob/master/AfterImage.py)

สิ่งที่พบตรงจาก CSV คือเกิน 99.9% ของ Gafgyt TCP/UDP ในสอง validation มี HH_jit_L5_mean > 100 ล้าน ขณะที่ weight=1 และ variance=0; benign ที่มีลักษณะนี้มีประมาณ 0.054% บน Philips และ 0.183% บน Ecobee ค่าเฉลี่ย TCP อยู่ราว 1,505,913,560 ส่วน UDP ราว 1,505,913,450 ข้ามทั้ง train และ validation

ตัวเลขขนาดนี้ชวนให้ตรวจเรื่อง initialization/เวลาการบันทึก แต่ยังเป็นสมมติฐาน ไม่มี raw pcap และ extractor commit รุ่นที่สร้าง CSV ให้ตรวจย้อน จึงไม่เรียกว่าคอลัมน์ timestamp ดิบ ไม่ยืนยัน shared recording และไม่กล่าวว่า label ผิด ควรระวังการทำคะแนนให้สูงด้วยรายละเอียดที่อาจผูกกับขั้นตอนเก็บข้อมูล ดู [jitter_signature.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/jitter_signature.json), [jitter_profiles.csv](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/jitter_profiles.csv) และ [แหล่งข้อมูลที่ตรวจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/primary_sources.json)

### เหตุใดส่ง float64 เข้า RF เฉย ๆ จึงยังไม่แก้

ตรวจ environment ที่ใช้งานจริงพบ dtype ภายในเป็น float32 และเอกสาร scikit-learn 1.8.0 ยืนยันการแปลงนี้ใน fit/predict การเตรียมค่าใหม่จึงต้องเกิดก่อน cast; เปลี่ยนชนิด array ที่เรียก RF อย่างเดียวไม่ได้รักษาความต่างทั้งหมด [RandomForestClassifier 1.8.0](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.RandomForestClassifier.html)

### ผล sensitivity ที่กำหนดไว้ก่อนรัน

A: StandardScaler fit บน RF train float64 เท่านั้น แล้ว transform ก่อน cast เป็น float32 ไม่ clip validation ไม่ใช้ validation fit scaler. B: ตั้ง 15 ค่า HH_jit เป็นศูนย์ใน input สำเนาโดยคงความกว้าง 115 เพื่อวัดการพึ่งกลุ่มนี้ ไม่แก้ CSV; การ mask เป็นการทดลองวินิจฉัย ไม่ใช่ preprocessing ที่นำไปใช้จริง

| Input | ชุด | ความถูกต้องชื่อ (argmax) | Macro-F1 | Recall ชื่อ TCP | Recall ชื่อ UDP |
| --- | --- | --- | --- | --- | --- |
| RF11 เดิม | Philips | 99.666872% | 0.996678 | 96.583532% | 99.914919% |
| RF11 เดิม | Ecobee | 99.761089% | 0.997603 | 98.179350% | 99.914115% |
| Scale float64 ก่อน cast | Philips | 91.500869% | 0.880842 | 0.042125% | 99.915865% |
| Scale float64 ก่อน cast | Ecobee | 88.604889% | 0.879990 | 0.041044% | 99.915069% |
| ปิด HH_jit 15 ค่า (วินิจฉัย) | Philips | 80.369117% | 0.796914 | 0.046446% | 99.913029% |
| ปิด HH_jit 15 ค่า (วินิจฉัย) | Ecobee | 88.591729% | 0.879856 | 0.045253% | 99.912206% |

ตัวเลขนี้เป็นการเลือกคลาสคะแนนสูงสุด ยังไม่ได้ใช้เกณฑ์แจ้งเตือนคัดก่อนตั้งชื่อ จึงต้องอ่านแยกจาก detection ด้านล่าง

Scale ทำให้ไม่พบ exact float32 input ที่ข้าม labels ทั้งใน RF train และสอง validation ที่ตรวจ แต่เพดาน accuracy=100% ตามเงื่อนไขนี้เป็นเพียงการไม่มีข้อขัดแย้งจาก input ตรงกัน ไม่ใช่การรับรองว่าโมเดลจะเรียนรู้ได้หรือ generalize ดี คะแนนจริงกลับลดลง และ TCP ถูกทายเป็น UDP 92,488 แถวบน Philips / 94,927 แถวบน Ecobee

อาการเกิดใน train ด้วย: RF11 เดิมมี train accuracy 99.862779%, TCP recall 97.516667%; แบบ scale มี train accuracy 94.481692%, TCP recall 0.133333% จึงไม่ใช่เพียงการถ่ายโอนข้ามอุปกรณ์ การแยกค่าทางเลขออกจากกันไม่เท่ากับ tree ใช้แยก class ได้ ภายใต้การ scale นี้ระยะ median ของ jitter means บางคอลัมน์เหลือประมาณ 1.19e-7–2.38e-7 และจำนวน splits ระหว่าง TCP/UDP medians ลดลงมาก

โค้ด tree ของ scikit-learn มี FEATURE_THRESHOLD=1e-7 สำหรับความต่างของค่า feature จึงเป็นกลไกที่อาจมีส่วน แต่ sensitivity นี้เปลี่ยนสเกลทุกคอลัมน์พร้อมกันและไม่ได้แยกทดสอบ tolerance เชิงสาเหตุ จึงยังยืนยันว่าเป็นสาเหตุเดียวไม่ได้ [ค่าคงที่ใน scikit-learn 1.8.0](https://github.com/scikit-learn/scikit-learn/blob/1.8.0/sklearn/tree/_partitioner.pxd), [ข้อมูล splits ของโมเดลจริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/jitter_split_diagnostics.csv)

แบบปิด HH_jit ทำ TCP/UDP จำนวนมากเหมือนกันทั้ง input และทำ Mirai UDP/UDPplain สับสนเพิ่มบน Philips (UDP→UDPplain 74,978 และ UDPplain→UDP 35,571 แถว) จึงไม่ควรลบกลุ่มนี้ทันที การเปลี่ยนชุด features/ลำดับการสุ่ม feature ใน tree ยังมีผลร่วมด้วย ไม่ใช้ผลนี้พิสูจน์ว่าทุกค่าใน HH_jit เป็นสัญญาณพฤติกรรมที่ถูกต้อง

![ผลการทดลอง input](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/figures/03_representation_sensitivity.png)

### ตรวจพบโจมตีได้มาก แต่ทายชื่ออาจผิด

ใช้ grid/วิธีเลือก cutoff เดิมบน Ecobee แยกแต่ละ sensitivity ภายใต้งบ 1% เพื่อดู tradeoff ไม่แก้ cutoff ของโมเดลเดิม

| Input | ชุด | Cutoff | ตรวจพบโจมตี | เตือนปกติผิด | FP | FN |
| --- | --- | --- | --- | --- | --- | --- |
| RF11 เดิม | Philips | 0.1 | 99.998701% | 2.428099% | 4255 | 12 |
| RF11 เดิม | Ecobee | 0.1 | 99.998541% | 0.663464% | 87 | 12 |
| Scale float64 ก่อน cast | Philips | 0.07 | 99.998917% | 4.131477% | 7240 | 10 |
| Scale float64 ก่อน cast | Ecobee | 0.07 | 99.998785% | 0.854114% | 112 | 10 |
| ปิด HH_jit 15 ค่า (วินิจฉัย) | Philips | 0.1 | 99.995885% | 4.302100% | 7539 | 38 |
| ปิด HH_jit 15 ค่า (วินิจฉัย) | Ecobee | 0.1 | 99.995017% | 0.930374% | 122 | 41 |

## 2. เกณฑ์แจ้งเตือนต่างกันเพราะอะไร

RF11 cutoff เดิม 0.10 ถูกเลือกบน Ecobee ภายใต้ตาราง 0.01 ไม่ใช่ค่าที่รับรอง FPR ทุกอุปกรณ์ แบบ exact sensitivity ใช้ benign scores เท่านั้นเลือกเกณฑ์ที่ FP ไม่เกิน floor(budget×จำนวน benign) และไม่แยกตัวอย่างที่มีคะแนนเท่ากัน comparator ยังเป็น >= ไม่ใช้ attack labels เลือก sensitivity cutoff

ผลที่งบ 1%:

| เลือกเกณฑ์จาก | ประเมินบน | Cutoff | FPR | FP | FN |
| --- | --- | --- | --- | --- | --- |
| เกณฑ์เดิม | Philips | 0.1 | 2.428099% | 4255 | 12 |
| เกณฑ์เดิม | Ecobee | 0.1 | 0.663464% | 87 | 12 |
| Exact จาก Ecobee | Philips | 0.0866666666667 | 2.719699% | 4766 | 12 |
| Exact จาก Ecobee | Ecobee | 0.0866666666667 | 0.945626% | 124 | 12 |
| Exact จาก Philips | Philips | 0.21 | 0.999201% | 1751 | 47 |
| Exact จาก Philips | Ecobee | 0.21 | 0.045756% | 6 | 49 |

ตารางละเอียดขึ้นช่วยใช้ budget บน Ecobee ได้ใกล้ 1% แต่ทำ Philips แย่ลงเป็น 2.72% จึงไม่ใช่ปัญหา grid หยาบอย่างเดียว ในทางกลับกัน cutoff ประมาณ 0.21 ทำทั้งสองชุดมี FPR รวมต่ำกว่า 1% แต่ FN เพิ่มเป็น 47/49 แถว ผลนี้ใช้ Philips เลือกเกณฑ์แล้วจึงเป็น retrospective development sensitivity ไม่ใช่หลักฐานประสิทธิภาพใหม่ และไม่ได้ติดตั้งเป็นเกณฑ์ใช้งาน

![ผลการถ่ายโอน cutoff](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/figures/01_threshold_transfer.png)

### คะแนนปกติและ features เปลี่ยนข้ามอุปกรณ์

คะแนนปกติของ Philips มีหางคะแนนสูงกว่า Ecobee โดย features ปกติที่มี distribution ต่างมากเป็นกลุ่ม weight ของ H/MI_dir/HH (KS เป็นขนาดความต่างเชิงพรรณนา ไม่รายงาน p-value เพราะแถวไม่เป็นอิสระ):

| Feature | KS Philips/Ecobee | Median train benign | Median Philips | Median Ecobee |
| --- | --- | --- | --- | --- |
| MI_dir_L0.01_weight | 0.9973 | 28.4211 | 100.1989 | 12.6499 |
| H_L0.01_weight | 0.9973 | 28.4211 | 100.1989 | 12.6499 |
| H_L0.1_weight | 0.9920 | 3.6538 | 10.5924 | 2.4244 |
| MI_dir_L0.1_weight | 0.9920 | 3.6538 | 10.5924 | 2.4244 |
| HH_L0.01_weight | 0.9392 | 6.5355 | 76.2076 | 8.6517 |

ข้อมูลนี้สนับสนุนว่าทราฟฟิกปกติข้ามอุปกรณ์มีลักษณะต่างกัน แต่ไม่พิสูจน์ว่าแต่ละ feature เป็นสาเหตุของ FP โดยตรง RF11 FP บน Philips ส่วนใหญ่มีชื่อผู้สมัคร mirai_ack (2,237) และ gafgyt_tcp (1,826); ชื่อเหล่านี้เป็นคำทายผิดของข้อมูลปกติ ไม่ใช่การติด botnet จริง

### การเตือนผิดกระจุกตามลำดับแถว

เมื่อแบ่ง benign CSV เป็น 10 ช่วงตาม row rank เท่ากัน Philips ช่วงแรกมี RF11 FPR 9.877882% (1,731/17,524) ขณะที่บางช่วงเป็น 0% จึงไม่ควรใช้ค่าเฉลี่ยทั้งไฟล์อย่างเดียว เอกสาร/CSV ไม่มี timestamp ดิบหรือ session IDs ให้แปลงช่วงเหล่านี้เป็นเวลาหรือเหตุการณ์อิสระ

![การกระจุกตามช่วงแถว](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/figures/02_benign_row_ranges.png)

### ตรวจเกณฑ์กับช่วงแถวที่กันออก

แบ่งแต่ละ source file เป็น 5 contiguous row blocks กัน block เดียวกันของทั้งสอง validation ออก แล้ว calibrate จาก benign อีก 4 blocks เท่านั้น เปรียบเทียบ pooled benign กับ max ของ cutoff รายอุปกรณ์ ทุกแถวถูกประเมินเมื่อเป็น block ที่กันออกหนึ่งครั้ง โมเดลถูกตรึง ไม่ใช้ attack เลือก cutoff

| โมเดล | กฎเกณฑ์ | FPR ต่ำสุดต่อ block/อุปกรณ์ | FPR สูงสุดต่อ block/อุปกรณ์ | FP รวม held blocks | FN รวม held blocks |
| --- | --- | --- | --- | --- | --- |
| binary_RF | pooled_benign | 0.000000% | 4.257019% | 1992 | 91 |
| binary_RF | max_device_benign | 0.000000% | 4.211367% | 1891 | 92 |
| RF11 | pooled_benign | 0.000000% | 4.276992% | 1963 | 97 |
| RF11 | max_device_benign | 0.000000% | 4.228487% | 1859 | 104 |
| shared_AE | pooled_benign | 0.000000% | 1.637754% | 1918 | 952558 |
| shared_AE | max_device_benign | 0.000000% | 1.586396% | 1827 | 957332 |

RF11 แบบ max-device มี aggregate FPR ของ held blocks ประมาณ 0.987% รวมสองอุปกรณ์ แต่บาง block สูงถึง 4.228487% การเลือกเกณฑ์คุมค่าเฉลี่ยไม่เท่ากับคุมทุกช่วง และเกณฑ์จากอุปกรณ์สองรุ่นไม่รับรองรุ่นใหม่ การวิเคราะห์นี้ไม่มี gap และโมเดลเคยเลือกบน Philips แล้ว จึงเป็น conditional stability check ไม่ใช่ cross-validation ที่ให้ผลประเมินอิสระใหม่

## การตรวจรับ

- Tests สำหรับขั้นนี้ผ่าน 8 รายการ: ties/ขอบงบ/comparator/role guard/train-only scaler/row-block separation/input copy
- ตรวจ source/config ของงานนี้และ protocol เดิมผ่าน อ่าน CSV float64 เทียบ float32 กับ Pilot ทุกแถว และเก็บ source access log ไม่มี test
- โหลด RF sensitivity ทั้งสองกลับมา ตรวจ probabilities/reference และ Macro-F1/confusion ด้วย sklearn ซ้ำ
- นับ TP/FP/TN/FN อิสระ 252 จุดของ threshold transfer/blocked checks และ 12 จุดของ sensitivity detection รวม 264 จุด
- ตรวจการกัน held block และงบ benign calibration เพิ่มครบ 180 records
- Dataset ต้นทาง SHA-256 ตรงเดิม 25/25 ไฟล์; binary Pilot, binary benchmark 27 jobs และ multiclass Pilot artifacts เดิมไม่เปลี่ยน
- Preflight แรกหยุดก่อนอ่าน CSV/ฝึกเพราะชี้ไป inventory ที่มีเฉพาะ benign; แก้ให้ใช้ full 89-CSV inventory ตาม prior config ล็อกใหม่ก่อนรันจริง และเก็บ log/lock ที่หยุดไว้ตาม preflight_correction.json

## ขั้นต่อไปที่แนะนำ

1. คง raw RF11/binary และ AE เดิมเป็น reference ไม่ใช้ scaler/การปิด HH_jit หรือ cutoff 0.21 จากงานนี้แทนค่าจริงทันที
2. ตรวจ provenance กับ extractor รุ่นที่ผลิต N-BaIoT CSV หรือ raw pcap หากหาได้ โดยเฉพาะนิยาม/initialization ของ HH_jit; ถ้ายืนยันที่มาไม่ได้ให้รายงานเป็นข้อจำกัด ไม่แปลงค่าที่ดูคล้ายเวลาให้เป็นสัญญาณโจมตีโดยอัตโนมัติ
3. ก่อนรันเต็ม ให้ล็อก sensitivity ด้าน calibration ที่มีหลายอุปกรณ์และรายงาน FPR รายอุปกรณ์/รายช่วง พร้อมข้อแลกเปลี่ยน FN; ต้องแยกข้อมูลสำหรับเลือกโมเดลและเลือกเกณฑ์อย่างชัดเจนตามแผน ไม่ย้าย Philips มาคุมเกณฑ์แล้วอ้างเป็น validation ที่ไม่เคยใช้
4. เมื่อ protocol รอบต่อไปพร้อม จึงรัน paired multiclass benchmark หลายอุปกรณ์/หลาย seeds; การเปลี่ยนหลัง binary test เดิมถูกเปิดต้องเปิดเผยว่า exploratory และหาหลักฐานอิสระเพิ่มเติมก่อน deployment

## ไฟล์ผลลัพธ์

- [สรุปเข้าใจง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/development_precision_threshold_v1/SUMMARY_SIMPLE_TH.md), [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/verification.json), [ตรวจเพิ่มเติม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/additional_checks.json)
- [Sensitivity metrics](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/sensitivity_comparison.csv), [Threshold transfer](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/threshold_transfer.csv), [Blocked stability](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/blocked_threshold_stability.csv)
- [Jitter source profiles](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/jitter_profiles.csv), [Precision witness หลัง scale](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/scaled_precision_witness.json), [Feature shifts](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/benign_feature_shift_ranking.csv)
- [ขอบเขตและแผนที่ล็อก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/DEVELOPMENT_PRECISION_THRESHOLD_PROTOCOL_TH.md), [Source references](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1/primary_sources.json)
