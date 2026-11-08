# Python แยกสำหรับ ML1byPlanE

Python ของโครงการ: `.venv/python.exe` เป็นConda environmentเต็มชุด แยกinterpreter/stdlib/site-packagesจากnongpla และสร้างแบบofflineด้วยสำเนาไฟล์ แพ็กเกจอื่นจากต้นทางยังมีอยู่ในสำเนานี้ ไม่ใช่minimal environmentที่ตัดให้เหลือเฉพาะML

เรียกจากโฟลเดอร์ ML:

```powershell
.\ml.cmd --check-docs
.\ml.cmd --check-layout
.\ml.cmd scripts/training/run_multidevice.py --help
.\ml-python.cmd -c "import sys; print(sys.executable)"
.\ml-python.cmd -m pip --version
```

ml.cmdส่งต่อไปproject.py ส่วนml-python.cmdเรียกPythonใหม่โดยตรงและเตรียมDLLPATHเฉพาะprocess ไม่ต้องactivate nongpla ไม่เปลี่ยนPATHหรือPythonเริ่มต้นของเครื่อง ใช้python -m pipผ่านตัวเรียกนี้เมื่อต้องจัดการแพ็กเกจ เพื่อผูกกับinterpreterของโครงการอย่างชัดเจน การติดตั้ง/ดาวน์โหลดเพิ่มยังต้องประเมินและแจ้งตามAGENTS.md

ไฟล์ตรึงเวอร์ชัน: configs/requirements-ml-local.lock.txt เป็นdependencyclosureของrequirements MLที่ตรวจแล้ว ไม่ได้แทนfullcloneinventoryซึ่งอยู่ในvalidation/attempt_001/TARGET_RUNTIME.jsonของdeliverable Python environment รุ่นนี้ requirements.txtเดิมไม่เปลี่ยน

ตรวจรับ: Python3.11.15; importและเวอร์ชันcoreMLตรงต้นทาง ผลคำนวณคงที่ตรงกัน; DLLไม่โหลดจากMinicondaเดิม; A14–A19จำลอง200กรณีผ่านในruntimeสำเนาใหม่ ไม่มีการฝึก เปิดโมเดล/dataset/workbookจริง หรือสลับระบบเว็บที่กำลังทำงาน ยังไม่ใช่การรับรองคุณภาพโมเดล/productionหรือทุกแพ็กเกจอื่นที่ติดมากับต้นทาง

.venvและ.env-cacheอยู่ใต้MLrootและถูกignore เก็บlocalcacheไว้เพื่อทำซ้ำoffline ไม่มีsymlink/hardlinkกลับnongplaที่ตรวจพบตามหลักฐาน สำเนายังคงเวอร์ชันเก่าไว้ก่อน อย่าอัปเกรดแพ็กเกจในสภาพแวดล้อมที่ใช้ร่วมกันเพื่อแก้โปรเจกต์นี้

การย้อนกลับ: เลือกPythonเดิมโดยระบุpathได้ ไม่ต้องลบenvironmentใหม่หรือผลทดลองเก่า ห้ามย้าย.venvไปพาธอื่นตรง ๆ เพราะentrypoints/metadataอาจผูกพาธ ควรสร้างใหม่จากหลักฐานที่ตรวจรับ
