# Paired RF11 บน V23 global group holdout — Pilot รุ่น24

ฝึก2โมเดลใหม่บนfit_07ด้วยFIT pools/budgetsรุ่น23เท่านั้น เปลี่ยนเฉพาะsamplingTCP/UDP/mirai_scan ไม่มีการเปลี่ยนCSV/AE/referenceหรือเปิดoutervalidation/test

```powershell
python project.py -m unittest tests.experiments.rf_group_holdout_v24.test_pilot -v
python project.py -m src.experiments.rf_group_holdout_v24.run prepare
python project.py -m src.experiments.rf_group_holdout_v24.run run
python project.py -m src.experiments.rf_group_holdout_v24.audit
```

ผลรุ่นนี้ตรึงแล้ว prepare/runจะปฏิเสธการเขียนทับ ใช้ผลfinal_verify.pyแบบread-onlyตรวจdeliveryที่ปิดแล้ว การรันauditเป็นการตรวจสร้างintegrityและscore-auditunits ไม่ใช่trainใหม่

common.pyตรึงsources/parents/cache/runtime/params/protocol; sampling.pyรับFIT groupidsของsourcefileเดียวและงบ; data.pyอ่านcacheแบบread-only; run.pyตรึง2samples+4cohortsก่อนfitและ8scoresก่อนcutoffs; worker.pyฝึกRF11ใหม่/scoreหรือreproduce; metrics.pyรายงานrows/patternsและsharedglobalgroupbootstrap; audit.pyreconstructsamples/metadata/trees/fullscores/cuts/metrics/bootstrap ไม่มีauto-updateรุ่นอ้างอิง

งบ257,797ต่อarm benign7,797 attack10kต่อpresentfile Seedสุ่ม[44,file_id,24,0],coverage[44,file_id,24,1],RF44 Roles/groupsใช้V23ตรึงเดิม 115input/MI_dir/Hmask30/active85/HH_jitเปิด balanced_subsample ไม่มีsampleweightsเพิ่ม

Model artifactsเป็นsklearnPipeline(mask,rf) mask class canonical src.experiments.rf_group_mask_v10.pipeline.MaskMIH เก็บในresults/rf_group_holdout_v24/models/{uniform10k,coverage10k}/model.joblib พร้อมSHAและreference ไม่ใช่deploymentartifacts

[ผลอ่านง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/EXPERIMENT_REPORT_TH.md) · [protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_GROUP_HOLDOUT_V24_PROTOCOL_TH.md)
