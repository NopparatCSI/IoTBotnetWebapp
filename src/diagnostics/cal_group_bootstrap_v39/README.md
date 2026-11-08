# CAL global-input-group bootstrap แผนรุ่น39

โปรแกรมสำหรับ source CAL รุ่น36/37 โดยคงโมเดล/selector/dataset/referenceเดิม แยกการตรวจรับ implementation ออกจากการสุ่มจริง ไม่มีงานใดทำงานอัตโนมัติเมื่อ import

ใช้ [protocolที่ตรึง](../../../docs/protocols/CAL_GROUP_BOOTSTRAP_V39_PROTOCOL_TH.md) และ [แผนขั้นเตรียม](../../../results/cal_group_bootstrap_v39/preparation/protocol_plan.json) ไม่แก้ไฟล์เหล่านี้หรือผลรุ่นเก่า

## คำสั่งตรวจรับก่อนสุ่มจริง

รันจาก rootของ ML1byPlanE โดยใช้ Python environment `nongpla` และ `project.py` ตามโครงสร้างโครงการ รันทีละคำสั่ง:

```powershell
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py -m unittest tests.experiments.cal_group_bootstrap_v39.test_methods tests.experiments.cal_group_bootstrap_v39.test_pipeline -v
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py -m src.diagnostics.cal_group_bootstrap_v39.run check
& 'C:\Users\noppa\miniconda3\envs\nongpla\python.exe' -B -X utf8 project.py -m src.diagnostics.cal_group_bootstrap_v39.run verify
```

`check` ตรวจ24CALbundles/metadata/role/sourceallowlist, baselineallones120blockorderstats/6officialcuts/bindingsทุกบิต, independentdescendingrank, ASTและsyntheticunit/integrationtests พร้อมSHAparentก่อน–หลัง แล้วสร้าง `results/cal_group_bootstrap_v39/implementation_001/` แบบไม่เขียนทับ `verify` อ่านอย่างเดียวเพื่อตรวจeditionที่ตรึง

การทดสอบRNGและpipelineใช้universeจำลองขนาด7–11กลุ่มและจำนวนรอบเล็กในtemporaryworkspaceเท่านั้น ไม่สุ่มCALจริง ไม่สร้าง `run_001` จริง ขั้นbaselineใช้น้ำหนักหนึ่งต่อกลุ่ม ไม่มีbootstrap

## คำสั่งขั้นสุ่มจริงในอนาคต — ไม่รวมในการตรวจรับ

หลังผ่านcheck/verify จึงใช้คำสั่งตามลำดับต่อไปนี้เมื่องานเข้าสู่ขั้นรันจริง:

```powershell
python project.py -m src.diagnostics.cal_group_bootstrap_v39.run generate-draws
python project.py -m src.diagnostics.cal_group_bootstrap_v39.run analyze
python project.py -m src.diagnostics.cal_group_bootstrap_v39.run audit
```

`generate-draws` สร้าง5,000attempts/fold สามfold รวม15,000pairedattempts จัดchunks100 ตรึงครบทุกfoldและSHAก่อนderivedcut ถ้าหยุดกลางทางใช้คำสั่งเดิมเพิ่ม `--resume` ได้เฉพาะdrawsที่ยังไม่seal ตรวจseed/shape/IDs/sumsก่อนreuseโดยไม่เขียนทับchunkเดิม runtime/source/inputต้องตรงeditionเดิม

`analyze` ตรวจmanifestและdrawsทุกfoldก่อนคำนวณ คงinvalidattemptsและsupportขั้นต่ำ1,000ครบ20blocks รายงานconditionalintervals/pairedchanges/bindings/ties/concentration/twohalves พร้อมrawJSONLและCSV แยกfold

`audit` ตรวจSHA/RNGทุกdrawและdescendingweightedrankทุกblock/งบFP/pairedvalidity/quantiles/bindingdenominators/parentintegrityก่อนสร้างcompletion ไม่มีmodelpromotionหรือselectedcut

ไฟล์ที่เขียนค้าง/เสียหายจะถูกเก็บไว้และปฏิเสธการเขียนทับ ไม่มีการซ่อมหรือสุ่มทดแทนอัตโนมัติ การresumeรองรับเฉพาะdrawgenerationที่ยังไม่seal; analysisที่เขียนค้างต้องเก็บไว้และออกแบบrevisionแยก ไม่แก้ผลค้างเพื่ออ้างว่าเป็นการรันเดิมสำเร็จ

## ขอบเขตและข้อจำกัด

`inputs.py` อนุญาตเฉพาะ24cachedCALscoresและCALcohortmetadata/globalrolesที่ผูกSHA ไม่มีimportsของparentEVALloader/modeltraining ข้อมูลEVALในparentpreservationrecordsถูกhashเพื่อintegrityเท่านั้น ไม่เปิดscore/features/labelsเพื่อbootstrap

source/blockstressรุ่น38เป็นบริบทเดิม sourceที่กันจากCALยังอยู่ในFIT ไม่ใช่unseen-model-devicevalidation ผลbootstrapconditionalCALไม่รับรองdevice-shift/FPRบนเครื่องใหม่ ไม่ใช้ช่วงหรือmedianเป็นpolicy และไม่ผ่อนprimary/anchor/practicalguards

โมดูลหลัก: `methods.py` คณิตศาสตร์, `inputs.py` allowlist, `preflight.py` ตรวจรับ/lock, `pipeline.py` futurestages, `audit.py` ตรวจอิสระ, `storage.py` finiteJSON/exclusivefiles, `run.py` ทางเข้า
