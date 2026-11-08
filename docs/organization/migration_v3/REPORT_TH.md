# จัดโครงสร้างไฟล์อื่นตามหน้าที่ — รอบที่3

วันที่26ตุลาคม2026 · ย้ายไฟล์จริง ไม่ใช่เพียงดัชนี

## ผลที่ทำ

- รวมโค้ด20กลุ่มไว้src/core,pipelines,experiments,diagnostics
- รวมชุดทดสอบเดิม21กลุ่มและtoolingอีก1กลุ่มไว้tests/core,experiments,tooling
- ย้ายentry scripts7ไฟล์ไปscripts/trainingและscripts/validation
- ย้ายexperiment_planไปconfigs/base,inventory/split CSVไปdata/metadata และCURRENT_RESEARCH_REFERENCEไปmodels/research_reference รวม4ไฟล์
- แยกconfigsเดิมอีก5ไฟล์เป็นpilots,pipelinesและbenchmarks
- ย้ายดัชนีcodeเดิมจากexperiments/READMEไปdocs/development และนำโฟลเดอร์ว่างเดิมออก
- ย้าย__pycache__ระดับrootไปtools/_runtime/cache_archiveโดยไม่ลบdatasetหรือผล

ระดับrootจาก15ไฟล์/48โฟลเดอร์หลังรอบก่อน เหลือ4ไฟล์/10โฟลเดอร์ มีREADME.md,project.py,requirements.txtและ.gitignoreเท่านั้น

## สิ่งที่คงไว้และเหตุผล

Datasetอยู่ในDatasetsIoTBotnetซึ่งแยกเป็นหมวดอยู่แล้ว และCSVที่คลาย/caches/models/scoresของแต่ละrunยังอยู่resultsตามsource inventoryและmanifestเดิม ไม่ย้ายหรือคัดลอกข้อมูลก้อนใหญ่เพื่อจัดรูปแบบ

models/research_referenceเก็บรายการที่ใช้อ้างอิง ส่วนweightsอยู่results/<run>/modelsข้างscoresและmanifestของรุ่นนั้น เพื่อให้ผลกับโมเดลไม่หลุดคู่และไม่เกิดสำเนาหลายชุด ไม่มีการexportproduction modelใหม่

## รักษาการทำงานของผลเก่าอย่างไร

Runtime mapบันทึก204ไฟล์ source/config/metadata และ42กลุ่มdirectory ตัวเรียกproject.pyรองรับทั้งชื่อเดิมและตำแหน่งใหม่ เปิดสำเนาbyte-exactชั่วคราวตามpathเดิมเพื่อรักษาROOT,importsและชื่อclassในjoblib แล้วเก็บออกเมื่อจบ ไม่ใช้symlink/hardlinkและไม่ต้องใช้สิทธิ์admin

ต้นฉบับของการทดลอง/metadata/config201ไฟล์คงbytesเดิม ส่วนtestsเครื่องมือปัจจุบัน3ไฟล์ไม่ใช่sourceของMLเก่า จึงปรับให้เข้าตำแหน่งใหม่ได้และบันทึกdiff hashesไว้ ไม่แก้sourceของโมเดลเก่าเพียงเพื่อจัดโฟลเดอร์

## ตรวจรับ

- Tooling25testsผ่าน รวมimportจากlegacy view,ROOT,foreign-file protection,cleanupเมื่อผิดพลาด,ไม่ลบuser output,namespace/script/test-directory translationและการกันคำสั่งซ้อน
- คำสั่งชื่อเดิมและตำแหน่งใหม่ผ่าน ทั้งverifyของrunner/batch,helpของscript/moduleและcore data-protocol regression5tests
- ตรวจsource/metadataที่ตรึง,protected286hashesเดิม,V14 bindings218และV13/parents
- โหลดโมเดลอ้างอิงจริงได้ classยังเป็นrf_group_mask_v10.pipeline.MaskMIH มี300trees/115input/11classes ไม่ฝึกหรือทำนายใหม่
- checksumข้อมูล25ต้นทาง/89CSVที่คลายไม่เปลี่ยน
- ตรวจหลังจบคำสั่ง ไม่มีsource/document/runtime metadataค้างที่root

## ความเห็นสำหรับการดูแลระยะยาว

การแยกsrc/scripts/tests/configsเหมาะกับการให้ทีมทำงานต่อ ส่วนresultsควรเก็บเป็นrun artifactsที่รวมmodel/score/config/provenanceของตัวเอง สำหรับcandidateใหม่ให้สร้างversionและoutputใหม่ ไม่แก้frozen sourcesเดิม

หากจะทำpackageติดตั้งได้เต็มรูปแบบหรือย้ายraw datasetทั้งหมดเข้าdata/raw ควรทำเป็นmigrationใหม่พร้อมปรับpath/provenanceและทดสอบแยก รอบนี้ไม่เปลี่ยนความหมายการทดลองหรืออ้างว่าคุณภาพโมเดลเพิ่มจากการจัดไฟล์

[แผนผังและข้อเสนอ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/development/DIRECTORY_STRUCTURE_TH.md) · [Code map](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/development/CODE_MAP_TH.md) · [Test suites](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/development/TEST_SUITES_TH.md)

[File map](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v3/FILE_MAP.json) · [ผลตรวจsource/model/dataset](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v3/LEGACY_CHECKS.json) · [ผลCLI](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v3/CLI_CHECKS.json) · [ตรวจส่งมอบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v3/VERIFICATION.json)
