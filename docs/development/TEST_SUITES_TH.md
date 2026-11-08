# ชุดทดสอบหลังรวมหมวด

| หมวด | ชุดจริง |
|---|---|
| core_tests | [tests/core](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/core) |
| experiment_tests | [tests/experiments/coverage_diagnostics_v14](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/coverage_diagnostics_v14) |
| experiment_tests | [tests/experiments/feature_diagnostics_v9](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/feature_diagnostics_v9) |
| experiment_tests | [tests/experiments/fit_device_comparison_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/fit_device_comparison_v1) |
| experiment_tests | [tests/experiments/measurements_4_6_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/measurements_4_6_v1) |
| experiment_tests | [tests/experiments/measurements_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/measurements_v1) |
| experiment_tests | [tests/experiments/multidevice_analysis_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/multidevice_analysis_v1) |
| experiment_tests | [tests/experiments/multidevice_batch_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/multidevice_batch_v1) |
| experiment_tests | [tests/experiments/multidevice_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/multidevice_v1) |
| experiment_tests | [tests/experiments/rf11_transfer_v11](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf11_transfer_v11) |
| experiment_tests | [tests/experiments/rf_group_mask_v10](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_group_mask_v10) |
| experiment_tests | [tests/experiments/rf_inner_device_v4](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_inner_device_v4) |
| experiment_tests | [tests/experiments/rf_leaf_v7](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_leaf_v7) |
| experiment_tests | [tests/experiments/rf_masked_weights_v13](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_masked_weights_v13) |
| experiment_tests | [tests/experiments/rf_max_features_v12](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_max_features_v12) |
| experiment_tests | [tests/experiments/rf_multical_v5](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_multical_v5) |
| experiment_tests | [tests/experiments/rf_pattern_v3](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_pattern_v3) |
| experiment_tests | [tests/experiments/rf_rotation_v6](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_rotation_v6) |
| experiment_tests | [tests/experiments/score_shift_v8](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/score_shift_v8) |
| experiment_tests | [tests/experiments/threshold_transfer_v2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/threshold_transfer_v2) |
| experiment_tests | [tests/experiments/transfer_diagnostics_v1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/transfer_diagnostics_v1) |
| maintenance_tests | [tests/tooling](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/tooling) |

## วิธีรัน

```powershell
python -m unittest discover -s tests/tooling -v
python project.py -m unittest discover -s tests/core -p test_data_protocol.py -v
python project.py -m unittest discover -s tests/experiments/rf_group_mask_v10 -v
```

Toolingเป็นเครื่องมือปัจจุบัน ใช้Pythonตรงได้ ส่วนtestsของการทดลองเดิมให้ผ่านproject.py ซึ่งแปลงไปยังรายชื่อtest modulesที่ลงทะเบียน ไม่เดินทั้งcanonicalและruntime viewซ้ำกัน จึงรักษา__file__/ROOTและจำนวนtestsตามsuiteเดิม

การผ่านtestsไม่ใช่ความแม่นยำของโมเดลจริง ไม่เปิดการฝึกdatasetหรือoutertestเพื่อทดสอบการย้ายโครงสร้าง


## ชุดทดสอบรุ่น15

[tests/experiments/rf_coverage_v15](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_coverage_v15/test_sampling.py) ผ่าน8testsสำหรับminimal swaps/coverage/budget/reproducibilityและการปฏิเสธnoveltyที่supportไม่พอ รันด้วยชื่อmoduleชัดเจน:

```powershell
python project.py -m unittest tests.experiments.rf_coverage_v15.test_sampling -v
```

ไม่ใช้discoverกับsuiteใหม่ที่ยังไม่ได้ลงทะเบียนlegacy mapping การตรวจโมเดลจริงอยู่ [integrity.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage_v15/integrity.json) แยกจากunit tests


## ชุดทดสอบรุ่น16

[tests/experiments/rf_learning_curve_v16](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_learning_curve_v16/test_protocol.py) ผ่าน13testsด้านnested samples/seed/invalid budget/quality guards/Windows peak RAM API รันด้วย `python project.py -m unittest tests.experiments.rf_learning_curve_v16.test_protocol -v` การตรวจโมเดลจริงอยู่ [integrity.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/integrity.json)


## ชุดทดสอบbenignรุ่น17

[tests/experiments/benign_shift_v17](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/benign_shift_v17/test_methods.py) ผ่าน11testsเรื่องthreshold ties/partitions/tails/KS/crossover/ranges/ตัวอย่างและsmall-group guard รันด้วย `python project.py -m unittest tests.experiments.benign_shift_v17.test_methods -v` ผลตรวจข้อมูลจริงอยู่ [integrity.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/integrity.json)


## ชุดทดสอบรุ่น18

[tests/experiments/rf_benign_weight_v18](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_benign_weight_v18/test_weights.py) ผ่าน8tests รวมPipelineweight routingจริงบนsyntheticdataและbootstrapclassmass/guard10kpreservation รัน `python project.py -m unittest tests.experiments.rf_benign_weight_v18.test_weights -v` การตรวจโมเดลจริงอยู่ [integrity.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/integrity.json)


## ชุดตรวจคะแนนและจุดตัดรุ่น19

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/score_threshold_v19/test_methods.py) ผ่าน9tests รวมties/nextafter/integerbudget/recallceiling/zero support รัน `python project.py -m unittest tests.experiments.score_threshold_v19.test_methods -v` ตรวจข้อมูลจริงผ่าน990classcounts/225AUC/6KS/996boundary-feasibility ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/integrity.json)


## ชุดตรวจfeatures/coverageรุ่น20

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/feature_coverage_v20/test_methods.py) ผ่าน8tests: percentile ties/tiny ranges/train-only basis/distanceเทียบscipy/rangeกับjointcoverage/groupเล็ก รัน `python project.py -m unittest tests.experiments.feature_coverage_v20.test_methods -v` ตรวจข้อมูลจริง1,615profiles/7,874distances/fit3provenance และ39full115matches ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/integrity.json)


## ชุดทดสอบablationรุ่น21

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_jitter_ablation_v21/test_ablation.py) ผ่าน8tests: exactonefeaturemask/inputnonmutation/schema/realpipeline/rootmass/joblibroundtrip/84projection/coverageandpreservationguards รัน `python project.py -m unittest tests.experiments.rf_jitter_ablation_v21.test_ablation -v` โมเดลจริงตรวจ3,000ต้น/fullscore20ชุด ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/integrity.json)


## ชุดทดสอบเตรียมcoverage10kรุ่น22

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_coverage10k_v22/test_sampling.py) ผ่าน11tests รวมbudget10000/minimalreplacement/slotpreservation/determinism/nonmutation/noheldAPI/noveltygate รัน `python project.py -m unittest tests.experiments.rf_coverage10k_v22.test_sampling -v` ตรวจข้อมูลจริง78targetfile choices/270file groups/20cohortsผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/integrity.json)


## ชุดทดสอบ global group holdout รุ่น23

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/pattern_holdout_v23/test_partition.py) ผ่าน13tests รวมdeterminism,rounding,globalcrossdevice/labelgroup,anchors,disjointroles,nonmutation,FITeligibility,rankblocksและsupportgate รัน `python project.py -m unittest tests.experiments.pattern_holdout_v23.test_partition -v` ตรวจข้อมูลจริง45files/3,435,722rows/988,308groups/270budgets/20routesผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/integrity.json)


## ชุดทดสอบ RF11 paired group holdout รุ่น24

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_group_holdout_v24/test_pilot.py) ผ่าน17testsก่อนprepare รวมminimalreplacement/FIT-onlyAPI/noinputmutation,groupcollapse,sharedbootstrapacrossdevices,zeroCIเมื่อarmsเหมือนกัน,integercalibrationties,min1000และpilotguards รัน `python project.py -m unittest tests.experiments.rf_group_holdout_v24.test_pilot -v` ตรวจข้อมูลจริง56filechoices/600trees/8scorebundles/4thresholdsและmetrics/bootstrapซ้ำผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/integrity.json)


## ชุดทดสอบ multisource CAL รุ่น25

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_multisource_cal_v25/test_calibration.py) ผ่าน12testsก่อนprepare รวมsourceinventory/heldexclusion/benign-only/role/min1000/ties/monotoniccutoffsและpoolingไม่รับประกันทุกblock รัน `python project.py -m unittest tests.experiments.rf_multisource_cal_v25.test_calibration -v` ASTตรวจ5modulesไม่มีfitcall และตรวจจริง3CALcohorts/7scorebundles/8cutoffs/20primaryconstraintsต่อrouteผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/integrity.json)


## ชุดทดสอบ Samsung FP รุ่น26

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/samsung_fp_v26/test_methods.py) ผ่าน12testsก่อนprepare: cutoffequality/attackexclusion/blockmatching/rankties/patterncollapse/ranges/percentilesaturation/normalizeddistance AST5modulesไม่มีfit/predict ตรวจ397exportsและoriginalCSV,profilesด้วยfloat64independentU,nearest3920pairsและbruteforce40จุดผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/integrity.json) วิธีreproduceหลังprecisionfixคือ `python project.py -m results.samsung_fp_v26.audit_verified`


## ชุดทดสอบ class-confidence รุ่น27

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_class_confidence_v27/test_scoring.py) ผ่าน10testsก่อนprepare: สูตร/ขอบเขต/invalidinputs/nonmutation/attackties/rowtransition/CALcuts/heldexclusion AST5modulesไม่มีfit/predict ตรวจ7derivedbundles298199rows/8cuts×20blocks/8metrics/transitions/bootstrap3methods×2000ซ้ำผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/integrity.json)


## ชุดทดสอบ lost attacks รุ่น28

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/margin_lost_attacks_v28/test_methods.py) ผ่าน6testsก่อนprepare: massvsclassargmax,excludeexistingFN/normal,controlsclass/block/fallback/usedrows,invalidprobability,competitionties ตรวจรับ12probabilityrows/300trees/60nearestfloat64bruteforce/CSV6แถว/85hashes/rolesผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/integrity.json)


## ชุดทดสอบ signed margin รุ่น29

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_signed_margin_v29/test_scoring.py) ผ่าน10testsก่อนprepare รองรับnegatives/extremes/inputnonmutation/invalidscores/negativecut/tiedboundarynextafter/heldexclusion/attackrows/wrongrole/min1000/strictestblock AST5modulesไม่มีfit/predict ตรวจ4cutoffs20blocksต่อcutและpairedgroupbootstrap2000ผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/integrity.json)


## ชุดทดสอบ binary inner-device รุ่น30

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_binary_inner_v30/test_methods.py) ผ่าน10testsก่อนprepare:canonicaltargetsnonmutation/invalidlabels/binaryclassorder/noinventedattacktype/RF11missingclasspadding/invalidprobabilities/2sourceCAL/held-role/min1000/ties ตรวจfullscorebundles18/models6/rootmasses/mask/slots/metadata/cuts/confusion/CIผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/integrity.json)


## ชุดทดสอบ binary newFP รุ่น31

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/binary_new_fp_v31/test_methods.py) ผ่าน10testsก่อนprepare ครอบคลุม4normalstates/ACK/threshold>=/alignment/blockseed/insufficientcontrols/rankties/float32medianpromotion/nonfinite/file+rowidentity/rolereferenceguard AST5modulesไม่มีfit/predict ตรวจ413newFP/413matchedTN/1ACK/2550featureeffects/3995assigneddistances/120brutechecksผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/integrity.json)


## ชุดทดสอบ equalweights รุ่น32

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_equal_weights_v32/test_methods.py) ผ่าน10testsก่อนprepare:canonicalglobalmass/binarynotreweight/inputpreservation/sameclassweights/missing-invalidlabels/bootstraprepetition/alignment/bothprimarypracticalrequired ตรวจ6models1800weightedroots/3pairs300seeds-bootstrapSHA/9inputs/18fullscores/6cuts/confusion/2groupbootstrapผ่าน ดู [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/integrity.json)


## Source diversity readiness รุ่น33

[ชุดทดสอบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_source_diversity_v33/test_methods.py) 7กรณี: largestremainder/คลาสขาด/capacity/งบผิด/rarepattern/งบน้อยกว่าunique/seedและไม่คืนแถว รัน `python project.py -m unittest tests.experiments.rf_source_diversity_v33.test_methods -v` แล้วผ่าน และตรวจauditของmetadata/selectedfeatures6ชุดเพิ่มเติม


## RF11 source diversity รุ่น34

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_source_diversity_v34/test_methods.py) 10กรณี: ทั้งคู่เปรียบเทียบต้องผ่าน/FPRลดจริง/device-blockguards/Recall/typeF1/roworder/CALheldและsourcesครบ ผ่านแล้ว และauditทำนายซ้ำ30bundles/300treebootstrapต่อคู่/guardsและcutsอิสระ


## Source diversity diagnostic รุ่น35

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/source_diversity_v35/test_methods.py) 7กรณี: lost/recoveredกับnetFNต่างกัน, >=ties, normalpartition, blockmatchseedและcapacity, sameclass/blockcontrol, score/cutcounterfactual ผ่านแล้ว พร้อมaudit680rankeffects/2189NNpairs/182bruteforce/58probabilitypairs/239CSVstrings


## RF11 benign-only diversity รุ่น36

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_benign_diversity_v36/test_methods.py) 8กรณี: attackslotsคงเดิม/benignslotsมาจากsource4/targetcounts/inputไม่mutate/targetmisalignment/metadataincomplete/contextไม่แทนcontrol/ทั้งสองcomparisonต้องผ่าน ตรวจaudit11inputs/15newfullscores/30reuseSHAเพิ่มเติม


## RF11 benign FIT coverage รุ่น37

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/rf_benign_coverage_v37/test_methods.py) 9กรณี representatives/maskedcolumns/monotonicscale/rarefarpattern/prefix/ties/roworder/invalidquota/ทั้ง3comparisonsต้องผ่าน Audit6498greedysteps/sourceFITgeometry/15newfullscoresและ45reuseSHAเพิ่มเติม


## CAL transfer diagnostic รุ่น38

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_transfer_v38/test_methods.py) 9กรณี ครอบคลุมขอบcut/ties/nextafter/งบFP/การแยกผลfixedcutและการตรวจinputผิด Auditอิสระตรวจ30cachedscores/120CALblockorderstats/24leave-sourcecases/30heldblocks/227cut-shiftrows ไม่มีฝึกหรือเลือกcutใหม่


## CAL group bootstrap รุ่น39

[tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_group_bootstrap_v39/test_methods.py) และ [pipeline](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_group_bootstrap_v39/test_pipeline.py) 42synthetictestsผ่าน พร้อมรุ่น38regression9testsและbaseline120blocks/6cutsทุกบิต Auditจริงทวน15,000draws/600,000blockrecords/weightedbudgets/pairedmasks/quantiles/bindingcredits ไม่มีfit/predict/เลือกcutจากEVAL


## CAL tail influence รุ่น40

[13deterministictests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_tail_protocol_v40/test_methods.py) ครอบคลุมgroupcounts/scoreconsistency/copyfeasibility/budget/support/weightedtails/marginidentity/variancepartition/ties/null พร้อมตรวจ354inputSHA ไม่รันcandidateหรือEVAL


## Candidate40ขั้นBimplementation

[methods tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_group_stress_v40/test_methods.py) และ [pipeline tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_group_stress_v40/test_pipeline.py) รวม33testsผ่านด้วยข้อมูลจำลอง ตรวจexactminimum/expandedrows/allgroupstress/cross-sourcegroup/ties/nextafter/budgets/support/degenerate/allowlist/outputSHA และgateห้ามrealCALcutsearchระหว่างcheck


## ตรวจรับactualCALcuts40ขั้นBข้อ2

ใช้accepted33tests/sourceเดิม [actualaudit](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_candidate_001/independent_CAL_constraint_audit.json) ทวน60nominalblocks/3,219,820globalgroupstresscases/60minimumblockcuts/3foldmaxcuts และverify-cutsSHAผ่าน ไม่มีcandidateEVALmetrics

## ชุดประเมิน candidate40 — 29ตุลาคม2026

[tests18ข้อ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_candidate_eval_v40/test_methods.py) ผ่านก่อนfreeze: row/pattern,metadata,ties,monotonicity,FPR/recall/F1/support,ครบสามคู่และinputallowlist Auditจริง15routes/75blocksผ่าน การผ่านtests/auditคือโปรแกรมและตัวเลขถูกต้อง ไม่ใช่candidateผ่านguards

```powershell
python -B -X utf8 project.py -m unittest tests.experiments.cal_candidate_eval_v40.test_methods -v
```

## เตรียมprotocol41 — 29ตุลาคม2026

รุ่น41ข้อ1ตรวจความครบถ้วนของprotocol/allowlist/hash/ลิงก์/การรักษาฉบับเดิมเท่านั้น ยังไม่มีtestsของrunnerข้อ2และไม่อ้างว่าผ่าน การพัฒนาข้อ2ต้องตรวจsource-exclusion,scoreties,budget/support,group-overlap,row/patternidentity,empty/low-supportและปฏิเสธEVAL/เขียนทับก่อนรัน

[ข้อกำหนดการตรวจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md)

## รุ่น41ข้อ2เสร็จ — 29ตุลาคม2026

รุ่น41ผ่าน28synthetic testsก่อนfreezeและก่อนCALจริง ตามunit_test_recordในanalysis_001 Auditอิสระ120blockcuts/24cases/432partitions/216deltasผ่าน ไม่เท่ากับcandidateผ่านguards ใช้ชื่อmoduleชัดเจน: python -B -X utf8 project.py -m unittest tests.experiments.cal_source_transfer_v41.test_methods -v

[โปรแกรม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_source_transfer_v41/README.md) · [tests](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/tests/experiments/cal_source_transfer_v41/test_methods.py)
