> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/archived_numeric_cache_v1/README_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# แคชตัวเลขเก่าที่บีบอัดเพื่อคืนพื้นที่

วันที่ 24 ตุลาคม 2026 ระหว่างรัน Pilot หลายอุปกรณ์ พบว่าไดรฟ์ D เหลือพื้นที่ประมาณ 1 GB จึงเก็บ raw64_cache ของ development_precision_threshold_v1 เป็น gzip แบบ lossless

ไฟล์ที่เก็บคือ rf_train.npy, validation_model.npy และ validation_threshold.npy ซึ่ง completion manifest ของงานเดิมระบุเป็น reconstructible/excluded caches อยู่แล้ว ตรวจ SHA-256 ของ bytes ที่คลาย gzip ตรงกับไฟล์แคชเดิมและขนาดตรงครบก่อนนำไฟล์แคชที่คลายอยู่เดิมออก

Dataset ที่ได้รับ, extracted CSV, labels, โมเดล, prediction scores และ metrics เดิมคงเดิม ไฟล์ .json ข้างแต่ละ .gz ระบุ original_path, archive_path, original_sha256, original_bytes และผลตรวจ decompression เพื่อกู้คืนได้

หากต้องรัน helper เก่าที่อ่าน raw64_cache ให้คลาย .gz กลับไปยัง original_path โดยมีพื้นที่เพียงพอ แล้วตรวจ SHA-256 ให้ตรง original_sha256 ก่อนใช้ ไม่จำเป็นต้องกู้คืนแคชเหล่านี้เพื่อใช้โมเดลหรือดูรายงานผลที่บันทึกไว้
