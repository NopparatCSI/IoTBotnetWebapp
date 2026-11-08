# ค่าตั้งและรายการอ้างอิงหลังจัดหมวด

| หมวดจริง | หน้าที่ |
|---|---|
| [configs/base](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/configs/base) | experiment_planเริ่มต้น |
| [configs/pilots](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/configs/pilots) | binary/multiclass Pilot |
| [configs/pipelines](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/configs/pipelines) | multi-device runnerและbatch |
| [configs/benchmarks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/configs/benchmarks) | binary benchmark |
| [configs/compat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/configs/compat) | แผนที่source/configย้ายตำแหน่ง |
| [data/metadata](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/data/metadata) | inventoryและsplit table |
| [models/research_reference](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/models/research_reference) | รายการโมเดลฐานวิจัย ไม่ใช่โมเดลproductionใหม่ |

Configurationเก่าคงbytes และproject.pyเปิดpathเดิมชั่วคราวให้ตรวจlocksได้ ไม่ใช้ไฟล์runtime viewเป็นฉบับแก้ไข การทดลองใหม่ต้องมีconfig/version/manifestใหม่ ไม่ผ่อนเกณฑ์เก่าย้อนหลัง
