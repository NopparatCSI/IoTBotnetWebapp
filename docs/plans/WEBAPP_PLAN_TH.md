# แผน Web App สำหรับตรวจทราฟฟิก IoT ด้วย Random Forest + Autoencoder

วันที่ 13 ตุลาคม 2026 — ข้อเสนอออกแบบ ยังไม่ได้สร้างเว็บ ฝึกโมเดล หรือเชื่อมเครือข่ายจริง

## 1. คำตอบเรื่องการใช้งานจริง

พัฒนาให้ใช้งานจริงได้ในฐานะระบบช่วยตรวจจับและติดตามทราฟฟิก IoT โดยต้องสร้างทั้งเว็บ บริการประมวลผล และจุดรับทราฟฟิก พร้อมประเมินบนเครือข่ายเป้าหมาย ผล N-BaIoT เพียงอย่างเดียวยังไม่รับรองความแม่นยำกับอุปกรณ์หรือสภาพแวดล้อมใหม่

สมมติฐานตั้งต้นคือองค์กรติดตั้งบนเครือข่ายภายในหนึ่งสถานที่ ใช้ sensor แบบ passive และให้เจ้าหน้าที่ตรวจคำเตือนก่อนดำเนินการ หากมีหลายสาขาหรือทราฟฟิกสูงจึงเพิ่ม sensor/worker ตามผลวัด ไม่จำเป็นต้องเริ่มด้วยระบบกระจายขนาดใหญ่

แยกความสามารถสามเรื่อง: รับและประมวลผลข้อมูลได้, มีคุณภาพการตรวจที่ประเมินแล้ว, และให้บริการได้ต่อเนื่อง ทั้งสามต้องผ่านการตรวจของตนเอง

## 2. โครงสร้างระบบ

```mermaid
flowchart TD
    I[อุปกรณ์ในเครือข่าย] --> M[จุดสำเนาทราฟฟิก SPAN หรือ TAP]
    M --> S[Sensor: รับแพ็กเก็ตและรักษาลำดับเวลา]
    S --> F[ตัวสกัด 115 คุณลักษณะและสถานะย้อนหลัง]
    P[อัปโหลด PCAP] --> F
    C[อัปโหลด CSV 115 คุณลักษณะ] --> V[ตรวจ schema และคุณภาพข้อมูล]
    F --> V
    V --> Q[คิวงานและบันทึกการรับข้อมูล]
    Q --> W[Inference worker: RF และ pooled AE]
    W --> R[กติกาแจ้งเตือนและรวมเหตุการณ์]
    R --> D[ฐานข้อมูลผล อุปกรณ์ และเหตุการณ์]
    D --> A[Backend API]
    A --> U[Web App สำหรับผู้ใช้งาน]
    H[สถานะ sensor คิว และโมเดล] --> A
    B[ชุดโมเดลที่ผ่านการประเมินและระบุ version] --> W
```

การฝึกและประเมินโมเดลทำแยกจากเส้นทางรับข้อมูลจริง ไม่ฝึกใหม่ทุกครั้งที่ผู้ใช้เปิดเว็บหรืออัปโหลดไฟล์

Sensor ต้องอยู่ในจุดที่เห็นทราฟฟิกเป้าหมายจริง เครื่องที่เปิดเว็บไม่ได้เห็นแพ็กเก็ตทั้งหมดของ LAN โดยอัตโนมัติ วางจุดรับก่อน NAT เมื่อจำเป็นต้องระบุอุปกรณ์ภายใน และสำรวจ VLAN/เส้นทาง east-west เพื่อไม่ให้มีส่วนที่ตรวจไม่เห็น ต้องจัดการสิทธิ์ capture แยกจากสิทธิ์ของเว็บ

## 3. หน้าจอที่ควรมี

| หน้า | ข้อมูลและการใช้งาน |
| --- | --- |
| ภาพรวม | อุปกรณ์ที่มีข้อมูลล่าสุด, จำนวนอุปกรณ์ใหม่, เหตุการณ์ที่ยังไม่ตรวจสอบ, ความเสี่ยง, สถานะ sensor และเวลาข้อมูลล่าสุด |
| อุปกรณ์ | รายการ ชื่อ จุดติดตั้ง IP/MAC ที่สังเกตได้ last seen สถานะข้อมูล รุ่นที่ยืนยันแล้ว/ยังไม่ทราบ และสถานะการประเมินโมเดล |
| รายละเอียดอุปกรณ์ | ประวัติเหตุการณ์ กราฟ RF score และ AE error แยกหน่วย เกณฑ์ที่ใช้ ปริมาณทราฟฟิก และช่องให้เจ้าหน้าที่บันทึกผล |
| ตรวจไฟล์ | อัปโหลด CSV/PCAP, ตรวจ format, แสดง progress/แถวที่ใช้ได้/แถวเสีย, ยกเลิกงาน, เปิดผลย้อนหลังและส่งออกรายงาน |
| เหตุการณ์แจ้งเตือน | กรองเวลา/อุปกรณ์/เหตุผล, ผู้รับผิดชอบ, เปิดหลักฐาน, รับเรื่อง/กำลังตรวจ/ปิดเรื่อง พร้อมผลตรวจจริง |
| ผลประเมินโมเดล | ผลจากชุดที่มี label, confusion matrix, Recall/FPR รายรุ่น, ข้อจำกัดของ coverage และรายงาน unseen-device |
| โมเดลและการตั้งค่า | เวอร์ชัน active/candidate, ชุด preprocessing/schema/threshold/policy, ประวัติการเปลี่ยนและ rollback; จำกัดสิทธิ์แก้ไข |
| สุขภาพระบบ | sensor offline, packet drops, feature errors, queue lag, throughput, RAM/disk, model load failures และประวัติบริการ |

Live mode ต้องไม่แสดง Accuracy/Recall แบบเรียลไทม์เมื่อไม่มี ground-truth label ใช้จำนวนคำเตือน/สัดส่วนคำเตือนแทน และอย่าเรียกจำนวนแถวหรือแพ็กเก็ตที่เตือนว่าเป็นจำนวนการโจมตี

ตัวอย่าง card อุปกรณ์ใหม่:

> กล้องทางเข้า — พบครั้งแรกวันนี้ — ยังไม่ยืนยันรุ่น
> สถานะการตรวจ: โมเดลกลางกำลังประเมิน
> สถานะหลักฐาน: ยังไม่มีผลประเมินเฉพาะรุ่นนี้
> ผลล่าสุด: AE พบความผิดปกติ; RF ไม่แจ้งเตือน
> การดำเนินการ: ตรวจสอบพฤติกรรมและบริบทการใช้งาน

## 4. โหมดตรวจข้อมูล

### A. CSV สำหรับเริ่มพัฒนา

รับ 115 คอลัมน์ตาม schema ที่บันทึกไว้ แยก metadata และ label ออกจาก features อย่างชัดเจน CSV ไม่มี label ก็ตรวจได้แต่คำนวณความแม่นยำไม่ได้ ให้ผู้ใช้แนบ label ที่เชื่อถือได้แยกต่างหากสำหรับ evaluation

CSV N-BaIoT ไม่มี timestamp ดิบและไม่มี IP/MAC เป็นคอลัมน์แสดงตัวตน ห้ามสร้างกราฟเวลาจริงหรืออ้างค้นพบอุปกรณ์จริงจาก feature vector อย่างเดียว ใช้ชื่อชุดข้อมูล/row index แสดงผล และรับ device metadata ผ่าน manifest หากมี

ประมวลผลฝั่ง server แบบ chunks ผ่าน background job; เก็บ job_id, checksum, progress, invalid counts, failure reason และ model bundle version ไม่ส่ง CSV ทั้งชุดเข้า browser เพื่อคำนวณ

### B. PCAP/replay เพื่อเชื่อมจาก benchmark สู่ทราฟฟิกจริง

อ่านแพ็กเก็ตตาม capture time ด้วยตัวสกัดเดียวกับที่จะใช้ live รักษา state ของสถิติย้อนหลังและกำหนด warm-up/reset policy ให้ชัด หากใช้ virtual clock ใน replay ต้องใช้ packet timestamp ไม่ใช่ความเร็วที่อ่านไฟล์

AfterImage ใน Kitsune ใช้สถิติสะสมเพื่อสกัดคุณลักษณะจาก packet stream จึงเป็นจุดอ้างอิงที่เกี่ยวข้อง แต่ต้องตรวจ schema/สูตร/ทิศทาง/หน่วย/decay factors เทียบกับ N-BaIoT จริงก่อนใช้ ไม่ถือว่าเครื่องมือใดที่ให้ 115 ค่าเข้ากันได้ทันที [Kitsune-py](https://github.com/ymirsky/Kitsune-py)

กำหนด golden capture ที่รู้ expected features หรือ reference implementation แล้วเปรียบเทียบผลตาม tolerance ใช้ capture เดียวกันตรวจว่า replay กับ live extraction ให้ผลสอดคล้อง รวม restart และ warm-up หากเปลี่ยนตัวสกัดจนความหมาย features เปลี่ยน ต้องฝึกและประเมินใหม่

### C. Live monitoring

Sensor ส่ง feature batch พร้อม sensor_id, stream/session identifier, device observation, event_time, sequence number และ schema/extractor version ไป backend ตัวสกัดต้องมีเจ้าของ state ที่แน่นอนตาม network context ไม่สุ่มกระจายแต่ละ packet ไปคนละ worker จนประวัติขาด

บันทึกเวลาได้รับข้อมูลแยกจาก event_time จัดการข้อมูลซ้ำ/มาช้า/restart; ใช้ event ID สำหรับ idempotency และคิวที่รองรับ retry หาก queue เต็มหรือ capture ทิ้ง packet ให้แสดง coverage ลดลง ไม่รายงานว่าปกติ

## 5. อุปกรณ์เดิมและอุปกรณ์ใหม่

คำว่า “ใหม่” มีได้อย่างน้อย 3 แบบ: เพิ่งเชื่อมต่อแต่เป็นรุ่นเดิม, รุ่นที่โมเดลไม่เคยเห็น, และอุปกรณ์เดิมที่ firmware/รูปแบบการใช้งานเปลี่ยน ทั้งสามควรติดตามแยกกัน

| กรณี | การประเมินที่เสนอ | ข้อความความครอบคลุม |
| --- | --- | --- |
| รุ่นที่มีผลประเมิน | ใช้ RF กลาง + pooled AE และ policy ที่ผ่านการทดสอบ | เคยประเมินบนรุ่นนี้ แต่สภาพแวดล้อมปัจจุบันยังต้องติดตาม |
| รุ่นใหม่หรือยังไม่ทราบรุ่น | ใช้โมเดลกลางเดียวกันได้เมื่อ features ถูกต้องและผ่าน warm-up | ยังไม่มีหลักฐานเฉพาะรุ่น; anomaly อาจเกิดจากพฤติกรรมปกติที่ต่าง |
| รุ่นเดิมเปลี่ยน firmware/การใช้งาน | ใช้โมเดลเดิมต่อพร้อมตรวจ drift และบริบท | ต้องตรวจว่าประสิทธิภาพเปลี่ยนหรือไม่ |
| schema ไม่เข้ากันหรือข้อมูลไม่พอ | หยุดประเมินส่วนที่ไม่ถูกต้อง | ประเมินไม่ได้/กำลังรวบรวมข้อมูล ไม่ใช่ปกติ |

โมเดลกลางไม่จำเป็นต้องรู้ชื่อรุ่นเพื่อคำนวณคะแนน แต่ระบบต้องรู้ว่าจะผูกข้อมูลกับอุปกรณ์ใด ห้ามใช้ IP อย่างเดียวเป็นรหัสถาวร; ใช้ internal device_id กับประวัติ IP/MAC/sensor/site และข้อมูลทะเบียน DHCP/asset ที่ตรวจสอบได้ MAC อาจเปลี่ยน/ปลอมได้และมองไม่เห็นข้าม router จึงต้องเก็บความมั่นใจในการระบุตัวตนด้วย

RF แบบ binary นี้ไม่ระบุชนิดหรือสายพันธุ์ Botnet จากคะแนนเพียงค่าเดียว AE ก็ไม่สามารถยืนยันว่าเป็นการโจมตีชนิดใหม่

ระยะต่อยอดอาจสร้าง baseline ตามกลุ่มอุปกรณ์หรือปรับเฉพาะรุ่น แต่ใช้เฉพาะข้อมูลปกติที่ผ่านการตรวจโดยคนและแยกช่วงประเมินหลังปรับ คงผลการทดลองแบบไม่ปรับจากอุปกรณ์ใหม่ไว้ต่างหาก ห้ามนำข้อมูลที่โมเดลไม่เตือนมาใช้เป็น benign เพื่อ retrain โดยอัตโนมัติ

## 6. กติกาการแจ้งเตือน

ใช้ BOTH_ALERT, RF_ONLY, AE_ONLY และ NO_ALERT ตามแผน ML; BOTH_ALERT จะแสดงระดับสูงเมื่อเกณฑ์มีหลักฐาน validation รองรับ ข้อมูลเสีย โมเดลล้มเหลว sensor หยุด และสถานะ warm-up ต้องมีสถานะแยก

เก็บผลระดับแถวกับเหตุการณ์คนละชั้น: ชั้นแรกบันทึก model scores; ชั้นเหตุการณ์รวมสัญญาณต่ออุปกรณ์ตามเวลาเพื่อไม่แจ้งซ้ำจำนวนมาก ค่า window, จำนวนครั้งขั้นต่ำ, cooldown และเงื่อนไขปิดเหตุการณ์ต้องเลือกจาก replay/validation ที่มีเวลา พร้อมวัด detection delay ไม่ตั้งค่าตายตัวจาก CSV ที่ไม่มีเวลา

การยกระดับ/ลดระดับและการรวมเหตุการณ์ต้องทดสอบทั้ง attack recall และ false alerts/device-day โดยใช้ช่วง benign ที่ตรวจสอบแล้ว อัตราการแจ้งเตือนสูงเฉย ๆ ยังไม่บอกว่าเป็น false positive

เจ้าหน้าที่เลือกผลตรวจ “ยืนยันโจมตี / ปกติที่ถูกเตือน / ยังสรุปไม่ได้” แยกจากสถานะงาน “เปิด / รับเรื่อง / ปิด” การกดปิดเหตุการณ์ไม่ใช่ label ว่าปกติ และไม่ควรมีการตัดเครือข่ายอัตโนมัติในรุ่นแรก

## 7. เทคโนโลยีและขอบเขตบริการที่เสนอ

| ส่วน | ข้อเสนอ | เหตุผลเชิงออกแบบ |
| --- | --- | --- |
| Frontend | React + TypeScript | หน้าตาราง กราฟ ตัวกรอง และรายละเอียดเหตุการณ์ |
| API | Python FastAPI | เชื่อม preprocessing, scikit-learn RF และ PyTorch AE |
| งานไฟล์/Inference | Python worker แยกจาก API พร้อม durable queue | งานใหญ่ไม่ขวางหน้าจอ จัด retry และจำกัด concurrency ได้ |
| ฐานข้อมูล | PostgreSQL | เก็บ devices, jobs, alerts, feedback, versions และ audit history |
| ไฟล์ขนาดใหญ่ | โฟลเดอร์ที่ควบคุมสิทธิ์หรือ object storage ภายใน | เก็บ uploads, prediction partitions และ model bundles |
| คิว | Redis Streams พร้อม persistence/ack/retry ที่ออกแบบไว้ | รองรับ background work ระยะแรก โดยยังต้องทดสอบ recovery |
| อัปเดตหน้าจอ | Server-Sent Events หรือ polling | แสดง progress/เหตุการณ์ล่าสุด; ไม่ต้องส่งทุก packet ไป browser |
| ติดตั้ง | Docker Compose บน Linux server ภายใน | เริ่มด้วย deployment ที่ดูแลง่ายและย้ายเครื่องได้ |

นี่เป็นชุดเทคโนโลยีที่เสนอ ไม่ใช่ผลตรวจว่าเครื่องปัจจุบันติดตั้งไว้แล้ว จำนวน workers ต้องวัดเทียบ RAM เพราะหลาย process อาจมีสำเนาโมเดลแยกกัน [FastAPI deployment concepts](https://fastapi.tiangolo.com/deployment/concepts/)

เริ่มจากบริการ API หนึ่งชุดและ inference worker ที่โหลดโมเดลค้างไว้ ถ้าแยก training ให้จำกัด CPU/RAM/GPU ไม่แย่งทรัพยากร live worker ใช้ deployment version ที่ pin dependencies และ migration ที่ย้อนกลับได้

ตัวอย่าง API ที่จะออกแบบ: POST /analysis-jobs, GET /analysis-jobs/{id}, POST /sensor-batches, GET /devices, GET /alerts, POST /alerts/{id}/reviews, GET /model-versions, POST /model-versions/{id}/activate และ GET /health/ready

## 8. ข้อมูลที่ต้องเก็บ

- devices และ device_observations: ตัวตนภายใน ประวัติที่อยู่ first/last seen รุ่น/firmware ที่ยืนยัน และแหล่งข้อมูล
- sensors: site, version, heartbeat, packet drop counters, extraction state epoch
- analysis_jobs และ input_files: owner, checksum, job status, progress, valid/invalid count, dataset scope
- predictions: reference ถึง input/event, scores, decision, thresholds และ bundle version; แบ่ง partition ตามเวลา/run
- alerts และ alert_evidence: incident window, device, counts, evidence references, severity และ policy version
- reviews: analyst, disposition, evidence, timestamp; แยกจาก model prediction
- model_versions: artifact hashes, training provenance, schema, scaler, thresholds, validation report และ deployment history
- audit_logs: ใครเปลี่ยน policy/model/สิทธิ์หรือส่งออกรายงาน เมื่อใด

ตัดสินใจระยะเก็บ feature rows, PCAP และ summaries ตามความจำเป็น ไม่เก็บข้อมูลปริมาณสูงทั้งหมดตลอดไป รายงานต้องระบุ model version, ช่วงเวลา, coverage และ label source เสมอ

## 9. สิ่งที่ต้องผ่านก่อนใช้กับงานจริง

| ด้าน | เกณฑ์ตรวจรับ |
| --- | --- |
| ML | ประเมินแยกอุปกรณ์ตาม PLAN_TH.md; รายงาน worst-device และไม่ใช้ test ปรับค่า |
| Feature compatibility | Golden capture/reference ผ่าน; replay กับ live สอดคล้อง; warm-up/reset มีสถานะแสดง |
| เครือข่ายเป้าหมาย | Shadow mode ที่มีสภาพปกติหลายแบบและ attack replay ที่ควบคุมได้; ตรวจ benign/attack label โดยหลักฐาน |
| ภาระคำเตือน | กำหนด false alerts/device-day, Recall และ detection delay ที่รับได้จากผู้ดูแลก่อนเลือก policy |
| ความเร็ว | กำหนด peak packet/feature rate และ p95 latency เป้าหมายจากเครือข่ายจริง แล้ว load test รวม capture/extraction/inference/UI |
| ความต่อเนื่อง | ทดสอบ sensor disconnect, worker restart, queue overflow, duplicate delivery, backup/restore และ rollback |
| สิทธิ์ | Login; viewer/analyst/admin; TLS; sensor credentials; บันทึกการเปลี่ยนแปลง |
| ไฟล์นำเข้า | จำกัดขนาดและชนิด ตรวจเนื้อหา แยกพื้นที่เก็บ กำหนด timeout/resource limits สำหรับ parser |
| Model integrity | โหลดเฉพาะ artifact จากแหล่งที่เชื่อถือได้ ตรวจ hash/version; ไม่เปิดให้อัปโหลด pickle/joblib อิสระ |

ยังไม่ทราบจำนวนอุปกรณ์ ปริมาณทราฟฟิก จุด capture ทรัพยากร server และภาระคำเตือนที่รับได้ จึงยังระบุตัวเลข SLA หรือสเปกเครื่องที่เพียงพอไม่ได้ เก็บข้อมูลเหล่านี้ในขั้นสำรวจระบบก่อน sizing

เริ่ม shadow mode โดยบันทึกผลและให้คนทบทวนก่อนเพิ่มการแจ้งเตือนภายนอก ติดตาม data drift, coverage, ผล review และประสิทธิภาพตามเวลา การเฝ้าติดตามระบบหลัง deploy เป็นส่วนหนึ่งของวงจรประเมิน ไม่ใช่งานครั้งเดียว [NIST AI RMF Core](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/)

## 10. ลำดับพัฒนา

1. **ML และ artifact contract:** ทำตาม M1–M4 ของแผนเดิมจนมีโมเดลที่ประเมินแล้ว พร้อม schema/scaler/threshold/policy bundle
2. **เว็บตรวจ CSV:** อัปโหลดจริง ประมวลผลจริง แสดงสองคะแนน ตาราง 4 กลุ่ม รายละเอียด/รายงาน และ job history ให้ครบก่อน
3. **Device registry และ PCAP replay:** เพิ่มตัวตน เวลา extraction และตรวจความสอดคล้องของ features; ทดสอบการรวมคำเตือนเป็นเหตุการณ์
4. **Live sensor และ shadow mode:** รับข้อมูลเครือข่ายภายใน ติดตาม coverage/health ทดลองอุปกรณ์รุ่นที่ไม่เคยเห็นและให้เจ้าหน้าที่ทบทวน
5. **พร้อมปฏิบัติงาน:** ผ่านเกณฑ์ภาระคำเตือน/latency/recovery/สิทธิ์ แล้วเปิดใช้งานตาม scope ที่พิสูจน์แล้ว
6. **การปรับตัวต่ออุปกรณ์ใหม่:** เก็บผลที่คนยืนยัน ฝึก candidate แบบ offline ประเมินแยก แล้วเลื่อนเวอร์ชันพร้อม rollback โดยไม่ปะปนกับผล zero-adaptation

Dashboard เดิมใน `D:\ProjectFinal4Y1T\413L\AllDashboard` ใช้เป็นตัวอย่างการนำเสนอข้อมูลได้ แต่ตาม README เป็นเว็บสำรวจข้อมูลสรุป ไม่ใช่บริการ inference หรือ live monitoring จึงต้องพัฒนา backend และเส้นทางข้อมูลข้างต้นเพิ่ม

เอกสารที่เกี่ยวข้อง: [แผน ML](./PLAN_TH.md), [ลำดับงาน ML](./IMPLEMENTATION_CHECKLIST.md), [ภาพรวมโครงการ](./README.md)
