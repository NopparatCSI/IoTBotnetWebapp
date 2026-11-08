# Benign score shift diagnosis — รุ่น17

ตรวจผล2k/5k/10kจากรุ่น16บน20ทิศทาง โดยเจาะแถวปกติที่เปลี่ยน2kTN→10kFP เทียบคะแนน/sourcecutoff/benigncoverage/featuresของfit3 คงอุปกรณ์และrow IDsเดิม ไม่มีmodel fit/inferenceใหม่หรือcutoffใช้งานใหม่

```powershell
python project.py -m unittest tests.experiments.benign_shift_v17.test_methods -v
python project.py -m src.diagnostics.benign_shift_v17.run prepare
python project.py -m src.diagnostics.benign_shift_v17.run run
python project.py -m src.diagnostics.benign_shift_v17.report
python project.py -m src.diagnostics.benign_shift_v17.render
python project.py -m src.diagnostics.benign_shift_v17.audit audit
```

ใช้environment nongplaและเรียกจากrootML1byPlanEผ่านproject.pyเพื่อรักษาlegacy model namespaces/source hashes โปรแกรมไม่เขียนทับผลเดิม ถ้ารันค้างให้เก็บartifactไว้ ไม่ลบเพื่อให้รันผ่าน เมื่อผ่านauditและตรวจภาพจริงแล้วบันทึกvisual_review.jsonจึงรัน `python project.py -m src.diagnostics.benign_shift_v17.audit finalize`

[Protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/BENIGN_SHIFT_V17_PROTOCOL_TH.md) · [ผลรุ่น17](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17)

Exact matchหมายถึงค่าinputตรงหลังprecision/maskที่กำหนด การไม่ตรงไม่ได้แปลว่าจำเป็นต้องเพิ่มข้อมูล Full fit benign poolใช้เพื่อวินิจฉัยเท่านั้น ไม่ได้เปลี่ยนสิทธิ์การเลือกRF/AE fit-stop/gap rows ส่วนfeature contrastsเป็นassociationและcounterfactualcutoffsเป็นบัญชีตัวเลข ไม่ใช่causalityหรือเกณฑ์deploy
