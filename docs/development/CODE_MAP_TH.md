# โครงสร้างโค้ดและการทดลอง

ไฟล์ย้ายจริงแล้ว ไม่ใช่ดัชนีของpackagesที่ยังอยู่root ใช้project.pyเพื่อให้sourceรุ่นเก่ายังคงROOTและชื่อmoduleเดิมตอนรัน โมเดลที่บันทึกไว้จึงโหลดต่อได้โดยไม่แก้sourceเก่าหรือฝึกใหม่

## โค้ดพื้นฐาน

| โค้ดจริง | ชื่อmoduleเดิมที่ยังรองรับ |
|---|---|
| [src/core](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/core) | src |

## Pipelineและคิวงาน

| โค้ดจริง | ชื่อmoduleเดิมที่ยังรองรับ |
|---|---|
| [src/pipelines/multidevice_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/pipelines/multidevice_v1) | multidevice_v1 |
| [src/pipelines/multidevice_batch_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/pipelines/multidevice_batch_v1) | multidevice_batch_v1 |

## การฝึกและปรับRF

| โค้ดจริง | ชื่อmoduleเดิมที่ยังรองรับ |
|---|---|
| [src/experiments/rf_pattern_v3](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_pattern_v3) | rf_pattern_v3 |
| [src/experiments/rf_inner_device_v4](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_inner_device_v4) | rf_inner_device_v4 |
| [src/experiments/rf_multical_v5](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_multical_v5) | rf_multical_v5 |
| [src/experiments/rf_rotation_v6](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_rotation_v6) | rf_rotation_v6 |
| [src/experiments/rf_leaf_v7](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_leaf_v7) | rf_leaf_v7 |
| [src/experiments/rf_group_mask_v10](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_group_mask_v10) | rf_group_mask_v10 |
| [src/experiments/rf_max_features_v12](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_max_features_v12) | rf_max_features_v12 |
| [src/experiments/rf_masked_weights_v13](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_masked_weights_v13) | rf_masked_weights_v13 |

## การวัดและวินิจฉัย

| โค้ดจริง | ชื่อmoduleเดิมที่ยังรองรับ |
|---|---|
| [src/diagnostics/measurements_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/measurements_v1) | measurements_v1 |
| [src/diagnostics/measurements_4_6_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/measurements_4_6_v1) | measurements_4_6_v1 |
| [src/diagnostics/threshold_transfer_v2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/threshold_transfer_v2) | threshold_transfer_v2 |
| [src/diagnostics/transfer_diagnostics_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/transfer_diagnostics_v1) | transfer_diagnostics_v1 |
| [src/diagnostics/fit_device_comparison_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/fit_device_comparison_v1) | fit_device_comparison_v1 |
| [src/diagnostics/score_shift_v8](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/score_shift_v8) | score_shift_v8 |
| [src/diagnostics/feature_diagnostics_v9](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/feature_diagnostics_v9) | feature_diagnostics_v9 |
| [src/diagnostics/rf11_transfer_v11](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/rf11_transfer_v11) | rf11_transfer_v11 |
| [src/diagnostics/coverage_diagnostics_v14](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/coverage_diagnostics_v14) | coverage_diagnostics_v14 |

## สคริปต์รัน

| สคริปต์จริง | คำสั่งตัวอย่าง |
|---|---|
| [scripts/training/run_experiment.py](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/scripts/training/run_experiment.py) | `python project.py scripts/training/run_experiment.py ...` |
| [scripts/training/run_pilot.py](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/scripts/training/run_pilot.py) | `python project.py scripts/training/run_pilot.py ...` |
| [scripts/training/run_multiclass_pilot.py](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/scripts/training/run_multiclass_pilot.py) | `python project.py scripts/training/run_multiclass_pilot.py ...` |
| [scripts/training/run_multidevice.py](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/scripts/training/run_multidevice.py) | `python project.py scripts/training/run_multidevice.py ...` |
| [scripts/training/run_multidevice_batch.py](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/scripts/training/run_multidevice_batch.py) | `python project.py scripts/training/run_multidevice_batch.py ...` |
| [scripts/validation/run_smoke.py](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/scripts/validation/run_smoke.py) | `python project.py scripts/validation/run_smoke.py ...` |
| [scripts/validation/verify_pilot_artifacts.py](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/scripts/validation/verify_pilot_artifacts.py) | `python project.py scripts/validation/verify_pilot_artifacts.py ...` |

เรียกmoduleตามตำแหน่งใหม่ได้ เช่น `python project.py -m src.diagnostics.coverage_diagnostics_v14.main --help` และยังรับชื่อเดิม `coverage_diagnostics_v14.main` ตัวเรียกแปลงชื่อกลับก่อนโหลด เพื่อรักษาชื่อclassของjoblibและsource bindings

[โครงสร้างและข้อเสนอ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/development/DIRECTORY_STRUCTURE_TH.md) · [วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/getting_started/MAINTENANCE_TH.md)


## การทดลองใหม่หลังจัดโครงสร้าง

[RF11coverageรุ่น15](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_coverage_v15/README.md) ใช้canonical namespaceโดยตรงผ่านproject.py ไม่เพิ่มlegacy aliasใหม่ รายงานและสำเนาซ่อมตัวตรวจอยู่results/rf_coverage_v15


## ข้อ2learning curveรุ่น16

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_learning_curve_v16/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/SUMMARY_SIMPLE_TH.md) ใช้canonical namespaceผ่านproject.py ไม่เพิ่มlegacy alias Workerแยกfit/scoreเพื่อวัดpeak RAM


## ตรวจbenignรุ่น17

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/benign_shift_v17/README.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/SUMMARY_SIMPLE_TH.md) ใช้scoresเดิม ตรวจ20ทิศทาง ไม่fit/inferenceหรือเลือกthresholdใช้งานใหม่ ตัวอย่างCSV48แถวตรวจย้อนถึงบรรทัดต้นฉบับ


## ทดลองbenignweight2รุ่น18

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_benign_weight_v18/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/SUMMARY_SIMPLE_TH.md) ใช้10krows/cohortsเดิม เปลี่ยนเฉพาะbenignsampleweight2 ตรึง10weightvectorsก่อนfitแรกและตรวจpreservationทั้ง2k/10k


## ตรวจคะแนนและจุดตัดรุ่น19

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/score_threshold_v19/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/SUMMARY_SIMPLE_TH.md) ใช้12score bundlesเดิม วิเคราะห์6กรณี ไม่fit/inferenceใหม่ oracleเป็นdiagnosticเท่านั้น


## ตรวจfeaturesและcoverageรุ่น20

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/feature_coverage_v20/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/SUMMARY_SIMPLE_TH.md) ใช้featurecacheเดิม/fit3references ตรวจ85activefeatures ไม่มีfit/inferenceใหม่


## ทดลองปิดHH_jit_L0.01_meanรุ่น21

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_jitter_ablation_v21/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/SUMMARY_SIMPLE_TH.md) ฝึก10โมเดลRF11ใหม่บนrows10kเดิม mask31/effective84 ตรึงcohortsก่อนfit ไม่มีextraweights


## เตรียมcoverage10kรุ่น22

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_coverage10k_v22/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/SUMMARY_SIMPLE_TH.md) คง85features/weightsเดิม เลือกแถวTCP/UDP/mirai_scanแบบminimumreplacement+preserveslots ใช้fit3เท่านั้น packageนี้ไม่มีtrainer runสร้างmetadata/cohortsและreadiness ไม่fit


## Global pattern holdout รุ่น23

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/pattern_holdout_v23/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/SUMMARY_SIMPLE_TH.md) common/partition/main/audit สร้างกลุ่มactual85ทั่วtrain5 ตรึงroles+45assignmentsก่อนsupport ตรวจ270fit-source budgets/20routes ไม่มีtrainerหรือpredict ใช้FITeligiblepositionsเท่านั้นสำหรับsamplerที่จะพัฒนาภายหลัง


## RF11 global holdout pilot รุ่น24

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_group_holdout_v24/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/SUMMARY_SIMPLE_TH.md) samplingรับFIT poolของไฟล์เดียว; runตรึงsamples/cohortsก่อนfit; workerฝึก2RFใหม่/score8bundles; metricsคำนวณrow/pattern/pairedgroupCI; auditreconstructsamplesและรันscoreซ้ำทั้งหมด ไม่มีการเลื่อนcurrentreferenceอัตโนมัติ


## CAL หลายsource รุ่น25

[โค้ดและวิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_multisource_cal_v25/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/SUMMARY_SIMPLE_TH.md) calibration.pyรับเฉพาะCALbenign/heldname/expectedsource set; runตรึง3cohorts/5CALscores/8cutoffsก่อนre-evaluation; auditpredictซ้ำ5CAL+2EVALและตรวจconstraints/metrics/bootstrap ไม่มีtrainerหรือfitcall เก็บmodelcoverageเดิมตามSHA


## วินิจฉัยSamsung FP รุ่น26

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/samsung_fp_v26/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/SUMMARY_SIMPLE_TH.md) mainอ่านscores/featuresที่ตรึงแล้ว เปรียบเทียบ85features/scoreoutputs/normalenvelopes/5nearestreferences ไม่มีfit/predict/thresholdใหม่ Export397แถวพร้อมค่าCSVต้นฉบับ ใช้ [auditor precision-corrected](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/audit_verified.py) แยกจากfrozenoriginalaudit ตาม [บันทึก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/audit_precision_correction.json)


## Class-confidence score experiment รุ่น27

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_class_confidence_v27/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/SUMMARY_SIMPLE_TH.md) scoringคำนวณ4scoresจากcachedS/A/margin; runตรึง7derivedbundlesแล้ว8CALcutsก่อนEVALmetrics; auditตรวจสูตรอิสระ/roles/sourceconstraints/metrics/transitions/bootstrap ไม่มีfit/predictและไม่เปลี่ยนmodel Pipeline


## Margin lost attacks diagnostic รุ่น28

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/margin_lost_attacks_v28/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/SUMMARY_SIMPLE_TH.md) ตรวจ6lost+6controls, full11 probabilitiesจากmodelเดิม, refsselected/fullFIT/CALในactive85percentileพิกัดจากFIT, ตรวจ60nearestด้วยfloat64bruteforce/ค่าเฉลี่ย300trees/CSVstrings ไม่fitและไม่ตั้งcutใหม่


## Signed margin score trial รุ่น29

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_signed_margin_v29/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/SUMMARY_SIMPLE_TH.md) derive7cachedbundles signed=A−(1−S),signedCALroutineรับ[-1,1]และคุม20integerconstraints ตรึง4cutsก่อนmetrics2methods×2helddevices ตรวจ7bundles298199rows/independentorderstats/confusion/bootstrap ไม่มีfit/predict


## Binary inner-source experiment รุ่น30

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_binary_inner_v30/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/SUMMARY_SIMPLE_TH.md) data.pyตรึง14inputunits;worker.pyฝึก6pairedmodels/18scoresบนsource2-device;run.pyfreeze10CALblockconstraints/cutก่อนmetricsและconditionalconfirmationเมื่อinnerผ่านเท่านั้น methods.pybinarymapping/absentRF11padding/guardsemantics; audit.pyตรวจfullscore/modelroots/inputhashes/slots/CI


## Binary new false-positive diagnostic รุ่น31

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/binary_new_fp_v31/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/SUMMARY_SIMPLE_TH.md) run.pyreuseV30scores/masks/seedblockcontrols/FITbenignbasis/85featureprofiles/envelopes/5referenceNN/featureusage; audit.pyใช้float64MannWhitney/quantiles/3995assignedpairs/120bruteforce/414CSVstringsตรวจอิสระ ไม่fit/predictหรือตั้งcutใหม่


## Equal row weights experiment รุ่น32

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_equal_weights_v32/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/SUMMARY_SIMPLE_TH.md) data.pyfreeze9inputsและweightSHA;worker.pyส่งrf__sample_weight/class_weightNoneและตรวจ300bootstrapweightedroots;run.pyfreeze6models18scoresก่อน6cuts เปรียบprimary/practical2bootstrap; audit.pyอิสระcanonicalweights/RandomStatebootstrap/confusion/fullscores/CI


## Source diversity readiness รุ่น33

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_source_diversity_v33/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v33/SUMMARY_SIMPLE_TH.md) methods.pyแบ่งงบต่อclass/sourceและselectorFIT-only; prepare.pyตรวจ45CSV/cache/fingerprints/rolesและตรึง6pairedsamples; audit.pyตรวจโควตา/source/rolesอิสระและreplayselection ไม่มีfit/predict รุ่น33เป็นขั้นตรวจความพร้อม ไม่ใช่โมเดลใหม่


## RF11 source diversity รุ่น34

[โค้ด/วิธีรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_source_diversity_v34/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v34/SUMMARY_SIMPLE_TH.md) data.pyfreeze14inputsจากV33/V30;worker.pyฝึกsource4ใหม่3และตรวจpairedbootstrap300/roots;run.pyreuse9scoresเพิ่ม21scoresก่อน6CAL4cuts/2comparisons;methods.pyguardprimary/practical; audit.pyfullprediction30/independentcuts-confusion-guards/2bootstrap2000 ไม่มีauto-promote


## Source diversity diagnostic รุ่น35

[โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/source_diversity_v35/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/source_diversity_v35/SUMMARY_SIMPLE_TH.md) methods.pycohort/control/counterfactual;run.py680featureprofiles/FITpercentileNN/58frozenmodelprobabilitypairs/239CSVstrings; audit.pyMannWhitney/2189NNpairs/182bruteforce/300treemeans ไม่fit/cut/newscorebundle


## RF11 benign-only diversity รุ่น36

[โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_benign_diversity_v36/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/SUMMARY_SIMPLE_TH.md) methods.pyhybridslotcomposition+dualguards;data.pyfreeze11inputs;worker.pyfit3Bmodels/15scores;run.pyreuse30A/Cscores/3Bcuts/2comparisons;audit.pyexactattack-benignslots/pairedbootstrap/newfullprediction15+reuse30SHA/independentmetrics-guards-cuts


## RF11 benign FIT coverage รุ่น37

[โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/experiments/rf_benign_coverage_v37/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_coverage_v37/SUMMARY_SIMPLE_TH.md) methods.pyFITgeometry/farthestprefix/3comparisonAND;data.pyfreeze5rankingsก่อนCAL/EVALXแล้ว11inputs;worker.py3models15scores;run.pyreuse45/3cuts/3bootstrap2000;audit.py6498greedysteps/coverage/slots/15fullscores/45SHA/independentcuts-metrics-guards


## CAL transfer diagnostic รุ่น38

[โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_transfer_v38/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/SUMMARY_SIMPLE_TH.md) อ่าน30cachedscores; methods.pyคำนวณorderstat/CALsource-blocksensitivity/fixed-cutdecomposition; run.pyตรึงbindingsและตาราง; audit.pyตรวจซ้ำ120CALblocks/24sourcecases/30heldblocks ไม่มีfit/predictหรือเลือกcutจากEVAL


## CAL group bootstrap รุ่น39

[โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_group_bootstrap_v39/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_group_bootstrap_v39/SUMMARY_SIMPLE_TH.md) แยกcheck/verifyจากgenerate-draws/analyze/audit; sourceCALallowlist24bundles; weightedorderstatistics/pairedglobalgroups/supportvalidity/ties; source/runtime/drawlocksก่อนcut ไม่มีfit/predictหรือheldEVALในทางคำนวณ


## CAL tail influence รุ่น40 ขั้นA

[โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_tail_protocol_v40/README.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md) reuse39draws; frozen-tailprofiles/localcopyfeasibility;600,000marginidentities/589,592cutraisechecks/720rawrowchecks/binding-setvariance ไม่มีRNG/derivedcutหรือcandidateขั้นBimplementation


## โปรแกรมcandidate40ขั้นB — ตรวจรับข้อ1

[โค้ด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_group_stress_v40/README.md) · [ตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_implementation_001/READINESS_REPORT_TH.md) Binaryfeasibility/descendingrank/real-dataexecutiongate;check/verifyไม่หาcutจริง;calibrate/verify-cutsเป็นข้อ2ในอนาคต ไม่มีEVALcommand


## Candidate40ขั้นBข้อ2 CAL-only

[cutmanifest](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/revisions/stage_B_CAL_001/CAL_REPORT_TH.md) โปรแกรมacceptededitionเดิมคำนวณ3cuts/60blocksและตรวจ3,219,820globalstressconstraintsแล้ว ไม่มีEVALcommandหรือmodelprediction

## ประเมิน candidate40 — 29ตุลาคม2026

[โปรแกรม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_candidate_eval_v40/README.md) ใช้cachedEVAL9bundles/15routes คืน12controlsตรงเดิม ตรวจอิสระโดยไม่fit/predict/RNGหรือค้นcut ผลไม่ผ่านทั้งสามคู่

## เตรียมprotocol41 — 29ตุลาคม2026

รุ่น41ข้อ1มีเฉพาะprotocol/แผน/รายการSHA/การเก็บฉบับเอกสารในresults ยังไม่มี src/diagnostics/cal_source_transfer_v41 และยังไม่คำนวณpartitionหรือรันวินิจฉัยใหม่

[ข้อกำหนดการตรวจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md)

## รุ่น41ข้อ2เสร็จ — 29ตุลาคม2026

โปรแกรม41ตรวจรับผล38เดิมและแยกกลุ่มinputบนCALเท่านั้น source/tests/runtime/inputSHAตรึงก่อนรัน ไม่มีEVAL/model/RNG execution Output432partitions/216paired deltas auditผ่าน

[โปรแกรม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_source_transfer_v41/README.md) · [tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_source_transfer_v41/test_methods.py)
