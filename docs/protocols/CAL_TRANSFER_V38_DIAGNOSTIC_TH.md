# ตรวจการถ่ายโอนจุดตัด CAL รุ่น37 เทียบรุ่น36 — รุ่น38

วันที่28ตุลาคม2026 ผู้ใช้ขอวิเคราะห์ก่อนเปลี่ยนวิธีเลือกแถวอีกครั้ง ใช้cachedscores/cutsรุ่น36/37ที่ตรึงไว้เท่านั้น ไม่fit/predict/เปลี่ยนsampler/features/weights ไม่เลือกcutหรือpolicyจากEVAL ไม่เปลี่ยนผลตัดสินรุ่น37

## คำถามและcohorts

3innerfoldsกันEcobee/Ennio/SimpleHomeเหมือนเดิม แต่ละโมเดลใช้CAL4sourceชุดเดียวกันและEVALrowsเดิม รวม30cachedscorebundles(2versions×3folds×5) ตรวจmetadata/globalrolesตรงกัน ไม่เปิด4outervalidation/test

เปรียบscorequantiles/tailsทั้งrow/pattern, pooledCAL/แต่ละsource/20CALblocks และheldbenign/5EVALblocks ตรวจcutorderstatisticsและsource/blockที่กำหนดcutสูงสุดก่อน–หลัง การมีcutคุมsourcefalsepositive≤1%ไม่ใช่หลักประกันว่าheldเครื่องใหม่จะ≤1.2%/ทุกblock≤2%

## วิธีที่อนุญาต — วินิจฉัยเท่านั้น

1. ใช้cutรุ่น36และ37เดิม คำนวณ3จุด: B36score@cut36; D37score@cut36; D37score@cut37 เพื่อแยกscorecomponentกับcutcomponentเชิงคำนวณ ผลรวมต้องเท่าการเปลี่ยนFP/FNจริง การแยกนี้ขึ้นกับเส้นทางcounterfactual ไม่ใช่causalproofของfeatures ไม่เลือกใช้cutเดิมเป็นcandidateเพิ่มจากEVAL
2. ตรวจCALแต่ละblockด้วยorderstatงบfloor1%/nextafter/>=และmin1000เหมือนpolicyเดิม รวม120sourceblocksของสองรุ่น ต้องreproduce6officialcutsและbindingconstraintsตรงทุกบิต ไม่มีepsilonใหม่ในการแจ้งเตือน รายงานexacttiesและnearcut1e-12เพื่อแยกความละเอียดfloatโดยไม่เปลี่ยนกฎ
3. Source-onlyleave-one-CAL-source sensitivity: ตัดsourceหนึ่งออกจากการตั้งcut ใช้max15blockcutsของอีก3sourceและวัดบนCALsourceที่ตัดออก รวม24กรณี อุปกรณ์นั้นยังอยู่ในmodelFIT จึงเป็นcalibration-sourceholdout ไม่ใช่unseen-device/modelholdout ห้ามอ้างว่าเป็นหลักฐานgeneralizationเต็มรูปแบบ ไม่ใช้heldEVALประเมินderivedcutsชุดนี้ และไม่เลือกpolicyจากsensitivityนี้ในงาน38
4. Leave-one-CAL-block sensitivity: maxของ19blockcutsที่เหลือ ใช้วัดcutdominanceเท่านั้น ไม่ทดลองบนheldEVAL ไม่มีการเพิ่มชุดthresholdgridเพื่อหาFPRที่ผ่าน
5. เปรียบCAL-scoreCDFกับheldbenignCDF/quantiles/scoretailและpatterncountsเชิงบรรยาย ไม่ใช้heldquantileหรือEVALlabelเลือกcut ไม่มีการปรับbudget/guardย้อนหลัง

## ข้อจำกัดและหลักฐาน

Rankblocksเป็นส่วนแบ่งตามลำดับแถวที่กำหนดไว้ ไม่ใช่sessionอิสระหรือช่วงเวลาจริงที่ยืนยันได้ Scoresของinputgroupซ้ำไม่ใช่เหตุการณ์อิสระ รายงานrow/patternweightคู่กัน CALleave-sourceยังมีFITของsourceอยู่ในโมเดล ผลนี้ไม่ประเมินuncertaintyจากtrainingseedหรือการresampleCALใหม่ และไม่แทนหลายfolds/seeds

Auditคำนวณorderstatsด้วยdescendingอันดับอิสระและตรวจFPR/classcountsกับparentmetrics ตรวจadditiveFP/FN/227cutshiftcases/30scoreSHAและglobalroles ตรวจsourceไม่มีfit/predictcalls parentmodels/cuts/sampling/CSV/cache/referenceไม่เปลี่ยน ให้ผลposthocdiagnosticและข้อเสนอถัดไปเท่านั้น ไม่มีauto-promote
