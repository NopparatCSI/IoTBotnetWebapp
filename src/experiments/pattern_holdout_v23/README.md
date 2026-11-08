# Global pattern holdout รุ่น23

ออกแบบและสร้างชุดแบ่งภายในoriginaltrain5เท่านั้น ไม่มีtrainerหรือinference

```powershell
python project.py -m unittest tests.experiments.pattern_holdout_v23.test_partition -v
python project.py -m src.experiments.pattern_holdout_v23.main prepare
python project.py -m src.experiments.pattern_holdout_v23.main run
python project.py -m src.experiments.pattern_holdout_v23.audit
```

ผลรุ่นนี้ตรึงแล้ว prepare/runจะปฏิเสธการเขียนทับ ใช้auditตรวจซ้ำได้ แต่หลังfinalizeการตรวจซ้ำที่เขียนintegrityใหม่จะเปลี่ยนmanifest ควรรันfinal_verifyแบบread-onlyแทน

partition.pyเป็นpuregroupalgorithm; common.pyตรึงinputs; main.pyสร้างglobalgroupsและ45assignmentsก่อนsupport/budgets; audit.pyตรวจซ้ำhash,roles,metadata,anchors,blocksและ270budgets ทุกroleglobaldisjointตามactual85features เก็บoutervalidation/testไว้

[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/DESIGN_REPORT_TH.md) · [กติกา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/PATTERN_HOLDOUT_V23_PROTOCOL_TH.md) · [ขั้นต่อไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/NEXT_EXPERIMENT_TH.md)
