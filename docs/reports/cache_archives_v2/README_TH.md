> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cache_archives_v2/README_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# แคชเก่าที่จัดเก็บแบบบีบอัด

จัดพื้นที่ไดรฟ์ D สำหรับโปรแกรมหลาย folds โดยเก็บเฉพาะไฟล์ x.npy ที่สร้างซ้ำได้จาก benchmark_binary_v1 ในบทบาท train / validation_model / validation_threshold ไม่แตะ test cache, dataset, โมเดล, predictions, scores หรือ metrics

registry.json ระบุที่อยู่เดิม SHA256 และที่อยู่ gzip ของแต่ละไฟล์ ไฟล์ที่เหมือนกันทุกไบต์ใช้ compressed object เดียวกัน จึงมีรายการแคชมากกว่าจำนวน objects ตรวจคลาย gzip แล้วตรง SHA256 และจำนวนไบต์ก่อนนำสำเนาแคชเดิมออกทุกไฟล์ ผลสุดท้ายดู ../multidevice_batch_checks_v1/cache_integrity_final.json

การกู้คืนแคชรายไฟล์: เลือกรายการจาก registry.json ตรวจ SHA256 ของ archive และตรวจว่าปลายทางเดิมยังไม่มี จากนั้นใช้ Python gzip.open อ่าน archive และเขียนกลับ original_path โดยเปิดแบบ xb (ห้ามเขียนทับ) เมื่อตรวจ SHA256 ของไฟล์ที่กู้ตรง original_sha256 จึงนำไปใช้งาน ต้องมีพื้นที่ว่างเพียงพอสำหรับขนาด original_bytes และควรหยุดคิวหลาย folds ก่อนกู้แคชขนาดใหญ่

การกู้แคชนี้ไม่จำเป็นสำหรับการโหลดโมเดลเดิมหรืออ่านผลการทดลองเดิม completion manifests เดิมไม่ผูกโฟลเดอร์ cache ไฟล์ gzip/registry เป็นหลักฐานการกู้คืน จึงควรเก็บไว้
