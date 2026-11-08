# ทดลองตั้งจุดตัด CAL หลายอุปกรณ์ — รุ่น25

27 ตุลาคม 2026 · ผู้ใช้ให้เก็บ coverage model รุ่น24 และทดลอง CAL หลายอุปกรณ์ · 0โมเดลใหม่

คง model.joblib ของ V24/coverage10k/fit_07 SHA เดิม ใช้FIT/CAL/EVAL global-pattern rolesรุ่น23เดิม ไม่แก้CSV/labels/AE/featuremask85/weights ไม่เปิดoutervalidation/test ไม่เลื่อนcurrentreference2k ผลEVALรุ่น24เคยทราบแล้ว จึงเป็นposthoc development experiment ไม่อ้างว่าทดสอบแบบไม่เคยเห็นผลมาก่อน กติกาต่อไปนี้ตรึงก่อนinferenceCALใหม่และก่อนคำนวณผลประเมินใหม่ ห้ามเลือกpolicyจากEVAL

## แหล่ง CAL

สำหรับแต่ละheldในDanmini/Samsung ใช้CAL benignของอีก4devicesในoriginaltrain5 ได้แก่fit3(Ecobee,Ennio,SimpleHome1003)ร่วมกับcaldeviceเดิม ต้องตัดhelddeviceออกจากทั้งข้อมูลและconstraints CALของfit3ไม่ใช่แถวFITที่โมเดลฝึก: V23กันglobalgroupsไว้คนละroleแล้ว ทุกCALgroupต้องไม่อยู่FIT/EVALของอุปกรณ์ใด

ใช้CALscoresเดิมของDanmini/Samsungจากcoverageรุ่น24และคำนวณเพิ่มเฉพาะCALbenign3devicesของfit3 รวม28,760แถว/3scorebundles เก็บcohorts/rowIDs/metadata/featureSHAและsealก่อนinference ตรึง5CALscore referencesก่อนคำนวณthreshold ทุกsourceต้องมี5rankblocksรุ่น23และ>=1000แถวต่อblock ไม่ลดminimum

## กติกาจุดตัดที่กำหนดล่วงหน้า

ทุกวิธีใช้คะแนน1−P(benign),alertเมื่อscore>=cutoff,integerfloor(1%×n)และnextafter(score_boundary,+inf)เพื่อคุมties

- single_source: controlเดิม ใช้max5blockcutsของcaldeviceเดิม ต้องคำนวณได้thresholdและผลตรงV24ทุกค่า
- pooled: ข้อมูลประกอบ รวม4sourceCALrowsแล้วตั้งcut1%รวม แหล่งที่มีแถวมากจะมีน้ำหนักมากกว่า ไม่รับประกัน1%ทุกdevice/block
- device_max: ข้อมูลประกอบ ตั้ง1%ต่อsourcedeviceทั้งก้อนแล้วใช้cutสูงสุด คุมทุกsourcedevice แต่ไม่รับประกันทุกblock
- **block_max: primary** ตั้ง1%ในทุกsource-device×block รวม20constraintsแล้วใช้cutสูงสุด คุมทุกsourceblock โดยthresholdต้อง>=single_sourceเดิมของrouteนั้น เพราะรวมconstraintsเดิมไว้ด้วย

บันทึกcounts/FPbudget/violationsของทุกsourceและblock รวมbindingconstraintsที่ทำให้primarycutสูงสุด ไม่ใช้EVALเลือกจากสามวิธีรอง ไม่เลือกbudgetหรือseedใหม่หลังดูผล ตรึง6multi-source cutoffsและ2single-source controlsก่อนre-evaluation

## ประเมินและตัดสินใจ

ใช้EVALscores/rowsเดิมของcoverageV24ทั้งสองheld ไม่predictEVALเพื่อหาcut เปลี่ยนเฉพาะการตัดสิน>=threshold รายงานFPR/FP/FN/perclassattackRecall/closed-setF1/gatedF1/5benignblockFPR ทั้งrowweightedและหนึ่งเสียงต่อglobalgroupต่อdevice Closed-setargmaxไม่เปลี่ยนเพราะโมเดลเดิม แต่gatedclassificationอาจเปลี่ยนจากthreshold

Primaryสำเร็จเชิงpilotก็ต่อเมื่อFPRทุกheld<=1.2%,ทุกbenignblock<=2%,attackalertsรายคลาสลดจากcoverage-single-sourceไม่เกินfloor(1%×support),class-balanced/device-balancedmacroattackRecallลด<=0.1percentagepoint,present-classclosed-setmacroF1ลด<=1pp,มีrecallโจมตีเป็นบวก และmean-deviceFPRลดจริง ไม่ใช้FNรวมกลบTCP/UDPที่มีsupportน้อย แม้ผ่านก็ไม่promoteหรือสรุปเสถียรครบ5devices; UDPplainมีเพียงDanminiในpilotนี้

คำนวณpairedclass-stratifiedglobal-groupbootstrap2,000ครั้งเฉพาะprimaryเทียบsingle-source ด้วยseedและalgorithmV24เดิม ([44,24,2400,class_index]) จับทั้งgroupร่วมทุกdevice/ทั้งสองวิธี รายงานdeltaprimary−singleและ95%CIสำหรับFPR/Recallbenign,TCP,UDP,Mirai_scan,UDPplain ทั้งrow/pattern แบบconditionalบนmodel/cuts/splitเดิม ไม่ใช้CIเลือกthresholdและไม่ถือแถวซ้ำเป็นข้อมูลอิสระ

ตรวจรับโดยสร้าง3cohortsซ้ำจากV23assignments ตรวจhash/metadata/roleและno-overlap รันCALscoresซ้ำทั้ง5sourcesรวม3ใหม่+2เดิมและEVAL2เดิม ตรวจthresholds/sourceconstraints/metrics/decision/bootstrapซ้ำ เก็บretained_candidate.jsonอ้างmodelpath+SHAเดิม ไม่มีfit/trainer/โมเดลใหม่ คงทุกparentmanifestและcache/model/referenceเดิม เก็บเอกสารฉบับก่อนแก้พร้อมmanifestใหม่ หากลดFPแต่ทำให้Recallเสียเกินเกณฑ์ต้องสรุปว่าไม่ผ่าน ไม่ผ่อนเกณฑ์หรือเลือกวิธีรองย้อนหลัง
