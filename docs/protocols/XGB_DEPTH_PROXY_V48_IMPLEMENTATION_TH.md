# รุ่น48 — พัฒนาและทดสอบโปรแกรม pilot XGBoost depth3/6 ก่อนฝึกจริง

เริ่ม29/ปิดงาน30 ตุลาคม 2026 · รอบนี้ synthetic-only ไม่มีrealFITfeature/realtraining/newcut

ยึดPILOT_HANDOFF/metriccontract47 และrecipe46/47เดิม ใช้17test-selectorที่ปิดแล้วเป็นบริบท รอบ48ทดสอบrunnerใหม่โดยไม่แก้47/46/44หรือdataset/reference10/WebApp36

## ข้อกำหนดโปรแกรม

1. NativeXGB3.0.5ในexperiment-localruntime44 คงparams47ทุกค่า ต่างเฉพาะmax_depth3/6 จำนวน300rounds ไม่มีevals/earlystop/grid/recomputeweights ฝึกdepth6innercontrolใหม่ ไม่ใช้fullFITmodel44ทำนายMODEL_DEV
2. ReaderตรวจSHA/47partition/indices/fullweights/subsetweights/globalFIT0/fileassignment/masked85fingerprints/sourceภายในfoldก่อนfeaturemapping อ่านfeatureเฉพาะlocalroleที่อนุญาต OfficialCAL/EVAL/outer4ไม่มีcapability
3. INNER_FITและPROXY_CALเปิดก่อนcutได้ MODEL_DEVfeaturesต้องหลัง6distinctfold-depthproxycutsถูกตรึงและตรวจsealsครบ Metadata/indices/labelsที่ใช้ตรวจidentityจาก47อาจmaterializeเพื่อbindingก่อนcut ไม่อ้างunseenmetadata แต่ห้ามส่งMODEL_DEVfeatures/labelsเข้าfit/calibration/metricก่อนproof
4. PROXY_CALมีnormalเท่านั้น ≥500rows/≥200groups/100groupsต่อsource, pooledFPbudget=n//100,cut=nextafter(descending[n//100],+inf),alert>=cut ไม่ใช่official20blockCAL/productionqualification
5. ทุกmodelตรวจDMatrixget_weightตรงfloat32canonicalของ47subsetที่ส่งเข้า ไม่มีคำนวณจากinnerclasscountsใหม่ ตรวจclass11/features115mask0..29/nativeconfig/rounds/save-load/probabilitysumtol2e-6/scorefloat64ก่อน1−P0 และscalarhead/ties
6. Rowmetricsคงทุกlabelพร้อม11classconfusion/Recall/F1และsourceFPR Patternbinaryยุบหนึ่งvote/groupตามbinarylabel;patternsubtypeใช้(group,class)และแสดงpaircountแยกuniqueinputs เก็บmixedtype-errorboundแยก ไม่หักจากactualerrors/guards
7. ตัดสินglobaldepth3เมื่อmeanFPRเฉลี่ย12source/foldcellsต่ำกว่า6อย่างstrict(1e-12numerictolerance),candidateทุกcellFPR≤1.2%,perclasslostalerts/fold≤support//100,balancedmacroattackrecall drop≤.001+1e-12,closedpresentF1 dropต่อfold≤.01+1e-12 และMODEL_DEVsupportครบ11class/20groupsทุกclass/normal100groupsต่อsource Missing/NaN/identityผิดหยุด ไม่มีเลือกdepthต่างfoldหรือเพิ่มdepthอื่น
8. ถ้าไม่ผ่านเลือกfallback6เพื่อคง44 ไม่มีfullrefit6ซ้ำ ไม่มีpromote/officialCAL-EVALaccessหรือconfirmationอัตโนมัติ
9. เก็บmodels6/CALscores6/cuts6/MODEL_DEVscores6/metrics/independentaudits/decision/accesslogแบบexclusivecreate ตรึงmodels+CALก่อนcut;6cutsก่อนMODEL_DEVfeatures;MODELVscoresก่อนmetrics

## ทดสอบก่อนreal

ทดสอบsyntheticrole/SHA/path/indices/weights/globalrole/heldsource/fingerprints/tampering;positiveและnegativecutproofครบ6distinctcells;quantileties/budget/support/nextafter1;probabilityprecision/ties/save-load/mask/300roundsทั้ง2depth;row/patternmixedlabelmetricsและscalarreference;guardboundaries/loss/fallback/tie/missing/NaN/globalchoice;end-to-end3fold pipelineจากไฟล์สังเคราะห์ผ่านreaderจริง

End-to-endสังเคราะห์ใช้roundsสั้นเพื่อตรวจลำดับ ไม่อ้างผลคุณภาพ ตรวจfull300roundsแยกในnative-smoketestsทั้งdepth3/6 ไม่มีทดสอบfullFITmodelเก่าหรืออ่านrealarraysมาทำfixture

Test harnessใช้Pythonaudit-hookปฏิเสธการเปิดไฟล์numericalจริงภายใต้โครงการนอกsynthetic-testroot อ่านได้เฉพาะruntime/source/JSONmetadataที่จำเป็น Syntheticartifactชื่อ/สถานะชัดว่าไม่ใช่ผลโมเดลจริง

## เกณฑ์จบรอบ48

ทุกtestผ่าน/independentauditorตรง/runtime47hashตรง/source-tests-freeze/byte-onlyhandoffจริงพร้อม ก่อนrunจริงต้องสร้างexecutionlockด้วยคำสั่งrealที่ชัดเจนหลังได้รับคำสั่งฝึกของผู้ใช้ รอบนี้ไม่เรียกfreeze-real/run-real ไม่เปิดrealnpz/npy/modelobjects จัดทำHistorychat/SummarySimple48และarchiveglobaldocsเดิมทุกครั้ง

Programผ่านไม่ได้แปลว่าdepth3ดีกว่าหรือแก้FP483ได้ ชุด47มีdominantanchorsไม่ถูกheldout/MODEL_DEVยังsource-only proxy/modeldevTCP38–40rows ต้องบันทึกข้อจำกัดและยึดguardsเดิมเมื่อทดลองจริง
