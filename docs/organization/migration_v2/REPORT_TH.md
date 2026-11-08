# ย้ายเอกสารจริงเข้า docs — รอบที่2

วันที่26ตุลาคม2026 · ดำเนินการตามคำชี้แจงของผู้ใช้ว่าต้องการย้ายไฟล์เข้าหมวดจริง ไม่ใช่สร้างดัชนีอย่างเดียว

## สิ่งที่เปลี่ยนจริง

- ย้ายเอกสารจากrootเพิ่ม32ไฟล์เข้าdocs/plans,docs/protocols,docs/statusและdocs/history
- คู่มือทีม คำศัพท์ และประวัติ3ฉบับที่ย้ายมาก่อนอยู่ในdocsตามเดิม และนำไฟล์ทางเข้าเดิม3ไฟล์ที่rootออกแล้ว
- จากMarkdown36ไฟล์ที่root ตอนนี้เหลือเพียงREADME.mdเป็นทางเข้า เอกสารหลักอื่น35ฉบับอยู่ในdocsทั้งหมด
- READMEฉบับยาวก่อนจัดเก็บในsnapshot ส่วนหน้าเริ่มต้นปัจจุบันกระชับและชี้ตรงหมวดใหม่
- ไม่ย้ายdataset,models,scoresหรือsource codeของการทดลองเก่า

## โครงสร้างปัจจุบัน

```text
ML1byPlanE/
├── README.md
├── project.py
├── docs/
│   ├── README.md
│   ├── getting_started/  คู่มือจริง คำศัพท์ และวิธีรัน
│   ├── plans/            แผนจริง
│   ├── protocols/        protocolsจริง
│   ├── status/           statusและchecklistจริง
│   ├── history/          ประวัติและการประเมินย้อนหลังจริง
│   ├── reading/          ฉบับอ่านปรับลิงก์ของแผน/protocols/status
│   ├── reports/          รายงานฉบับอ่านจากหลักฐานเดิม
│   ├── data/             ทางเข้าสคีมาและinventory
│   └── organization/    หลักฐานการจัดและsnapshot
├── tools/                เครื่องมือรองรับการย้าย
├── configs/
├── src/ และpackagesรุ่นต่างๆ
├── tests/ และtests_*
├── results/              ผลและโมเดลต้นฉบับที่ตรึงไว้
└── DatasetsIoTBotnet/     datasetต้นฉบับ
```

## เอกสารจริงกับฉบับอ่าน

เอกสาร32ไฟล์ที่ย้ายคงbytesเดิมทุกไฟล์ เพื่อรักษาchecksumและหลักฐานของการทดลองเดิม จึงสร้างฉบับอ่านในdocs/readingที่แก้เฉพาะลิงก์และเพิ่มคำอธิบายหัวเอกสาร รวมแก้เส้นคั่นตารางเก่าที่มีคอลัมน์เกิน1จุดในฉบับอ่าน โดยไม่แก้ตัวเลขหรือต้นฉบับ ส่วนรายงานที่ถูกตรึงในresultsยังเก็บต้นฉบับ และมีฉบับอ่านในdocs/reportsให้ทีมอ่านจากdocsได้

ไม่รวมREADMEของthird-party archives/source snapshotsเป็นคู่มือของทีม การมีฉบับอ่านไม่ใช่การทดลองใหม่และไม่เปลี่ยนผลโมเดล อย่าแก้ไฟล์สร้างอัตโนมัติแทนต้นฉบับ

## เรียกโปรแกรมหลังย้าย

โค้ดและlocksเดิมผูกชื่อเอกสารที่rootไว้ จึงเพิ่มproject.pyแทนการแก้source codeย้อนหลัง ตัวเรียกสร้างสำเนาbytesตรงของเอกสารตำแหน่งเก่าชั่วคราวระหว่างคำสั่ง และลบสำเนาที่ตนสร้างเมื่อจบ เอกสารหลักยังอยู่ในdocs ไม่ต้องมีsymlinkหรือสิทธิ์admin

```powershell
python project.py --check-docs
python project.py run_multidevice.py --help
python project.py run_multidevice_batch.py --help
python project.py -m coverage_diagnostics_v14.main --help
```

เติมproject.pyหน้าคำสั่งPythonของrunner/moduleเก่า การเริ่มtrainingยังต้องเป็นคำสั่งที่ผู้ใช้ตั้งใจและตรงprotocolเหมือนเดิม รอบจัดนี้ไม่เริ่มfitหรือinference

## การตรวจรับ

- ทดสอบเครื่องมือ8กรณี: เปิด/เก็บสำเนาชั่วคราว,ไม่ทับไฟล์ผู้อื่น,ตรวจhash,เก็บเมื่อคำสั่งผิดพลาด,กู้journalเก่า,ไม่ลบไฟล์ที่ถูกแทน,ไม่ออกนอกworkspaceและกันคำสั่งซ้อน
- ทดสอบฉบับอ่านเพิ่ม5กรณี รวม13testsผ่าน ทั้งลิงก์เดิม ลิงก์ภายนอก reference definitionsและรูปแบบตาราง
- ตรวจเรียกhelpของmulti-device,multi-foldและcoverageผ่าน3entry points
- ตรวจ218bindingsของรุ่น14 และlocksรุ่น13/parentsผ่าน
- เทียบ286ไฟล์source/tests/config/หลักฐาน/model-referenceเดิมผ่านขณะเปิดcompatibility paths
- checksumข้อมูลที่ผู้ใช้ให้25ไฟล์และCSV89ไฟล์ตรงเดิม
- ตรวจเอกสารต้นฉบับ32ไฟล์หลังย้ายbytesตรงเดิม และตรวจrootหลังคำสั่งจบเหลือREADME.mdเท่านั้น
- ตรวจลิงก์ในฉบับอ่านและเอกสารปัจจุบัน พร้อมผูกhashของการส่งมอบใหม่

## หลักฐานก่อนและหลัง

[แผนที่ตำแหน่งเอกสาร](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v2/DOCUMENT_LOCATIONS.json) · [ทะเบียนฉบับอ่าน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v2/READING_VIEWS.json) · [การตรวจโปรแกรมเก่า](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v2/LEGACY_CHECKS.json)

[snapshotก่อนย้าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v2/before) · [ผลตรวจส่งมอบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v2/VERIFICATION.json)

รายงานจัดรอบแรกเก็บไว้เป็นประวัติ แต่โครงสร้างที่ระบุว่าคงเอกสารไว้ที่rootถูกแทนที่ด้วยรอบนี้ ไม่แก้manifestรอบแรกย้อนหลัง

[สารบัญdocs](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/README.md) · [วิธีดูแลและเรียกโปรแกรม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/getting_started/MAINTENANCE_TH.md)
