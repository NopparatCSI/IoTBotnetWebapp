> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/DIAGNOSTIC_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ตรวจคะแนนและการถ่ายโอนจุดตัด RF11mask — รุ่น11

**ตรวจเสร็จแล้ว** RF11mask20คู่เทียบbaseline20คู่ ใช้40ชุดคะแนนเดิมในfold04/seed44 ไม่มีfit/inferenceใหม่ ไม่เปลี่ยนcutoffใช้งาน

**ผลเรื่องจุดตัด:** มีบางคู่ที่ไม่มีจุดตัดใดบนคะแนนชุดนี้ที่ผ่านทั้งtargetFPcountsและRecallcountguardsพร้อมกัน จึงไม่ควรคาดว่าเปลี่ยนจุดตัดอย่างเดียวจะทำให้ครบทุกเกณฑ์ และบางคู่มีความขัดแย้งเพิ่มเมื่อบังคับsourcebudgetเดิมร่วมด้วย ข้อพิสูจน์จำกัดเฉพาะคะแนน/แถว/เงื่อนไขที่วัดนี้ ไม่ได้บอกว่าโมเดลอื่นทำไม่ได้

## สี่คู่ที่มีปัญหาเด่น

เปรียบเทียบsourcecutoffเดิมกับtarget-gateoracle: จุดตัดต่ำสุดจากbenigntargetที่คุมFPRรายdevice<=1.2%/ทุกblock<=2% เพื่อดูขีดจำกัดเชิงวินิจฉัย **oracleใช้ข้อมูลปลายทางชุดเดียวกับที่วัดผล ห้ามนำไปอ้างเป็นวิธีdeployหรือผลทดสอบอิสระ**

| คู่/โมเดล | cutoffเดิม→targetoracle | target FPRเดิม→oracle | commonTCPพบก่อน→หลัง | commonUDPพบก่อน→หลัง | sourceblocksที่เกิน1%เมื่อใช้oracle |
|---|---:|---:|---:|---:|---:|
| Danmini→Samsung / baseline | 0.050000→0.260000 | 6.18%→0.96% | 87/87→70/87 | 99/103→73/103 | 0/5 |
| Danmini→Samsung / mask_mih | 0.083333→0.366667 | 6.09%→0.81% | 84/87→78/87 | 100/103→81/103 | 0/5 |
| Danmini→SimpleHome1003 / baseline | 0.046667→0.073333 | 2.28%→1.16% | 82/85→78/85 | 95/99→91/99 | 0/5 |
| Danmini→SimpleHome1003 / mask_mih | 0.116667→0.510000 | 5.61%→0.64% | 80/85→70/85 | 95/99→60/99 | 0/5 |
| SimpleHome1003→Danmini / baseline | 0.086667→0.033333 | 0.32%→0.95% | 78/85→82/85 | 91/102→98/102 | 5/5 |
| SimpleHome1003→Danmini / mask_mih | 0.576667→0.096667 | 0.00%→0.72% | 71/85→80/85 | 62/102→98/102 | 5/5 |
| SimpleHome1003→Ecobee / baseline | 0.106667→0.146667 | 2.62%→1.18% | 79/86→73/86 | 86/103→79/103 | 0/5 |
| SimpleHome1003→Ecobee / mask_mih | 0.620000→0.223333 | 0.00%→1.11% | 71/86→75/86 | 66/103→83/103 | 5/5 |

commonใช้cohort115featuresเดิม ส่วนกลุ่มที่ยังไม่ซ้ำหลังmaskจริงรายงานแยกในpolicy_summary.csvที่prefixeffective_ ตัวเลขเป็นแถวซ้ำข้ามโมเดล ไม่ใช่เหตุการณ์อิสระ

## มีช่วงจุดตัดที่ทำได้หรือไม่

| family | ผ่านtargetcounts+Recallcountsได้ | เพิ่มsourcebudgetแล้วยังทำได้ | target+Recallไม่มีช่วง | มีช่วงtargetแต่ติดsource |
|---|---:|---:|---:|---:|
| baseline | 10/20 | 10/20 | 10/20 | 0/20 |
| mask_mih | 15/20 | 14/20 | 5/20 | 1/20 |

Recallcountguardsอ้างbaselineเดิมและยอมเสียfloor(1%×n)ต่อattackclass/overall/actual-unmatched/common-unmatched (noveln>=20) ถ้ามีช่วงยังไม่รับรองglobalmacroRecallgateหรือเลือกโมเดลผ่านทุกข้อ; ถ้าไม่มีช่วงแปลว่าจุดตัดตัวเดียวบนscoresนี้แก้componentconstraintsพร้อมกันไม่ได้

อ่าน [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf11_transfer_v11/DIAGNOSTIC_REPORT_TH.md), [ผลทุกpolicy](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/policy_summary.csv), [ขอบเขตทุกคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/threshold_bounds.csv), [ข้อจำกัดรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/recall_constraints.csv) และ [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/integrity.json)

ยังไม่ปิดหัวข้อความเสถียร ไม่แก้dataset/labels/115features/AE/โมเดล/cutoffเดิม ไม่เปิดoutertest และไม่เริ่มฝึกหรือทดลองเลือกcutoffจริงต่ออัตโนมัติ

## วิธีและขอบเขต

ใช้20directionsของfit3/cal1/held1ที่ตรึงในรุ่น10 อุปกรณ์ทั้งหมดroleoutertrain source/held/fit3ไม่ทับกันต่อroute ไม่มีการรวมscoreข้ามโมเดล ทั้งสองfamilyมีclasses/devices/file_id/row_index/blocks/matched/common_unmatchedตรงกัน ใช้effective-commonจากcandidateกับทั้งสองfamilyบนแถวเดียวกัน ไม่ถือว่าbaselineได้รับinputmask

คะแนนsource/targetbenign: quantiles/ECDF/KSเป็นeffectsizeไม่มีp-valueเพราะแถวอาจสัมพันธ์กัน AUC=P(scoreattack>scorebenign)+halfties ใช้commonTCP/UDP/UDPplainแยกoriginal/effective ไม่รับรองผลatlowFPRจากAUCอย่างเดียว

sourcecutoffทำซ้ำexact1%max5blocks,n>=1000,nextafterboundary,alert>=cutoff บล็อกเป็นvalid-row-rankไม่ใช่timewindow; target_1pct_oracleใช้สูตรเดียวกันบนtarget ส่วนtarget_gate_oracleใช้floor1.2%รวมdeviceและfloor2%รายblock เลือกlowerboundสูงสุด ค่าแสดงในตารางปัดเพื่ออ่านแต่ใช้float64เต็มคำนวณ ทุกoracleใช้benigntargetซ้ำในการวัดผลและไม่ใช้attacklabelsสร้างfloor

Recallupperboundเป็นการตรวจหลังเห็นlabelheldอย่างเปิดเผย ใช้baselinealertsเดิม: required=max(0,before-floor(.01*n));ถ้าrequired>0 จุดตัดสูงสุดคือscoreของrequired-thhighest (รวมtiesด้วย>=) แล้วเลือกminทุกconstraint คู่ที่floor>ceilingไม่มีช่วงที่ผ่านพร้อมกันในsampleนี้ เพราะthresholdสูงขึ้นทำFPลดและRecallไม่เพิ่ม ไม่มีการใช้ceilingนี้เลือกcutoffจริง

jointfloor=max(sourcecutoff,targetgatefloor) targetonlyfloorอาจลดลงต่ำกว่าsourceและทำให้sourcebudgetเกิน จึงต้องรายงานสองแบบแยกกัน Feasibilityของcomponentguardsไม่ครอบคลุมglobalmacroRecallloss<=0.1ppหรือการเลือกfamilyทั้งหมด ไม่ตีความผ่านสองสามข้อว่าqualifiedmodel

## ขอบเขตครบทุกคู่

| คู่/family | sourcefloor | targetgatefloor | Recallceiling | target-onlyมีช่วง | source+targetมีช่วง |
|---|---:|---:|---:|---:|---:|
| SimpleHome1003→Samsung / baseline | 0.620000 | 0.660000 | 0.653333 | ไม่มี | ไม่มี |
| Samsung→SimpleHome1003 / baseline | 0.670000 | 0.603333 | 0.676667 | มี | มี |
| SimpleHome1003→Ennio / baseline | 0.206667 | 0.566667 | 0.210000 | ไม่มี | ไม่มี |
| Ennio→SimpleHome1003 / baseline | 0.773333 | 0.110000 | 0.776667 | มี | มี |
| Samsung→Ennio / baseline | 0.403333 | 0.670000 | 0.410000 | ไม่มี | ไม่มี |
| Ennio→Samsung / baseline | 0.793333 | 0.376667 | 0.806667 | มี | มี |
| SimpleHome1003→Ecobee / baseline | 0.106667 | 0.146667 | 0.113333 | ไม่มี | ไม่มี |
| Ecobee→SimpleHome1003 / baseline | 0.166667 | 0.076667 | 0.173333 | มี | มี |
| Samsung→Ecobee / baseline | 0.570000 | 0.400000 | 0.580000 | มี | มี |
| Ecobee→Samsung / baseline | 0.440000 | 0.510000 | 0.450000 | ไม่มี | ไม่มี |
| Ennio→Ecobee / baseline | 0.786667 | 0.073333 | 0.836667 | มี | มี |
| Ecobee→Ennio / baseline | 0.093333 | 0.620000 | 0.096667 | ไม่มี | ไม่มี |
| SimpleHome1003→Danmini / baseline | 0.086667 | 0.033333 | 0.090000 | มี | มี |
| Danmini→SimpleHome1003 / baseline | 0.046667 | 0.073333 | 0.050000 | ไม่มี | ไม่มี |
| Samsung→Danmini / baseline | 0.336667 | 0.036667 | 0.356667 | มี | มี |
| Danmini→Samsung / baseline | 0.050000 | 0.260000 | 0.066667 | ไม่มี | ไม่มี |
| Ennio→Danmini / baseline | 0.706667 | 0.310000 | 0.750000 | มี | มี |
| Danmini→Ennio / baseline | 0.336667 | 0.673333 | 0.343333 | ไม่มี | ไม่มี |
| Ecobee→Danmini / baseline | 0.106667 | 0.023333 | 0.113333 | มี | มี |
| Danmini→Ecobee / baseline | 0.046667 | 0.080000 | 0.050000 | ไม่มี | ไม่มี |
| SimpleHome1003→Samsung / mask_mih | 0.710000 | 0.686667 | 0.953333 | มี | มี |
| Samsung→SimpleHome1003 / mask_mih | 0.696667 | 0.686667 | 0.956667 | มี | มี |
| SimpleHome1003→Ennio / mask_mih | 0.576667 | 0.236667 | 0.663333 | มี | มี |
| Ennio→SimpleHome1003 / mask_mih | 0.640000 | 0.510000 | 0.976667 | มี | มี |
| Samsung→Ennio / mask_mih | 0.383333 | 0.320000 | 0.883333 | มี | มี |
| Ennio→Samsung / mask_mih | 0.593333 | 0.356667 | 0.973333 | มี | มี |
| SimpleHome1003→Ecobee / mask_mih | 0.620000 | 0.223333 | 0.160000 | ไม่มี | ไม่มี |
| Ecobee→SimpleHome1003 / mask_mih | 0.260000 | 0.580000 | 0.333333 | ไม่มี | ไม่มี |
| Samsung→Ecobee / mask_mih | 0.493333 | 0.286880 | 0.933333 | มี | มี |
| Ecobee→Samsung / mask_mih | 0.386880 | 0.476667 | 0.710000 | มี | มี |
| Ennio→Ecobee / mask_mih | 0.680000 | 0.116667 | 0.966667 | มี | มี |
| Ecobee→Ennio / mask_mih | 0.193333 | 0.266667 | 0.103333 | ไม่มี | ไม่มี |
| SimpleHome1003→Danmini / mask_mih | 0.576667 | 0.096667 | 0.196667 | มี | ไม่มี |
| Danmini→SimpleHome1003 / mask_mih | 0.116667 | 0.510000 | 0.066667 | ไม่มี | ไม่มี |
| Samsung→Danmini / mask_mih | 0.386667 | 0.053333 | 0.810000 | มี | มี |
| Danmini→Samsung / mask_mih | 0.083333 | 0.366667 | 0.003333 | ไม่มี | ไม่มี |
| Ennio→Danmini / mask_mih | 0.610000 | 0.116667 | 0.803333 | มี | มี |
| Danmini→Ennio / mask_mih | 0.163333 | 0.356229 | 0.863333 | มี | มี |
| Ecobee→Danmini / mask_mih | 0.163333 | 0.053333 | 0.170000 | มี | มี |
| Danmini→Ecobee / mask_mih | 0.076667 | 0.103333 | 0.163333 | มี | มี |

## กราฟ

![Focus score ECDF](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/01_focus_ECDF.png)

![Candidate threshold feasibility](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/02_threshold_bounds.png)

![Focus policy tradeoffs](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/03_focus_tradeoff.png)

## การตรวจรับ

ทดสอบties/floor/counts/ceiling>=/กรณีไม่มีช่วง ตรวจsourcecutoff40ตรงเดิม sourceblocks200ผ่านงบ, independentcountsทุกpolicy/class/subgroup,sklearnAUC/scipyKS และboundaryminimalityทั้งfloorและceilingด้วยnextafter รายละเอียดจำนวนจริงในintegrity.json ตรวจSHAparentV10/V6รวมโมเดล/คะแนน/ผลและ25supplied+89extractedก่อนหลัง ไม่มีfit/inferenceใหม่

source/protocolตรึงก่อนคำนวณในdiagnostic_lock.json เป็นposthocdevelopment ไม่ใช่preregisteredindependenttest ไม่เปลี่ยนguards/label/overlapหลังเห็นผล ไม่เปลี่ยนcutoffใช้งานหรือเปิดoutertest


# สรุปความหมายของผลตรวจรุ่น11

**ตรวจคะแนนและการถ่ายโอนจุดตัดรอบนี้เสร็จแล้ว** ใช้RF11รุ่น10และbaselineเดิม ไม่มีfit/inferenceใหม่ ผลจำกัดfold04/seed44และแถวdevelopmentเดิม

## พบปัญหาสองส่วน

1. **คะแนนปกติเปลี่ยนเมื่อข้ามอุปกรณ์** เช่นSimpleHome1003ต้องใช้sourcecutoff0.57667เพื่อคุมbenignต้นทาง แต่เมื่อนำไปDanminiจะพลาดUDPมาก การลองลดเป็น0.09667บนtargetเองทำUDP62/102→98/102 และFPRtarget0.002→0.72%ได้ ทว่าถ้านำcutoffเดียวกันกลับไปsourceSimpleHome1003จะเตือนผิด15.45%และผิดงบ1%ครบทั้ง5blocks จึงไม่ใช่cutoffเดียวที่ย้ายใช้ได้โดยตรง
2. **คะแนนโจมตีบางแถวทับซ้อนbenign** เช่นDanmini→Samsung: เพื่อคุมtargetFPตามเกณฑ์ต้องใช้threshold>=0.36666666666666675 แต่เพื่อรักษาTCPalertsตามguardเดิมต้องthreshold<=0.0033333333333332993 สองช่วงไม่ทับกัน การใช้target-gateoracleลดFPR6.09→0.81% แต่commonTCP84/87→78/87 และUDP100/103→81/103

จุดตัดtargetoracleใช้benigntargetชุดเดียวกับที่วัดผล เป็นขีดจำกัดเพื่อวินิจฉัย ห้ามนำค่าที่เห็นไปdeployหรืออ้างเป็นindependenttest Recallceilingยังใช้attacklabelsheldในการตรวจหลังผลถูกตรึง จึงไม่ใช่สูตรcalibrationที่นำไปเลือกจุดตัดใช้งานได้

## สรุปขอบเขต20คู่ของRF11mask

- **14คู่**: มีช่วงที่ผ่านsource1%/targetdevice1.2%/targetblock2%และRecallcountconstraintsที่ตรวจได้พร้อมกันในsampleนี้ ยังไม่รับรองglobalmacroRecallguardหรือqualityทุกข้อ
- **5คู่**: แม้อนุญาตoracleจากbenigntarget ก็ไม่มีthresholdบนคะแนนชุดนี้ที่ผ่านtargetFPcountsและรักษาRecallตามbaselineguardsพร้อมกัน ได้แก่ Danmini→Samsung,Danmini→SimpleHome1003,Ecobee→SimpleHome1003,Ecobee→Ennio,SimpleHome1003→Ecobee
- **1คู่**: SimpleHome1003→Danmini มีช่วงtarget-onlyแต่ขัดกับsourcebudgetเดิม

baselineก่อนmaskมีช่วงtarget-only/joint10/20คู่ ส่วนmaskเพิ่มเป็น15/20และ14/20ตามลำดับ จึงเป็นการปรับที่ช่วยrepresentationบางส่วน แต่ยังไม่ครบเกณฑ์

## เกณฑ์Recallมีความเข้มอย่างไร

ยึดbaselinealertsเดิมและยอมเสียfloor(1%×n)ตามprotocol ดังนั้นcommonTCPของSamsungn87ยอมเสีย0แถว และbaselineตรวจได้87/87 ตอนsourcecutoffเดิม รุ่นmaskปัจจุบันตรวจ84/87แล้วจึงไม่ผ่านการรักษาRecallรายคู่นี้ตั้งแต่ต้น การพิสูจน์ว่าไม่มีช่วงหมายถึงไม่ผ่านเงื่อนไขที่ตรึงไว้ในsampleนี้ ไม่ได้แปลว่าโมเดลแยกโจมตีไม่ได้เลยหรือไม่มีประโยชน์

บางคู่ทั้งsourceและheldจึงมีscore/thresholdtradeoffต่างกัน AUCสูงเฉลี่ยไม่รับประกันว่าจะรักษาการโจมตีทุกแถวใกล้ช่วงFPRต่ำได้ ตัวเลขthresholdในรายงานสรุปปัดเพื่ออ่าน แต่ผลbound/minimalityใช้float64เต็มรวมtiesด้วย>=

## สิ่งที่ควรทำต่อ

**คงRF11maskเป็นcandidateวิจัย แล้วทดลองปรับการฝึกหนึ่งปัจจัยเพื่อแก้การแยกคะแนน** การหาค่าcutoffใหม่เพียงอย่างเดียวบนscoresเดิมไม่สามารถผ่านcomponentguardsครบ20คู่ภายใต้เงื่อนไขปัจจุบันได้ จึงยังไม่ควรขยายfolds/seedsเป็นการยืนยันความเสถียร

เสนอการทดลองจำกัดถัดไป: ปรับmax_featuresของRF11maskจากsqrtเป็น0.30 โดยคงmask30columns/actualrows/115schema/depth/leaf/trees/seed/classweightsทั้งหมด ใช้10fitsets/20directionsเดิม และตรวจguardsV6/V10เทียบbaseline115เดิมครบ พร้อมรายงานเทียบRF11maskปัจจุบันด้วย สมมติฐานคือการให้แต่ละnodeพิจารณาfeaturesมากขึ้นอาจช่วยหาจุดแบ่งที่ใช้สัญญาณแยกกลุ่มที่ยังพลาด เป็นเพียงสมมติฐาน ไม่ได้พิสูจน์จากoracleและอาจทำให้overfitหรือFPสูงขึ้น จึงต้องตรึงprotocolก่อนfit

ยังไม่ได้เริ่มการฝึกmax_featuresรอบนี้ ไม่ใช้ผลtargetlabelsเลือกแถวฝึก/น้ำหนัก ไม่เปลี่ยนguardsให้ผ่านย้อนหลัง ไม่ใช้oraclecutoffจริง ไม่แทนbaselineอัตโนมัติ หากpilotใหม่ผ่านครบจึงยืนยันหลายfolds/seeds

**หัวข้อความเสถียรยังไม่ปิด** Dataset/labels/115features/AE/โมเดลและcutoffใช้งานเดิมไม่เปลี่ยน ไม่เปิดoutertest
