> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_batch_checks_v1/BATCH_READINESS_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานความพร้อมโปรแกรมหลาย folds — 24 ตุลาคม 2026

## ผลการเตรียม

สถานะ prepared_not_executed; งานจริง 0/27, real_training_started=false และ real test inference=false ในงานครั้งนี้ ไม่มีการปรับ dataset หรือสถาปัตยกรรม เก็บ source รุ่นใหม่ใน multidevice_batch_v1 และ CLI run_multidevice_batch.py แยกจาก source/config/แผนที่ล็อกไว้เดิม

Batch lock: `9b64434f231ee87186b5225de0021caef3f35d8c19b32e669d9c694ea433cfca` ผูก 30 ไฟล์ พร้อมตรวจ base lock 130 ไฟล์ต่อเนื่อง Base lock ยังคง 9b5198a13376b4db46c51e5d2c4e6c410d1529d9bfb222e3abcf9909696b032c

| พื้นที่ | ใช้ทำอะไร |
|---|---|
| results/multidevice_batch_preparation_v1 | lock, source snapshot และคิว 27 งาน สร้างแล้ว |
| results/benchmark_multidevice_v1 | กำหนดไว้เก็บ queue_state/logs/archives/cleanup/summary จะสร้างเมื่อเริ่มรัน |
| results/multidevice_batch_work_v1 | กำหนดไว้ทำงานทีละ attempt จะสร้างเมื่อเริ่มรัน |
| results/cache_archives_v2 | แคชเก่าที่บีบอัดและ registry สำหรับกู้คืน สร้างแล้ว |
| results/multidevice_batch_checks_v1 | tests, integrity, capacity, สำเนา archive Pilot และรายงานครั้งนี้ |

ใช้ 5 train / 1 model validation / 2 threshold / 1 test และ row manifests เดิมครบ 27 งาน ไม่สุ่มใหม่ RF binary/RF11 ใช้แถวเดียวกัน shared AE/scaler; candidates 8 RF + 2 AE; freeze ก่อน primary และ C1 ก่อน secondary คง C1–C4, E1–E5, budgets 0.1/0.5/1% และ held blocks/gap เดิม

## การรันต่อและรักษาผล

มี lease สำหรับคิวและ worker; ป้องกัน process ซ้อนและรับช่วง stale lease เมื่อ process เดิมตายเท่านั้น แต่ละงานใช้ subprocess แยก ตรวจ completion และ archive ก่อนข้าม ไม่ฝึกงานสำเร็จซ้ำ หากหยุดหลัง completion สามารถแพ็กต่อได้; หากหยุดหลังแพ็กสามารถตรวจแล้วล้างพื้นที่ต่อได้; หากยังไม่ครบ completion เก็บ attempt เดิมแล้วเริ่มใหม่ สูงสุด 3 attempts ต่อ job ไม่มี epoch checkpoint

แพ็กทุก durable output รวม selected/candidate models, probabilities, scores, metrics, row identities, config และ snapshot ยกเว้น cache ตรวจ SHA256 ทั้ง archive และทุก member ก่อนล้าง expanded attempt เฉพาะใต้ work root ที่กำหนด ตรวจ root/ancestors/entries ว่าไม่มี junction หรือ symlink archive เสียหรือ identity/scope ไม่ตรงต้องหยุด ไม่ฝึกทับเพื่อกลบปัญหา

summarize อ่านเฉพาะ archive ที่ตรวจผ่าน ส่งออก aggregate.csv, fold_means.csv, seed_means.csv, seed_variation.csv, device_records.json และ raw detection/type records ระบุ partial หากยังไม่ครบ 27 งาน รวม counts ก่อนเฉลี่ยใน development ให้ device/seed/fold น้ำหนักเท่ากันในแต่ละระดับ รายงาน std/min/max ข้าม folds และ seeds

## ขอบเขต development และ outer test

run/resume --execute อย่างเดียวรัน development-only ไม่เปิด test การเพิ่ม --with-outer-test เปิด test หลังตรวจ development และ seal โมเดล/scaler/schema/row IDs/thresholds/config แล้วเท่านั้น ตรวจ freeze ก่อนและหลังอ่าน test ไม่มี refit หรือ recalibration จาก test แยก access log และ verification ของ outer test จาก development ชัดเจน ขอบเขตเลือกครั้งเดียวต่อ output queue; resume เปลี่ยน scope ไม่ได้

Outer test ใช้ทุก valid row ไม่ dedup รายงาน 120 detection points/job + 12 gated type matrices, argmax และ overlap float64/float32 เทียบ train ทั้งสาม use คลาสไม่มี support ระบุ N/A พร้อม fixed-11 และ supported-class Macro-F1 เส้นทางนี้ทดสอบด้วย fixture จำลองแล้ว ไม่ได้ประเมิน test จริงครั้งนี้

## พื้นที่

แคชเก่า 40 ไฟล์รวม 16,714,005,760 bytes เก็บเป็น 7 content-addressed gzip objects รวม 731,438,437 bytes แคชที่ซ้ำทุกไบต์แชร์ object เดียว ตรวจ roundtrip ทุก object ใหม่อีกครั้งผ่าน เก็บ original path/SHA/bytes ใน registry ไม่แตะ dataset/test cache/โมเดล/คะแนน/metrics เดิม

พื้นที่ว่างก่อนจัดเก็บประมาณ 1.31 GB; หลังจัดเก็บประมาณ 17.24 GB ค่าเปลี่ยนตามการใช้เครื่อง สำเนาแพ็ก Pilot ขนาด 45,738,926 bytes โดยคง original Pilot และ cache ไว้ โปรแกรมเผื่อ archive 192 MiB/job สำหรับ 27 งาน (~5.44 GB), scratch สูงสุดรวม outer test ~5.69 GB และ reserve 2 GiB รวมต้องมีพื้นที่ว่าง ~13.27 GB สถานะ ready ณ เวลาตรวจ ใช้ scratch margin 1.75 และ archive estimate มากกว่า 2 เท่าของ Pilot ที่วัดได้ ขนาดจริงยังไม่รับประกัน ตรวจซ้ำก่อนทุกงานและหยุดก่อน fit ถ้าไม่พอ

## การตรวจรับ

- tests ใหม่ 20 รายการผ่าน (`tests_final.log`) และ regression เดิม 37 รายการผ่าน (`regression.log`)
- Synthetic fold_02/seed_43 development, fold_01/seed_42 outer ผ่าน โดยฝึกเฉพาะ synthetic_data ตรวจ development 1,560 จุด และ outer 120 จุด + 12 type matrices พร้อมแพ็ก/restore/partial summary
- ครอบคลุม resume, interruption ระหว่าง pack/cleanup, incomplete retry, corrupt archive, live/stale lease, active worker, insufficient disk, scope mismatch, checksum/config drift และ freeze/role guards
- ตรวจ dataset ต้นฉบับ 25 ไฟล์ + extracted CSV 89 ไฟล์ด้วย SHA256 ตรงเดิม ไม่ parse features เพื่อเลือก/ฝึกในขั้นนี้
- ตรวจ prior locks และ selected model seals เดิม, completion ของ binary 27 งาน และ latest Pilot core/report ผ่าน
- ดู integrity.json (หลังเก็บแคช 29 รายการแรก) และ cache_integrity_final.json (ครบ 40 รายการสุดท้าย)

## คำสั่ง

ใช้ environment เดิมและเริ่มที่โฟลเดอร์โครงการ:

```powershell
Set-Location 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
$mlPython = 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe'
& $mlPython run_multidevice_batch.py verify
& $mlPython run_multidevice_batch.py status
& $mlPython run_multidevice_batch.py storage-plan --with-outer-test
```

คำสั่งข้างบนตรวจได้โดยไม่เริ่มฝึก prepare ถูกใช้สร้างรุ่นนี้แล้ว ไม่ต้องเรียกซ้ำกับชื่อเดิม

**คำสั่งสำหรับอนาคตเมื่อสั่งเริ่มทดลองเต็ม — ยังไม่ได้รันในครั้งนี้:**

```powershell
& $mlPython run_multidevice_batch.py run --execute --with-outer-test
# หากหยุด ให้ใช้ scope เดิม
& $mlPython run_multidevice_batch.py resume --execute --with-outer-test
& $mlPython run_multidevice_batch.py summarize
```

หากตั้งใจรันเฉพาะ development ให้ละ --with-outer-test ตั้งแต่ครั้งแรก; หากภายหลังจะเปลี่ยน scope ต้องสร้าง config/preparation/output รุ่นใหม่ ไม่สามารถต่อ outer test ลง queue development เดิมได้ `--limit-jobs 1` จำกัดจำนวนงานใหม่ต่อการเรียกและคงผลไว้สำหรับ resume

กู้ durable archive ไปโฟลเดอร์ใหม่ด้วย `run_multidevice_batch.py restore --archive <archive.tar.gz> --restore-to <new_folder>` โปรแกรมตรวจทุก checksum และ completion ก่อนยืนยันผล cache ไม่รวมใน archive การกู้แคชเก่าเฉพาะไฟล์ดู results/cache_archives_v2/README_TH.md

## ข้อจำกัดที่ยังคงอยู่

Pilot เดิมผ่าน engineering gate บน threshold devices สองตัว แต่ Philips model-validation ยังมี FPR binary 3.94% / RF11 1.10% ไม่รับประกันอุปกรณ์ใหม่ทุกตัว ยังไม่ยืนยัน HH_jit generator ตรงรุ่น/recording independence และเคยเห็นผล binary test เดิมแล้ว จึงใช้คำว่า exploratory และไม่อ้าง deployment readiness คง primary C4/E1/1% ล่วงหน้า ไม่เลือกนโยบายจากผล test
