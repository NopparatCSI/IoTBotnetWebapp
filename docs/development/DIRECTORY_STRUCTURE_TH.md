# โครงสร้างที่จัดตามหน้าที่และข้อเสนอสำหรับทีม

## โครงสร้างที่มีจริง

```text
ML1byPlanE/
├── README.md
├── project.py
├── requirements.txt
├── .gitignore
├── docs/
├── src/
│   ├── core/
│   ├── pipelines/
│   ├── experiments/
│   └── diagnostics/
├── scripts/
│   ├── training/
│   └── validation/
├── tests/
│   ├── core/
│   ├── experiments/
│   └── tooling/
├── configs/
│   ├── base/
│   ├── pilots/
│   ├── pipelines/
│   ├── benchmarks/
│   └── compat/
├── data/metadata/
├── models/research_reference/
├── results/
├── DatasetsIoTBotnet/
└── tools/
```

20กลุ่มโค้ดอยู่ใต้src ชุดทดสอบเดิม21กลุ่มรวมในtests พร้อมtoolingอีก1กลุ่ม สคริปต์7ไฟล์แยกtraining/validation และย้ายmetadata/config/reference4ไฟล์เข้าหมวดจริง ระดับrootเหลือ4ไฟล์และ10โฟลเดอร์

## เหตุผลและความเห็นในการจัด

- ใช้srcแบ่งหน้าที่ แยกcore,pipeline,การฝึกและdiagnostics เพื่อไม่ให้โค้ดหลายรุ่นกระจายที่root
- scriptsมีเฉพาะทางเริ่มรัน ไม่ปะปนกับฟังก์ชันหลักและชุดทดสอบ
- testsใช้หมวดเดียวกันกับโค้ด ทีมเลือกsuiteได้ตรงงาน ไม่ต้องค้นtests_*ที่root
- metadataของdatasetอยู่data/metadata ส่วนexperiment_planอยู่configs/base
- models/research_referenceเก็บตัวชี้ฐานวิจัยจริง ไฟล์น้ำหนักยังอยู่results/<run>/modelsร่วมกับscores/config/manifestของรอบนั้น ไม่คัดลอกโมเดลก้อนใหญ่ให้มีสองฉบับ
- DatasetsIoTBotnetและผลที่ตรึงในresultsเป็นหมวดข้อมูล/ผลอยู่แล้ว จึงคงเส้นทางที่ถูกบันทึกไว้ ไม่ย้ายหรือทำสำเนาหลายGBเพื่อความสวยงาม
- __pycache__เก่าระดับrootย้ายเข้าtools/_runtime/cache_archive ไม่ลบผลหรือข้อมูลดิบ

## ทำไมยังต้องใช้project.py

นี่คือการย้ายphysical layoutพร้อมรักษาโค้ดเก่า ไม่ใช่การrefactorimportsทั้งหมด โค้ดเก่าบางส่วนคำนวณROOTจาก__file__และโมเดลเก่าบันทึกชื่อmoduleไว้ ตัวเรียกจึงเปิดsource/config/documentสำเนาbytesตรงตามpathเดิมเฉพาะระหว่างคำสั่งและเก็บออกเมื่อจบ ปิดการสร้างpycของchildเพื่อไม่ทิ้งcacheในโครงสร้างชั่วคราว

ชื่อscript/moduleเดิมและชื่อที่จัดหมวดใหม่รองรับทั้งคู่ งานใหม่ควรใช้เส้นทางใหม่ผ่านproject.pyและกำหนดproject rootอย่างชัดเจน เช่นML1_PROJECT_ROOT ไม่อาศัยจำนวนparentsตายตัว การย้ายimportsเป็นpackageติดตั้งได้เต็มรูปแบบควรทำเป็นเวอร์ชันใหม่แยกจากผลที่ตรึงแล้ว

## แนวทางเพิ่มงานในอนาคต

1. Candidateฝึกใหม่อยู่src/experiments/<version> งานวิเคราะห์อยู่src/diagnostics/<version> พร้อมtests/experiments/<version>
2. ตรึงconfig/protocol/rowsก่อนรัน และเขียนผลรุ่นใหม่ในresults/<run> ไม่แก้sourceของผลเก่าเพื่อทดลองต่อ
3. ส่งออกโมเดลใช้งานจริงไปmodels/releases/<version>เมื่อผ่านเกณฑ์แล้วเท่านั้น ตอนนี้ยังไม่มีproduction modelที่รับรอง
4. หากรับdatasetใหม่อิสระ ค่อยออกแบบdata/raw/<dataset-version>พร้อมinventoryใหม่ ไม่รวมสำเนาชุดเดิมเป็นข้อมูลเพิ่ม
5. ก่อนใช้Gitร่วมทีม ควรกำหนดนโยบายไม่commitdataset,weightsก้อนใหญ่และruntime cache; รอบนี้คง.gitignoreเดิมเพื่อไม่เปลี่ยนหลักฐานเก่าโดยไม่จำเป็น

[บัญชีตำแหน่งไฟล์จริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v3/FILE_MAP.json) · [ผลการตรวจย้าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v3/REPORT_TH.md)
