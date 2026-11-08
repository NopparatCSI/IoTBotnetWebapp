# รุ่น45 — วินิจฉัย source CAL → เครื่องที่ประเมินของ XGBoost44

29 ตุลาคม 2026 · ตรึงก่อนอ่าน score arrays ของงานนี้

## Iteration Compact

Goal: อธิบาย FP483ของXGB44 เทียบRFmatched334 ว่าการตั้งcutผิดกฎหรือคะแนนnormalในheldไม่เหมือนCAL และเตือนด้วยclosed-headแบบใด ไม่ออกcandidateใหม่

Who cares/owner: ผู้ดูแลคำเตือนและเจ้าของโครงการ งบวิจัยเดิมdeviceFPR1.2%/block2%ยังคง ไม่สรุปงบfalseeventsต่อวันโดยไม่มีข้อมูลจริง

Labels/data: development EVAL3เครื่องเดิมและsourceCAL4เครื่องต่อfold ใช้cachedscorebundles44รวม30ชุด (CAL24/EVAL6) พร้อมrow/group/block/class/headmetadataและ6officialcutsที่ตรึงแล้ว ผูกSHAกับ44manifestก่อนอ่าน ไม่ใช้rawfeatures/FIT/modelobjects/AE/outer4

Baseline: RFfixedและXGB44ที่ได้รับsharedweightsเดียวกัน คะแนนของแต่ละตัวใช้cutของตนเอง ไม่ตีความเลขscore/cutข้ามlearnerเป็นความมั่นใจที่เท่ากัน

Success: สร้างFP/FN/support/alertsเดิมกลับได้ทุกclass/device;ตรวจCALcutและ120constraintsตรงเดิม;ตารางtail/head/paircaseผ่านauditorอิสระ;oldresultsและdocumenteditionsเก็บครบ

Unacceptable: ใช้EVALเลือกcut/params/weights/features/rows, sweepthreshold, cross-modelcutcounterfactual, เปลี่ยนreference/datasetหรือผลเดิม,อ้างfeatureOOD/causalreasonจากscoresเท่านั้น

Fallback: คงresearchreference10/WebApp36prototypeและคำตัดสิน44ไม่ผ่าน ไม่มีpromotion

## A. ตรวจข้อมูลและกฎcutเดิม

ก่อนnpzloadตรวจSHA+allowlistที่มีrole/fold/arm/deviceตรงidentity;fieldsเฉพาะfile_id,row_index,classes,devices,group_id,blocks,scores,closed_set,candidate_class,candidate_score,class_margin ห้ามpickle

ยืนยันpairedRF/XGB metadataทุกแถว/rawfeatureidentityที่บันทึกตรงกัน, CALlabelsbenign/all5blocks/≥1000rowsต่อblock,ไม่มีhelddeviceในCAL,groupsระหว่างCAL/EVALไม่ซ้ำ และsamegroupให้score/headตรงกันภายในmodel/fold คะแนนเป็นfloat64ตาม44 ตรวจความสัมพันธ์headกับ1-scoreด้วยtolerance4×float64epsilonสำหรับการลบกลับที่อาจเสียบิตท้าย ไม่โหลดXGBหรือเรียกpredict

ทวนsourceCALblockcutsโดยsortคะแนนเดิม: budget=n//100,boundaryคืออันดับbudgetเมื่อเรียงมาก→น้อย,cut=nextafter(boundary,+inf);officialcut=max20cutsและalert>=cut ยืนยัน120constraints/6officialcutsเดิม ไม่เลือกcutใหม่ เก็บตัวกำหนดcutที่เท่าค่าสูงสุดได้หลายblockเมื่อtie

ภาคแก้ความหมายบันทึกก่อนattempt002: parent44constraint.FPนับที่cutเฉพาะblock ไม่ใช่officialcommoncut ให้ตรวจFP_at_block_cutตรงparent.FP และคำนวณFP_at_official_cutแยก รายการbins/quantiles/slices/กฎcutเดิมไม่เปลี่ยน เก็บprotocol/source/lock/testsของattempt001พร้อมERRORไว้ทั้งหมด ความต่างนี้เป็นการแก้ตัวตรวจ45 ไม่ใช่แก้ผล44

## B. Normal score transfer ที่ประกาศล่วงหน้า

รายงานแยกfold/arm/CALsource/EVALheld ทั้งpooledและ5blocks rows/patterns(FITinputhashgroupที่ตรึงเดิม) quantilesแบบlinear q50/q90/q95/q99/q99.9/max, FP/FPRที่ownofficialcut, closed-headและcandidateheadทั้งหมด11คลาส

CALpoolrowweightedใช้rowsทุกsource;patternweightedยุบglobalgroupข้ามCALsourcesหนึ่งครั้ง heldยุบในdeviceเดียว source/blockpatterncountsไม่บวกเป็นuniqueรวม

เทียบheldFPRกับCALpoolFPRเป็นdescriptive differenceและratio (ถ้าCALFPR0ให้nullไม่หารศูนย์) ไม่ใช้pvalueหรือCIใหม่ ไม่ทวนbootstrap44ซ้ำ

อธิบายheldbenignFPจาก:

- FPscore−owncut: min/median/max และ bins [0,0.01],(0.01,0.1],>0.1 (diagnosticbinsตรึงก่อนอ่าน ไม่ใช่candidatecuts)
- closedbenign/closedattack,candidateclass และscore>=0.5เพื่อแยกกลุ่มสกอร์สูงแบบคงที่ ไม่เลือกoperatingpoint0.5
- FPที่score>CALpoolmax,>CALq99,>CALq99.9 โดยstrictcomparison;เก็บCALscore≥FPscore countรวมtiesเพื่อระบุtail support ห้ามเรียกfeatureOODหรือพิสูจน์data/labelcorruptionจากคะแนนเกินช่วง

FP/TNที่ไม่มีsupportให้count0และquantilesnull ไม่แทนค่าที่คำนวณไม่ได้เป็นscore0

## C. Paired RFmatched→XGB ที่owncutsเท่านั้น

Benignแบ่งshared_FP/new_XGB_FP/resolved_RF_FP/both_correct;attackแบ่งshared_FN/new_XGB_FN/recovered_RF_FN/both_detected สรุปrows/patterns/device/classและheads เก็บerrorunion IDsพร้อมscore/cut/heads/margins/CALtailsupportเป็นhistoricalregressioncases ห้ามคัดไปฝึกหรือเพิ่มweightsตามEVAL

ยืนยันFP334→483/FN20→4และnetFP+149/FN−16 แต่ไม่สมมติล่วงหน้าว่าจำนวนnewFP149หรือrecoveredFN16เพราะผลสุทธิอาจหักล้าง

## D. ทดสอบและตรวจอิสระก่อนเผยแพร่

Syntheticก่อนarraysจริง: equality/nextafter/ties/multiplecutdrivers;missingblocks/ต่ำกว่า1000/wrongrole/path/SHA;nonfinite/range/shape/identity/headschema;linearquantiles;emptyFP;CDFties;patternweighting/crosssourcegroupdedup;ทุกtransitionและcorruptiondetection

Auditorอิสระใช้sorted/pythonmath.nextafter/Counter/sets/scalarcomparisonทวนquantiles/counts/tails/heads/transitions/cases ไม่ใช้productionstatshelperสร้างexpectedเอง รักษาsource/tests/runtime lockก่อนอ่านจริง outputexclusive-create เก็บattemptที่ล้มเหลวทุกครั้ง

จบเป็นdiagnostic45เท่านั้น รุ่นฝึกล่าสุด44/reference10/WebApp36เดิม อัปเดตHistorychat/SummarySimple45และglobalhistory/status/indexแบบเก็บฉบับก่อน ไม่แก้sealed44 Futurehypothesesต้องใช้source-onlyselectionและระบุconfirmationaccesshistoryก่อนทดลอง
