# เรียกโปรแกรมหลังรวมหมวดโค้ดและเอกสาร

## คำสั่งเริ่มต้น

```powershell
Set-Location 'D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE'
conda activate nongpla
python project.py --check-layout
python project.py --check-docs
python project.py scripts/training/run_multidevice.py --help
python project.py -m src.diagnostics.coverage_diagnostics_v14.main --help
```

คำสั่งcheck/helpไม่ฝึกโมเดล รองรับชื่อเดิมด้วย เช่น `python project.py run_multidevice.py verify` การเริ่มtrainingยังต้องมีคำสั่งและflagsที่ตั้งใจตามprotocol

## ทำไมใช้project.py

Sourceเก่าบางรุ่นคำนวณROOTจาก__file__ และโมเดลเก่าบันทึกชื่อmoduleไว้ เราจึงย้ายไฟล์จริงโดยไม่แก้sourceของผลเดิม ตัวเรียกเปิดsource/config/เอกสารสำเนาbytesตรงในตำแหน่งเก่าเฉพาะระหว่างคำสั่ง แปลงชื่อscript/moduleจากตำแหน่งใหม่กลับเป็นชื่อเดิมก่อนโหลด แล้วเก็บสำเนาที่ตนสร้างออกเมื่อจบ

ตัวอย่าง `src.diagnostics.coverage_diagnostics_v14.main` ถูกเรียกด้วยชื่อเดิม `coverage_diagnostics_v14.main` ภายใน เพื่อรักษาrelative importsและชื่อclassในjoblib ไม่ควรเรียกไฟล์canonicalของlegacyด้วยPythonตรง ๆ หรือใช้ปุ่มRun Fileแล้วคาดว่าROOTจะเหมือนเดิม ให้ผ่านproject.py

Childได้รับPYTHONDONTWRITEBYTECODE=1เพื่อไม่ทิ้งpycในruntime view และML1_PROJECT_ROOTชี้rootจริงสำหรับโค้ดใหม่ Journal/leaseอยู่tools/_runtime เมื่อคำสั่งหยุดกลางทาง ครั้งถัดไปกู้เฉพาะสำเนาที่บันทึกว่าเป็นของเครื่องมือ หากพบไฟล์ถูกแก้หรือเป็นของผู้อื่นจะเก็บไว้และหยุด ไม่เขียนทับ/ลบทิ้ง

## ชุดทดสอบ

```powershell
python -m unittest discover -s tests/tooling -v
python project.py -m unittest discover -s tests/core -p test_data_protocol.py -v
python project.py -m unittest discover -s tests/experiments/rf_group_mask_v10 -v
```

Toolingใช้Pythonตรงได้ ส่วนsuiteเก่าให้ผ่านproject.py ตัวเรียกใช้รายชื่อtest modulesที่ลงทะเบียนแทนการเดินทั้งcanonicalและruntime view จึงไม่รันซ้ำและรักษา__file__/ROOT

## เอกสารและmetadataที่แก้ไข

- คู่มือ/คำศัพท์: docs/getting_started ประวัติ: docs/history
- แผน/protocolที่ถูกตรึง: คงต้นฉบับ สร้างversionใหม่เมื่อต้องเปลี่ยนการทดลอง
- Sourceเก่าที่ผูกhash: คงbytes อย่าแก้เพื่อทำcandidateใหม่ ให้แยกรุ่นและลงทะเบียนตำแหน่ง/หลักฐานก่อนfit
- Reading/reports: ฉบับสร้างอัตโนมัติ อย่าแก้แทนต้นฉบับ สร้างใหม่ด้วย `python -m tools.build_document_views`
- Metadata: data/metadata; แผนเริ่มต้น: configs/base; ตัวชี้โมเดล: models/research_reference
- Runtime view: เป็นสำเนาชั่วคราว ไม่ใช่จุดแก้source/config/document

ตรวจsource/locks/model loading/datasetแบบไม่ฝึกหรือทำนายเพิ่มด้วย `python project.py -m tools.check_project_layout` การโหลดโมเดลเพื่อตรวจclassไม่ใช่การประเมินคุณภาพโมเดลใหม่

## เพิ่มงานใหม่

ใส่codeตามหน้าที่ในsrc,testsในtests และผลในresults/<new-run> ใช้project rootที่กำหนดชัดเจนแทนparentsจำนวนตายตัว หากต้องให้legacy sourceใหม่ทำงานในnamespaceเดิม ให้เพิ่มmappingและตรึงsource/hashเป็นรุ่นใหม่ก่อนฝึก ไม่แก้expected hashesเพื่อบังคับให้ผลเก่าผ่าน
