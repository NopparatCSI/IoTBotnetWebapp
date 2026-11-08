# รายงานตรวจและจัดโครงสร้างโครงการ

วันที่26ตุลาคม2026 · จัดเอกสารและทางเข้าตามหมวด โดยรักษาเส้นทางทดลองเดิม

## 1. ผลตรวจเดิม

มี49ไฟล์และ45โฟลเดอร์ที่ระดับบนสุด เอกสารแผน/protocol/สถานะ/คู่มือวางรวมกัน โค้ด20กลุ่มและtests21ชุดเป็นpackagesแยกรุ่นที่root ผล64โฟลเดอร์อยู่ในresultsแต่ยังไม่มีดัชนีตามหน้าที่

โครงสร้างเดิมใช้งานได้ในฐานะงานวิจัยที่พัฒนาทีละรุ่น แต่ทีมใหม่หาทางเริ่มอ่านและแยกactive referenceจากผลลบได้ยาก จึงจัดเอกสารและเพิ่มดัชนีครอบคลุมของเดิมทุกหมวด

## 2. สิ่งที่จัดให้จริง

- ย้ายคู่มือทีมและอภิธานศัพท์เข้าหมวดdocs/getting_started
- ย้ายประวัติการพัฒนาเข้าdocs/history
- เก็บไฟล์ชื่อเดิม3ไฟล์ที่rootเป็นทางเข้าลิงก์เก่า ชี้ไปฉบับจริง ไม่มีสองฉบับที่ต้องแก้พร้อมกัน
- สร้างสารบัญเอกสาร7หมวด: getting_started/plans/protocols/status/history/data/organization
- เพิ่มexperiments/README.mdเป็นดัชนีโค้ด20กลุ่มและentry points7ไฟล์
- เพิ่มtests/README.mdเป็นดัชนี21ชุดทดสอบ และresults/INDEX_TH.mdเป็นดัชนี64โฟลเดอร์ผล
- อัปเดตREADMEและคู่มือทีมให้ชี้ไปโครงสร้างใหม่ พร้อมบัญชีระดับบนสุดเดิมครบ94รายการ

## 3. โครงสร้างจริงหลังจัด

```text
ML1byPlanE/
├── README.md                      เริ่มจากที่นี่
├── docs/
│   ├── README.md                  สารบัญเอกสาร
│   ├── getting_started/           คู่มือทีมและคำศัพท์ฉบับจริง
│   ├── plans/README.md            ดัชนีแผนต้นฉบับ
│   ├── protocols/README.md        ดัชนีprotocols
│   ├── status/README.md           ดัชนีสถานะและreference
│   ├── history/                   ประวัติฉบับจริงและดัชนีรายงานเก่า
│   ├── data/README.md             dataset/schema/manifests
│   └── organization/              แผนจัดระเบียบ บัญชีไฟล์ และผลตรวจ
├── experiments/README.md          ดัชนีโค้ดเดิมตามหน้าที่
├── configs/                       ค่าตั้งเดิม
├── src/                           โค้ดพื้นฐานเดิม
├── tests/README.md                ดัชนีชุดทดสอบ
├── results/INDEX_TH.md            ดัชนีผลตามหมวด
├── DatasetsIoTBotnet/             ข้อมูลต้นฉบับ ตำแหน่งเดิม
├── rf_*/multidevice_*/...         packagesเดิมที่ผูกimportsและlocks
├── tests_*/                       testsเดิมที่ผูกหลักฐาน
├── *_PROTOCOL_TH.md และแผนเดิม   ต้นฉบับที่ยังคงเส้นทาง
└── TEAM_GUIDE/GLOSSARY/HISTORY    ไฟล์.mdทางเข้าเดิม3ไฟล์
```

เส้นทางที่เขียนrf_*/...ในภาพคือกลุ่มหลายโฟลเดอร์ ไม่ใช่ชื่อโฟลเดอร์ใหม่ ส่วนexperimentsมีดัชนี โค้ดไม่ได้ถูกย้ายเข้าไป รอบนี้ไม่ได้ทำให้rootเหลือเพียงไม่กี่รายการ เพราะยังรักษาcompatibilityของงานวิจัยเก่า

## 4. ทำไมไม่ย้ายแผน โค้ด และผลทั้งหมด

ROOTบางส่วนคำนวณจากตำแหน่งไฟล์ Python, importsอ้างชื่อpackagesเดิม, manifestเก็บpathและchecksumของsource/plan/models การลากย้ายทั้งโฟลเดอร์อาจทำให้โปรแกรมหรือการตรวจผลเก่าเสียแม้เนื้อหาไฟล์เหมือนเดิม

จึงคงdataset,source code,tests,configs,protocols,model pathsและผลเดิมไว้ ดัชนีแต่ละหมวดชี้ไปต้นฉบับโดยตรง ไม่คัดลอกโค้ดหรือโมเดลเป็นอีกชุด งานย้ายpackagesทั้งหมดควรเป็นmigrationแยกที่มีกรอบทดสอบและprotocolใหม่ ไม่แก้ย้อนรุ่นเก่าเพื่อให้ดูเรียบร้อย

## 5. หลักฐานและการตรวจรับ

- ย้ายเฉพาะ3ไฟล์ที่ไม่อยู่ในexperiment bindings ตรวจabsolute source/destinationให้อยู่ในworkspaceก่อนย้าย
- เก็บsnapshot4ไฟล์ก่อนแก้: READMEและเอกสาร3ฉบับ ในbefore_organization
- เปรียบเทียบ286ไฟล์ที่ต้องคงเดิม รวมsource/tests/config/rootหลักฐาน/manifestsและmodel/referenceปัจจุบัน ผลตรงก่อนจัด
- ตรวจ218bindingsของรุ่น14 และlocksรุ่น13/parents ผ่านหลังจัด
- checksumข้อมูลที่ผู้ใช้ให้25ไฟล์และCSVที่คลาย89ไฟล์ตรงเดิม
- ตรวจลิงก์ทั้งในเอกสารที่ย้ายและดัชนีใหม่ รวมทางเข้าเดิมและรูปแบบตาราง ก่อนส่งมอบ

พบมาก่อนเริ่มจัดว่าmanifestความพร้อมbatchเก่าบันทึกhashของREADME/BUILD_STATUS/CHECKLISTฉบับในอดีตไว้ ซึ่งต่างจากไฟล์สถานะที่ถูกอัปเดตก่อนงานนี้3รายการ บันทึกค่าก่อนจัดไว้ในPLAN.json ไม่แก้manifestเก่าย้อนหลัง และไม่ได้อ้างว่าความต่างนี้เพิ่งเกิดจากการย้ายเอกสาร

## 6. วิธีใช้และดูแลต่อ

ให้ทีมเริ่มdocs/README แล้วเลือกหมวด แก้คู่มือที่ตำแหน่งcanonicalในdocsเท่านั้น ไม่เพิ่มเนื้อหาในไฟล์ทางเข้าเดิม เมื่อต้องเพิ่มprotocolหรือทดลองใหม่ให้กำหนดตำแหน่งก่อนตรึงงาน แล้วเพิ่มลิงก์ในหมวดที่เกี่ยวข้อง

เมื่อมีผลใหม่ อัปเดตดัชนีและสถานะโดยระบุรุ่นและขอบเขต อย่าแก้ไฟล์ผลเก่าที่ถูกseal อย่ารวมสำเนาข้อมูลเป็นข้อมูลฝึกใหม่ และอย่าลบผลลบหรือsnapshotsเพื่อให้รายการสั้นลง

บัญชีตำแหน่ง: [FILE_MAP.csv](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/FILE_MAP.csv) · [FILE_MAP.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/FILE_MAP.json)

หลักฐานก่อนจัด: [PLAN.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/PLAN.json) · [snapshotsก่อนจัด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/before_organization)

ผลตรวจส่งมอบ: [VERIFICATION.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/VERIFICATION.json)

ทางเข้า: [เอกสาร](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/README.md) · [โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/experiments/README.md) · [tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/README.md) · [results](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/INDEX_TH.md)
