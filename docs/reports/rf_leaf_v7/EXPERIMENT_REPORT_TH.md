> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ข้อ2: ทดลองเพิ่มmin_samples_leaf — รุ่น7

**ข้อ2ในขอบเขตsingle-factor pilotเสร็จแล้ว** ยังไม่มีcandidate/referenceผ่านเกณฑ์ครบในทั้งสองแขน จึงยังไม่แทนโมเดลเดิมและไม่ขยายหลายseeds หัวข้อความเสถียรยังไม่ปิด

ทั้งค่า5และ20ทำให้FPและFNรวมสูงกว่าbaselineในpilotนี้ แม้worstFPRบางกรณีลดลงเล็กน้อย จึงยังไม่มีหลักฐานให้เพิ่มleafต่อหรือใช้แทนรุ่นเดิม

## การทดลองก่อนดูผล

fold04/seed44/10fitsets/fit3-cal1-held1/20directionsตามรุ่น6ทุกค่า เปลี่ยนเฉพาะmin_samples_leafจาก1เป็น5และ20เทียบunweightedbaseline ไม่เพิ่มsampleweights คง300trees,max_depth20,max_features=sqrt,balanced_subsample,bootstrap,actualrows,115float32featuresและseed ค่าตั้งอื่นเคยเลือกจากVMมาก่อน จึงเป็นconditionalstudy ไม่ใช่train-onlyRFsearchทั้งหมดใหม่

ฝึกใหม่40forests ทำนายใหม่80full-device bundles ใช้baseline/weighted80routeoutcomesเดิมแบบexact รวม160routeevaluations Weightedเป็นcontextreferenceที่เปลี่ยนweightsจากbaseline ไม่ใช่controlที่ต่างจากleafcandidateเพียงค่าเดียว

Calใช้benignเท่านั้น5blocks min1000 งบFP1%/blockและ>=เหมือนเดิม คำนวณcutoffตามคะแนนแต่ละmodel ไม่poolข้ามmodels เมื่อเปลี่ยนcal สมาชิกfit3เปลี่ยนด้วย แต่candidate/controlภายในrouteเดียวกันใช้fit/cal/heldและrowsชุดเดียวกัน

## ผลทุกcandidateที่กำหนดไว้

| โมเดล / รุ่น | FPRเฉลี่ยheld | FPRdeviceแย่ที่สุด | directionsที่FPRเกิน1.2% | FNประเมินซ้ำ |
|---|---:|---:|---:|---:|
| Binary / เดิม leaf1 | 8.59% | 64.92% | 7/20 | 1,708 |
| Binary / weighted เดิม | 7.99% | 64.94% | 8/20 | 1,649 |
| Binary / leaf5 | 9.59% | 64.58% | 9/20 | 2,011 |
| Binary / leaf20 | 9.22% | 64.74% | 8/20 | 2,470 |
| RF11 / เดิม leaf1 | 8.52% | 64.58% | 9/20 | 2,209 |
| RF11 / weighted เดิม | 8.07% | 64.03% | 10/20 | 2,101 |
| RF11 / leaf5 | 9.07% | 64.13% | 9/20 | 2,331 |
| RF11 / leaf20 | 9.12% | 61.93% | 9/20 | 2,476 |

FPRเฉลี่ยcalviewsภายในheldก่อนแล้วเฉลี่ยheldเท่ากัน จำนวนFP/FNประเมินแถวเดิมซ้ำ4calrotationsและหลายfamilies ไม่ใช่เหตุการณ์อิสระ ตัวเลขเป็นinnerfit3source-one ไม่ใช่โมเดลเต็มfit5/C4

![FPRทุกcandidate](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7/figures/01_FPR.png)

เปรียบเทียบpairedกับbaselineบนrows/rotationsเดียวกัน:

- Binary / leaf5: FPRเฉลี่ยเปลี่ยน+1.01pp, FP+8,012, FN+303; worst-device FPRเปลี่ยน-0.34pp
- Binary / leaf20: FPRเฉลี่ยเปลี่ยน+0.63pp, FP+5,009, FN+762; worst-device FPRเปลี่ยน-0.18pp
- RF11 / leaf5: FPRเฉลี่ยเปลี่ยน+0.56pp, FP+3,452, FN+122; worst-device FPRเปลี่ยน-0.45pp
- RF11 / leaf20: FPRเฉลี่ยเปลี่ยน+0.61pp, FP+3,546, FN+267; worst-device FPRเปลี่ยน-2.64pp

![ข้อแลกเปลี่ยน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7/figures/02_tradeoff.png)

## เกณฑ์คุณภาพและการเลือก

deviceFPR<=1.2%,block<=2%ทุกdirection,MacroRecallloss<=0.1pp,class/actual/common-unmatchedRecallloss<=1ppเทียบbaseline,typeF1loss<=1pp,targetcommoncoverage>=2uniquehelddevices/class,usefulทุกroute เกณฑ์เท่าเดิม ไม่ปรับหลังเห็นผล Candidateต้องผ่านครบก่อนจัดอันดับworstcommon-targetRecall/commonMacroRecall/worstFPR และtieลำดับที่ตรึงไว้

| โมเดล / รุ่น | Eligible | เงื่อนไขที่ไม่ผ่าน |
|---|---|---|
| Binary / เดิม leaf1 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง |
| Binary / weighted เดิม | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| Binary / leaf5 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| Binary / leaf20 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| RF11 / เดิม leaf1 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง |
| RF11 / weighted เดิม | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| RF11 / leaf5 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |
| RF11 / leaf20 | ไม่ผ่าน | FPRอุปกรณ์, FPRช่วง, actual-unmatchedRecall, common-unmatchedRecall |

![Quality gates](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7/figures/03_selection.png)

selectedfamilyจากinnerpilot: {"binary": null, "multiclass": null} ค่าnullหมายถึงไม่มีcandidateผ่าน ไม่ใช่เลือกbaselineโดยอัตโนมัติ

## TCP/UDPบนcommoncohortเดียวกันทุกmodel

| โมเดล / รุ่น | Common-unmatched class | Recallเฉลี่ยheld | Recallrouteแย่ที่สุด | ROC AUCเฉลี่ยheld |
|---|---|---:|---:|---:|
| Binary / เดิม leaf1 | gafgyt_tcp | 65.03% | 4.65% | 0.9421 |
| Binary / เดิม leaf1 | gafgyt_udp | 60.09% | 8.74% | 0.9347 |
| Binary / weighted เดิม | gafgyt_tcp | 66.23% | 11.63% | 0.9453 |
| Binary / weighted เดิม | gafgyt_udp | 61.65% | 12.62% | 0.9423 |
| Binary / leaf5 | gafgyt_tcp | 58.67% | 0.00% | 0.9095 |
| Binary / leaf5 | gafgyt_udp | 56.83% | 0.97% | 0.9158 |
| Binary / leaf20 | gafgyt_tcp | 44.68% | 0.00% | 0.8519 |
| Binary / leaf20 | gafgyt_udp | 48.78% | 0.00% | 0.8797 |
| RF11 / เดิม leaf1 | gafgyt_tcp | 59.11% | 0.00% | 0.9248 |
| RF11 / เดิม leaf1 | gafgyt_udp | 53.16% | 2.91% | 0.9091 |
| RF11 / weighted เดิม | gafgyt_tcp | 60.68% | 0.00% | 0.9288 |
| RF11 / weighted เดิม | gafgyt_udp | 56.45% | 3.88% | 0.9254 |
| RF11 / leaf5 | gafgyt_tcp | 55.69% | 0.00% | 0.9275 |
| RF11 / leaf5 | gafgyt_udp | 53.22% | 0.00% | 0.9218 |
| RF11 / leaf20 | gafgyt_tcp | 51.48% | 0.00% | 0.9336 |
| RF11 / leaf20 | gafgyt_udp | 49.91% | 0.00% | 0.9336 |

![Fixed common recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_leaf_v7/figures/04_common.png)

Support/rowmasksต้องตรงv6ทุกค่า Actualunmatchedอ้างactualfit3แต่ละroute Commonอ้างintersectionของ4rotationต่อheld ทั้งสองมีguard support>=20เหมือนเดิม ไม่มีMiraiในบางdeviceแสดงN/A ไม่คิดเป็น0 คะแนนAUCใช้allbenignของheldชุดเดียวกันเป็นnegativeและcommonclassเป็นpositive เป็นreportingเสริมไม่ใช้เลือกcandidate ดูREPORTING_NOTE_TH.md ซึ่งกำหนดหลังcorelockแต่ก่อนคำนวณcandidateoutcomes ไม่อ้างAUCสูงเป็นการรับรองcutofftransfer

## ข้อเสนอหลังการทดลองนี้

ทั้งค่า5และ20ทำให้FPและFNรวมสูงกว่าbaselineในpilotนี้ แม้worstFPRบางกรณีลดลงเล็กน้อย จึงยังไม่มีหลักฐานให้เพิ่มleafต่อหรือใช้แทนรุ่นเดิม ไม่ปรับguardsหรือเลือกsubsetcalที่ดูดีเพื่ออ้างว่าผ่าน ข้อมูลนี้ไม่สนับสนุนให้เพิ่มleafอีกหลายระดับโดยไม่ตรวจสาเหตุ

กรณีที่เพิ่มFPมากที่สุดของแต่ละcandidate:

| โมเดล / candidate | Calibration → held | FPRเปลี่ยน | FPเพิ่ม | FNเปลี่ยน |
|---|---|---:|---:|---:|
| Binary / leaf5 | Danmini_Doorbell → Ennio_Doorbell | +15.34pp | +5,998 | +18 |
| Binary / leaf20 | Danmini_Doorbell → Ennio_Doorbell | +5.86pp | +2,293 | +88 |
| RF11 / leaf5 | Danmini_Doorbell → Ennio_Doorbell | +8.02pp | +3,134 | +0 |
| RF11 / leaf20 | Danmini_Doorbell → Ennio_Doorbell | +28.35pp | +11,085 | +15 |

BinaryมีAUCcommonTCP/UDPเฉลี่ยลดลงเมื่อเพิ่มleaf ส่วนRF11มีAUCเฉลี่ยดีขึ้นเล็กน้อยแต่FPR/FNที่sourcecutoffแย่ลง จึงต้องแยกความสามารถจัดอันดับจากการถ่ายโอนoperatingpointและคะแนนbenign การที่typeF1ดีขึ้นเล็กน้อยก็ไม่ชดเชยผลตรวจจับที่เสีย

ขั้นถัดไปที่แนะนำคือวินิจฉัย **Danmini→Ennio** ซึ่งเพิ่มFPมากที่สุดในทั้ง4arm/candidate comparisons และ **Ecobee→Ennio** ซึ่งยังมีFPRสูง โดยใช้คะแนน/โมเดล/featurecacheที่มีอยู่ เปรียบเทียบsourcebenign,heldbenign,commonTCPUDP และตรวจfeature/เส้นทางต้นไม้ของแถวที่เตือนผิด เพื่อเลือกสมมติฐานการปรับคะแนน/กลุ่มfeaturesหรือน้ำหนักเพียงปัจจัยเดียวก่อนfitต่อ ไม่อ้างว่าfeatureต่างกันคือข้อมูลเสียหรือสาเหตุที่พิสูจน์แล้ว เมื่อมีcandidateผ่านครบจึงfreezeค่าและประเมินfoldsอื่น ก่อนหลายseeds/ข้อมูลอิสระ

## ขอบเขตและตรวจรับ

งานนี้1stressfold/seed44ที่เคยเห็นdevelopmentoutcomesแล้ว ไม่ทำCIpopulationจากแถวที่ซ้ำ ไม่เลือกdeploymentmodelหรือประเมินoutertest ไม่เปลี่ยนสถาปัตยกรรม/AE/CSV/labels/featuresหรือโมเดล/thresholdเดิม

ตรวจ40modelsและทุกtreeมีขั้นต่ำleafตามค่าที่ตั้ง,parametersต่างเฉพาะleaf,actualfitrows/scoreidentities/masks,400candidatecalibrationgroups,80parentmetricsexactcopy,independentcounts/typeF1/AUC,selectorและparentguardsตรงเดิม รวมSHAข้อมูล25/89และผลv6/v4unchangedในintegrity.json ภาพตรวจด้วยตาก่อนส่ง

[Protocolก่อนfit](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_LEAF_V7_PROTOCOL_TH.md)
