# ส่วนขยาย Multi-class และการอธิบายลักษณะการโจมตี

วันที่ 22 ตุลาคม 2026 — ข้อเสนอเพิ่มเติม ยังไม่ได้ฝึกโมเดล multi-class และยังไม่แทนที่ configuration ของ binary baseline

เพิ่มเติม 23 ตุลาคม: [แผน Benchmark](./BENCHMARK_PROTOCOL_TH.md) ล็อก multiclass split/row identities และ coverage ทั้ง 9 folds × 3 seeds ไว้สำหรับเปรียบเทียบในอนาคตแล้ว ยังไม่ฝึก RF 11-class หรือเลือกเกณฑ์ระบุชนิด ต้องกำหนด config/objective ให้เสร็จก่อนเปิด test สำหรับการเปรียบเทียบนั้น

## 1. แนวทางที่เสนอ

ใช้ Random Forest แบบ 11 คลาส ได้แก่ benign และ attack 10 คลาส คู่กับ pooled Autoencoder ที่ฝึก benign ตามเดิม ทั้งสองตรวจตัวอย่างเดียวกัน RF ให้คะแนนรายคลาส ส่วน AE ให้ reconstruction error และไม่ทำหน้าที่ระบุชื่อ attack

คง RF binary + AE จากแผนเดิมเป็น baseline เพื่อวัดว่าการเพิ่มรายละเอียดชนิดโจมตีทำให้การตรวจปกติ/โจมตีแย่ลงหรือไม่ หาก multi-class RF ลดคุณภาพการตรวจอย่างมีนัยสำคัญเชิงงาน ค่อยทดลองทางเลือก RF binary + RF attack-type + AE โดยรายงานต้นทุนและความผิดพลาดจากการส่งต่อระหว่างโมเดลแยกต่างหาก

RandomForestClassifier รองรับคะแนนแยกคลาส แต่ต้องบันทึกและใช้ลำดับ `classes_` จริงในการอ่านคะแนน ไม่สมมติว่า benign อยู่ index 0 เสมอ [เอกสาร RandomForestClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html)

## 2. คลาสจากข้อมูลที่มี

ตรวจจาก data_header_inventory.csv พบ benign และ Gafgyt แต่ละชนิดใน 9 อุปกรณ์ ส่วน Mirai แต่ละชนิดใน 7 อุปกรณ์ จำนวนนี้เป็น coverage ของไฟล์ ไม่ใช่จำนวนแถวหรือผลความแม่นยำ

| Class ID ที่เสนอ | กลุ่มพฤติกรรมสำหรับเว็บ | ความหมายของ label ในชุดข้อมูล |
| --- | --- | --- |
| benign | ปกติ | ทราฟฟิกปกติที่บันทึกไว้ |
| gafgyt_scan | Scan | ค้นหาอุปกรณ์ที่มีช่องโหว่ |
| gafgyt_junk | Junk | ส่งข้อมูลขยะ |
| gafgyt_udp | UDP flood | ส่ง UDP flood |
| gafgyt_tcp | TCP flood | ส่ง TCP flood |
| gafgyt_combo | Combo | ส่งข้อมูลขยะและเปิด connection ไป IP/port ที่กำหนด |
| mirai_scan | Scan | สแกนค้นหาอุปกรณ์ที่มีช่องโหว่โดยอัตโนมัติ |
| mirai_ack | ACK flood | ส่ง ACK flood |
| mirai_syn | SYN flood | ส่ง SYN flood |
| mirai_udp | UDP flood | ส่ง UDP flood |
| mirai_udpplain | UDP flood | รูปแบบ UDP flood ที่ลดตัวเลือกเพื่อเพิ่มอัตราแพ็กเก็ต |

นิยามโจมตีอ้างอิงส่วน Attacks executed ของ [บทความ N-BaIoT](https://arxiv.org/html/1805.03409) ส่วน [UCI](https://archive.ics.uci.edu/dataset/442/detection+of+iot+botnet+attacks+n+baiot) ระบุว่าข้อมูลใช้ทำ 10 attack classes + benign ได้

เว็บควรแสดงพฤติกรรมก่อน เช่น “ลักษณะคล้าย UDP flood” และรายละเอียด “คลาสที่ RF คาด: mirai_udp” การทำนาย label ของข้อมูลไม่ยืนยันว่าเครื่องติด malware family นั้นจริง ต้องใช้หลักฐานอื่นประกอบ ไม่รวมทุกคลาสเป็น DDoS เพราะ scan ไม่ใช่ flooding และข้อมูลจากอุปกรณ์เดียวไม่พิสูจน์การโจมตีแบบกระจายหลายแหล่ง

## 3. คะแนนและกติกาประกอบกับ AE

กำหนด p(c) เป็นคะแนน RF ของคลาส c:

- `attack_score = 1 - p(benign)` ใช้เทียบ t_attack ที่เลือกใหม่จาก validation
- `candidate_class = argmax p(c)` เฉพาะ attack classes เป็นเพียงตัวเลือกที่ใกล้เคียงที่สุด
- `candidate_score = p(candidate_class)` และ `class_margin` คือส่วนต่างคะแนน attack อันดับ 1 กับอันดับ 2
- `rf_alert = attack_score >= t_attack`; `ae_alert = reconstruction_error >= t_ae`

การตัดสินว่าควรแจ้งเตือนกับการตัดสินว่าใส่ชื่อชนิดใดเป็นคนละขั้น ผลรวม attack_score อาจสูงแม้ไม่มี attack class ใดเด่น จึงห้ามใช้ argmax เพียงอย่างเดียวเป็นกฎแจ้งเตือนทั้งหมด

เสนอให้ใส่ชื่อ attack เฉพาะเมื่อ rf_alert เป็นจริง และ candidate_score/margin ผ่านเกณฑ์การระบุชนิดที่เลือกบน validation หากไม่ผ่านให้แสดง “พบสัญญาณเสี่ยง แต่ยังระบุชนิดไม่ได้” โดยไม่ยกเลิกคำเตือน

| RF alert | AE alert | ผลแจ้งเตือน | การระบุชนิด |
| --- | --- | --- | --- |
| ใช่ | ใช่ | ทั้งสองโมเดลเตือน; severity ตาม policy ที่ประเมิน | แสดงชนิดเฉพาะเมื่อผ่านเกณฑ์ระบุชนิด |
| ใช่ | ไม่ | คล้ายการโจมตีที่เคยเรียนรู้ | แสดงชนิดเฉพาะเมื่อผ่านเกณฑ์ระบุชนิด |
| ไม่ | ใช่ | พฤติกรรมผิดปกติ | ยังไม่ระบุชนิด; ไม่เรียกว่าเป็น attack ใหม่แน่นอน |
| ไม่ | ไม่ | ไม่พบสัญญาณเสี่ยง | ไม่แสดง candidate attack เป็นข้อสรุป |

สถานะไม่ระบุชนิดเป็นผลจาก policy ไม่ใช่คลาสที่ 12 ที่ได้ฝึกแล้ว ไม่ถือว่า rejection ด้วย score/margin หรือ AE เป็นเครื่องรับรองการตรวจ unknown attack; RF อาจให้คะแนนสูงกับตัวอย่างที่ไม่เคยเห็นได้เช่นกัน

เลือก t_attack, t_ae ใหม่ภายใต้งบ OR FPR เดิมเพื่อเปรียบเทียบกับ binary baseline ห้ามนำ threshold ของ RF binary มาใช้โดยถือว่าเทียบเท่ากัน ส่วนเกณฑ์ระบุชนิดเลือกตามความผิดพลาดที่รับได้และรายงานสัดส่วนที่ยอมระบุชื่อด้วย ค่าจริงยังต้องวัด ไม่ตั้ง 0.8 หรือ 0.9 เป็นค่าที่รับรองแล้ว

คะแนน RF ยังไม่ใช่ความน่าจะเป็นที่สอบเทียบแล้ว AE error ไม่ใช่ความน่าจะเป็น การแสดงกลุ่มพฤติกรรมอาจรวมคะแนนของหลายคลาส เช่น UDP = gafgyt_udp + mirai_udp + mirai_udpplain แต่ต้องประเมินเกณฑ์ระดับกลุ่มแยก ไม่เรียกค่ารวมว่าเป็นคะแนนยืนยันการติดเชื้อ

## 4. Characteristics: ต้องแยกสามชนิดของคำอธิบาย

### A. ความหมายทั่วไปของประเภท

แสดงนิยามในตารางข้อ 2 เป็นข้อความให้ความรู้ โดยติดป้ายว่า “คำอธิบายประเภทการโจมตี” ไม่เขียนให้เหมือนเป็นสิ่งที่วัดได้จากเหตุการณ์ปัจจุบัน

### B. ค่าสถิติที่วัดได้จาก 115 features

แสดงค่าที่สังเกตได้และช่วงอ้างอิงจาก benign-fit ของ train พร้อมระบุหน่วย/การแปลงค่า เช่น:

- กลุ่ม MI/H: สถิติที่รวมตาม source MAC-IP/source host
- กลุ่ม HH: สถิติช่องทางระหว่าง host; กลุ่ม HpHp: สถิติระดับ host/port pair
- กลุ่ม HH_jit: สถิติความแปรปรวนของจังหวะเวลาใน channel
- weight, mean, std/variance, covariance และ pcc ในช่วง decay ต่างกัน

weight เป็นน้ำหนักสะสมที่ลดตามเวลา ไม่ใช่ packets/second โดยตรง และ mean แต่ละกลุ่มต้องตีความตามนิยามตัวสกัด ไม่ใช่ขนาดแพ็กเก็ตทุกคอลัมน์ [คำอธิบายคุณลักษณะ UCI](https://archive.ics.uci.edu/dataset/442/detection+of+iot+botnet+attacks+n+baiot)

รายงาน percentile ของค่าที่สังเกตเทียบ pooled benign training reference ได้ โดยระบุว่าอุปกรณ์ใหม่อาจมีปกติต่างจาก reference ส่วน AE แสดง top reconstruction-error contributions จาก `(z_j - reconstructed_z_j)^2` ได้ แต่ต้องเรียกว่า features ที่สร้างกลับได้คลาดเคลื่อนสูง ไม่ใช่สาเหตุการโจมตีหรือคำอธิบาย RF

หากเพิ่มคำอธิบาย RF รายตัวอย่าง ให้ใช้ local feature attribution ที่ตรวจ implementation และหน่วยแล้ว แยกจาก global feature importance; ห้ามนำ feature importance รวมของโมเดลมาอ้างว่าเป็นเหตุผลเฉพาะเหตุการณ์นี้ และ feature attribution ไม่พิสูจน์เหตุและผล

### C. หลักฐานจาก packet/flow ที่ควรเก็บเพิ่มเมื่อมี sensor

| กลุ่มพฤติกรรมที่สงสัย | หลักฐานเพิ่มเติมเพื่อให้ผู้ดูแลตรวจสอบ |
| --- | --- |
| Scan | จำนวนปลายทาง/พอร์ตที่ต่างกันต่อช่วงเวลา รูปแบบการลองเชื่อมต่อ และผลตอบกลับ |
| UDP flood | สัดส่วน UDP, packets/second, bytes/second, การกระจายปลายทางและขนาดแพ็กเก็ต |
| SYN flood | จำนวน/อัตรา SYN flags และสถานะ handshake เมื่อจุด capture มองเห็นทั้งสองทิศทาง |
| ACK flood | จำนวน/อัตรา ACK flags และบริบท connection |
| TCP flood | อัตรา TCP และรูปแบบ connection/flags ที่สังเกตได้ |
| Junk/Combo | พฤติกรรมการส่งข้อมูลและ connection; หากไม่มีหลักฐาน payload ไม่สรุปว่าเนื้อหาเป็นขยะ |

ตารางนี้เป็นรายการสิ่งที่เสนอให้เก็บเพิ่ม ไม่ใช่สิ่งที่วัดแล้วหรือมีอยู่ครบใน CSV เดิม ตัวชี้วัดเหล่านี้เพียงอย่างเดียวก็ไม่ยืนยันการโจมตี ต้องพิจารณาบริบทปกติด้วย

115 features เดิมไม่มีคอลัมน์ protocol/TCP flags/จำนวนปลายทางให้ใช้ยืนยันข้อความเหล่านี้ตรง ๆ เก็บเป็น evidence metadata สำหรับเว็บก่อนได้ หากเพิ่มเป็น input โมเดล ต้องสร้าง dataset/schema และฝึกประเมินใหม่ ห้ามต่อคอลัมน์เพิ่มเข้า artifact 115 features เดิมทันที

## 5. การฝึกและการแบ่งข้อมูล

1. สร้าง label จาก family + filename เป็น 11 คลาส โดยเก็บ binary label ควบคู่สำหรับ baseline ห้ามใช้ชื่อไฟล์/อุปกรณ์เป็น feature
2. RF multi-class ใช้ benign และ attack ของ train devices; AE และ scaler ใช้ benign-fit ตามเดิม
3. สมดุลการฝึกตาม device/class; ไม่ทำให้ชุด test สมดุลเทียม และรายงานจำนวนจริงทุกคลาส
4. ยังคงกันอุปกรณ์ทั้งรุ่น และแยก train/validation_model/validation_threshold/test แต่ต้องแก้ manifest สำหรับการทดลอง multi-class ให้ validation ทั้งสองมี coverage ของ 11 คลาสก่อนใช้เลือกเกณฑ์รายชนิด
5. หลักเลือกที่ทำซ้ำได้: ในแต่ละ outer fold กัน test ก่อน จากนั้นเดินตามลำดับชื่อแบบวงกลมหลัง test เลือกสองอุปกรณ์แรกที่มีทุกคลาส ให้ตัวแรกเป็น validation_threshold และตัวที่สองเป็น validation_model ที่เหลือเป็น train 6 อุปกรณ์ ตรวจ support ระดับแถวอีกครั้งหลัง audit
6. สร้าง `split_plan_multiclass.csv` ในขั้น implementation และใช้ manifest ใหม่นี้รัน binary baseline ซ้ำด้วย เพื่อเปรียบเทียบอย่างยุติธรรม ห้ามเทียบคะแนนคนละ split เป็นผลเปลี่ยน architecture อย่างเดียว
7. เหตุผลที่ปรับ: Ennio และ Samsung ไม่มี Mirai ใน manifest เดิม บาง fold จึงไม่มี Mirai สำหรับเลือกโมเดลหรือเกณฑ์ ไม่สามารถอ้างว่าได้ปรับ threshold ทุกชนิดแล้ว
8. วิธีเลือกนี้ทำให้ Mirai-capable devices อยู่ใน validation บ่อยกว่า เป็นข้อจำกัดที่ต้องรายงาน หากทำ repeated split ให้กำหนดไว้ก่อนเปิด test; test ยังคงหมุนครบทั้ง 9 อุปกรณ์
9. หากหลัง audit คลาสใดไม่มีหรือมีน้อยเกินไปใน validation ให้ระบุว่าไม่มีหลักฐานพอสำหรับ threshold เฉพาะคลาส ไม่ใช้ test อุดช่องว่าง

สัดส่วนข้อมูลและ architecture เริ่มจากแผนเดิม แต่การเลือก RF candidate ควรพิจารณาทั้ง attack detection ภายใต้งบ FPR และ macro-F1 ของ 11 คลาส โดยระบุ objective/tie-break ก่อนรัน ไม่เลือกจาก accuracy รวมอย่างเดียว

## 6. การวัดผลที่ต้องเพิ่ม

- Closed-set: confusion matrix 11×11, Precision/Recall/F1/support รายคลาส, macro-F1 และ weighted-F1; รายอุปกรณ์ที่ไม่มี true class ให้ Recall เป็น N/A แต่ยังนับ false predictions ไปคลาสนั้น
- Detection: รวม attack 10 คลาสเป็น attack แล้ววัด Recall/FPR เทียบ binary RF + AE ที่งบ validation เดียวกัน
- Behavior view: วัดกลุ่ม Scan, UDP flood, TCP flood, SYN flood, ACK flood, Junk, Combo และ benign โดยแยกจาก family-specific labels
- หลังมี rejection: เพิ่มคอลัมน์ “ไม่ระบุชนิด” ในผล policy; รายงาน coverage (สัดส่วนที่ยอมใส่ชื่อ), precision ในส่วนที่ยอมใส่ชื่อ และ end-to-end correct-type recall บน true attack ทั้งหมด ไม่ตัดแถวที่ระบุไม่ได้ออกจากรายงานรวม
- Unseen-device: รายงานจำแนกชนิดแยกแต่ละรุ่น พร้อมผล macro ระหว่างรุ่น และ confusion ของคู่ mirai_udp/gafgyt_udp หรือ scan ข้าม family
- Unseen-attack: ทดลองกันชนิดหรือ family ออกจาก train และ validation ทั้งสองทั้งหมด จึงวัด unknown detection/rejection บน test แยกจากการกันอุปกรณ์; จะปรับ rejection เพื่อโจมตีใหม่ต้องใช้ proxy unknown จาก development folds และห้ามใช้ target unknown test จูน
- หลักฐานเว็บ: วัดว่าข้อความ characteristics มาจาก field จริง มีหน่วย/แหล่งอ้างอิง/เวลาครบ ไม่แต่งข้อความจากชื่อคลาสเพียงอย่างเดียว

Multi-class ปกติให้หนึ่ง label ต่อหนึ่งตัวอย่าง; การแสดงหลายกลุ่มใน incident ทำได้จากผลหลายตัวอย่างตามเวลา แต่ไม่เท่ากับฝึก multi-label ซึ่งต้องมี ground truth หลาย label ต่อหนึ่งตัวอย่างและ protocol ใหม่

## 7. Contract และผลบนเว็บ

เพิ่มฟิลด์จาก contract เดิม: `attack_score`, `class_scores`, `candidate_class`, `candidate_score`, `class_margin`, `reported_class` (อาจ null), `classification_status`, `behavior_group`, `class_schema_version` และ `evidence` ที่แยก observed_features/packet_metadata/class_description

ตัวอย่างต่อไปนี้เป็นข้อความจำลอง ไม่มีผล inference จริง:

> ผลตรวจ: พบพฤติกรรมผิดปกติและ RF แจ้งเตือน
> ประเภทที่คาด: UDP flood
> คลาสที่ใกล้เคียง: mirai_udp — ผ่านเกณฑ์ระบุชนิดของเวอร์ชันนี้
> หลักฐาน: ดูค่าคุณลักษณะที่วัดจริงและ reconstruction error เทียบเกณฑ์
> สถานะอุปกรณ์: รุ่นที่ยังไม่มีผลประเมินเฉพาะรุ่น
> หมายเหตุ: ผลจำแนกจากทราฟฟิก ยังไม่ยืนยันการติดเชื้อ Mirai

หาก AE เตือนตัวเดียว ให้ข้อความ “พฤติกรรมผิดปกติ ยังระบุชนิดไม่ได้” ไม่แสดง top attack ของ RF เป็นหัวเรื่องหลัก ทั้งนี้ระดับ alert เดิมกับชนิดที่คาดต้องเก็บแยกกัน

## 8. งานต่อไป

สร้าง class schema และ manifest ใหม่ → audit coverage → ฝึก binary baseline และ RF 11-class บน split เดียวกัน → เลือก alert/rejection thresholds → ประเมิน seen/unseen-device → ทดลอง unseen-attack แยก → เชื่อม UI พร้อม evidence ที่มีจริง

เอกสารนี้เป็นส่วนขยายทางเลือกของ [แผน ML](./PLAN_TH.md) และ [แผนเว็บ](./WEBAPP_PLAN_TH.md) ค่าใน experiment_plan.json ยังคงเป็น binary baseline จนกว่าจะพัฒนา configuration multi-class แยกเวอร์ชัน
