> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/PROVENANCE_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ตรวจที่มาของ HH_jit เพิ่มเติม

วันที่ 24 ตุลาคม 2026 — ยืนยันนิยามและสายอ้างอิงได้ แต่ยังยืนยัน generator รุ่นที่สร้าง CSV ไม่ได้

## สิ่งที่ได้เพิ่มจากการตรวจรอบก่อน

พบไฟล์ N_BaIoT_dataset_description_v1.txt ใน dataset ของผู้ใช้ และดาวน์โหลดเอกสารชื่อเดียวกันจาก UCI โดยตรง ทั้งคู่ตรงกันทุกไบต์ ขนาด 4,626 bytes SHA-256: `801d1fd92831e261f914c2721bf2ff80189599eb0eb7b1d226b1488fca42dee7` ไม่ได้เขียนทับไฟล์ใน dataset

เอกสารต้นฉบับเชื่อมตัวสกัด pcap→CSV ไปยังบทความ Kitsune และอธิบาย HH_jit ว่าเป็น channel jitter ระหว่าง source/destination hosts พร้อม decay factors L5/L3/L1/L0.1/L0.01 จึงยืนยันความหมายและสายอ้างอิงได้จาก primary source โดยไม่พึ่งโครงการทำซ้ำของบุคคลอื่น [เอกสาร UCI ต้นฉบับ](https://archive.ics.uci.edu/ml/machine-learning-databases/00442/N_BaIoT_dataset_description_v1.txt)

บทความ N-BaIoT ระบุการสกัดสถิติหลายช่วงรวม 115 features โดย jitter เป็นช่วงเวลาระหว่างแพ็กเก็ต ส่วนบทความ Kitsune อธิบายกรอบ feature extraction [N-BaIoT ตาราง II และ feature extraction](https://arxiv.org/html/1805.03409v1), [Kitsune](https://arxiv.org/abs/1802.09089)

## ตรวจ repository ย้อนหลังและเก็บ commit แน่นอน

อ่านประวัติ default branch ของ repository ผู้เขียนจาก GitHub API และเก็บโค้ดเป็นข้อความที่อ้าง commit SHA คงที่ ไม่ import/compile/run โค้ดที่ดาวน์โหลด ตรวจสี่รุ่นดังนี้:

| รุ่นที่ตรวจ | Commit | ความกว้าง vector ของ netStat | init ของเส้นทาง update |
| --- | --- | --- | --- |
| 2018_foundation | `1d1a97dac53f` | 100 | ใช้เวลาปัจจุบัน |
| 2019_NDSS | `2759bb753c46` | 100 | ใช้เวลาปัจจุบัน |
| 2020_NDSS_revert | `96e08c1ee66d` | 100 | ใช้เวลาปัจจุบัน |
| current_pinned | `7c8ea51e8926` | 100 | ใช้เวลาปัจจุบัน |

โค้ด foundation ที่ตรวจอยู่ใน commit วันที่ 3 กรกฎาคม 2018 ขณะที่ UCI ระบุวันบริจาค dataset 18 มีนาคม 2018 จึงไม่ควรถือว่าโค้ดสาธารณะรุ่นหลังเป็น generator ที่ใช้ก่อนหน้านั้นโดยอัตโนมัติ การตรวจนี้ครอบคลุมประวัติที่เข้าถึงได้ของ repository นี้ ไม่ใช่หลักฐานว่าไม่เคยมี extractor รุ่นอื่น

โค้ด netStat ที่ตรวจคืนกลุ่ม MI/HH/HH_jit/HpHp รวม 100 ค่า (15+35+15+35) ส่วนกลุ่ม H มีโค้ดปิดไว้ และชื่อสถิติบางส่วนต่างจาก supplied schema 115 คอลัมน์ จึงยังนำมาใช้แปลง pcap แล้วอ้างว่าเทียบเท่า CSV เดิมไม่ได้ [netStat รุ่น 2018 ที่ตรึง commit](https://github.com/ymirsky/Kitsune-py/blob/1d1a97dac53f9f9e5412d4a550cdcf0c118cfd42/AfterImage/netStat.py)

เก็บเนื้อหา URL/commit/SHA-256 ใน [external_source_manifest.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/external_source_manifest.json) และตำแหน่งบรรทัดที่ตรวจใน [static_source_comparison.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/static_source_comparison.json) ไฟล์ snapshot อยู่ใน external_sources/ โดยรักษา license ที่มากับต้นฉบับ

## เหตุใดจึงยังสรุปว่าบั๊กเริ่มต้นเวลาเป็นศูนย์ไม่ได้

ทุก AfterImage รุ่นที่ตรวจมี constructor ที่ยอมให้ init_time เริ่มเป็นศูนย์ และคำนวณความต่างระหว่างเวลาปัจจุบันกับ lastTimestamp แต่เส้นทาง update ที่ใช้งานตามปกติส่งเวลาปัจจุบันเข้า register ตอนสร้าง stream ใหม่ ค่าเริ่มต้นของ constructor จึงไม่ใช่หลักฐานว่าทางเรียกจริงใช้ศูนย์ [AfterImage รุ่น 2018](https://github.com/ymirsky/Kitsune-py/blob/1d1a97dac53f9f9e5412d4a550cdcf0c118cfd42/AfterImage/AfterImage.pyx), [NDSS รุ่นที่เพิ่มในปี 2019](https://github.com/ymirsky/Kitsune-py/blob/2759bb753c46066233f2fcbb2e1c0190175489df/AfterImage_NDSS.py)

ตัวอย่างคณิตศาสตร์โดยสมมติแพ็กเก็ตแรกที่ t=1505913530.6284699: ถ้าเวลาครั้งก่อนเป็นศูนย์จะได้ mean ประมาณ t, weight=1, variance=0; ถ้าเริ่มที่ t ตาม update path ที่ตรวจจะได้ mean=0 ตัวอย่างนี้อธิบายว่าลักษณะตัวเลขแบบใน CSV เกิดได้ภายใต้สมมติฐานหนึ่ง แต่ไม่ได้พิสูจน์ว่าสมมติฐานนั้นเป็นที่มาจริง [ตัวอย่างคณิตศาสตร์ที่ตรวจได้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/initialization_arithmetic_illustration.json)

ค่าดังกล่าวหากตีความเป็น Unix seconds จะตรงกับวันที่ 20 กันยายน 2017 แต่การแปลงหน่วยนี้เป็นเพียงภาพประกอบ ไม่ใช่การกู้คืน timestamp ที่ยืนยันแล้ว และไม่ใช้สร้าง label/แบ่งข้อมูลใหม่

หลักฐานจากการตรวจครั้งก่อนยังคงอยู่: Gafgyt TCP/UDP ส่วนใหญ่มี HH_jit mean ขนาดใหญ่พร้อม weight=1/variance=0 และการ cast float32 ทำรายละเอียดบางค่าหายไป แต่การ scale เพื่อแยกค่ากลับทำคะแนนชื่อแย่ลง จึงไม่ควรตีความรายละเอียดเหล่านี้เป็นสัญญาณการโจมตีที่เชื่อถือได้โดยอัตโนมัติ [ผล development เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/development_precision_threshold_v1/DEVELOPMENT_REPORT_TH.md)

## ข้อสรุปด้าน provenance

| ประเด็น | สถานะ |
| --- | --- |
| คำอธิบาย dataset ในเครื่องตรงกับ UCI | ยืนยันด้วยทั้งไฟล์ SHA-256 |
| HH_jit เป็นสถิติ channel timing/jitter | ยืนยันจาก UCI/บทความ |
| สายอ้างอิงตัวสกัดไปยัง Kitsune/AfterImage | ยืนยันจากเอกสาร dataset และงานผู้เขียน |
| Commit/โปรแกรมที่สร้าง supplied CSV นี้จริง | ยังไม่ยืนยัน |
| ค่าขนาดใหญ่เกิดจาก initialization bug/เวลาเก็บข้อมูล | ยังไม่ยืนยัน |
| Shared recording หรือ label ผิด | หลักฐานนี้ยังพิสูจน์ไม่ได้ |

ไม่พบ pcap/pcapng หรือ extractor source ใน dataset folder ที่ได้รับ จึงยังตรวจย้อนระดับแพ็กเก็ตไม่ได้ หากจะยืนยันต้องมี generator source/version, วิธี reset state/key, หน่วยเวลา และ pcap ตัวอย่างที่จับคู่กับ CSV พร้อม checksum ไม่มีการติดต่อผู้เขียนหรือส่งข้อความออกไปในรอบนี้

เก็บ raw reference ไว้และติดธง provenance_unresolved ในงานถัดไป การขาดหลักฐานนี้ไม่ห้าม exploratory research แต่ยังใช้ยืนยัน recording independence หรือความพร้อม deployment ไม่ได้ ไม่ลบ HH_jit/แถวซ้ำหรือ relabel เพื่อทำคะแนนให้สูงขึ้น

[ผลตรวจแบบเครื่องอ่าน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1/provenance_findings.json) · [แผนหลายอุปกรณ์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/MULTIDEVICE_CALIBRATION_PLAN_TH.md)
