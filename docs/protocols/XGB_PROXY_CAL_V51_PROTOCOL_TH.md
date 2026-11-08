# รุ่น51 — เทียบ pooled กับ source-max proxy CAL บน depth6 เดิม

30 ตุลาคม 2026 · ตรึงก่อนอ่านคะแนนสำหรับคำนวณจุดตัดcandidate

ผู้ใช้อนุญาตเดินตามแผนหลัง50ตามลำดับ รอบ51เป็นข้อ1: replayกฎCALเท่านั้น ไม่ฝึก/predict/เปลี่ยนweights/rows/features/dataset/reference10/WebApp36หรือofficialcuts

อ่านตัวเลขเฉพาะ6scores.npzของdepth6รุ่น49 (3fold×PROXY_CAL/MODEL_DEV) ผูกSHAกับmanifest49; depth3/officialCAL/EVAL/outer4/FITarrays/modelobjectsไม่มีสิทธิ์ใน51 ใช้metadata/JSONผูกบริบทเดิมได้

baselineคือpooledcut49ของdepth6 คำนวณซ้ำจากPROXY_CALnormalเพื่อยืนยันตรงเดิม Candidateเดียว: sourceแต่ละเครื่องใน4fit_devicesมีnormal≥100rows/≥100groups; ทั้งCAL≥500rows/≥200groups ทุกsourcecut=nextafter(descending_scores[floor(n_source/100)],+inf); candidatecut=max4sourcecuts ใช้หนึ่งcutต่อfold ไม่routeตามเครื่องinput

ตรึง3candidatecutsและหลักฐานSHAครบก่อนrunnerเปิดMODEL_DEV; ต้องตรวจcut≥baselineและempiricalCALFP≤floor1%ทุกsource ไม่ใช้DEVเลือกcut/percentile ไม่มีเพิ่มpolicyหรือผ่อนเกณฑ์หลังเห็นผล DEVนี้เคยเห็นใน49/50แล้ว จึงเป็นexploratory ไม่ใช่confirmation

เกณฑ์เทียบcandidateกับpooledบนคะแนนเดียวกัน: rowFPR≤1.2%ทุก12source-cells, meanFPRเฉลี่ยcellsลดจริง, perclasslostalerts≤support//100ทุกclass/fold, balancedmacroattackRecallลด≤0.001, closedpresentF1คงเดิม ตรวจ11class/≥20groupsต่อclass/normal≥100groupsต่อsource Missing/NaN/SHAหรือidentityผิดหยุด ต้องมีFPไม่เพิ่ม/FNไม่ลดตามmonotoniccut และเก็บทุกแถว/label/mixedgroupเดิม ไม่หักtypeerrorbound

ทดสอบsyntheticก่อนจริง: ties/budget/nextafter1/monotonic/source missing/support/role+depth+SHA/DEVก่อนproof/tamper/3cutproof/globalguard/rareclassloss/closedinvarianceและvector-scalarparity เก็บsource/tests/runtime/lockก่อนจริง มีauditอิสระcalibration/metrics/decision และเก็บattemptเดิมหากผิด

ถ้าตกปิดcandidatepolicy ไม่ไล่percentileต่อ ถ้าผ่านได้เพียงproxyที่สอดคล้องเป้าหมาย ยังไม่แทนofficialCALหรือเป็นเหตุfullrefitสูตร44เดิมซ้ำ จากนั้นเดินข้อ2 FITcoverage/weightauditแยกversionตามคำสั่งผู้ใช้ เก็บHistorychat/SummarySimple51/Historyและเอกสารร่วมฉบับก่อนครบ
