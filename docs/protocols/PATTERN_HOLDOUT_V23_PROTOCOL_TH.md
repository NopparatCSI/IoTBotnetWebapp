# ออกแบบglobal input-pattern holdout — รุ่น23

27ตุลาคม2026 · preparation/design only · ใช้originaltrain5/fold04seed44เดิม ไม่มีfit/predictใหม่ ไม่เปิดoutervalidation/test ไม่เปลี่ยนreference2k/featuremask85/weights/AE/dataset

คำถามใหม่คือการตรวจinputvectorsที่ไม่เคยอยู่ในtrainingหรือthresholdcalibrationของโมเดลใหม่ ภายใน11คลาสเดิม ไม่ใช่zero-day/attack-family holdout และไม่ใช่การทดสอบอนาคตตามเวลา เพราะข้อมูลไม่มีsession/timestampดิบให้พิสูจน์ความเป็นอิสระของhistory windows

## กติกากลุ่มและroleที่ตรึงก่อนตรวจsupport

ใช้hashfloat32ของactual85featuresหลังMI_dir/Hmask30เดิม ให้hashเดียวกันทุกอุปกรณ์/ทุกlabelเป็นgroupเดียว ห้ามแยกgroupข้ามroles เก็บlabel-membershipbitmask/device-membershipและจำนวนแถว แสดงconflicting-label groupsทั้งmulticlassและbenign-vs-attack ไม่ทิ้งหรือแตกgroupเพื่อให้คะแนนดีขึ้น

เลือกกลุ่มที่มีจำนวนแถวสูงสุดของแต่ละsourcefileเป็นanchorFIT (ถ้าเสมอเลือกhashที่เรียงก่อน) รวมanchorsข้ามไฟล์แล้วตรึงไว้ในFITเท่านั้น เพื่อให้ส่วนฝึกมีpatternsหลักและไม่สูญเสียclasspoolเพราะgroupที่ครองแถวส่วนใหญ่ถูกย้ายไปevaluation Ruleนี้ใช้ความถี่ข้อมูลoriginaltrainอย่างเดียว ไม่ใช้ผลโมเดล จึงเป็นfrequency-anchoredstress-test ไม่ใช่การสุ่มtestแทนความถี่ทราฟฟิกธรรมชาติ

แยกremaininggroupsเป็นstrataตามชุดlabelทั้งหมดของgroup แล้วshuffleด้วยdefault_rng([44,23,label_bitmask])บนลำดับhashที่sortแล้ว ใช้largest-remainderapportionmentและtie priority FIT,CAL,EVAL ไม่มีrerollseedหรือเปลี่ยนอัตราหลังดูsupport

- กลุ่มที่มีbenignอยู่ในlabelset: FIT20%,CAL40%,EVAL40% ของremaininguniquegroups เหตุผลคือEcobeeมีbenign13,113แถวเดิม ต้องเผื่ออย่างน้อย5,000แถวทั้งCALและEVALสำหรับ5rankblocks×min1000 จึงยอมให้trainingbenignลดลงและรายงานจำนวนใหม่
- กลุ่มpureattack (ไม่มีbenignในlabelset): FIT75%,CAL0%,EVAL25% ของremaininguniquegroups Calibrationใช้benignเท่านั้นจึงไม่กันpureattackไว้โดยไม่จำเป็น หากmixedgroupมีbenignให้ใช้กฎbenignทั้งgroupและรายงานattackrowsที่อยู่CALว่าไม่ใช้เลือกthreshold
- อัตราข้างต้นเป็นอัตราuniquegroupsหลังแยกanchors ไม่ใช่ร้อยละแถว จำนวนแถวจริงอาจต่างมากและต้องรายงาน ไม่อ้างเป็นnatural-prevalence/independent-eventtest

## Rolesระดับอุปกรณ์และงบฝึกใหม่

ยังใช้10fitsets/20ทิศทางเดิม แต่ใหม่ทั้งหมดในเชิงข้อมูล: trainingใช้เฉพาะFITgroupsจากสามfitdevices; thresholdcalibrationใช้เฉพาะbenignCALgroupsของcalibrationdeviceที่กันจากfit3; evaluationใช้เฉพาะEVALgroupsของhelddeviceที่กันจากfit3และcaldevice Globalgroup rolesทำให้EVALgroupsไม่อยู่ในFIT/CALของอุปกรณ์ใดเลย แม้groupนั้นเคยมีในแถวฝึกของโมเดลเก่า ดังนั้นห้ามreuseโมเดล/คะแนน2k10kเดิมเป็นcontrolของsplitใหม่ ต้องrefitcontrols

งบต่อclass/fileของแต่ละfitset=minimum(cap,จำนวนFITrowsน้อยสุดในfit-sourcefilesที่มีclassนั้น) โดยcapbenign=13,113และattack=10,000 ใช้fit3เท่านั้นตั้งงบและคงจำนวนเท่ากันระหว่างอุปกรณ์ที่มีclassนั้นตามcommon-minimumpolicy ห้ามใช้countsของcal/heldตั้งงบ ห้ามoversampleเพื่อเรียกจำนวนเดิม หากattackbudgetต่ำกว่า10kให้รายงานrequested10kไม่feasible ไม่เปลี่ยนชื่ออ้างว่า10kจริง Benignจะลดลงตามgroupsที่กันไว้และต้องแสดงจริง

ตรวจก่อนfitว่าแต่ละpresent-fitfileมี>=1000แถว,ทุกclass0..10มีfitcoverage,sourceCALbenignและEVALbenignมี>=1000ต่อ5rankblocks (recomputeblocksตามลำดับrawrowภายในrole subset),TCP/UDP/UDPplainEVALมี>=20แถวต่อheldในอย่างน้อย2held รวมdistinctgroups/จำนวนdevicesและMirai_scanแยก ถ้าไม่พอหยุดที่design/report ไม่ลดเกณฑ์หรือปรับratio/seedเงียบๆ แม้feasibleงานนี้ก็ยังfit_authorized=false

## สัญญาสำหรับการทดลองภายหลัง — ยังไม่เริ่มfitในงานนี้

Primarycomparisonควรเป็น10k-uniformcontrolใหม่เทียบ10k-coveragecandidateใหม่ ภายใต้FITpools/งบ/labels/file slots/RF/mask/weightsเดียวกัน เปลี่ยนเฉพาะselectorของTCP/UDP/mirai_scan Baselineเลือกแบบไม่คืนตัวอย่างจากFITeligiblepositionsด้วยseedที่ต้องตรึงในfitprotocol; coverageเลือกrepresentativesเฉพาะFITsubset ห้ามส่งfullfilehashesที่รวมCAL/EVALเข้าsamplerรุ่น22แล้วดึงreservedpatternsกลับเข้าฝึก

Source-onlycalibrationคง1%integer/>=/nextafter/max5blocks/min1000 ไม่ใช้CALattacklabelsหรือEVALlabelsเลือกthreshold คงFPRdevice<=1.2%/ทุกblock<=2%,Recall/type/coveragepreservationเดิมในการทดลองใหม่ แต่ผลชุดEVALนี้เป็นconditional-new-patternstress-test ไม่ใช่FPRบนทราฟฟิกธรรมชาติทั้งอุปกรณ์ รายงานrowweightedและpatternweightedพร้อมgroup counts และหากคำนวณCIให้resampleทั้งglobalgroups ไม่ถือแถวซ้ำเป็นอิสระ

รูปแบบใกล้เคียง/near-duplicatesหรือhistory-windowoverlapอาจยังอยู่คนละgroup เพราะกลุ่มนี้กันexact85inputเท่านั้น ไม่อ้างsession independenceหรือgeneralizationต่อunknownclasses ต้องระบุdevelopment/posthocscopeและเก็บoutervalidation/testไว้ตามแผนหลัก

## ตรวจรับและผลส่งมอบ

ตรึงsource/tests/protocol/parent/cacheก่อนสร้างroles แล้วตรึงglobalgroups+45fileassignmentsก่อนsupportaudit เก็บhashes/roles/rawrowIDs/metadata/anchors/strata/จำนวนจริงทุกclass/device/20route budgets/fit-eligiblepoolsแยกdataset ตรวจrole85hashintersectionทั้งสามคู่ต้อง0,conflictinglabelsอยู่roleเดียว,ทุกgroupassign deterministic,anchorsFIT,mincounts/eligibilityซ้ำตรง,source/cache/models/CSVคงเดิม พร้อมreportไทยละเอียด/มือใหม่/กราฟ/updatecurrentdocsแบบเก็บก่อนแก้/manifest งานนี้ไม่สร้างmodel/threshold/คะแนนFPRใหม่หรือย้ายreference
