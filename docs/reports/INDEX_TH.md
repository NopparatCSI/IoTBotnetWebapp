> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/INDEX_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ดัชนีผลทดลองแยกหมวด

อัปเดต26ตุลาคม2026 ไม่มีการย้ายหรือแก้ผลเก่า โฟลเดอร์ผลแต่ละรุ่นคงชื่อและตำแหน่งตามmanifestเดิม

เริ่มอ่านSUMMARY_SIMPLE_TH.mdก่อน แล้วดูREPORT/INTERPRETATIONและCSV/JSON ชื่อรุ่นสูงไม่ได้แปลว่าโมเดลดีขึ้นหรือมีการfitใหม่ และผลคนละsplit/cohortไม่เทียบตัวเลขตรง ๆ

## เริ่มจากผลที่เกี่ยวกับรุ่นอ้างอิงล่าสุด

| ผล/หลักฐาน | เริ่มอ่าน |
|---|---|
| [coverage_diagnostics_v14](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/coverage_diagnostics_v14/SUMMARY_SIMPLE_TH.md) |
| [rf11_transfer_v11](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf11_transfer_v11/SUMMARY_SIMPLE_TH.md) |
| [rf_group_mask_v10](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_group_mask_v10/SUMMARY_SIMPLE_TH.md) |
| [rf_masked_weights_v13](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_masked_weights_v13/SUMMARY_SIMPLE_TH.md) |
| [rf_max_features_v12](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_max_features_v12/SUMMARY_SIMPLE_TH.md) |

## Baseline Pilot benchmark และการเตรียมระบบ

| ผล/หลักฐาน | เริ่มอ่าน |
|---|---|
| [benchmark_binary_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1) | [RUN_STATUS_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/benchmark_binary_v1/RUN_STATUS_TH.md) |
| [benchmark_multidevice_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_multidevice_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [benchmark_preparation_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_preparation_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [multidevice_batch_preparation_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_batch_preparation_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [multidevice_batch_work_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_batch_work_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [multidevice_implementation_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_implementation_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_implementation_v1/SUMMARY_SIMPLE_TH.md) |
| [multidevice_preparation_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_preparation_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [pilot_binary_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_binary_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [pilot_multiclass_preparation_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_preparation_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [pilot_multiclass_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multiclass_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/pilot_multiclass_v1/SUMMARY_SIMPLE_TH.md) |
| [pilot_multidevice_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pilot_multidevice_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/pilot_multidevice_v1/SUMMARY_SIMPLE_TH.md) |
| [smoke_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/smoke_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |

## การวัดผลและวิเคราะห์สาเหตุ

| ผล/หลักฐาน | เริ่มอ่าน |
|---|---|
| [development_diagnostics_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_diagnostics_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [development_precision_threshold_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/development_precision_threshold_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/development_precision_threshold_v1/SUMMARY_SIMPLE_TH.md) |
| [hhjit_provenance_multidevice_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/hhjit_provenance_multidevice_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/hhjit_provenance_multidevice_v1/SUMMARY_SIMPLE_TH.md) |
| [model_assessment_20261025_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/model_assessment_20261025_v1) | [REPORT_MANIFEST.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/model_assessment_20261025_v1/REPORT_MANIFEST.json) |
| [multidevice_development_analysis_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_development_analysis_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_development_analysis_v1/SUMMARY_SIMPLE_TH.md) |
| [multidevice_measurements_4_6_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_4_6_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_measurements_4_6_v1/SUMMARY_SIMPLE_TH.md) |
| [multidevice_measurements_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_measurements_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_measurements_v1/SUMMARY_SIMPLE_TH.md) |

## การปรับปรุงและวินิจฉัยย้อนหลัง

| ผล/หลักฐาน | เริ่มอ่าน |
|---|---|
| [feature_diagnostics_v9](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/feature_diagnostics_v9/SUMMARY_SIMPLE_TH.md) |
| [fit_device_comparison_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_device_comparison_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/fit_device_comparison_v1/SUMMARY_SIMPLE_TH.md) |
| [rf_inner_device_v4](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_inner_device_v4/SUMMARY_SIMPLE_TH.md) |
| [rf_leaf_v7](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_leaf_v7/SUMMARY_SIMPLE_TH.md) |
| [rf_multical_v5](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multical_v5) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_multical_v5/SUMMARY_SIMPLE_TH.md) |
| [rf_pattern_v3](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_pattern_v3/SUMMARY_SIMPLE_TH.md) |
| [rf_rotation_v6](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_rotation_v6) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_rotation_v6/SUMMARY_SIMPLE_TH.md) |
| [score_shift_v8](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/score_shift_v8/SUMMARY_SIMPLE_TH.md) |
| [threshold_transfer_diagnostics_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_diagnostics_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/threshold_transfer_diagnostics_v1/SUMMARY_SIMPLE_TH.md) |
| [threshold_transfer_v2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/threshold_transfer_v2/SUMMARY_SIMPLE_TH.md) |

## ข้อมูลต้นทาง provenance การแบ่งข้อมูล และarchive

| ผล/หลักฐาน | เริ่มอ่าน |
|---|---|
| [archived_numeric_cache_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/archived_numeric_cache_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [audit_new_dataset_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/audit_new_dataset_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [audit_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/audit_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [cache_archives_v2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cache_archives_v2) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [duplicate_example_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/duplicate_example_v1) | [EXAMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/duplicate_example_v1/EXAMPLE_TH.md) |
| [duplicate_extent_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/duplicate_extent_v1) | [DUPLICATE_EXTENT_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/duplicate_extent_v1/DUPLICATE_EXTENT_TH.md) |
| [new_dataset_recheck_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/new_dataset_recheck_v1) | [RECHECK_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/new_dataset_recheck_v1/RECHECK_TH.md) |
| [splits_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/splits_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [splits_v2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/splits_v2) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |

## หลักฐานตรวจรับและไฟล์ตรวจโปรแกรม

| ผล/หลักฐาน | เริ่มอ่าน |
|---|---|
| [benchmark_checks_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_checks_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [feature_diagnostics_v9_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [fit_device_comparison_v1_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_device_comparison_v1_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [measurements_1_3_checks_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/measurements_1_3_checks_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [measurements_4_6_checks_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/measurements_4_6_checks_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [multiclass_checks_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multiclass_checks_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [multidevice_batch_checks_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_batch_checks_v1) | [SUMMARY_SIMPLE_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_batch_checks_v1/SUMMARY_SIMPLE_TH.md) |
| [multidevice_pilot_checks_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/multidevice_pilot_checks_v1) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf11_transfer_v11_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_group_mask_v10_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_inner_device_v4_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_leaf_v7_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_masked_weights_v13_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_max_features_v12_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_multical_v5_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multical_v5_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_pattern_v3_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_pattern_v3_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [rf_rotation_v6_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_rotation_v6_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [score_shift_v8_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [test_tmp](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/test_tmp) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [threshold_transfer_diagnostics_v1_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_diagnostics_v1_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |
| [threshold_transfer_v2_checks](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/threshold_transfer_v2_checks) | เปิดโฟลเดอร์เพื่อดูหลักฐานตามรุ่น |

[รายการcontrolจริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/models/research_reference/CURRENT_RESEARCH_REFERENCE.json) · [ประวัติการพัฒนา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/history/MODEL_DEVELOPMENT_HISTORY_TH.md) · [โค้ดตามหมวด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/development/CODE_MAP_TH.md)

การจัดดัชนีไม่เปลี่ยนdataset/cache/model/scoreและไม่ทำให้testที่เคยเห็นกลับเป็นอิสระ
